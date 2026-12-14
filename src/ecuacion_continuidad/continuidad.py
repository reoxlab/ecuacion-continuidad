"""Simulación numérica 1D de la ecuación de continuidad en tobera convergente.

Modela dos regímenes físicos en la misma geometría de tubo (entrada Ø 0,20 m,
garganta Ø 0,10 m, cociente de áreas A₁/A₂ = 4):
1. Agua incompresible (ρ constante): v(x) = Q / A(x) y advección RK4 de un
   tapón marcador cuyo volumen se mide por cuadratura en cada instante.
2. Gas compresible (ρ variable): continuidad 1D en volúmenes finitos upwind
   con pulsos periódicos y oleada de bomba a la entrada, balance de masa
   medido en el volumen de control y verificación estacionaria ρ₁A₁v₁ = ρ₂A₂v₂.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import numpy as np

# Umbrales de validación declarados explícitamente en el repositorio
UMBRAL_ERROR_VOLUMEN_AGUA = 1e-5
UMBRAL_ERROR_COCIENTE_VELOCIDAD = 1e-6
UMBRAL_ERROR_BALANCE_MASA_GAS = 1e-11
UMBRAL_ERROR_ESTACIONARIO_GAS = 1e-6

# Nodos y pesos de Gauss-Legendre de 16 puntos para cuadraturas exactas
_GL_NODOS, _GL_PESOS = np.polynomial.legendre.leggauss(16)

# Líneas exactas mostradas en el núcleo técnico (20–24 s), <= 45 caracteres/línea
LINEAS_NUCLEO_TECNICO: tuple[str, ...] = (
    "v_agua = caudal / area",
    "flujos = rho * area_c * v_c",
    "f_izq = np.r_[f_in, flujos[:-1]]",
    "masa += dt * (f_izq - flujos)",
    "rho = masa / vol_celda",
)


@dataclass(frozen=True)
class ParametrosTobera:
    """Parámetros geométricos de la tobera convergente 1D.

    Qué hace:
        Agrupa las dimensiones reales del tubo en unidades del Sistema
        Internacional (metros) y la zona de transición suave.

    Atributos:
        longitud_m: Longitud total del dominio axial en metros.
        diametro_entrada_m: Diámetro de la sección de entrada (0,20 m).
        diametro_garganta_m: Diámetro de la garganta estrecha (0,10 m).
        x_inicio_estrechamiento_m: Posición axial donde inicia el estrechamiento.
        x_fin_estrechamiento_m: Posición axial donde termina el estrechamiento.
    """

    longitud_m: float = 2.00
    diametro_entrada_m: float = 0.20
    diametro_garganta_m: float = 0.10
    x_inicio_estrechamiento_m: float = 0.70
    x_fin_estrechamiento_m: float = 1.20

    @property
    def radio_entrada_m(self) -> float:
        """Devuelve el radio de entrada en metros.

        Qué hace:
            Calcula la mitad del diámetro de entrada.

        Parámetros:
            Ninguno.

        Devuelve:
            Radio de entrada en metros.

        Lo no obvio:
            Se expone como propiedad para evitar duplicar divisiones por dos.
        """
        return 0.5 * self.diametro_entrada_m

    @property
    def radio_garganta_m(self) -> float:
        """Devuelve el radio de garganta en metros.

        Qué hace:
            Calcula la mitad del diámetro de la garganta.

        Parámetros:
            Ninguno.

        Devuelve:
            Radio de la garganta en metros.

        Lo no obvio:
            Permite derivar el área exacta de garganta `π r₂²`.
        """
        return 0.5 * self.diametro_garganta_m

    @property
    def area_entrada_m2(self) -> float:
        """Devuelve el área transversal de entrada en m².

        Qué hace:
            Calcula `π · r₁²` en la sección ancha.

        Parámetros:
            Ninguno.

        Devuelve:
            Área transversal de entrada en m².

        Lo no obvio:
            Con `D₁ = 0,20 m` vale aproximadamente `0,031416 m²`.
        """
        return math.pi * (self.radio_entrada_m ** 2)

    @property
    def area_garganta_m2(self) -> float:
        """Devuelve el área transversal de la garganta en m².

        Qué hace:
            Calcula `π · r₂²` en la sección estrecha.

        Parámetros:
            Ninguno.

        Devuelve:
            Área transversal de garganta en m².

        Lo no obvio:
            Al dividir `D₁` a la mitad, el área se reduce exactamente a `1/4`.
        """
        return math.pi * (self.radio_garganta_m ** 2)

    @property
    def cociente_areas(self) -> float:
        """Devuelve el cociente geométrico de áreas `A₁ / A₂`.

        Qué hace:
            Divide el área de entrada entre el área de la garganta.

        Parámetros:
            Ninguno.

        Devuelve:
            Cociente adimensional `A₁ / A₂` (igual a `4,0`).

        Lo no obvio:
            Es independiente del valor de `π` y depende solo de `(D₁/D₂)²`.
        """
        return self.area_entrada_m2 / self.area_garganta_m2


@dataclass(frozen=True)
class ParametrosGas:
    """Parámetros físicos y numéricos para el gas compresible en 1D.

    Qué hace:
        Define densidad base, velocidades características, amplitud y periodo de
        pulsos, oleada de la bomba y malla de volúmenes finitos.

    Atributos:
        rho_base_kg_m3: Densidad de referencia del gas en kg/m³.
        v_entrada_m_s: Velocidad axial del gas en la entrada (m/s).
        v_garganta_m_s: Velocidad axial del gas en la garganta (m/s).
        amplitud_pulso_kg_m3: Amplitud de los pulsos periódicos de densidad.
        periodo_pulso_s: Periodo de los pulsos de densidad en segundos.
        amplitud_oleada_kg_m3: Amplitud máxima de la oleada de la bomba.
        t_oleada_s: Instante central de la oleada de la bomba en segundos.
        ancho_oleada_s: Desviación temporal de la oleada gaussiana en segundos.
        n_celdas: Número de volúmenes finitos en `[0, L]`.
        dt_s: Paso temporal de integración en segundos.
        duracion_s: Duración física total de la corrida transitoria en segundos.
    """

    rho_base_kg_m3: float = 1.20
    v_entrada_m_s: float = 0.60
    v_garganta_m_s: float = 3.00
    amplitud_pulso_kg_m3: float = 0.30
    periodo_pulso_s: float = 1.20
    amplitud_oleada_kg_m3: float = 0.60
    t_oleada_s: float = 2.40
    ancho_oleada_s: float = 0.42
    n_celdas: int = 200
    dt_s: float = 0.001
    duracion_s: float = 6.00


@dataclass
class ResultadoAgua:
    """Resultados medidos de la simulación 1D de agua incompresible.

    Qué hace:
        Almacena la historia temporal del tapón marcador advectado y las
        métricas medidas de conservación de volumen y relación de velocidades.
    """

    tiempos_s: np.ndarray
    x_cola_m: np.ndarray
    x_frente_m: np.ndarray
    longitud_tapon_m: np.ndarray
    volumen_tapon_m3: np.ndarray
    v_cola_m_s: np.ndarray
    v_frente_m_s: np.ndarray
    v_centro_m_s: np.ndarray
    rho_agua_kg_m3: float
    caudal_m3_s: float
    flujo_masico_kg_s: float
    v_entrada_m_s: float
    v_garganta_m_s: float
    cociente_velocidades_medido: float
    cociente_areas_real: float
    longitud_inicial_m: float
    longitud_final_garganta_m: float
    factor_estiramiento_medido: float
    volumen_inicial_m3: float
    error_rel_volumen_max: float


@dataclass
class ResultadoGas:
    """Resultados medidos de la simulación transitoria de gas compresible.

    Qué hace:
        Almacena campos espacio-temporales de densidad `ρ(x, t)` y el balance
        de masa medido dentro de la tobera frente al flujo neto acumulado.
    """

    tiempos_s: np.ndarray
    x_centros_m: np.ndarray
    rho_xt_kg_m3: np.ndarray
    rho_entrada_t_kg_m3: np.ndarray
    v_centros_m_s: np.ndarray
    masa_dentro_kg: np.ndarray
    masa_balance_flujo_kg: np.ndarray
    flujo_entra_kg_s: np.ndarray
    flujo_sale_kg_s: np.ndarray
    error_rel_balance_max: float
    cfl_max: float
    rho_min_kg_m3: float
    rho_max_kg_m3: float


@dataclass
class ResultadoEstacionarioGas:
    """Resultados medidos del régimen estacionario compresible `ρ₁A₁v₁ = ρ₂A₂v₂`.

    Qué hace:
        Verifica que en ausencia de pulsos transitorios el flujo másico
        `ρ(x) A(x) v(x)` converge a una constante a lo largo de toda la tobera.
    """

    rho_entrada_kg_m3: float
    rho_garganta_kg_m3: float
    flujo_masico_entrada_kg_s: float
    flujo_masico_garganta_kg_s: float
    error_rel_estacionario_garganta: float
    error_rel_estacionario_max_dominio: float


@dataclass
class ResultadoMediciones:
    """Resumen completo de mediciones numéricas exportable a JSON.

    Qué hace:
        Consolida todas las cifras medidas en la geometría, agua incompresible,
        gas compresible transitorio y gas estacionario junto con sus umbrales.
    """

    parametros_tobera: dict
    agua: dict
    gas_transitorio: dict
    gas_estacionario: dict
    umbrales_verificacion: dict


def formatear_coma(valor: float, decimales: int = 2) -> str:
    """Formatea un número flotante usando coma decimal al estilo español.

    Qué hace:
        Convierte `valor` a texto con `decimales` cifras decimales y reemplaza
        el punto por coma decimal (manteniendo separador de miles si aplica).

    Parámetros:
        valor: Número real a formatear.
        decimales: Cantidad de dígitos tras la coma decimal.

    Devuelve:
        Cadena formateada con coma decimal, por ejemplo `'2,00'`.

    Lo no obvio:
        Evita `-0,00` cuando un valor negativo minúsculo redondea a cero.
    """
    if abs(valor) < 0.5 * (10.0 ** (-decimales)):
        valor = 0.0
    txt = f"{valor:,.{decimales}f}"
    return txt.replace(",", "_").replace(".", ",").replace("_", ".")


def formatear_cientifico_coma(valor: float, decimales: int = 1) -> str:
    """Formatea un número muy pequeño en notación científica con coma decimal.

    Qué hace:
        Produce una representación legible tipo `'3,2 × 10⁻¹⁴'` para errores
        numéricos muy pequeños.

    Parámetros:
        valor: Valor real positivo o nulo.
        decimales: Cifras decimales de la mantisa.

    Devuelve:
        Cadena con mantisa en coma decimal y superíndice Unicode para el exponente.

    Lo no obvio:
        Usa superíndices Unicode reales (`⁰¹²³⁴⁵⁶⁷⁸⁹⁻`) para que Pillow dibuje
        potencias limpias sin necesitar LaTeX.
    """
    if valor == 0.0:
        return "0,0"
    exp = int(math.floor(math.log10(abs(valor))))
    mant = valor / (10.0 ** exp)
    tabla = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    exp_txt = str(exp).translate(tabla)
    return f"{formatear_coma(mant, decimales)} × 10{exp_txt}"


def radio_tubo(
    x_m: np.ndarray | float,
    tobera: ParametrosTobera = ParametrosTobera(),
    factor_estrechamiento: float = 1.0,
) -> np.ndarray:
    """Calcula el radio interno `r(x)` del tubo en cada posición axial `x`.

    Qué hace:
        Evalúa un perfil suave C¹ compuesto por tramo recto de entrada,
        transición cosenoidal alzada y tramo recto de garganta.

    Parámetros:
        x_m: Posición o arreglo de posiciones axiales en metros.
        tobera: Geometría de referencia de la tobera.
        factor_estrechamiento: Factor en `[0, 1]` (`0` = tubo recto uniforme de
            Ø 0,20 m; `1` = tobera completa hasta garganta de Ø 0,10 m).

    Devuelve:
        Arreglo NumPy con el radio `r(x)` en metros.

    Lo no obvio:
        Parametrizar `factor_estrechamiento` permite animar la transición de
        tubo recto (3–10 s) a estrechamiento (10–20 s) usando la misma función.
    """
    x = np.asarray(x_m, dtype=np.float64)
    r1 = tobera.radio_entrada_m
    r2_eff = r1 + float(factor_estrechamiento) * (tobera.radio_garganta_m - r1)
    xa = tobera.x_inicio_estrechamiento_m
    xb = tobera.x_fin_estrechamiento_m
    s = np.clip((x - xa) / (xb - xa), 0.0, 1.0)
    peso = 0.5 * (1.0 - np.cos(math.pi * s))
    return r1 + (r2_eff - r1) * peso


def area_tubo(
    x_m: np.ndarray | float,
    tobera: ParametrosTobera = ParametrosTobera(),
    factor_estrechamiento: float = 1.0,
) -> np.ndarray:
    """Calcula el área transversal circular `A(x) = π · r(x)²`.

    Qué hace:
        Evalúa el área interna de paso del fluido a lo largo del eje `x`.

    Parámetros:
        x_m: Posición o arreglo de posiciones axiales en metros.
        tobera: Geometría de referencia de la tobera.
        factor_estrechamiento: Factor de contracción en `[0, 1]`.

    Devuelve:
        Arreglo NumPy con el área `A(x)` en m².

    Lo no obvio:
        Siempre es estrictamente positiva porque `r2 > 0`, evitando divisiones
        por cero al evaluar `v = Q / A(x)`.
    """
    r = radio_tubo(x_m, tobera=tobera, factor_estrechamiento=factor_estrechamiento)
    return math.pi * (r * r)


def integrar_volumen_tramo(
    x_izq_m: float,
    x_der_m: float,
    tobera: ParametrosTobera = ParametrosTobera(),
    factor_estrechamiento: float = 1.0,
) -> float:
    """Mide por cuadratura Gauss-Legendre el volumen interno entre dos abscisas.

    Qué hace:
        Calcula `∫_{x_izq}^{x_der} A(x) dx` con precisión de 16 puntos por
        subtramo, sin recurrir a aproximaciones de sección media.

    Parámetros:
        x_izq_m: Límite izquierdo del intervalo en metros.
        x_der_m: Límite derecho del intervalo en metros.
        tobera: Geometría de referencia de la tobera.
        factor_estrechamiento: Factor de contracción en `[0, 1]`.

    Devuelve:
        Volumen medido en metros cúbicos (m³).

    Lo no obvio:
        Dividir en 4 subintervalos antes de aplicar Gauss-Legendre de orden 16
        absorbe las uniones C¹ en `x_inicio_estrechamiento_m` y `x_fin` con
        error de cuadratura inferior a `10⁻¹²`.
    """
    if x_der_m <= x_izq_m:
        return 0.0
    sub = np.linspace(x_izq_m, x_der_m, 5)
    vol = 0.0
    for a, b in zip(sub[:-1], sub[1:]):
        medio = 0.5 * (a + b)
        semilong = 0.5 * (b - a)
        nodos_x = medio + semilong * _GL_NODOS
        areas = area_tubo(nodos_x, tobera=tobera, factor_estrechamiento=factor_estrechamiento)
        vol += float(semilong * np.sum(_GL_PESOS * areas))
    return vol


def velocidad_agua_1d(
    x_m: np.ndarray | float,
    caudal_m3_s: float,
    tobera: ParametrosTobera = ParametrosTobera(),
    factor_estrechamiento: float = 1.0,
) -> np.ndarray:
    """Calcula el campo de velocidad axial del agua incompresible `v(x) = Q / A(x)`.

    Qué hace:
        Aplica la ecuación de continuidad incompresible 1D para obtener la
        velocidad media en cada sección `x`.

    Parámetros:
        x_m: Posición o arreglo axial en metros.
        caudal_m3_s: Caudal volumétrico constante `Q` en m³/s.
        tobera: Geometría de referencia de la tobera.
        factor_estrechamiento: Factor de contracción en `[0, 1]`.

    Devuelve:
        Arreglo NumPy con la velocidad en m/s.

    Lo no obvio:
        Para fluido incompresible, `Q` es invariante aunque `A(x)` cambie.
    """
    area = area_tubo(x_m, tobera=tobera, factor_estrechamiento=factor_estrechamiento)
    caudal = caudal_m3_s
    # Forma idéntica al núcleo mostrado en pantalla
    v_agua = caudal / area
    return v_agua


def _paso_rk4_posicion(
    x: float,
    dt_s: float,
    caudal_m3_s: float,
    tobera: ParametrosTobera,
    factor_estrechamiento: float,
) -> float:
    """Avanza una partícula o frontera del tapón un paso `dt_s` con RK4.

    Qué hace:
        Integra la EDO `dx/dt = Q / A(x)` mediante el método clásico de
        Runge-Kutta de cuarto orden.

    Parámetros:
        x: Posición axial actual en metros.
        dt_s: Paso de tiempo en segundos.
        caudal_m3_s: Caudal volumétrico constante `Q` en m³/s.
        tobera: Geometría de la tobera.
        factor_estrechamiento: Factor de contracción en `[0, 1]`.

    Devuelve:
        Nueva posición axial en metros tras `dt_s`.

    Lo no obvio:
        La advección precisa de `x_cola` y `x_frente` permite que la conservación
        de volumen del tapón sea un resultado medido y no impuesto.
    """
    k1 = float(velocidad_agua_1d(x, caudal_m3_s, tobera, factor_estrechamiento))
    k2 = float(velocidad_agua_1d(x + 0.5 * dt_s * k1, caudal_m3_s, tobera, factor_estrechamiento))
    k3 = float(velocidad_agua_1d(x + 0.5 * dt_s * k2, caudal_m3_s, tobera, factor_estrechamiento))
    k4 = float(velocidad_agua_1d(x + dt_s * k3, caudal_m3_s, tobera, factor_estrechamiento))
    return x + (dt_s / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def simular_agua_incompresible(
    tobera: ParametrosTobera = ParametrosTobera(),
    v_entrada_m_s: float = 0.50,
    rho_agua_kg_m3: float = 998.0,
    x_cola_inicial_m: float = 0.15,
    longitud_inicial_m: float = 0.16,
    dt_s: float = 0.001,
    duracion_s: float = 1.75,
    factor_estrechamiento: float = 1.0,
) -> ResultadoAgua:
    """Simula el flujo 1D de agua incompresible y el estiramiento del tapón rojo.

    Qué hace:
        Fija un caudal constante `Q = A₁ v₁`, advecta la cola y el frente del
        tapón marcador mediante RK4 durante `duracion_s` y mide en cada instante
        su longitud, velocidad y volumen real integrado.

    Parámetros:
        tobera: Geometría de la tobera convergente.
        v_entrada_m_s: Velocidad del agua en la entrada ancha (m/s).
        rho_agua_kg_m3: Densidad constante del agua en kg/m³.
        x_cola_inicial_m: Posición inicial de la cola del tapón (m).
        longitud_inicial_m: Longitud inicial del tapón en la zona ancha (m).
        dt_s: Paso temporal de integración RK4 (s).
        duracion_s: Tiempo físico simulado (s). Con `1,75 s` el tapón termina
            completamente dentro de la garganta (`[1,31, 1,95] m`) para medir
            su estiramiento final sin rebasar la salida.
        factor_estrechamiento: Factor de geometría (`1,0` tobera completa,
            `0,0` tubo recto de referencia).

    Devuelve:
        Objeto `ResultadoAgua` con series temporales y métricas medidas.

    Lo no obvio:
        El volumen del tapón se mide independientemente integrando `A(x)` entre
        `x_cola(t)` y `x_frente(t)` para comprobar su invarianza numérica.
    """
    caudal = tobera.area_entrada_m2 * v_entrada_m_s
    flujo_masico = rho_agua_kg_m3 * caudal
    n_pasos = int(round(duracion_s / dt_s))

    tiempos = np.zeros(n_pasos + 1, dtype=np.float64)
    x_cola = np.zeros(n_pasos + 1, dtype=np.float64)
    x_frente = np.zeros(n_pasos + 1, dtype=np.float64)
    volumen = np.zeros(n_pasos + 1, dtype=np.float64)
    v_cola = np.zeros(n_pasos + 1, dtype=np.float64)
    v_frente = np.zeros(n_pasos + 1, dtype=np.float64)
    v_centro = np.zeros(n_pasos + 1, dtype=np.float64)

    xc = x_cola_inicial_m
    xf = x_cola_inicial_m + longitud_inicial_m

    for i in range(n_pasos + 1):
        tiempos[i] = i * dt_s
        x_cola[i] = xc
        x_frente[i] = xf
        volumen[i] = integrar_volumen_tramo(xc, xf, tobera, factor_estrechamiento)
        v_cola[i] = float(velocidad_agua_1d(xc, caudal, tobera, factor_estrechamiento))
        v_frente[i] = float(velocidad_agua_1d(xf, caudal, tobera, factor_estrechamiento))
        v_centro[i] = float(velocidad_agua_1d(0.5 * (xc + xf), caudal, tobera, factor_estrechamiento))
        if i < n_pasos:
            xc = _paso_rk4_posicion(xc, dt_s, caudal, tobera, factor_estrechamiento)
            xf = _paso_rk4_posicion(xf, dt_s, caudal, tobera, factor_estrechamiento)

    longitud_tapon = x_frente - x_cola
    vol_0 = float(volumen[0])
    err_vol_max = float(np.max(np.abs(volumen - vol_0) / vol_0))

    v_ent_med = float(velocidad_agua_1d(0.10, caudal, tobera, factor_estrechamiento))
    v_gar_med = float(velocidad_agua_1d(tobera.longitud_m - 0.10, caudal, tobera, factor_estrechamiento))
    coc_vel = v_gar_med / v_ent_med
    coc_areas = float(
        area_tubo(0.10, tobera, factor_estrechamiento)
        / area_tubo(tobera.longitud_m - 0.10, tobera, factor_estrechamiento)
    )

    return ResultadoAgua(
        tiempos_s=tiempos,
        x_cola_m=x_cola,
        x_frente_m=x_frente,
        longitud_tapon_m=longitud_tapon,
        volumen_tapon_m3=volumen,
        v_cola_m_s=v_cola,
        v_frente_m_s=v_frente,
        v_centro_m_s=v_centro,
        rho_agua_kg_m3=rho_agua_kg_m3,
        caudal_m3_s=caudal,
        flujo_masico_kg_s=flujo_masico,
        v_entrada_m_s=v_ent_med,
        v_garganta_m_s=v_gar_med,
        cociente_velocidades_medido=coc_vel,
        cociente_areas_real=coc_areas,
        longitud_inicial_m=float(longitud_tapon[0]),
        longitud_final_garganta_m=float(longitud_tapon[-1]),
        factor_estiramiento_medido=float(longitud_tapon[-1] / longitud_tapon[0]),
        volumen_inicial_m3=vol_0,
        error_rel_volumen_max=err_vol_max,
    )


def velocidad_gas_1d(
    x_m: np.ndarray | float,
    tobera: ParametrosTobera = ParametrosTobera(),
    gas: ParametrosGas = ParametrosGas(),
) -> np.ndarray:
    """Calcula el perfil de velocidad axial del gas en la tobera convergente.

    Qué hace:
        Define un perfil suave subsónico que acelera de `v_entrada` (0,60 m/s)
        a `v_garganta` (3,00 m/s) como potencia del cociente de áreas `A₁ / A(x)`.

    Parámetros:
        x_m: Posición o arreglo axial en metros.
        tobera: Geometría de referencia.
        gas: Parámetros del gas compresible.

    Devuelve:
        Arreglo NumPy con la velocidad del gas en m/s.

    Lo no obvio:
        El exponente `ln(v₂/v₁) / ln(A₁/A₂)` asegura que en garganta `v₂ > 4 v₁`,
        de modo que en estacionario `ρ₂ = ρ₁ (A₁ v₁)/(A₂ v₂) < ρ₁` (expansión
        subsónica realista al caer la presión en la garganta).
    """
    area = area_tubo(x_m, tobera=tobera, factor_estrechamiento=1.0)
    razon_vel = gas.v_garganta_m_s / gas.v_entrada_m_s
    exponente = math.log(razon_vel) / math.log(tobera.cociente_areas)
    return gas.v_entrada_m_s * ((tobera.area_entrada_m2 / area) ** exponente)


def densidad_entrada_gas(t_s: float, gas: ParametrosGas = ParametrosGas()) -> float:
    """Evalúa la densidad de entrada del gas con pulsos periódicos y oleada de bomba.

    Qué hace:
        Combina la densidad base `ρ₀ = 1,20 kg/m³`, pulsos cosenoidales suaves
        de amplitud `0,30 kg/m³` y una oleada gaussiana de bomba centrada en
        `t = 2,40 s` con amplitud `0,60 kg/m³`.

    Parámetros:
        t_s: Tiempo físico de simulación en segundos.
        gas: Parámetros del gas compresible.

    Devuelve:
        Densidad en la frontera de entrada (`x = 0`) en kg/m³.

    Lo no obvio:
        La forma `0,5 * (1 - cos(...))` garantiza que en `t = 0` la entrada
        arranque suavemente desde `ρ₀` sin discontinuidad artificial.
    """
    pulso = gas.amplitud_pulso_kg_m3 * 0.5 * (
        1.0 - math.cos(2.0 * math.pi * t_s / gas.periodo_pulso_s)
    )
    oleada = gas.amplitud_oleada_kg_m3 * math.exp(
        -0.5 * (((t_s - gas.t_oleada_s) / gas.ancho_oleada_s) ** 2)
    )
    return gas.rho_base_kg_m3 + pulso + oleada


def paso_continuidad_upwind(
    masa: np.ndarray,
    rho: np.ndarray,
    vol_celda: np.ndarray,
    area_c: np.ndarray,
    v_c: np.ndarray,
    f_in: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Ejecuta un paso temporal de continuidad 1D por volúmenes finitos upwind.

    Qué hace:
        Actualiza la masa de cada celda `i` con el flujo que entra por la cara
        izquierda menos el que sale por la cara derecha (`v > 0`, upwind = celda
        `i`) y recupera la densidad `ρ_i = M_i / V_i`.

    Parámetros:
        masa: Vector de masas por celda en kg.
        rho: Vector de densidades por celda en kg/m³.
        vol_celda: Volumen geométrico exacto de cada celda en m³.
        area_c: Área de las caras derechas `x_{i+1/2}` de cada celda en m².
        v_c: Velocidad del gas en las caras derechas `x_{i+1/2}` en m/s.
        f_in: Flujo másico que entra por la frontera izquierda `x = 0` (kg/s).
        dt: Paso temporal en segundos.

    Devuelve:
        Tupla `(masa_nueva, rho_nueva, flujo_salida)` donde `flujo_salida` es el
        flujo másico saliente por la última cara derecha (`kg/s`).

    Lo no obvio:
        El cuerpo de esta función contiene literalmente las líneas mostradas en
        el panel del núcleo técnico (20–24 s) del vídeo.
    """
    masa = masa.copy()
    flujos = rho * area_c * v_c
    f_izq = np.r_[f_in, flujos[:-1]]
    masa += dt * (f_izq - flujos)
    rho = masa / vol_celda
    return masa, rho, float(flujos[-1])


