"""Renderizador 9:16 (1080×1920, 30 fps, 45,0 s) de la ecuación de continuidad.

Construye cuadro a cuadro la animación física de la tobera convergente para
agua incompresible (tapón marcador advectado y líneas de flujo) y gas
compresible (volúmenes finitos upwind con pulsos y oleada de bomba), siguiendo
el esqueleto maestro de 45 s de Reox Lab y codificando con FFmpeg (H.264 + AAC).
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import math
from pathlib import Path
import subprocess
import tempfile
import tokenize
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ecuacion_continuidad.audio import guardar_wav_cc0
from ecuacion_continuidad.continuidad import (
    LINEAS_NUCLEO_TECNICO,
    ParametrosGas,
    ParametrosTobera,
    ResultadoAgua,
    ResultadoGas,
    ResultadoMediciones,
    area_tubo,
    formatear_cientifico_coma,
    formatear_coma,
    medir_todo,
    radio_tubo,
    simular_agua_incompresible,
    simular_gas_compresible,
    velocidad_agua_1d,
)

ANCHO = 1080
ALTO = 1920
FPS = 30
DURACION_S = 45.0
TOTAL_FOTOGRAMAS = int(round(DURACION_S * FPS))

# Paleta oficial Reox Lab y tonos físicos del fluido
COLOR_CARBON = (19, 19, 21)
COLOR_VINO = (128, 0, 30)
COLOR_DORADO = (204, 167, 87)
COLOR_DORADO_CLARO = (244, 216, 146)
COLOR_BLANCO = (245, 245, 247)
COLOR_GRIS = (165, 168, 178)
COLOR_BORDE = (48, 54, 68)
COLOR_PANEL = (24, 27, 35)
COLOR_PANEL_OSCURO = (13, 15, 21)

COLOR_AGUA_OSCURO = (18, 72, 114)
COLOR_AGUA_MEDIO = (38, 148, 214)
COLOR_AGUA_CLARO = (118, 212, 250)
COLOR_TAPON_ROJO = (225, 29, 72)
COLOR_TAPON_BRILLO = (251, 113, 133)
COLOR_TEAL = (94, 234, 212)
COLOR_AMBAR = (245, 158, 11)

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_LOGO_DEFAULT = RAIZ_PROYECTO / "assets" / "logo-v2.png"
RUTA_VIDEO_DEFAULT = RAIZ_PROYECTO / "video" / "ecuacion-continuidad-9x16-v100.mp4"
RUTA_PORTADA_DEFAULT = RAIZ_PROYECTO / "video" / "ecuacion-continuidad-portada.png"


def _buscar_fuente(preferencias: tuple[str, ...]) -> str:
    """Devuelve la primera ruta tipográfica disponible de la lista dada.

    Qué hace:
        Comprueba en orden qué archivo `.ttf` existe en disco para evitar caer
        en la tipografía bitmap por defecto de Pillow.

    Parámetros:
        preferencias: Tupla ordenada de rutas candidatas.

    Devuelve:
        Ruta absoluta al primer archivo encontrado.

    Lo no obvio:
        Lanza `FileNotFoundError` si ninguna candidata existe en el sistema.
    """
    for ruta in preferencias:
        if Path(ruta).is_file():
            return ruta
    raise FileNotFoundError(f"No se encontró ninguna tipografía en: {preferencias}")


RUTA_FUENTE_TITULO = _buscar_fuente(
    (
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    )
)
RUTA_FUENTE_CUERPO = _buscar_fuente(
    (
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
)
RUTA_FUENTE_MATE_BOLD = _buscar_fuente(
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",)
)
RUTA_FUENTE_MATE = _buscar_fuente(
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",)
)
RUTA_FUENTE_MONO = _buscar_fuente(
    (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
    )
)


@dataclass
class ContextoRender:
    """Agrupa resultados precalculados, capas estáticas y caché de tipografías.

    Qué hace:
        Evita recalcular las simulaciones NumPy y reconstruir la cabecera o la
        tarjeta final en cada uno de los 1350 fotogramas.
    """

    tobera: ParametrosTobera
    gas_params: ParametrosGas
    agua: ResultadoAgua
    gas: ResultadoGas
    mediciones: ResultadoMediciones
    fondo_base: Image.Image
    tarjeta_final: Image.Image
    fuentes: dict[tuple[str, int], ImageFont.FreeTypeFont]

    def fuente(self, estilo: str, tam: int) -> ImageFont.FreeTypeFont:
        """Devuelve una instancia `ImageFont` cacheada para `(estilo, tam)`.

        Qué hace:
            Carga la fuente TrueType solicitada una sola vez por tamaño y estilo.

        Parámetros:
            estilo: Uno de `'titulo'`, `'cuerpo'`, `'mate'`, `'mate_bold'`, `'mono'`.
            tam: Tamaño en píxeles.

        Devuelve:
            Objeto `ImageFont.FreeTypeFont`.

        Lo no obvio:
            Usa DejaVu para cadenas con subíndices o superíndices matemáticos.
        """
        clave = (estilo, tam)
        if clave not in self.fuentes:
            rutas = {
                "titulo": RUTA_FUENTE_TITULO,
                "cuerpo": RUTA_FUENTE_CUERPO,
                "mate": RUTA_FUENTE_MATE,
                "mate_bold": RUTA_FUENTE_MATE_BOLD,
                "mono": RUTA_FUENTE_MONO,
            }
            self.fuentes[clave] = ImageFont.truetype(rutas[estilo], tam)
        return self.fuentes[clave]


def _suavizar(u: float) -> float:
    """Aplica suavizado hermítico cúbico (smoothstep) acotado en `[0, 1]`.

    Qué hace:
        Suaviza transiciones geométricas sin saltos bruscos de velocidad.

    Parámetros:
        u: Parámetro normalizado en cualquier rango real.

    Devuelve:
        Flotante acotado a `[0, 1]`.

    Lo no obvio:
        Recorta `u` antes de evaluar `3u² - 2u³`.
    """
    t = max(0.0, min(1.0, float(u)))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, u: float) -> float:
    """Interpola linealmente entre `a` y `b` con peso `u`.

    Qué hace:
        Calcula `a + (b - a) * u`.

    Parámetros:
        a: Valor inicial.
        b: Valor final.
        u: Factor de mezcla.

    Devuelve:
        Valor interpolado como flotante.

    Lo no obvio:
        No acota `u` automáticamente.
    """
    return float(a + (b - a) * u)


def _cargar_logo_redondeado(ruta_logo: Path, tam: int, radio: int) -> Image.Image:
    """Carga `assets/logo-v2.png` con esquinas redondeadas y borde dorado.

    Qué hace:
        Redimensiona con LANCZOS, aplica máscara redondeada y añade un marco
        fino en `#CCA757`.

    Parámetros:
        ruta_logo: Ruta al PNG del logo v2.
        tam: Lado del cuadrado final en píxeles.
        radio: Radio de las esquinas en píxeles.

    Devuelve:
        Imagen RGBA de `(tam, tam)`.

    Lo no obvio:
        El aro dorado separa limpiamente el circuito sobre carbón y sobre vino.
    """
    im = Image.open(ruta_logo).convert("RGBA").resize((tam, tam), Image.Resampling.LANCZOS)
    masc = Image.new("L", (tam, tam), 0)
    ImageDraw.Draw(masc).rounded_rectangle((0, 0, tam - 1, tam - 1), radius=radio, fill=255)
    salida = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    salida.paste(im, (0, 0), masc)
    ImageDraw.Draw(salida).rounded_rectangle(
        (1, 1, tam - 2, tam - 2),
        radius=radio,
        outline=(*COLOR_DORADO, 215),
        width=2,
    )
    return salida


def _texto_centrado(
    draw: ImageDraw.ImageDraw,
    texto: str,
    cx: float,
    cy: float,
    fuente: ImageFont.FreeTypeFont,
    color: tuple[int, ...],
) -> None:
    """Dibuja `texto` centrado visualmente en `(cx, cy)` usando `textbbox`.

    Qué hace:
        Calcula el bounding box real del texto y compensa los desplazamientos
        tipográficos para centrar también signos como `¿`, `¡` o subíndices.

    Parámetros:
        draw: Contexto `ImageDraw`.
        texto: Cadena a renderizar.
        cx: Coordenada X del centro.
        cy: Coordenada Y del centro.
        fuente: Fuente FreeType.
        color: Tupla RGB o RGBA.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Compensar `(bb[0], bb[1])` evita que los títulos parezcan desplazados
        verticalmente respecto a las cajas.
    """
    bb = draw.textbbox((0, 0), texto, font=fuente)
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    x = int(round(cx - 0.5 * w - bb[0]))
    y = int(round(cy - 0.5 * h - bb[1]))
    draw.text((x, y), texto, font=fuente, fill=color)


def _texto_ajustado(
    draw: ImageDraw.ImageDraw,
    texto: str,
    cx: float,
    cy: float,
    ctx: ContextoRender,
    estilo: str,
    tam_inicial: int,
    color: tuple[int, ...],
    ancho_max: int = 960,
) -> None:
    """Dibuja un título centrado reduciendo el tamaño solo si supera `ancho_max`.

    Qué hace:
        Garantiza que ninguna línea desborde el ancho seguro del fotograma 1080p.

    Parámetros:
        draw: Contexto `ImageDraw`.
        texto: Cadena a dibujar.
        cx: Centro horizontal.
        cy: Centro vertical.
        ctx: Contexto con caché de fuentes.
        estilo: Estilo de fuente en `ctx.fuente`.
        tam_inicial: Tamaño deseado en píxeles.
        color: Color RGB/RGBA.
        ancho_max: Ancho máximo permitido en píxeles.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Mide el ancho real en píxeles con la fuente exacta antes de pintar y
        conmuta a DejaVu cuando aparecen símbolos matemáticos o flechas (`→`).
    """
    if any(c in texto for c in "→∂ρ₁₂₀⁻¹²³⁴⁵⁶⁷⁸⁹"):
        if estilo == "titulo":
            estilo = "mate_bold"
        elif estilo == "cuerpo":
            estilo = "mate"
    tam = tam_inicial
    f = ctx.fuente(estilo, tam)
    while tam > 24:
        bb = draw.textbbox((0, 0), texto, font=f)
        if (bb[2] - bb[0]) <= ancho_max:
            break
        tam -= 2
        f = ctx.fuente(estilo, tam)
    _texto_centrado(draw, texto, cx, cy, f, color)


def _construir_fondo_base(ruta_logo: Path) -> Image.Image:
    """Construye la capa fija de cabecera (0–42 s): logo v2, `REOX LAB`, pastilla y marca.

    Qué hace:
        Crea el fondo carbón `#131315` con leve halo vino superior, ubica el logo
        v2 + `REOX LAB` arriba desde el fotograma 0, añade la pastilla
        «Simulado con Python» en `y ≈ 134–178` y coloca una marca de agua discreta
        `@reoxlab` dentro de la zona segura.

    Parámetros:
        ruta_logo: Ruta a `assets/logo-v2.png`.

    Devuelve:
        Imagen RGB de `1080×1920`.

    Lo no obvio:
        La pastilla queda siempre bajo la cabecera (`y ≤ 178`), nunca en la
        franja inferior donde la tapa la interfaz de Shorts/Reels/TikTok.
    """
    yy, xx = np.mgrid[0:ALTO, 0:ANCHO]
    dx = (xx - ANCHO * 0.5) / (ANCHO * 0.65)
    dy = (yy - ALTO * 0.22) / (ALTO * 0.65)
    halo = np.exp(-(dx * dx + dy * dy) * 1.4)[:, :, None]

    arr = np.empty((ALTO, ANCHO, 3), dtype=np.float32)
    arr[:, :] = np.array(COLOR_CARBON, dtype=np.float32)
    arr = np.clip(arr + np.array([22.0, 4.0, 10.0], dtype=np.float32) * halo, 0, 255).astype(np.uint8)

    base = Image.fromarray(arr, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(base)

    # Cabecera fija: logo v2 + REOX LAB centrados en y = 78
    f_marca = ImageFont.truetype(RUTA_FUENTE_TITULO, 36)
    txt_marca = "REOX LAB"
    bb = draw.textbbox((0, 0), txt_marca, font=f_marca)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    tam_logo = 60
    esp = 18
    x0 = (ANCHO - (tam_logo + esp + tw)) // 2
    cy = 78
    logo = _cargar_logo_redondeado(ruta_logo, tam_logo, radio=14)
    base.paste(logo, (x0, cy - tam_logo // 2), logo)
    draw.text((x0 + tam_logo + esp - bb[0], cy - th // 2 - bb[1]), txt_marca, font=f_marca, fill=COLOR_BLANCO)

    # Pastilla «Simulado con Python» en y = 128..172
    f_pill = ImageFont.truetype(RUTA_FUENTE_CUERPO, 23)
    txt_pill = "Simulado con Python"
    bb_p = draw.textbbox((0, 0), txt_pill, font=f_pill)
    pw = (bb_p[2] - bb_p[0]) + 56
    ph = 42
    px0 = (ANCHO - pw) // 2
    py0 = 128
    draw.rounded_rectangle(
        (px0, py0, px0 + pw, py0 + ph),
        radius=ph // 2,
        fill=(38, 16, 24, 235),
        outline=(*COLOR_DORADO, 195),
        width=2,
    )
    dot_x = px0 + 24
    dot_y = py0 + ph // 2
    draw.ellipse((dot_x - 5, dot_y - 5, dot_x + 5, dot_y + 5), fill=COLOR_DORADO)
    draw.text(
        (dot_x + 14 - bb_p[0], dot_y - (bb_p[3] - bb_p[1]) // 2 - bb_p[1]),
        txt_pill,
        font=f_pill,
        fill=COLOR_DORADO_CLARO,
    )

    # Marca de agua discreta dentro de la zona segura (y = 1565 < 1600)
    f_wm = ImageFont.truetype(RUTA_FUENTE_CUERPO, 21)
    draw.text((76, 1558), "@reoxlab", font=f_wm, fill=(165, 168, 178, 95))

    return base.convert("RGB")


def _construir_tarjeta_final(ruta_logo: Path) -> Image.Image:
    """Construye la tarjeta final vino `#80001E` exclusiva de 42–45 s.

    Qué hace:
        Renderiza el diseño único de cierre con logo v2, «¡Suscríbete!» en
        dorado, «Ciencia y tecnología sin humo» en blanco y `@reoxlab` en dorado.

    Parámetros:
        ruta_logo: Ruta a `assets/logo-v2.png`.

    Devuelve:
        Imagen RGB de `1080×1920`.

    Lo no obvio:
        Conserva la tonalidad dominante `#80001E` con un sutil brillo central y
        marco dorado interior.
    """
    yy, xx = np.mgrid[0:ALTO, 0:ANCHO]
    dx = (xx - ANCHO * 0.5) / (ANCHO * 0.65)
    dy = (yy - ALTO * 0.44) / (ALTO * 0.55)
    halo = np.exp(-(dx * dx + dy * dy) * 1.5)[:, :, None]

    arr = np.empty((ALTO, ANCHO, 3), dtype=np.float32)
    arr[:, :] = np.array(COLOR_VINO, dtype=np.float32)
    arr = np.clip(arr + np.array([20.0, 4.0, 8.0], dtype=np.float32) * halo, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        (56, 118, ANCHO - 56, ALTO - 138),
        radius=36,
        outline=(*COLOR_DORADO, 115),
        width=2,
    )

    tam_logo = 236
    logo = _cargar_logo_redondeado(ruta_logo, tam_logo, radio=42)
    img.paste(logo, ((ANCHO - tam_logo) // 2, 430), logo)

    f_sub = ImageFont.truetype(RUTA_FUENTE_TITULO, 84)
    f_lema = ImageFont.truetype(RUTA_FUENTE_CUERPO, 44)
    f_handle = ImageFont.truetype(RUTA_FUENTE_TITULO, 54)

    _texto_centrado(draw, "¡Suscríbete!", ANCHO / 2, 835, f_sub, COLOR_DORADO)
    _texto_centrado(draw, "Ciencia y tecnología", ANCHO / 2, 990, f_lema, COLOR_BLANCO)
    _texto_centrado(draw, "sin humo", ANCHO / 2, 1055, f_lema, COLOR_BLANCO)

    draw.line((ANCHO // 2 - 120, 1165, ANCHO // 2 + 120, 1165), fill=(*COLOR_DORADO, 190), width=3)
    _texto_centrado(draw, "@reoxlab", ANCHO / 2, 1255, f_handle, COLOR_DORADO)
    return img.convert("RGB")


def crear_contexto_render(ruta_logo: Path = RUTA_LOGO_DEFAULT) -> ContextoRender:
    """Precalcula simulaciones de agua y gas, mediciones y capas base del render.

    Qué hace:
        Ejecuta una sola vez las simulaciones 1D en NumPy y genera el fondo base
        y la tarjeta final de cierre.

    Parámetros:
        ruta_logo: Ruta al archivo `assets/logo-v2.png`.

    Devuelve:
        Objeto `ContextoRender` reutilizable para todos los fotogramas.

    Lo no obvio:
        Reutilizar este contexto reduce el render de 1350 cuadros a unos segundos.
    """
    tobera = ParametrosTobera()
    gas_params = ParametrosGas()
    agua = simular_agua_incompresible(tobera=tobera)
    gas = simular_gas_compresible(tobera=tobera, gas=gas_params, pasos_por_muestra=10)
    mediciones = medir_todo(tobera=tobera, gas=gas_params)
    fondo_base = _construir_fondo_base(ruta_logo)
    tarjeta_final = _construir_tarjeta_final(ruta_logo)
    return ContextoRender(
        tobera=tobera,
        gas_params=gas_params,
        agua=agua,
        gas=gas,
        mediciones=mediciones,
        fondo_base=fondo_base,
        tarjeta_final=tarjeta_final,
        fuentes={},
    )


def _paleta_densidad_gas(rho_norm: np.ndarray) -> np.ndarray:
    """Mapea densidad normalizada `[0, 1]` a un gradiente RGB de alto contraste.

    Qué hace:
        Interpola entre azul pizarra (baja densidad en garganta), turquesa medio
        (densidad base), dorado Reox Lab (pulsos) y ámbar-naranja vivo (oleada).

    Parámetros:
        rho_norm: Arreglo NumPy en `[0, 1]` con la densidad normalizada.

    Devuelve:
        Arreglo `(..., 3)` float32 con valores RGB en `[0, 255]`.

    Lo no obvio:
        La curva evita tonos casi negros para que la garganta conserve contraste
        en pantallas móviles con compresión H.264.
    """
    stops = np.array([0.0, 0.28, 0.58, 0.84, 1.0], dtype=np.float32)
    colores = np.array(
        [
            [36.0, 96.0, 152.0],    # 0,96 kg/m³ (expansión en garganta)
            [52.0, 174.0, 168.0],   # 1,20 kg/m³ (base)
            [204, 167, 87],         # 1,45 kg/m³ (pulso)
            [245, 132, 42],         # 1,68 kg/m³ (oleada subiendo)
            [251, 74, 74],          # 1,81 kg/m³ (pico de oleada)
        ],
        dtype=np.float32,
    )
    u = np.clip(rho_norm, 0.0, 1.0).astype(np.float32)
    r = np.interp(u, stops, colores[:, 0])
    g = np.interp(u, stops, colores[:, 1])
    b = np.interp(u, stops, colores[:, 2])
    return np.stack([r, g, b], axis=-1)


def _dibujar_tobera_agua(
    img: Image.Image,
    ctx: ContextoRender,
    x0_px: int,
    x1_px: int,
    yc_px: int,
    r1_px: float,
    factor_estrechamiento: float,
    x_cola_m: float,
    x_frente_m: float,
    fase_particulas: float,
    mostrar_flechas: bool = True,
    escala_flechas: float = 1.0,
) -> None:
    """Dibuja la tobera con agua incompresible, líneas de flujo y tapón rojo.

    Qué hace:
        Rasteriza en NumPy el interior cilíndrico del tubo, tiñe exactamente el
        intervalo `[x_cola_m, x_frente_m]` como tapón marcador rojo conformado a
        las paredes, superpone 5 líneas de flujo, trazadores advectados y flechas
        de velocidad proporcionales a `v(x)`.

    Parámetros:
        img: Lienzo PIL destino.
        ctx: Contexto con geometría y parámetros del agua.
        x0_px: Borde izquierdo del tubo en pantalla (px).
        x1_px: Borde derecho del tubo en pantalla (px).
        yc_px: Centro vertical del tubo en pantalla (px).
        r1_px: Semialtura de la entrada en pantalla (px).
        factor_estrechamiento: Contracción en `[0, 1]`.
        x_cola_m: Posición de la cola del tapón en metros.
        x_frente_m: Posición del frente del tapón en metros.
        fase_particulas: Desplazamiento temporal continuo para partículas trazadoras.
        mostrar_flechas: Si dibuja flechas de velocidad en entrada y garganta.
        escala_flechas: Factor multiplicador visual de longitud de flechas.

    Devuelve:
        Ninguno (modifica `img` in-place).

    Lo no obvio:
        Como el tapón ocupa todo el radio interno `[-r(x), +r(x)]` entre
        `x_cola_m` y `x_frente_m`, su adelgazamiento y estiramiento simultáneos
        se aprecian con exactitud geométrica.
    """
    tobera = ctx.tobera
    l_m = tobera.longitud_m
    w_box = x1_px - x0_px
    xs_m = np.linspace(0.0, l_m, w_box)
    r_m = radio_tubo(xs_m, tobera=tobera, factor_estrechamiento=factor_estrechamiento)
    r_px = r_m * (r1_px / tobera.radio_entrada_m)

    pad_y = int(math.ceil(r1_px)) + 10
    y0_box = max(0, yc_px - pad_y)
    y1_box = min(ALTO, yc_px + pad_y + 1)

    arr = np.asarray(img, dtype=np.float32)
    parche = arr[y0_box:y1_box, x0_px:x1_px]

    ys_local = np.arange(y0_box, y1_box, dtype=np.float32)[:, None] - float(yc_px)
    r_row = r_px[None, :].astype(np.float32)
    dist_y = np.abs(ys_local)
    alpha = np.clip((r_row - dist_y) / 1.6, 0.0, 1.0)

    # Iluminación cilíndrica suave y ligero brillo especular superior
    eta = ys_local / np.maximum(r_row, 1.0)
    luz = 0.72 + 0.28 * np.cos(0.5 * math.pi * np.clip(eta, -1.0, 1.0))
    reflejo = np.exp(-(((eta + 0.45) / 0.18) ** 2)) * 0.24

    col_agua = np.array(COLOR_AGUA_MEDIO, dtype=np.float32)
    col_claro = np.array(COLOR_AGUA_CLARO, dtype=np.float32)
    base_fluido = col_agua[None, None, :] * luz[:, :, None] + col_claro[None, None, :] * reflejo[:, :, None]

    # Tapón marcador rojo con bordes suavizados en x_cola y x_frente
    dx_m = l_m / max(1, w_box - 1)
    suav_x = max(dx_m * 1.5, 0.004)
    m_cola = np.clip((xs_m - x_cola_m) / suav_x + 0.5, 0.0, 1.0)
    m_frente = np.clip((x_frente_m - xs_m) / suav_x + 0.5, 0.0, 1.0)
    m_tapon = (m_cola * m_frente)[None, :, None].astype(np.float32)

    col_tapon = np.array(COLOR_TAPON_ROJO, dtype=np.float32)
    col_tapon_br = np.array(COLOR_TAPON_BRILLO, dtype=np.float32)
    tapon_rgb = col_tapon[None, None, :] * luz[:, :, None] + col_tapon_br[None, None, :] * (reflejo[:, :, None] * 1.15)

    fluido_rgb = base_fluido * (1.0 - m_tapon) + tapon_rgb * m_tapon
    parche_nuevo = parche * (1.0 - alpha[:, :, None]) + fluido_rgb * alpha[:, :, None]
    arr[y0_box:y1_box, x0_px:x1_px] = np.clip(parche_nuevo, 0.0, 255.0)
    img.paste(Image.fromarray(arr.astype(np.uint8), mode="RGB"))

    draw = ImageDraw.Draw(img, "RGBA")
    xs_px_arr = np.linspace(x0_px, x1_px - 1, w_box)

    # 5 líneas de flujo exactas y(x) = η · r(x)
    for frac in (-0.68, -0.34, 0.0, 0.34, 0.68):
        ys_stream = yc_px + frac * r_px
        pts = list(zip(xs_px_arr[::4].tolist(), ys_stream[::4].tolist()))
        pts.append((float(xs_px_arr[-1]), float(ys_stream[-1])))
        draw.line(pts, fill=(215, 244, 255, 115), width=2)

    # Partículas trazadoras advectadas sobre las líneas de flujo según v(x)
    # Integramos una tabla rápida de tiempo de tránsito τ(x) para posicionarlas físicamente
    v_grid = velocidad_agua_1d(xs_m, ctx.agua.caudal_m3_s, tobera, factor_estrechamiento)
    tau_grid = np.zeros_like(xs_m)
    tau_grid[1:] = np.cumsum(0.5 * (1.0 / v_grid[:-1] + 1.0 / v_grid[1:]) * np.diff(xs_m))
    tau_total = float(tau_grid[-1])
    for idx_linea, frac in enumerate((-0.68, -0.34, 0.0, 0.34, 0.68)):
        for k in range(7):
            tau_obj = (fase_particulas + k / 7.0 * tau_total + idx_linea * 0.13) % tau_total
            x_p = float(np.interp(tau_obj, tau_grid, xs_m))
            px = x0_px + (x_p / l_m) * w_box
            rp = float(radio_tubo(x_p, tobera, factor_estrechamiento) * (r1_px / tobera.radio_entrada_m))
            py = yc_px + frac * rp
            draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(240, 250, 255, 200))

    # Bordes claros del tapón rojo para lectura nítida
    for xb_m in (x_cola_m, x_frente_m):
        if 0.0 <= xb_m <= l_m:
            px_b = x0_px + (xb_m / l_m) * w_box
            rb = float(radio_tubo(xb_m, tobera, factor_estrechamiento) * (r1_px / tobera.radio_entrada_m))
            draw.line((px_b, yc_px - rb + 2, px_b, yc_px + rb - 2), fill=(255, 224, 232, 230), width=3)

    # Paredes exteriores de la tobera
    pts_sup = list(zip(xs_px_arr[::2].tolist(), (yc_px - r_px[::2]).tolist()))
    pts_inf = list(zip(xs_px_arr[::2].tolist(), (yc_px + r_px[::2]).tolist()))
    pts_sup.append((float(xs_px_arr[-1]), float(yc_px - r_px[-1])))
    pts_inf.append((float(xs_px_arr[-1]), float(yc_px + r_px[-1])))
    draw.line(pts_sup, fill=COLOR_BLANCO, width=5)
    draw.line(pts_inf, fill=COLOR_BLANCO, width=5)

    # Aros elípticos sutiles en entrada y salida para sugerir sección circular 3D
    rx_aro = max(10.0, r1_px * 0.12)
    draw.arc((x0_px - rx_aro, yc_px - r1_px, x0_px + rx_aro, yc_px + r1_px), 90, 270, fill=COLOR_BLANCO, width=4)
    r_sal = float(r_px[-1])
    rx_sal = max(7.0, r_sal * 0.15)
    draw.ellipse((x1_px - rx_sal, yc_px - r_sal, x1_px + rx_sal, yc_px + r_sal), outline=COLOR_BLANCO, width=4)

    # Flechas de velocidad en entrada y garganta
    if mostrar_flechas:
        v_ent = float(velocidad_agua_1d(0.25, ctx.agua.caudal_m3_s, tobera, factor_estrechamiento))
        v_gar = float(velocidad_agua_1d(1.60, ctx.agua.caudal_m3_s, tobera, factor_estrechamiento))
        for x_m_pos, v_val in ((0.25, v_ent), (1.58, v_gar)):
            px_a = x0_px + (x_m_pos / l_m) * w_box
            largo = (38.0 * (v_val / 0.50)) * escala_flechas
            _dibujar_flecha_horizontal(draw, px_a - 0.5 * largo, yc_px, largo, COLOR_DORADO_CLARO, grosor=5)


def _dibujar_tobera_gas(
    img: Image.Image,
    ctx: ContextoRender,
    x0_px: int,
    x1_px: int,
    yc_px: int,
    r1_px: float,
    rho_perfil: np.ndarray,
    fase_particulas: float,
) -> None:
    """Dibuja la misma tobera con el campo de densidad `ρ(x, t)` del gas compresible.

    Qué hace:
        Interpola el perfil `rho_perfil` de volúmenes finitos sobre el ancho de
        la tobera, aplica la paleta térmica-dorada de densidad con sombreado
        cilíndrico, traza partículas advectadas a velocidad del gas y dibuja las
        paredes de la tobera a idéntica escala que el agua.

    Parámetros:
        img: Lienzo PIL destino.
        ctx: Contexto de render.
        x0_px: Borde izquierdo de la tobera (px).
        x1_px: Borde derecho de la tobera (px).
        yc_px: Centro vertical (px).
        r1_px: Semialtura de la entrada (px).
        rho_perfil: Vector 1D con la densidad en los centros de celda (kg/m³).
        fase_particulas: Fase temporal para partículas del gas.

    Devuelve:
        Ninguno (modifica `img` in-place).

    Lo no obvio:
        El rango de normalización se fija entre `rho_min_medida` y `rho_max_medida`
        para aprovechar todo el rango dinámico de color durante pulsos y oleada.
    """
    tobera = ctx.tobera
    l_m = tobera.longitud_m
    w_box = x1_px - x0_px
    xs_m = np.linspace(0.0, l_m, w_box)
    r_m = radio_tubo(xs_m, tobera=tobera, factor_estrechamiento=1.0)
    r_px = r_m * (r1_px / tobera.radio_entrada_m)

    rho_cols = np.interp(xs_m, ctx.gas.x_centros_m, rho_perfil)
    rho_lo = ctx.gas.rho_min_kg_m3
    rho_hi = max(rho_lo + 0.1, ctx.gas.rho_max_kg_m3)
    rho_norm = (rho_cols - rho_lo) / (rho_hi - rho_lo)
    colores_x = _paleta_densidad_gas(rho_norm)  # (w_box, 3)

    pad_y = int(math.ceil(r1_px)) + 10
    y0_box = max(0, yc_px - pad_y)
    y1_box = min(ALTO, yc_px + pad_y + 1)

    arr = np.asarray(img, dtype=np.float32)
    parche = arr[y0_box:y1_box, x0_px:x1_px]

    ys_local = np.arange(y0_box, y1_box, dtype=np.float32)[:, None] - float(yc_px)
    r_row = r_px[None, :].astype(np.float32)
    alpha = np.clip((r_row - np.abs(ys_local)) / 1.6, 0.0, 1.0)

    eta = ys_local / np.maximum(r_row, 1.0)
    luz = 0.74 + 0.26 * np.cos(0.5 * math.pi * np.clip(eta, -1.0, 1.0))
    reflejo = np.exp(-(((eta + 0.45) / 0.18) ** 2)) * 0.18

    gas_rgb = colores_x[None, :, :] * luz[:, :, None] + 255.0 * reflejo[:, :, None]
    parche_nuevo = parche * (1.0 - alpha[:, :, None]) + gas_rgb * alpha[:, :, None]
    arr[y0_box:y1_box, x0_px:x1_px] = np.clip(parche_nuevo, 0.0, 255.0)
    img.paste(Image.fromarray(arr.astype(np.uint8), mode="RGB"))

    draw = ImageDraw.Draw(img, "RGBA")
    xs_px_arr = np.linspace(x0_px, x1_px - 1, w_box)

    # Partículas del gas con tamaño/brillo proporcional a la densidad local
    v_grid = np.interp(xs_m, ctx.gas.x_centros_m, ctx.gas.v_centros_m_s)
    tau_grid = np.zeros_like(xs_m)
    tau_grid[1:] = np.cumsum(0.5 * (1.0 / v_grid[:-1] + 1.0 / v_grid[1:]) * np.diff(xs_m))
    tau_total = float(tau_grid[-1])
    for idx_linea, frac in enumerate((-0.62, -0.22, 0.22, 0.62)):
        for k in range(8):
            tau_obj = (fase_particulas + k / 8.0 * tau_total + idx_linea * 0.11) % tau_total
            x_p = float(np.interp(tau_obj, tau_grid, xs_m))
            px = x0_px + (x_p / l_m) * w_box
            rp = float(radio_tubo(x_p, tobera, 1.0) * (r1_px / tobera.radio_entrada_m))
            py = yc_px + frac * rp
            draw.ellipse((px - 3.5, py - 3.5, px + 3.5, py + 3.5), fill=(255, 248, 225, 190))

    pts_sup = list(zip(xs_px_arr[::2].tolist(), (yc_px - r_px[::2]).tolist()))
    pts_inf = list(zip(xs_px_arr[::2].tolist(), (yc_px + r_px[::2]).tolist()))
    pts_sup.append((float(xs_px_arr[-1]), float(yc_px - r_px[-1])))
    pts_inf.append((float(xs_px_arr[-1]), float(yc_px + r_px[-1])))
    draw.line(pts_sup, fill=COLOR_BLANCO, width=5)
    draw.line(pts_inf, fill=COLOR_BLANCO, width=5)

    rx_aro = max(10.0, r1_px * 0.12)
    draw.arc((x0_px - rx_aro, yc_px - r1_px, x0_px + rx_aro, yc_px + r1_px), 90, 270, fill=COLOR_BLANCO, width=4)
    r_sal = float(r_px[-1])
    rx_sal = max(7.0, r_sal * 0.15)
    draw.ellipse((x1_px - rx_sal, yc_px - r_sal, x1_px + rx_sal, yc_px + r_sal), outline=COLOR_BLANCO, width=4)


def _dibujar_flecha_horizontal(
    draw: ImageDraw.ImageDraw,
    x_ini: float,
    y: float,
    largo: float,
    color: tuple[int, ...],
    grosor: int = 4,
) -> None:
    """Dibuja una flecha horizontal hacia la derecha para indicar velocidad.

    Qué hace:
        Traza el cuerpo y la punta triangular de una flecha de longitud `largo`.

    Parámetros:
        draw: Contexto `ImageDraw`.
        x_ini: Coordenada X del origen.
        y: Coordenada Y central.
        largo: Longitud total en píxeles.
        color: Color RGB/RGBA.
        grosor: Ancho del trazo en píxeles.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Mantiene el tamaño de la punta acotado para flechas cortas y largas.
    """
    x_fin = x_ini + largo
    punta = min(18.0, max(10.0, largo * 0.26))
    draw.line((x_ini, y, x_fin - punta * 0.6, y), fill=color, width=grosor)
    draw.polygon(
        [
            (x_fin, y),
            (x_fin - punta, y - punta * 0.58),
            (x_fin - punta, y + punta * 0.58),
        ],
        fill=color,
    )


def _dibujar_cota_diametro(
    draw: ImageDraw.ImageDraw,
    x_px: float,
    yc_px: float,
    r_px: float,
    etiqueta: str,
    ctx: ContextoRender,
    color: tuple[int, ...] = COLOR_DORADO_CLARO,
) -> None:
    """Dibuja una cota vertical de diámetro sobre la sección transversal.

    Qué hace:
        Traza la línea vertical con remates en las paredes del tubo y coloca la
        etiqueta en SI justo encima del tubo.

    Parámetros:
        draw: Contexto `ImageDraw`.
        x_px: Posición horizontal donde medir el diámetro.
        yc_px: Centro vertical de la tobera.
        r_px: Semialtura del tubo en `x_px`.
        etiqueta: Texto de medida en SI (p. ej. `'Ø 0,20 m'`).
        ctx: Contexto con caché de fuentes.
        color: Color de la cota.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Situar el texto sobre la pared superior evita tapar las líneas de flujo.
    """
    y_top = yc_px - r_px
    y_bot = yc_px + r_px
    draw.line((x_px, y_top + 6, x_px, y_bot - 6), fill=color, width=3)
    draw.line((x_px - 10, y_top + 8, x_px + 10, y_top + 8), fill=color, width=3)
    draw.line((x_px - 10, y_bot - 8, x_px + 10, y_bot - 8), fill=color, width=3)
    _texto_centrado(draw, etiqueta, x_px, y_top - 30, ctx.fuente("titulo", 26), color)


def _interpolar_agua(agua: ResultadoAgua, t_fis: float) -> tuple[float, float, float, float]:
    """Interpola `(x_cola, x_frente, v_centro, longitud)` del tapón en `t_fis`.

    Qué hace:
        Obtiene con precisión sub-paso el estado del tapón advectado por RK4.

    Parámetros:
        agua: Resultado precalculado de `simular_agua_incompresible`.
        t_fis: Tiempo físico en `[0, agua.tiempos_s[-1]]`.

    Devuelve:
        Tupla `(x_cola_m, x_frente_m, v_centro_m_s, longitud_m)`.

    Lo no obvio:
        Acota `t_fis` al dominio simulado para evitar extrapolaciones fuera de
        la tobera.
    """
    t_c = max(0.0, min(float(agua.tiempos_s[-1]), float(t_fis)))
    xc = float(np.interp(t_c, agua.tiempos_s, agua.x_cola_m))
    xf = float(np.interp(t_c, agua.tiempos_s, agua.x_frente_m))
    vc = float(np.interp(t_c, agua.tiempos_s, agua.v_centro_m_s))
    return xc, xf, vc, (xf - xc)


def _dibujar_tarjeta_dato_inferior(
    draw: ImageDraw.ImageDraw,
    ctx: ContextoRender,
    etiqueta: str,
    cifra_principal: str,
    detalle: str,
    color_cifra: tuple[int, ...] = COLOR_DORADO_CLARO,
) -> None:
    """Dibuja la tarjeta inferior de telemetría con una sola cifra protagonista.

    Qué hace:
        Renderiza un panel limpio en `y = 1265..1525` (respetando la zona segura
        inferior `y > 1600`) con título descriptivo, dato principal en 54–58 px
        y aclaración contextual breve.

    Parámetros:
        draw: Contexto `ImageDraw`.
        ctx: Contexto con tipografías.
        etiqueta: Descripción corta del dato mostrado.
        cifra_principal: Cifra única protagonista en SI y coma decimal.
        detalle: Línea breve de contexto físico.
        color_cifra: Color RGB del número principal.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Concentrar la telemetría en una sola cifra grande por plano cumple la
        regla de claridad de la guía de marca.
    """
    x0, y0, x1, y1 = 76, 1265, ANCHO - 76, 1525
    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=26,
        fill=(*COLOR_PANEL, 238),
        outline=(*COLOR_DORADO, 175),
        width=2,
    )
    _texto_ajustado(draw, etiqueta, ANCHO / 2, y0 + 54, ctx, "cuerpo", 30, COLOR_GRIS, ancho_max=860)
    _texto_ajustado(draw, cifra_principal, ANCHO / 2, y0 + 132, ctx, "mate_bold", 58, color_cifra, ancho_max=860)
    _texto_ajustado(draw, detalle, ANCHO / 2, y0 + 210, ctx, "mate", 26, COLOR_BLANCO, ancho_max=860)


def _dibujar_curva_velocidad(
    draw: ImageDraw.ImageDraw,
    ctx: ContextoRender,
    x0_px: int,
    x1_px: int,
    y_top: int,
    alto: int,
    factor_estrechamiento: float,
    x_centro_tapon_m: float,
) -> None:
    """Dibuja una gráfica limpia de `v(x)` alineada debajo del tubo.

    Qué hace:
        Traza la velocidad axial `v(x) = Q / A(x)` bajo la misma escala `x` de
        la tobera y marca la posición instantánea del tapón marcador.

    Parámetros:
        draw: Contexto `ImageDraw`.
        ctx: Contexto con parámetros de tobera y caudal.
        x0_px: Borde izquierdo alineado al tubo.
        x1_px: Borde derecho alineado al tubo.
        y_top: Coordenada superior de la gráfica.
        alto: Altura del recuadro en píxeles.
        factor_estrechamiento: Contracción actual en `[0, 1]`.
        x_centro_tapon_m: Posición actual del centro del tapón (m).

    Devuelve:
        Ninguno.

    Lo no obvio:
        Compartir `x0_px..x1_px` permite al ojo conectar el punto exacto donde
        se estrecha la pared con el salto inmediato de `v(x)`.
    """
    draw.rounded_rectangle(
        (x0_px, y_top, x1_px, y_top + alto),
        radius=18,
        fill=(15, 18, 26, 225),
        outline=(*COLOR_BORDE, 220),
        width=2,
    )
    xs_m = np.linspace(0.0, ctx.tobera.longitud_m, 240)
    vs = velocidad_agua_1d(xs_m, ctx.agua.caudal_m3_s, ctx.tobera, factor_estrechamiento)
    v_max = 2.25
    xs_p = x0_px + 24 + (xs_m / ctx.tobera.longitud_m) * (x1_px - x0_px - 48)
    ys_p = (y_top + alto - 22) - (vs / v_max) * (alto - 54)

    pts = list(zip(xs_p.tolist(), ys_p.tolist()))
    draw.line(pts, fill=COLOR_TEAL, width=5)

    v_act = float(velocidad_agua_1d(x_centro_tapon_m, ctx.agua.caudal_m3_s, ctx.tobera, factor_estrechamiento))
    px_act = x0_px + 24 + (x_centro_tapon_m / ctx.tobera.longitud_m) * (x1_px - x0_px - 48)
    py_act = (y_top + alto - 22) - (v_act / v_max) * (alto - 54)
    draw.ellipse((px_act - 8, py_act - 8, px_act + 8, py_act + 8), fill=COLOR_TAPON_ROJO, outline=COLOR_BLANCO, width=2)
    draw.text((x0_px + 28, y_top + 12), "Perfil de velocidad v(x)", font=ctx.fuente("cuerpo", 22), fill=COLOR_GRIS)


def _tokenizar_python(lineas: tuple[str, ...]) -> list[list[tuple[int, int, tuple[int, int, int]]]]:
    """Resalta sintaxis básica de Python para las líneas del núcleo técnico.

    Qué hace:
        Identifica palabras clave, nombres de funciones NumPy y operadores para
        dar color legible al bloque de código en pantalla.

    Parámetros:
        lineas: Tupla de líneas exactas de código Python.

    Devuelve:
        Lista por línea con tuplas `(inicio, fin, color_rgb)`.

    Lo no obvio:
        Usa `tokenize.generate_tokens` de la biblioteca estándar para respetar
        los límites exactos de cada identificador.
    """
    src = "\n".join(lineas)
    res: list[list[tuple[int, int, tuple[int, int, int]]]] = [[] for _ in lineas]
    funciones = {"np", "r_", "caudal", "area", "masa", "rho"}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            fila = tok.start[0] - 1
            if not (0 <= fila < len(lineas)):
                continue
            ini, fin = tok.start[1], tok.end[1]
            if tok.type == tokenize.NAME and tok.string in {"np", "r_"}:
                res[fila].append((ini, fin, COLOR_TEAL))
            elif tok.type == tokenize.NAME and tok.string in funciones:
                res[fila].append((ini, fin, COLOR_DORADO_CLARO))
            elif tok.type == tokenize.OP:
                res[fila].append((ini, fin, COLOR_TAPON_BRILLO))
    except tokenize.TokenError:
        pass
    return res


def _dibujar_nucleo_tecnico(img: Image.Image, ctx: ContextoRender) -> None:
    """Superpone la tarjeta estática del núcleo técnico (20–24 s).

    Qué hace:
        Presenta de forma fija las 5 líneas clave reales de `continuidad.py`
        (máximo 32 caracteres por línea) con tipografía monoespaciada grande.

    Parámetros:
        img: Imagen RGB sobre la que se superpone el panel.
        ctx: Contexto de render.

    Devuelve:
        Ninguno.

    Lo no obvio:
        El bloque de código no se anima ni se desplaza para facilitar su lectura
        durante los 4 s en pantalla vertical.
    """
    draw = ImageDraw.Draw(img, "RGBA")
    _texto_ajustado(draw, "Núcleo del cálculo en NumPy", ANCHO / 2, 248, ctx, "titulo", 46, COLOR_BLANCO)

    x0, y0, x1, y1 = 54, 465, ANCHO - 54, 1085
    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=28,
        fill=(18, 21, 29, 242),
        outline=(*COLOR_DORADO, 215),
        width=3,
    )
    draw.rounded_rectangle((x0, y0, x1, y0 + 64), radius=28, fill=(38, 20, 28, 246))
    draw.rectangle((x0, y0 + 34, x1, y0 + 64), fill=(38, 20, 28, 246))
    draw.text(
        (x0 + 30, y0 + 18),
        "src/ecuacion_continuidad/continuidad.py",
        font=ctx.fuente("mono", 22),
        fill=COLOR_DORADO_CLARO,
    )

    f_code = ctx.fuente("mono", 34)
    tokens = _tokenizar_python(LINEAS_NUCLEO_TECNICO)
    y_ln = y0 + 122
    for idx, linea in enumerate(LINEAS_NUCLEO_TECNICO):
        x_cur = float(x0 + 42)
        pos = 0
        for ini, fin, col in sorted(tokens[idx], key=lambda item: item[0]):
            if ini > pos:
                trozo = linea[pos:ini]
                draw.text((x_cur, y_ln), trozo, font=f_code, fill=COLOR_BLANCO)
                x_cur += f_code.getlength(trozo)
            tok_txt = linea[ini:fin]
            draw.text((x_cur, y_ln), tok_txt, font=f_code, fill=col)
            x_cur += f_code.getlength(tok_txt)
            pos = fin
        if pos < len(linea):
            draw.text((x_cur, y_ln), linea[pos:], font=f_code, fill=COLOR_BLANCO)
        y_ln += 90

    draw.rounded_rectangle(
        (76, 1150, ANCHO - 76, 1320),
        radius=24,
        fill=(24, 27, 36, 232),
        outline=(*COLOR_TEAL, 165),
        width=2,
    )
    _texto_ajustado(
        draw,
        "∂(ρA)/∂t + ∂(ρAv)/∂x = 0   ·   A₁v₁ = A₂v₂",
        ANCHO / 2,
        1212,
        ctx,
        "mate_bold",
        33,
        COLOR_DORADO_CLARO,
    )
    _texto_ajustado(
        draw,
        "Volúmenes finitos upwind y advección RK4 en el repo",
        ANCHO / 2,
        1274,
        ctx,
        "cuerpo",
        25,
        COLOR_GRIS,
    )


def _dibujar_contraste(img: Image.Image, t: float, ctx: ContextoRender) -> None:
    """Renderiza el contraste agua vs gas en la misma tobera y escala (24–36 s).

    Qué hace:
        Alinea verticalmente la tobera de agua incompresible (arriba) y la de
        gas compresible (abajo) con el mismo eje `x` y dimensiones, mostrando la
        barra de densidad del gas y el balance de masa medido de la caja.

    Parámetros:
        img: Imagen RGB base.
        t: Tiempo actual en `[24,0, 36,0)`.
        ctx: Contexto con simulaciones precalculadas.

    Devuelve:
        Ninguno (modifica `img` in-place).

    Lo no obvio:
        En `t = 30,0 s` (fotograma usado también como portada), el tiempo físico
        del gas vale `3,00 s`: la oleada de la bomba se aprecia cruzando de
        lleno hacia la garganta mientras el tapón rojo se estira arriba.
    """
    draw = ImageDraw.Draw(img, "RGBA")
    _texto_ajustado(
        draw,
        "Misma tobera y escala: Agua vs Gas",
        ANCHO / 2,
        228,
        ctx,
        "titulo",
        44,
        COLOR_BLANCO,
    )

    x0_px, x1_px = 70, 1010
    r1_px = 132.0

    # Arriba: agua incompresible (tapón en ciclo continuo en torno a la contracción)
    t_local = t - 24.0
    t_ciclo_agua = 0.70 + ((t_local * 0.42) % 1.15)
    xc_m, xf_m, _, _ = _interpolar_agua(ctx.agua, t_ciclo_agua)

    yc_agua = 490
    draw.rounded_rectangle(
        (56, 286, ANCHO - 56, 338),
        radius=16,
        fill=(18, 44, 68, 225),
        outline=(*COLOR_AGUA_CLARO, 145),
        width=2,
    )
    _texto_ajustado(
        draw,
        "AGUA · Incompresible (ρ = 998 kg/m³ constante)",
        ANCHO / 2,
        312,
        ctx,
        "titulo",
        26,
        COLOR_AGUA_CLARO,
        ancho_max=920,
    )
    _dibujar_tobera_agua(
        img,
        ctx,
        x0_px=x0_px,
        x1_px=x1_px,
        yc_px=yc_agua,
        r1_px=r1_px,
        factor_estrechamiento=1.0,
        x_cola_m=xc_m,
        x_frente_m=xf_m,
        fase_particulas=t * 0.65,
        mostrar_flechas=True,
        escala_flechas=0.72,
    )

    # Abajo: gas compresible (t_gas = 0..6 s a lo largo de 24..36 s)
    t_gas = min(ctx.gas_params.duracion_s, max(0.0, t_local * 0.50))
    idx_g = int(np.searchsorted(ctx.gas.tiempos_s, t_gas, side="left"))
    idx_g = min(len(ctx.gas.tiempos_s) - 1, max(0, idx_g))
    rho_perfil = ctx.gas.rho_xt_kg_m3[idx_g]
    masa_dentro_g = float(ctx.gas.masa_dentro_kg[idx_g]) * 1000.0
    masa_bal_g = float(ctx.gas.masa_balance_flujo_kg[idx_g]) * 1000.0

    yc_gas = 925
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle(
        (56, 720, ANCHO - 56, 772),
        radius=16,
        fill=(48, 30, 18, 225),
        outline=(*COLOR_DORADO, 160),
        width=2,
    )
    _texto_ajustado(
        draw,
        "GAS · Compresible (pulsos + oleada de bomba)",
        ANCHO / 2,
        746,
        ctx,
        "titulo",
        26,
        COLOR_DORADO_CLARO,
        ancho_max=920,
    )
    _dibujar_tobera_gas(
        img,
        ctx,
        x0_px=x0_px,
        x1_px=x1_px,
        yc_px=yc_gas,
        r1_px=r1_px,
        rho_perfil=rho_perfil,
        fase_particulas=t * 0.85,
    )

    # Barra de escala de densidad del gas en y = 1102..1160
    draw = ImageDraw.Draw(img, "RGBA")
    bx0, bx1, by0, by1 = 230, ANCHO - 230, 1110, 1136
    grad = np.linspace(0.0, 1.0, bx1 - bx0, dtype=np.float32)
    cols_bar = _paleta_densidad_gas(grad).astype(np.uint8)
    bar_img = Image.fromarray(np.repeat(cols_bar[None, :, :], by1 - by0, axis=0), mode="RGB")
    img.paste(bar_img, (bx0, by0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle((bx0, by0, bx1, by1), outline=COLOR_BORDE, width=2)
    f_esc = ctx.fuente("mate", 22)
    draw.text((bx0 - 12, by0 + 13), f"{formatear_coma(ctx.gas.rho_min_kg_m3, 2)}", font=f_esc, fill=COLOR_GRIS, anchor="rm")
    draw.text((bx1 + 12, by0 + 13), f"{formatear_coma(ctx.gas.rho_max_kg_m3, 2)} kg/m³", font=f_esc, fill=COLOR_GRIS, anchor="lm")

    # Tarjeta inferior de balance de masa en vivo (y = 1205..1545)
    cx0, cy0, cx1, cy1 = 68, 1205, ANCHO - 68, 1545
    draw.rounded_rectangle(
        (cx0, cy0, cx1, cy1),
        radius=26,
        fill=(*COLOR_PANEL, 238),
        outline=(*COLOR_DORADO, 175),
        width=2,
    )

    if t < 30.0:
        _texto_ajustado(
            draw,
            "Balance de masa medido en la caja (gas)",
            ANCHO / 2,
            cy0 + 46,
            ctx,
            "cuerpo",
            28,
            COLOR_GRIS,
        )
        _texto_ajustado(
            draw,
            f"Masa dentro: {formatear_coma(masa_dentro_g, 1)} g",
            ANCHO / 2,
            cy0 + 114,
            ctx,
            "mate_bold",
            48,
            COLOR_DORADO_CLARO,
        )
        # Barras comparativas Masa dentro vs Flujo neto acumulado
        m_ref_g = ctx.mediciones.gas_transitorio["masa_max_dentro_kg"] * 1000.0 * 1.05
        bw_max = cx1 - cx0 - 120
        for k_b, (lbl, val_g, col_b, yb) in enumerate(
            [
                ("Medida en celdas", masa_dentro_g, COLOR_DORADO, cy0 + 190),
                ("Flujo neto (entra − sale)", masa_bal_g, COLOR_TEAL, cy0 + 266),
            ]
        ):
            draw.text((cx0 + 60, yb - 32), f"{lbl}: {formatear_coma(val_g, 2)} g", font=ctx.fuente("mate", 22), fill=COLOR_BLANCO)
            draw.rounded_rectangle((cx0 + 60, yb, cx0 + 60 + bw_max, yb + 20), radius=10, fill=(14, 16, 22))
            w_val = max(12.0, bw_max * (val_g / m_ref_g))
            draw.rounded_rectangle((cx0 + 60, yb, cx0 + 60 + w_val, yb + 20), radius=10, fill=col_b)
    else:
        _texto_ajustado(
            draw,
            "Agua: ρ fija y tapón 4×  |  Gas: ρ(x, t) variable",
            ANCHO / 2,
            cy0 + 52,
            ctx,
            "cuerpo",
            28,
            COLOR_GRIS,
        )
        _texto_ajustado(
            draw,
            f"Masa = Flujo neto: {formatear_coma(masa_dentro_g, 1)} g",
            ANCHO / 2,
            cy0 + 135,
            ctx,
            "mate_bold",
            48,
            COLOR_TEAL,
        )
        err_pct = ctx.mediciones.gas_transitorio["error_rel_balance_masa_max"] * 100.0
        _texto_ajustado(
            draw,
            f"Desajuste máx. medido en caja: {formatear_cientifico_coma(err_pct, 1)} %",
            ANCHO / 2,
            cy0 + 224,
            ctx,
            "mate",
            28,
            COLOR_DORADO_CLARO,
        )
        _texto_ajustado(
            draw,
            "Lo que cambia dentro es lo que entra menos lo que sale",
            ANCHO / 2,
            cy0 + 286,
            ctx,
            "cuerpo",
            24,
            COLOR_BLANCO,
        )


def _dibujar_veredicto(img: Image.Image, t: float, ctx: ContextoRender) -> None:
    """Renderiza el veredicto final con las cifras reales medidas (36–42 s).

    Qué hace:
        Responde en dos planos (36–39 s para agua incompresible y 39–42 s para
        gas compresible) presentando una sola cifra protagonista por plano con
        los valores exactos de `ctx.mediciones`.

    Parámetros:
        img: Imagen RGB base.
        t: Tiempo actual en `[36,0, 42,0)`.
        ctx: Contexto con mediciones reales.

    Devuelve:
        Ninguno.

    Lo no obvio:
        Ninguna cifra se escribe literal; todas provienen de `ctx.mediciones`.
    """
    draw = ImageDraw.Draw(img, "RGBA")
    agua_m = ctx.mediciones.agua
    gas_m = ctx.mediciones.gas_transitorio
    est_m = ctx.mediciones.gas_estacionario

    if t < 39.0:
        _texto_ajustado(
            draw,
            "Veredicto: la masa dicta la velocidad",
            ANCHO / 2,
            240,
            ctx,
            "titulo",
            44,
            COLOR_DORADO_CLARO,
        )
        # Muestra el tapón ya estirado en la garganta como evidencia visual
        _dibujar_tobera_agua(
            img,
            ctx,
            x0_px=70,
            x1_px=1010,
            yc_px=720,
            r1_px=205.0,
            factor_estrechamiento=1.0,
            x_cola_m=float(ctx.agua.x_cola_m[-1]),
            x_frente_m=float(ctx.agua.x_frente_m[-1]),
            fase_particulas=t * 0.5,
            mostrar_flechas=True,
            escala_flechas=0.88,
        )
        draw = ImageDraw.Draw(img, "RGBA")
        _dibujar_cota_diametro(draw, 210, 720, 205.0, "Ø 0,20 m", ctx)
        _dibujar_cota_diametro(draw, 860, 720, 102.5, "Ø 0,10 m", ctx)

        coc_v = formatear_coma(agua_m["cociente_velocidades_medido"], 2)
        v1_s = formatear_coma(agua_m["v_entrada_m_s"], 2)
        v2_s = formatear_coma(agua_m["v_garganta_m_s"], 2)
        err_vol_s = formatear_cientifico_coma(agua_m["error_rel_volumen_max"] * 100.0, 1)
        _dibujar_tarjeta_dato_inferior(
            draw,
            ctx,
            etiqueta="Agua · Área 4× menor (medido)",
            cifra_principal=f"v₂ / v₁ = {coc_v}×",
            detalle=f"{v1_s} → {v2_s} m/s  ·  error vol. tapón: {err_vol_s} %",
            color_cifra=COLOR_AGUA_CLARO,
        )
    else:
        _texto_ajustado(
            draw,
            "En gas, el balance en la caja cierra",
            ANCHO / 2,
            240,
            ctx,
            "titulo",
            44,
            COLOR_DORADO_CLARO,
        )
        # Muestra el perfil de gas en la oleada máxima sobre la tobera
        idx_pico = int(np.argmax(ctx.gas.masa_dentro_kg))
        _dibujar_tobera_gas(
            img,
            ctx,
            x0_px=70,
            x1_px=1010,
            yc_px=720,
            r1_px=205.0,
            rho_perfil=ctx.gas.rho_xt_kg_m3[idx_pico],
            fase_particulas=t * 0.7,
        )
        draw = ImageDraw.Draw(img, "RGBA")
        _dibujar_cota_diametro(draw, 210, 720, 205.0, "Ø 0,20 m", ctx)
        _dibujar_cota_diametro(draw, 860, 720, 102.5, "Ø 0,10 m", ctx)
        err_bal_s = formatear_cientifico_coma(gas_m["error_rel_balance_masa_max"], 1)
        err_est_s = formatear_cientifico_coma(est_m["error_rel_estacionario_garganta"], 1)
        _dibujar_tarjeta_dato_inferior(
            draw,
            ctx,
            etiqueta="Gas 1D · Balance de masa en volumen de control",
            cifra_principal=f"Error máx.: {err_bal_s}",
            detalle=f"Estacionario ρ₁A₁v₁ = ρ₂A₂v₂ (desvío rel.: {err_est_s})",
            color_cifra=COLOR_TEAL,
        )


def renderizar_fotograma(
    indice_fotograma: int,
    total_fotogramas: int = TOTAL_FOTOGRAMAS,
    ctx: ContextoRender | None = None,
) -> Image.Image:
    """Renderiza un fotograma exacto 1080×1920 del vídeo de 45,0 s.

    Qué hace:
        Selecciona la fase del esqueleto maestro según `t = indice / 30`,
        calcula el estado de la simulación correspondiente y compone la escena
        completa respetando paleta, coma decimal, unidades SI y zonas seguras.

    Parámetros:
        indice_fotograma: Índice entero en `[0, total_fotogramas - 1]`.
        total_fotogramas: Total de fotogramas (por defecto 1350).
        ctx: Contexto precalculado opcional.

    Devuelve:
        Imagen `PIL.Image.Image` en modo `'RGB'` de `1080×1920`.

    Lo no obvio:
        En `t = 0,0 s` (fotograma 0), el tapón rojo ya está entrando al
        estrechamiento con movimiento activo desde el primer cuadro, sin portada
        estática ni código inicial.
    """
    if ctx is None:
        ctx = crear_contexto_render()

    t = indice_fotograma / float(FPS)

    # 7. Tarjeta final vino única (42,0–45,0 s)
    if t >= 42.0:
        return ctx.tarjeta_final.copy()

    img = ctx.fondo_base.copy()
    x0_px, x1_px = 70, 1010
    yc_tube = 785
    r1_px = 235.0

    # 1. Gancho (0,0–3,0 s): tapón estirándose desde el fotograma 0, cero código
    if t < 3.0:
        t_fis = 1.05 + (t / 3.0) * 0.80
        xc_m, xf_m, _, _ = _interpolar_agua(ctx.agua, t_fis)
        draw = ImageDraw.Draw(img, "RGBA")
        _texto_ajustado(
            draw,
            "¿Por qué acelera el agua al estrecharse?",
            ANCHO / 2,
            245,
            ctx,
            "titulo",
            45,
            COLOR_BLANCO,
        )
        _dibujar_tobera_agua(
            img,
            ctx,
            x0_px=x0_px,
            x1_px=x1_px,
            yc_px=yc_tube,
            r1_px=r1_px,
            factor_estrechamiento=1.0,
            x_cola_m=xc_m,
            x_frente_m=xf_m,
            fase_particulas=0.25 + t * 0.60,
            mostrar_flechas=True,
        )
        draw = ImageDraw.Draw(img, "RGBA")
        _dibujar_cota_diametro(draw, 210, yc_tube, r1_px, "Ø 0,20 m", ctx)
        _dibujar_cota_diametro(draw, 860, yc_tube, 0.5 * r1_px, "Ø 0,10 m", ctx)
        _dibujar_tarjeta_dato_inferior(
            draw,
            ctx,
            etiqueta="Mismo caudal en un tubo más estrecho",
            cifra_principal="Área 4× menor",
            detalle="El tapón rojo se estira conservando su volumen",
            color_cifra=COLOR_TAPON_BRILLO,
        )
        return img

    # 2. Referencia (3,0–10,0 s): tubo recto uniforme, velocidad constante
    if t < 10.0:
        u_ref = (t - 3.0) / 7.0
        # Tapón avanza a velocidad constante v1 = 0,50 m/s sin estirarse
        xc_m = 0.14 + u_ref * 1.48
        xf_m = xc_m + 0.16
        draw = ImageDraw.Draw(img, "RGBA")
        if t < 6.5:
            _texto_ajustado(draw, "Referencia: tubo recto uniforme", ANCHO / 2, 245, ctx, "titulo", 46, COLOR_BLANCO)
            etq = "Diámetro constante en todo el tubo"
            cifra = "0,20 m"
            det = "Las líneas de flujo permanecen paralelas"
            col = COLOR_DORADO_CLARO
        else:
            _texto_ajustado(draw, "Sin estrechamiento, velocidad fija", ANCHO / 2, 245, ctx, "titulo", 46, COLOR_BLANCO)
            etq = "Velocidad constante del agua"
            cifra = f"{formatear_coma(ctx.agua.v_entrada_m_s, 2)} m/s"
            det = "El tapón conserva su longitud de 0,16 m"
            col = COLOR_AGUA_CLARO

        _dibujar_tobera_agua(
            img,
            ctx,
            x0_px=x0_px,
            x1_px=x1_px,
            yc_px=yc_tube,
            r1_px=r1_px,
            factor_estrechamiento=0.0,
            x_cola_m=xc_m,
            x_frente_m=xf_m,
            fase_particulas=t * 0.45,
            mostrar_flechas=True,
        )
        draw = ImageDraw.Draw(img, "RGBA")
        _dibujar_cota_diametro(draw, 210, yc_tube, r1_px, "Ø 0,20 m", ctx)
        _dibujar_cota_diametro(draw, 860, yc_tube, r1_px, "Ø 0,20 m", ctx)
        _dibujar_tarjeta_dato_inferior(draw, ctx, etq, cifra, det, col)
        return img

    # 3. Cambio (10,0–20,0 s): mismo encuadre, estrechamiento y subida de velocidad
    if t < 20.0:
        factor = _suavizar((t - 10.0) / 1.1)
        t_fis = max(0.0, min(float(ctx.agua.tiempos_s[-1]), ((t - 10.3) / 9.2) * float(ctx.agua.tiempos_s[-1])))
        if factor < 0.999:
            # Durante el primer segundo de transición el tapón espera al arranque en entrada
            xc_m = 0.15 + 0.04 * _suavizar((t - 10.0) / 1.1)
            xf_m = xc_m + 0.16
            vc_m_s = ctx.agua.v_entrada_m_s
            long_m = 0.16
        else:
            xc_m, xf_m, vc_m_s, long_m = _interpolar_agua(ctx.agua, t_fis)

        draw = ImageDraw.Draw(img, "RGBA")
        if t < 15.5:
            _texto_ajustado(draw, "Estrechamos a la mitad (Ø 0,10 m)", ANCHO / 2, 245, ctx, "titulo", 46, COLOR_BLANCO)
            etq = "Velocidad instantánea del tapón"
            cifra = f"{formatear_coma(vc_m_s, 2)} m/s"
            det = "Al reducirse el área, el frente acelera antes que la cola"
            col = COLOR_TEAL
        else:
            _texto_ajustado(draw, "4× menos área → 4× más velocidad", ANCHO / 2, 245, ctx, "titulo", 46, COLOR_DORADO_CLARO)
            etq = "Longitud del tapón en garganta (medida)"
            cifra = f"{formatear_coma(long_m, 2)} m"
            det = f"Estiramiento {formatear_coma(long_m / 0.16, 2)}×  ·  volumen constante"
            col = COLOR_TAPON_BRILLO

        _dibujar_tobera_agua(
            img,
            ctx,
            x0_px=x0_px,
            x1_px=x1_px,
            yc_px=yc_tube - 65,
            r1_px=r1_px * 0.85,
            factor_estrechamiento=factor,
            x_cola_m=xc_m,
            x_frente_m=xf_m,
            fase_particulas=t * 0.55,
            mostrar_flechas=True,
        )
        draw = ImageDraw.Draw(img, "RGBA")
        _dibujar_cota_diametro(draw, 210, yc_tube - 65, r1_px * 0.85, "Ø 0,20 m", ctx)
        d_gar_act = 0.20 + factor * (0.10 - 0.20)
        r_gar_px = (0.5 * d_gar_act / ctx.tobera.radio_entrada_m) * (r1_px * 0.85)
        _dibujar_cota_diametro(draw, 860, yc_tube - 65, r_gar_px, f"Ø {formatear_coma(d_gar_act, 2)} m", ctx)

        _dibujar_curva_velocidad(
            draw,
            ctx,
            x0_px=x0_px,
            x1_px=x1_px,
            y_top=1010,
            alto=195,
            factor_estrechamiento=factor,
            x_centro_tapon_m=0.5 * (xc_m + xf_m),
        )
        _dibujar_tarjeta_dato_inferior(draw, ctx, etq, cifra, det, col)
        return img

    # 4. Núcleo técnico (20,0–24,0 s): simulación tenue atrás + 5 líneas clave fijas
    if t < 24.0:
        t_fis = 0.70 + ((t - 20.0) / 4.0) * 1.10
        xc_m, xf_m, _, _ = _interpolar_agua(ctx.agua, t_fis)
        _dibujar_tobera_agua(
            img,
            ctx,
            x0_px=x0_px,
            x1_px=x1_px,
            yc_px=yc_tube,
            r1_px=r1_px,
            factor_estrechamiento=1.0,
            x_cola_m=xc_m,
            x_frente_m=xf_m,
            fase_particulas=t * 0.5,
            mostrar_flechas=False,
        )
        # Velo oscuro suave para destacar el código real sin tapar la geometría
        velo = Image.new("RGBA", (ANCHO, ALTO), (12, 14, 20, 155))
        img_rgba = img.convert("RGBA")
        img_rgba.alpha_composite(velo)
        img_osc = img_rgba.convert("RGB")
        _dibujar_nucleo_tecnico(img_osc, ctx)
        return img_osc

    # 5. Contraste (24,0–36,0 s): agua arriba vs gas abajo en misma tobera y escala
    if t < 36.0:
        _dibujar_contraste(img, t, ctx)
        return img

    # 6. Veredicto (36,0–42,0 s): respuestas con las cifras medidas
    _dibujar_veredicto(img, t, ctx)
    return img


def renderizar_video(
    ruta_salida: Path = RUTA_VIDEO_DEFAULT,
    ruta_portada: Path = RUTA_PORTADA_DEFAULT,
    ruta_logo: Path = RUTA_LOGO_DEFAULT,
    t_portada_s: float = 30.0,
) -> tuple[Path, Path]:
    """Renderiza el vídeo 9:16 completo (45,0 s, H.264 + AAC) y la portada en `t=30 s`.

    Qué hace:
        Sintetiza la música CC0 1.0 a WAV temporal, envía los 1350 fotogramas
        RGB24 por tubería a FFmpeg para generar `ruta_salida` y guarda además
        el fotograma exacto de `t = 30,0 s` en `ruta_portada`.

    Parámetros:
        ruta_salida: Ruta destino del archivo `.mp4`.
        ruta_portada: Ruta destino de la imagen de portada `.png`.
        ruta_logo: Ruta al logo v2 de Reox Lab.
        t_portada_s: Instante en segundos de la portada (por defecto 30,0 s).

    Devuelve:
        Tupla `(ruta_salida, ruta_portada)` con las rutas escritas.

    Lo no obvio:
        Al capturar la portada directamente durante el mismo pase de renderizado
        de `t = 30,0 s` se evita cualquier diferencia de color frente al vídeo.
    """
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_portada.parent.mkdir(parents=True, exist_ok=True)
    ctx = crear_contexto_render(ruta_logo=ruta_logo)
    idx_portada = int(round(t_portada_s * FPS))

    with tempfile.TemporaryDirectory(prefix="continuidad_audio_") as tmp_dir:
        ruta_wav = Path(tmp_dir) / "banda_cc0.wav"
        guardar_wav_cc0(ruta_wav, duracion_s=DURACION_S, sr=44100)

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{ANCHO}x{ALTO}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(ruta_wav),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-t",
            f"{DURACION_S:.1f}",
            "-movflags",
            "+faststart",
            str(ruta_salida),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for idx in range(TOTAL_FOTOGRAMAS):
                frame = renderizar_fotograma(idx, TOTAL_FOTOGRAMAS, ctx=ctx)
                if idx == idx_portada:
                    frame.save(ruta_portada)
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            pass

        stderr_bytes = proc.stderr.read() if proc.stderr is not None else b""
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(
                f"FFmpeg falló con código {ret}:\n{stderr_bytes.decode('utf-8', errors='replace')}"
            )

    return ruta_salida, ruta_portada


if __name__ == "__main__":
    video_p, portada_p = renderizar_video()
    print(f"Vídeo generado: {video_p}")
    print(f"Portada t=30 s: {portada_p}")