def _preparar_malla_fv(
    tobera: ParametrosTobera,
    gas: ParametrosGas,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construye centros, caras, volúmenes y velocidades de la malla 1D.

    Qué hace:
        Discretiza `[0, L]` en `gas.n_celdas` celdas uniformes e integra el
        volumen geométrico exacto de cada celda de la tobera.

    Parámetros:
        tobera: Geometría de referencia.
        gas: Parámetros numéricos del gas.

    Devuelve:
        Tupla `(x_centros, vol_celdas, area_caras_der, v_caras_der, v_centros)`.

    Lo no obvio:
        Usar volúmenes de celda exactos por cuadratura asegura que la suma de
        masas coincida con el volumen continuo total de la tobera.
    """
    x_caras = np.linspace(0.0, tobera.longitud_m, gas.n_celdas + 1)
    x_centros = 0.5 * (x_caras[:-1] + x_caras[1:])
    vol_celdas = np.array(
        [integrar_volumen_tramo(float(a), float(b), tobera, 1.0) for a, b in zip(x_caras[:-1], x_caras[1:])],
        dtype=np.float64,
    )
    area_caras_der = area_tubo(x_caras[1:], tobera=tobera, factor_estrechamiento=1.0)
    v_caras_der = velocidad_gas_1d(x_caras[1:], tobera=tobera, gas=gas)
    v_centros = velocidad_gas_1d(x_centros, tobera=tobera, gas=gas)
    return x_centros, vol_celdas, area_caras_der, v_caras_der, v_centros


def simular_gas_compresible(
    tobera: ParametrosTobera = ParametrosTobera(),
    gas: ParametrosGas = ParametrosGas(),
    pasos_por_muestra: int = 20,
) -> ResultadoGas:
    """Simula la continuidad 1D transitoria del gas con pulsos y oleada de bomba.

    Qué hace:
        Parte del estado base estacionario con `ρ₀ = 1,20 kg/m³`, inyecta pulsos
        de densidad y la oleada de bomba en `x = 0` durante `gas.duracion_s`, y
        mide en cada instante la masa total dentro del tubo frente al balance
        acumulado de flujo entrante menos saliente.

    Parámetros:
        tobera: Geometría de la tobera convergente.
        gas: Parámetros físicos y numéricos del gas.
        pasos_por_muestra: Cada cuántos pasos temporales se guarda una instantánea.

    Devuelve:
        Objeto `ResultadoGas` con campos espacio-temporales y error de balance.

    Lo no obvio:
        El esquema conservativo telescópico garantiza balance discreto exacto
        entre variación de masa interior e integral temporal de `F_entra - F_sale`.
    """
    x_centros, vol_celdas, area_c, v_c, v_centros = _preparar_malla_fv(tobera, gas)
    dx = tobera.longitud_m / gas.n_celdas
    cfl_max = float(np.max(v_c) * gas.dt_s / dx)
    if cfl_max >= 1.0:
        raise ValueError(f"CFL inestable ({cfl_max:.3f} >= 1,0); reduzca dt_s.")

    # Estado inicial estacionario exacto para ρ_base: F_i+1/2 = F_base en todas las caras
    f_base = gas.rho_base_kg_m3 * tobera.area_entrada_m2 * gas.v_entrada_m_s
    rho = f_base / (area_c * v_c)
    masa = rho * vol_celdas

    masa_inicial = float(np.sum(masa))
    masa_entra_acum = 0.0
    masa_sale_acum = 0.0

    n_pasos = int(round(gas.duracion_s / gas.dt_s))
    tiempos_lista: list[float] = [0.0]
    rho_xt_lista: list[np.ndarray] = [rho.copy()]
    rho_in_lista: list[float] = [densidad_entrada_gas(0.0, gas)]
    masa_dentro_lista: list[float] = [masa_inicial]
    masa_balance_lista: list[float] = [masa_inicial]
    flujo_entra_lista: list[float] = [f_base]
    flujo_sale_lista: list[float] = [f_base]

    for paso in range(1, n_pasos + 1):
        t_actual = (paso - 1) * gas.dt_s
        rho_in = densidad_entrada_gas(t_actual, gas)
        f_in = rho_in * tobera.area_entrada_m2 * gas.v_entrada_m_s
        masa, rho, f_out = paso_continuidad_upwind(
            masa=masa,
            rho=rho,
            vol_celda=vol_celdas,
            area_c=area_c,
            v_c=v_c,
            f_in=f_in,
            dt=gas.dt_s,
        )
        masa_entra_acum += gas.dt_s * f_in
        masa_sale_acum += gas.dt_s * f_out

        if paso % pasos_por_muestra == 0 or paso == n_pasos:
            tiempos_lista.append(paso * gas.dt_s)
            rho_xt_lista.append(rho.copy())
            rho_in_lista.append(densidad_entrada_gas(paso * gas.dt_s, gas))
            masa_dentro_lista.append(float(np.sum(masa)))
            masa_balance_lista.append(masa_inicial + masa_entra_acum - masa_sale_acum)
            flujo_entra_lista.append(f_in)
            flujo_sale_lista.append(f_out)

    masa_dentro = np.array(masa_dentro_lista, dtype=np.float64)
    masa_balance = np.array(masa_balance_lista, dtype=np.float64)
    rho_xt = np.vstack(rho_xt_lista)
    err_balance_max = float(np.max(np.abs(masa_dentro - masa_balance) / masa_dentro))

    return ResultadoGas(
        tiempos_s=np.array(tiempos_lista, dtype=np.float64),
        x_centros_m=x_centros,
        rho_xt_kg_m3=rho_xt,
        rho_entrada_t_kg_m3=np.array(rho_in_lista, dtype=np.float64),
        v_centros_m_s=v_centros,
        masa_dentro_kg=masa_dentro,
        masa_balance_flujo_kg=masa_balance,
        flujo_entra_kg_s=np.array(flujo_entra_lista, dtype=np.float64),
        flujo_sale_kg_s=np.array(flujo_sale_lista, dtype=np.float64),
        error_rel_balance_max=err_balance_max,
        cfl_max=cfl_max,
        rho_min_kg_m3=float(np.min(rho_xt)),
        rho_max_kg_m3=float(np.max(rho_xt)),
    )


def simular_gas_estacionario(
    tobera: ParametrosTobera = ParametrosTobera(),
    gas: ParametrosGas = ParametrosGas(),
    duracion_convergencia_s: float = 8.0,
) -> ResultadoEstacionarioGas:
    """Verifica el límite estacionario compresible `ρ₁ A₁ v₁ = ρ₂ A₂ v₂`.

    Qué hace:
        Parte de una densidad inicial uniforme fuera de equilibrio (`ρ = ρ₀`)
        y evoluciona la ecuación de continuidad 1D con entrada constante hasta
        alcanzar el estado estacionario, midiendo después `ρ A v` en entrada,
        garganta y en todo el dominio.

    Parámetros:
        tobera: Geometría de referencia.
        gas: Parámetros del gas compresible.
        duracion_convergencia_s: Tiempo total de relajación al estacionario (s).

    Devuelve:
        Objeto `ResultadoEstacionarioGas` con los flujos másicos medidos y sus
        errores relativos.

    Lo no obvio:
        Comenzar deliberadamente desde una densidad uniforme no estacionaria
        demuestra que el esquema converge al invariante `ρ₁A₁v₁ = ρ₂A₂v₂` por
        dinámica propia sin haberlo impuesto en la condición inicial.
    """
    _, vol_celdas, area_c, v_c, _ = _preparar_malla_fv(tobera, gas)
    rho = np.full(gas.n_celdas, gas.rho_base_kg_m3, dtype=np.float64)
    masa = rho * vol_celdas
    f_in = gas.rho_base_kg_m3 * tobera.area_entrada_m2 * gas.v_entrada_m_s
    n_pasos = int(round(duracion_convergencia_s / gas.dt_s))

    for _ in range(n_pasos):
        masa, rho, _ = paso_continuidad_upwind(
            masa=masa,
            rho=rho,
            vol_celda=vol_celdas,
            area_c=area_c,
            v_c=v_c,
            f_in=f_in,
            dt=gas.dt_s,
        )

    flujos_caras = rho * area_c * v_c
    idx_entrada = 5
    idx_garganta = gas.n_celdas - 5
    f1 = float(flujos_caras[idx_entrada])
    f2 = float(flujos_caras[idx_garganta])
    err_garganta = abs(f2 - f1) / f1
    err_max_dom = float(np.max(np.abs(flujos_caras - f_in) / f_in))

    return ResultadoEstacionarioGas(
        rho_entrada_kg_m3=float(rho[idx_entrada]),
        rho_garganta_kg_m3=float(rho[idx_garganta]),
        flujo_masico_entrada_kg_s=f1,
        flujo_masico_garganta_kg_s=f2,
        error_rel_estacionario_garganta=err_garganta,
        error_rel_estacionario_max_dominio=err_max_dom,
    )


def medir_todo(
    tobera: ParametrosTobera = ParametrosTobera(),
    gas: ParametrosGas = ParametrosGas(),
) -> ResultadoMediciones:
    """Ejecuta las simulaciones de agua y gas y recopila todas las mediciones.

    Qué hace:
        Corre `simular_agua_incompresible`, `simular_gas_compresible` y
        `simular_gas_estacionario` y empaqueta cada cifra medida en un objeto
        estructurado listo para serializarse a JSON y alimentar el render.

    Parámetros:
        tobera: Geometría de la tobera.
        gas: Parámetros del gas compresible.

    Devuelve:
        Objeto `ResultadoMediciones` con todas las métricas reales medidas.

    Lo no obvio:
        Ninguna cifra se fija a mano: todas provienen de ejecutar los modelos.
    """
    agua = simular_agua_incompresible(tobera=tobera)
    gas_tr = simular_gas_compresible(tobera=tobera, gas=gas)
    gas_est = simular_gas_estacionario(tobera=tobera, gas=gas)

    return ResultadoMediciones(
        parametros_tobera={
            "longitud_m": tobera.longitud_m,
            "diametro_entrada_m": tobera.diametro_entrada_m,
            "diametro_garganta_m": tobera.diametro_garganta_m,
            "area_entrada_m2": tobera.area_entrada_m2,
            "area_garganta_m2": tobera.area_garganta_m2,
            "cociente_areas": tobera.cociente_areas,
        },
        agua={
            "rho_kg_m3": agua.rho_agua_kg_m3,
            "caudal_m3_s": agua.caudal_m3_s,
            "flujo_masico_kg_s": agua.flujo_masico_kg_s,
            "v_entrada_m_s": agua.v_entrada_m_s,
            "v_garganta_m_s": agua.v_garganta_m_s,
            "cociente_velocidades_medido": agua.cociente_velocidades_medido,
            "cociente_areas_real": agua.cociente_areas_real,
            "longitud_tapon_inicial_m": agua.longitud_inicial_m,
            "longitud_tapon_garganta_m": agua.longitud_final_garganta_m,
            "factor_estiramiento_medido": agua.factor_estiramiento_medido,
            "volumen_tapon_m3": agua.volumen_inicial_m3,
            "error_rel_volumen_max": agua.error_rel_volumen_max,
        },
        gas_transitorio={
            "rho_base_kg_m3": gas.rho_base_kg_m3,
            "v_entrada_m_s": gas.v_entrada_m_s,
            "v_garganta_m_s": gas.v_garganta_m_s,
            "amplitud_pulso_kg_m3": gas.amplitud_pulso_kg_m3,
            "periodo_pulso_s": gas.periodo_pulso_s,
            "amplitud_oleada_kg_m3": gas.amplitud_oleada_kg_m3,
            "t_oleada_s": gas.t_oleada_s,
            "n_celdas": gas.n_celdas,
            "dt_s": gas.dt_s,
            "cfl_max": gas_tr.cfl_max,
            "rho_min_medida_kg_m3": gas_tr.rho_min_kg_m3,
            "rho_max_medida_kg_m3": gas_tr.rho_max_kg_m3,
            "masa_inicial_kg": float(gas_tr.masa_dentro_kg[0]),
            "masa_max_dentro_kg": float(np.max(gas_tr.masa_dentro_kg)),
            "masa_final_dentro_kg": float(gas_tr.masa_dentro_kg[-1]),
            "error_rel_balance_masa_max": gas_tr.error_rel_balance_max,
        },
        gas_estacionario={
            "rho_entrada_kg_m3": gas_est.rho_entrada_kg_m3,
            "rho_garganta_kg_m3": gas_est.rho_garganta_kg_m3,
            "flujo_masico_entrada_kg_s": gas_est.flujo_masico_entrada_kg_s,
            "flujo_masico_garganta_kg_s": gas_est.flujo_masico_garganta_kg_s,
            "error_rel_estacionario_garganta": gas_est.error_rel_estacionario_garganta,
            "error_rel_estacionario_max_dominio": gas_est.error_rel_estacionario_max_dominio,
        },
        umbrales_verificacion={
            "error_rel_volumen_agua_max": UMBRAL_ERROR_VOLUMEN_AGUA,
            "error_rel_cociente_velocidad_max": UMBRAL_ERROR_COCIENTE_VELOCIDAD,
            "error_rel_balance_masa_gas_max": UMBRAL_ERROR_BALANCE_MASA_GAS,
            "error_rel_estacionario_gas_max": UMBRAL_ERROR_ESTACIONARIO_GAS,
        },
    )


def ejecutar_y_guardar_mediciones(
    ruta_json: Path | None = None,
) -> ResultadoMediciones:
    """Ejecuta las simulaciones y guarda el JSON de mediciones en disco.

    Qué hace:
        Invoca `medir_todo()` y serializa el resultado con sangría legible a
        `out/mediciones.json` (o la ruta proporcionada).

    Parámetros:
        ruta_json: Ruta destino del JSON. Si es `None`, usa `<raiz>/out/mediciones.json`.

    Devuelve:
        Objeto `ResultadoMediciones` generado.

    Lo no obvio:
        Crea la carpeta padre automáticamente si no existe aún.
    """
    if ruta_json is None:
        ruta_json = Path(__file__).resolve().parents[2] / "out" / "mediciones.json"
    ruta_json.parent.mkdir(parents=True, exist_ok=True)
    med = medir_todo()
    ruta_json.write_text(
        json.dumps(asdict(med), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return med
