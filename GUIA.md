# Guía de marca y canal — Reox Lab

**Versión 1.0 — 6 de diciembre de 2026.**
**Base:** dos análisis independientes del mismo día — agy (Hydrogen XHigh, informe crudo en `analisis-marca-agy.md`) y Codex (gpt-6.2-sol, informe crudo en `analisis-marca-codex.md`). Donde los dos pases coinciden, la guía lo da por estándar. Donde solo uno lo encontró, se indica y se adopta si la evidencia es concreta. Los desacuerdos se resolvieron con evidencia (ver notas al pie de cada sección).
**Estado al 6 dic 2026:** ~40 vídeos en cola (dic 2026 – ene 2027), cadencia diaria 19:00 CST. Audiencia casi cero: Instagram 1 seguidor, Threads 0, TikTok 0, Facebook Página 18 seguidores, YouTube 2 Shorts públicos. La muestra es aún insuficiente para juzgar el ritmo por métricas; la guía se centra en lo controlable (identidad, producto, distribución, verificación).

---

## 1. Principios de marca

### 1.1 Identidad (no se negocia)

| Elemento | Estándar |
|---|---|
| Nombre y usuario | Reox Lab, `@reoxlab` en las 5 redes y en el sitio |
| Lema | «Ciencia y tecnología sin humo» |
| Colores | Vino `#80001E`, Dorado `#CCA757`, Carbón `#131315` |
| Tipografía | Montserrat (variable, autoalojada en web). DejaVu Sans solo para glifos matemáticos y DejaVu Sans Mono solo para código en pantalla |
| Símbolos | Principal **v2 circuito** (con nodo dorado). Secundario **v6 onda** para física/ciencia. **v4 hexágono** solo para app/favicon |
| Avatar | **v2 circuito dorado en las 5 redes** (TikTok hoy usa la onda v6: unificar a v2) |
| Voz | Directa, en español, sin adornos. Estructura: pregunta coloquial → fenómeno visible → número medido → veredicto. Nada de narración genérica |
| Idioma y unidades | Todo en español y sistema métrico. **Coma decimal siempre** (`2,5×`, `15,4 °C`, `0,73 kN`). Sin anglicismos en pantalla (`remolinos`, no `billows`) |

### 1.2 Reglas duras heredadas (siguen vigentes)

- **Acreditar la simulación** en pantalla y en docs: «Simulado con [Herramienta]» (Python/Numba, OpenFOAM, AeroJAX, JAX-FEM, Python/JAX). Una sola fórmula (ver §2).
- **Tarjeta de suscripción al final de TODOS los vídeos** (ver §2.4).
- **Números honestos:** lo medido es lo medido; la cifra declarada del original se marca como declarada, nunca como nuestra. Si una calibración no cierra, el vídeo no se publica (precedente: `secador-vs-toalla` v0.6.0).
- **No pedirle fechas a Francisco:** el calendario se organiza solo, en el primer hueco libre a las 19:00 CST.
- **YouTube siempre a @reoxlab** (sesión `reox.labs@gmail.com`), nunca al canal personal. Facebook: destino editorial `facebook.com/reoxlab` (ver §4 y §8, pendiente su acción).

### 1.3 Lo que los dos pases encontraron roto en la marca

- **Venturi (12 ene) rompe la identidad por completo:** fondo azul marino `#101623`, naranja/cian, fuente de Matplotlib (no Montserrat), 720×1280, sin audio, sin símbolo. Rehacer antes de su fecha (§6, P2).
- **Símbolo fragmentado:** v2 en web y 4 redes, v6 en TikTok y en algunos vídeos, ningún símbolo en `agujero-negro` ni `venturi`. Hay 4 tarjetas finales distintas (vino, azul marino, carbón con/sin créditos).
- **Web con notas internas en vivo:** en `/quien-soy/` se lee «FOTO PENDIENTE — Francisco: foto real en contexto de trabajo…» (también en la meta description) y 3 URLs académicas «(pendiente: confirmar URL)». `/divulgacion/`, `/docencia/` y `/proyectos/` dicen «Página en construcción» (`/divulgacion/` aún nombra `TableX`, nombre previo a `TableRL`). **404:** `/politica-de-privacidad/`, `/formulario/`, y los botones `Primeros pasos` y `Servidores y homelab` de `/linux/`.
- **Cabecera web:** el título real está oculto por CSS y se inyecta «eox Lab» (un lector de pantalla o un render sin CSS lee «eox Lab»); en el hero el icono aparece en vino sólido mientras el pie dice «Fig. 1 — el nodo dorado». Corregir en la misma limpieza del sitio.
- **`/herramientas/` desconectada:** es un HTML estático sin menú, logo, buscador ni pie del sitio, y el menú principal solo lista 5 de las 11 herramientas (`QRRL`, `CronRL`, `TiroRL`, `IntegraRL`, `RayoRL`, `LogisticaRL` invisibles desde la barra superior).

---

## 2. Estándar de vídeo — checklist por vídeo

### 2.1 Antes de renderizar

- [ ] SPEC con paleta, fuente, resolución y estructura. Gancho de 0–3 s definido por escrito (qué se ve y qué pregunta se oye/lee).
- [ ] Música definida: pista propia CC0 1.0 (ver §3) o, solo en vídeos ya cerrados, «Heroic Age» con versión de licencia verificada por archivo.
- [ ] Textos en pantalla revisados: 1 idea y máximo 3 números por plano; sin líneas que desborden (medir el ancho real con la fuente: el lema del agujero negro midió 805,6 px en un fotograma de 720 px y hubo que bajarlo a 619,7 px).
- [ ] Código en pantalla, si lo hay: máximo 45 caracteres por línea, sin recortes a la derecha.

### 2.2 Especificación técnica (obligatoria)

| Parámetro | Estándar |
|---|---|
| Resolución | **1080×1920 nativo**, 30 fps. No se entrega 720p (ni upscale de 720p salvo excepción documentada) |
| Duración | **45–48 s** como techo. Más solo con justificación narrativa (`paseo-pi` se fue a 60 s; no repetir) |
| Audio | **Obligatorio.** Un vídeo sin audio parece un error técnico en Shorts/Reels/TikTok. `agujero-negro` y `venturi` hoy no tienen pista de audio: no se programan así |
| Paleta y fuente | `#131315`, `#80001E`, `#CCA757`, Montserrat. Sin excepciones por proyecto |
| Simulación | **Llena el cuadro 9:16.** Paneles grandes, sin aire vacío (regla 5 dic: en `choque-cuartotubo` quedó 1/3 sin usarse). Geometrías (alas y similares) un poco más grandes en pantalla (regla 6 dic) |

### 2.3 Estructura (45–48 s)

### 2.3 Estructura (45 s) — esqueleto maestro (diseño de Rixuko, Codex y agy, 2026-12-07)

Capas fijas en todo el vídeo: logo v2 en cabecera desde el fotograma 0; simulación a cuadro completo 9:16, paneles grandes sin aire vacío; música propia CC0; español; unidades SI; una cifra por plano; sin narración genérica; sin leyenda de crédito al autor original; crédito de herramienta fijo en pastilla bajo la cabecera («Simulado con Python / OpenFOAM / AeroJAX»).

1. **0–3 s — Gancho:** el fenómeno ya en movimiento desde el fotograma 0, con la pregunta en grande encima (1 línea). Cero código. Nada de portadas estáticas de 3–4 s (`benard`, `kelvin-helmholtz`, `venturi` las tienen: quitarlas) ni de 12 s de código pasivo. Modelo a seguir: `pong-ia` (acción desde t=0, pregunta «¿Gana el cerebro o la paleta?»).
2. **3–10 s — Referencia:** se señala la región de interés y la condición que se va a variar; una cifra por plano.
3. **10–20 s — Cambio:** se cambia una condición con el mismo encuadre; una medición si ayuda a seguir el efecto.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento fijo de 1–6 líneas clave, ampliado, letra grande: muestra cómo se implementó el cambio. El archivo completo queda en el repo y enlazado en la descripción.
5. **24–36 s — Contraste:** se alternan los dos casos con la misma escala y se señala dónde divergen.
6. **36–42 s — Veredicto:** se responde la pregunta inicial sobre el resultado visible; una cifra principal por plano, con su contexto (medido vs declarado; «instantáneo» durante la simulación y «media» en el veredicto; las cifras ilustrativas se etiquetan, p. ej. «Ejemplo en agua (H = 10 cm)», no como dato del original).
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino `#80001E`, «¡Suscríbete!» en dorado, lema «Ciencia y tecnología sin humo» en blanco, `@reoxlab` en dorado. Sin música genérica de fondo, sin voz genérica.

Qué cambia según el tipo: **Python** — se varía un parámetro del modelo y se muestra una trayectoria; el código son líneas de ecuación o del paso temporal. **CFD (OpenFOAM)** — se varía una condición de frontera y se muestra un campo con escala de color común (m/s, Pa), con la malla visible; el código son líneas clave de diccionario (`controlDict`, frontera, turbulencia). **AeroJAX** — el núcleo es el código diferenciable clave; el contraste es optimizado frente a caso base. **Regla 2026-12-07 (todas las simulaciones, decisión de Francisco con Codex y agy de acuerdo): ningún vídeo abre con el panel de código. Retira la regla del 6 dic del código completo en pantalla. Los vídeos ya terminados NO se parchan.**

### 2.4 Elementos fijos en todos los vídeos

- **Cabecera superior fija:** símbolo (v6 para física/mates, v2 para tech/código) + `REOX LAB`.
- **Logo visible en pantalla (REGLA 2026-12-06):** el gráfico del logo (v2 circuito dorado) va junto a `REOX LAB` en la cabecera de todos los vídeos; **no basta el texto solo**. Verificado 6 dic 19:35: `curva-dragon` (t=20) y `pickups-tailgate` (t=10) llevan solo el texto «REOX LAB», sin el símbolo. Los vídeos ya terminados NO se parchan (decisión de Francisco 2026-12-06 19:40: solo a partir de los nuevos).
- **Crédito de herramienta fijo:** «Simulado con [Herramienta]» en pastilla limpia bajo la cabecera (`y ≈ 130–200` en 1080×1920). **No** en la franja inferior: en `pong-ia` (y=1820), `benard` (y=1856) y `kelvin-helmholtz` (y=1730) cae bajo la UI de las apps.
- **Marca de agua discreta** (símbolo v6) en zona de bajo detalle durante la simulación, para que el clip siga atribuido si se recorta o se re-sube sin el cierre. Hoy `agujero-negro` y `venturi` no tienen ninguna.
- **Zonas seguras 9:16 (1080×1920):** libres los ~180 px superiores, los ~320 px inferiores y ~130 px del borde derecho inferior (columna de botones de like/comentar/compartir). Nada crítico ahí: ni créditos, ni escalas de color, ni cifras.
- **Tamaños mínimos a 1080p:** título 60–72 px, dato principal 48–56 px, créditos 36–44 px. Verificar cada rótulo a escala de teléfono con la UI de cada destino superpuesta.

### 2.5 Después del render (verificación antes de programar)

- [ ] `ffprobe`: 1080×1920, 30 fps, duración 45–48 s, **pista de audio presente**.
- [ ] Fotogramas leídos: t≈0 (gancho), t=mitad (simulación), t=veredicto, t=tarjeta. Sin texto recortado, sin cifras tapadas por la UI, sin paneles oscuros ilegibles (el mapa de vorticidad de `kelvin-helmholtz` quedó casi negro en móvil: subir contraste o superponer contornos).
- [ ] md5 del máster anotado; tests del modelo en verde; Graphify actualizado.
- [ ] Texto de publicación completo por red (ver §5) antes de crear crons o programar en plataforma.

### 2.6 Qué quitar del vídeo

- Portadas estáticas de 3–4 s al inicio.
- 12 s de código pasivo sin resultado visual.
- Líneas de código recortadas a la derecha.
- Anglicismos en pantalla y bloques académicos de 9–13 líneas por lámina (las fórmulas largas y las variables secundarias van a la ficha del sitio, no al vídeo).
- Vídeos mudos, 720p, paleta ajena a la marca.
- Dos vídeos con el mismo título en la misma semana (caso `cilindro-reynolds` 2 ene / `cilindro-reynolds-openfoam` 8 ene: renombrar el del 8, p. ej. «Mismo cilindro, otro método: OpenFOAM vs Lattice Boltzmann»).

---

## 3. Música y licencias

- **Estándar para vídeos nuevos: música sintetizada propia, CC0 1.0.** Replicar y ampliar `soundtrack()` de `pong-ia/render.py` (y la de `arbol-navidad`, «Campanas de Navidad»): 3–4 variantes paramétricas — pulso rítmico (IA/algoritmos), ambiente armónico suave (fluidos/astronomía), percusión sutil (física clásica). Esto elimina el riesgo de reclamaciones, unifica la identidad sonora y evita la fatiga de oír la misma pista a diario.
- **«Heroic Age» (Kevin MacLeod) solo en vídeos ya cerrados.** La licencia está inconsistente: CC BY 3.0 en Gravedad, Cilindro OpenFOAM y Bernoulli; CC BY 4.0 en Bénard y Kelvin-Helmholtz; Girasol ya documenta la discrepancia. **Resolver la procedencia por archivo** (fuente, fecha y versión de adquisición, autor, transformaciones) y dejar la atribución completa en el pie de cada plataforma. No usar «Heroic Age» en vídeos nuevos.
- **Nunca música con licencia comercial** («Comptine d'un autre été», Mariah Carey y similares): no se usa aunque suene en el reel original.
- **Créditos de música y de referencia visual por separado** en cada pie de publicación.

---

## 4. Manejo por canal

| Red | Qué se publica | Cuándo y cómo | Estado al 6 dic 2026 | Qué falta / qué cambiar |
|---|---|---|---|---|
| **YouTube @reoxlab** | Shorts 9:16 diarios; a futuro, vídeo largo horizontal 8–12 min (decisión §8) | Programación manual en Studio, sesión `reox.labs@gmail.com`, 19:00 CST. **En cada carga: verificar selector de canal, ID de canal `UCutjqxMhhuveGcqrJWRziNw` e ID del Short** | 2 Shorts públicos. **5 de 8 episodios de Gravedad bloqueados** (9, 10, 11, 13 y 16 dic) por límite diario y falta de verificación de identidad/teléfono; sin miniaturas personalizadas. Categoría de subida `People & Blogs` | **P0: completar verificación de identidad y teléfono** (solo Francisco) y subir los 5 episodios antes del 9 dic. Cambiar categoría por defecto a **Ciencia y tecnología**. Banner con nombre, lema y horario dentro del área segura 1546×423. About con dominio, contacto y enlaces a IG/TikTok/Threads/GitHub/herramientas. Listas por serie (Gravedad, Flujos, OpenFOAM, Matemáticas y código) con numeración n/N y enlace al siguiente episodio. Preparar fotograma interno como portada aunque falle la miniatura |
| **Instagram @reoxlab** | Reels 9:16 diarios | Cron `runonce` de auto-publicación a las 19:00 CST (la programación nativa devolvió 403) | 6 publicaciones, 1 seguidor | Fijar un reel representativo (manifiesto o mejor pieza). Portadas con número de episodio. **Historias:** predicción con respuesta en el reel; enlaces a artículos/herramientas. Medir guardados y visitas al perfil, no solo seguidores |
| **Threads @reoxlab** | Mismo vídeo, pie corto (≤500 car.): tesis + cifra sorpresa + pregunta que abra hilo | Cron `runonce` 19:00 CST, con texto corto propio | 15 hilos, 0 seguidores. **Bug: `#ReoxLab` perdió la `#` en 4 de 4 posts** | **Poner `#ReoxLab` en segunda posición** y verificar el post publicado (prueba pendiente desde Miniconda). No repetir el caption: abrir conversación y enlazar la ficha del sitio. El hilo de respuesta aloja el dato omitido |
| **Facebook** | Reels 9:16 diarios | Programación en Biblioteca de contenido (límite ~29 días), 19:00 CST | **Desvío verificado:** los Reels recientes (`cilindro-reynolds`, `arbol-navidad`, `pong-ia`) se programaron en el **perfil personal**, no en la Página `facebook.com/reoxlab` (18 seguidores), por `PROFESSIONAL_CONSENT_REQUIRED` pendiente. Antecedente: `ciudad-matrix` y `hvac-auto` acabaron en el canal personal de YouTube `@theministryoftech` | **Destino editorial: la Página `facebook.com/reoxlab`** (es la que enlaza el sitio). El perfil personal solo para compartir, nunca como destino de programación. Registrar en cada publicación: perfil o página efectivo, enlace y estado. Aprovechar que FB admite textos largos (tablas y matices que en IG/YT no caben) |
| **TikTok @reoxlab** | Mismos vídeos 9:16, texto breve, apertura visual inmediata | TikTok Studio web, tandas manuales, **ventana ~10 días**, 19:00 CST | Creada 4 dic. 12 vídeos programados 5–16 dic con portadas propias. 0 seguidores, 0 me gusta, 1 vídeo visible. **Sin biografía. Avatar con onda v6** (distinto al v2 del resto) | Completar bio (lema + temas + `reoxlab.com`), **unificar avatar a v2 circuito dorado**, enlazar el sitio cuando la cuenta lo permita. Revisar el último día cubierto antes de que se agote cada tanda. Comparar aperturas por tiempo visto y finalización |
| **Web reoxlab.com** | Artículos, fichas por proyecto, herramientas | WordPress + Kadence; `/herramientas/` estáticas | 4 artículos listados; 11 herramientas. **404 y notas internas en vivo** (ver §1.3). El pie enlaza a GitHub, YT, IG, Threads y FB, **pero no a TikTok**. `/divulgacion/` no muestra los vídeos | **P0:** quitar «FOTO PENDIENTE» y los «(pendiente: confirmar URL)» de `/quien-soy/`; publicar la Política de privacidad (borrador WP 3); arreglar o redirigir los 404. **P1:** `/divulgacion/` con fichas por proyecto (vídeo + números + condiciones de la corrida + enlace al repo), enlazar las 11 herramientas en el menú, unificar cabecera/pie de `/herramientas/`, añadir TikTok al pie. Cada ficha enlaza al vídeo y cada vídeo enlaza a su ficha/herramienta hermana |

### Medición (lo que Codex subraya y agy no contradice)

- Con audiencia ~0, **no interpretar la cadencia diaria como señal de crecimiento**. Medir cohortes a edades iguales (24 h y 7 días desde la salida efectiva): vistas, retención, visita al perfil, seguimiento, guardados.
- **Registro por vídeo y red** (tabla maestra, §6): versión, zona horaria, fecha objetivo, estado, último comprobante, ID o enlace, fecha de próxima revisión. Para TikTok: último día cubierto. Para Facebook: perfil o página efectivo. Para enero: distinguir el cron que tramita la carga de la confirmación posterior en Studio/Biblioteca.

---

## 5. Textos de publicación

Cada vídeo lleva **un archivo `*-texto-publicacion.md` con las 4 versiones separadas** (hoy conviven archivos con las 4 versiones y archivos con un solo bloque sin separar, y `pong-ia` no tiene ni hashtags ni título de YouTube marcado):

- **Título YouTube** (≤100 car., funciona solo, con gancho y cifra si cabe).
- **Caption IG/FB** (pregunta inicial, resultado, herramienta, créditos).
- **Texto corto Threads** (≤500 car.: tesis + cifra + pregunta).
- **TikTok** (2 líneas visibles, texto breve).

### Limpieza obligatoria antes de pegar en redes

- [ ] Sin sintaxis Markdown: ni `[texto](url)` ni `**negritas**` (hoy aparecen literales en varios textos).
- [ ] Sin LaTeX crudo: ni `$r^*\Delta\theta$` ni `$3\pi/8$` (`volumen-cilindricas` lo tiene).
- [ ] Sin tablas Markdown en Facebook (`triangulo-arrastre`).
- [ ] **Coma decimal** en todas las cifras (hoy conviven `35,4 °C` y `35.4 °C`; el Short ya publicado `k6MrUnSi3Os` lleva punto: si se edita su descripción, corregirlo).
- [ ] Hashtags unificados: **`#ReoxLab`** (CamelCase, siempre) + tema en minúsculas **sin tildes** (`#fisica #simulacion #aerodinamica`). Hoy se mezclan `#ReoxLab`/`#reoxlab` y `#Física`/`#Fisica` en el mismo archivo.
- [ ] Créditos completos: herramienta, música (con versión de licencia), referencia original (autor y reel).
- [ ] Título de YouTube y hashtags presentes en **todos** los archivos (revisar `pong-ia`, `cortina-aire-co2`, `estela-gaviota`, `bernoulli-tres-formas`, que hoy no los tienen).

---

## 6. Calendario

- **Regla:** 1 vídeo al día, 19:00 CST, primer hueco libre. Sin preguntarle fechas a Francisco.
- **Tabla maestra única:** un solo registro de fechas por vídeo y red reemplaza a `COLA.md` como fuente de fechas (`COLA.md` queda como registro de producción, no de calendario: el 6 dic conservaba el árbol el 24 dic a las 19:00 cuando ya se había movido al 23 a las 09:00, y Pong como pendiente cuando ya estaba programado el 25). **Nadie programa sin consultar la tabla maestra y dejar su comprobante en ella.** Así se evitó el choque del 24 dic (`fractura` vs `arbol-navidad`) y se evita el del 14 ene.
- **Series con numeración visible** (n/N) en título y portada, y enlace al siguiente episodio. Series activas: Gravedad-planetas (8), Turbulencia RANS/LES/DNS (3), Seis flujos (6: cilindro AeroJAX, cilindro OpenFOAM, Bénard, Kelvin-Helmholtz, Venturi, anillo de humo y Burgers pendientes), filotaxis (rosa + girasol). En carpeta: OpenFOAM (92 casos, 9 temporadas), JAX-FEM (35 casos, 5 temporadas), neuroevolución.
- **Estado al 6 dic (para conciliar, no para reprogramar desde aquí):** hueco vacío **21 dic** (cubrir con el backlog); **19 dic** `perfiles-aerodinamicos` sin confirmar ni crons (y sin audio); **23 dic** doble publicación (09:00 árbol + 19:00 cortina CO2); **2 vs 8 ene** mismo título de cilindro (renombrar el del 8); **14 ene en disputa** (`agujero-negro` vs `flor-vida-completa`); **15 ene** también en disputa tras la propuesta de `tornado-neon` (ver §8); **20 dic** `jax-fem` solo en IG/Threads y con un avance superado (20/41 cuando la corrida terminó 41/41, compliance 12,05): decidir si se reemplaza por el cierre o se completa en las 4 redes. TikTok cubierto hasta el 16 dic.
- **Backlog sin fecha (7 vídeos terminados, usar para huecos):** `aerodinamica-autos`, `eclipse-1919`, `transformada-laplace`, `tunel-cuantico`, `ventilador-dentro-fuera` v0.2.0, `ventilador-ventana`, `volumen-cilindricas`. **No** `coche-caliente`: fue rechazado y borrado por Francisco el 4 dic.

---

## 7. Qué agregar / qué quitar / qué mejorar (priorizado)

### P0 — Inmediato (antes del 9 dic 2026)
1. Verificación de identidad y teléfono en YouTube + subir los 5 episodios de Gravedad pendientes (9, 10, 11, 13 y 16 dic).
2. Resolver el desvío de Facebook (Página vs perfil personal) y migrar la programación a `facebook.com/reoxlab`.
3. Limpiar `/quien-soy/` (quitar «FOTO PENDIENTE» y los pendientes de URL), publicar la Política de privacidad y arreglar los 404.
4. Verificar en Studio dónde quedó `ventilador-techo` (4 dic) en YouTube @reoxlab y publicarlo si falta.

### P1 — Semana del 7 al 14 dic 2026
5. Cerrar 19 dic (`perfiles-aerodinamicos`: numeración, música CC0, textos, crons), 20 dic (`jax-fem`: cierre 41/41 o completar 4 redes) y 21 dic (asignar un vídeo del backlog).
6. Bug de `#` en Threads (`#ReoxLab` en segunda posición, verificar el post) y limpieza de textos (Markdown, LaTeX, tablas, decimales, hashtags, títulos).
7. Bio y avatar v2 en TikTok; categoría de YouTube a Ciencia y tecnología; banner con nombre, lema y horario.

### P2 — Antes de enero de 2027
8. Plantilla audiovisual estándar (§2) aplicada a todos los renders nuevos y a los parches.
9. Rehacer `venturi` v0.2.0 (1080×1920, paleta oficial, Montserrat, v6, doble panel, audio) antes del 12 ene.
10. Parchear `agujero-negro` antes de agendarlo (código ≤45 car./línea, gancho visual de 3 s, cabecera de marca, audio) y `kelvin-helmholtz` (`billows` → `remolinos`, contraste de vorticidad).
11. Librería propia de 3–4 pistas CC0 1.0; atribución CC BY completa y por archivo en los vídeos ya cerrados con «Heroic Age».
12. Resolver enero: renombrar el cilindro del 8 ene; asignar 14 y 15 ene en la tabla maestra única.

### P3 — Crecimiento (enero 2027 en adelante)
13. Web ↔ redes: `/divulgacion/` con fichas, menú con las 11 herramientas, primer comentario fijado o pie con enlace a la herramienta hermana.
14. Listas de YouTube por serie y tráiler del canal cuando las listas existan (Codex: el tráiler puede esperar a tener listas a las que conduzca).
15. Vídeo largo horizontal 8–12 min semanal/quincenal (empezando por «Elige tu distro»): **a decidir por Francisco** (§8). Es la vía para construir comunidad y optar a programas como Google for Creators (meta 10.000 seguidores, propuesta de agy).

---

## 8. Qué NO hacer

- No publicar en cuentas personales: ni YouTube `@theministryoftech` ni Facebook perfil personal ni canal frapega. Todo a @reoxlab / `facebook.com/reoxlab`.
- No programar sin consultar la tabla maestra ni sin dejar comprobante (ID/enlace) por red.
- No vídeos mudos, no 720p, no paleta ajena, no portadas estáticas de 3–4 s, no código recortado a la derecha.
- No música con licencia comercial ni CC sin atribución completa y versión verificada por archivo.
- No Markdown, LaTeX ni tablas en los textos de redes. No punto decimal. No anglicismos en pantalla.
- No dos vídeos con el mismo título en la misma semana. No cifras sin su contexto (instantáneo/media, medido/declarado, ejemplo etiquetado).
- No publicar un vídeo que no pasó su calibración. No inflar cifras ni tolerancias.
- No pedirle fechas a Francisco. No reintentar Opus/Argon fuera de sus reglas (Opus reservado a reoxlab.com y Linuxtlan; Argon prohibido salvo El Autódromo).

---

## 9. Pendientes de Francisco (decisiones y acciones que solo él puede tomar)

1. **Verificación de identidad y teléfono en YouTube** (selfie/documento + teléfono). Sin esto no hay miniaturas ni se desbloquea el límite diario.
2. **Facebook:** dar a su perfil acceso de control total en la Página «Reox Lab» y confirmar la Página como destino de programación.
3. **Sitio:** foto real para `/quien-soy/` + URLs de ORCID, Google Scholar y LinkedIn; aprobar la Política de privacidad (borrador WP 3).
4. **14 ene:** `agujero-negro` v1.1.0 o `flor-vida-completa`. **15 ene:** `flor-vida-completa` o `tornado-neon` (el tornado se relanzó el 6 dic a las 13:27, ítem 22 de COLA.md, tras el aviso de control de riesgo de las 13:01).
5. **Venturi v0.2.0:** rehacer con identidad de marca o publicar como está.
6. **Vídeo largo horizontal semanal (8–12 min):** sí o no, y con qué serie se empieza.
7. **19 dic (`perfiles-aerodinamicos`) y 21 dic (hueco):** confirmar la pieza del 19 y elegir la del 21 entre el backlog.

---

## 10. Nota metodológica

Los dos pases leyeron las mismas fuentes (MEMORY.md, skill de publicación, textos de publicación, SPECs de 5–6 vídeos, perfiles públicos) y coincidieron en lo esencial: verificación de YouTube, desvío de Facebook, «Heroic Age», gancho y legibilidad, y conciliación del calendario. agy aportó la auditoría técnica fina (ffprobe, fotogramas, 42 textos, 404s y notas internas del sitio, zonas seguras medidas); Codex aportó la cautela métrica (audiencia ~0, muestra insuficiente), la detección de `COLA.md` desactualizado, la discrepancia de crédito del cilindro OpenFOAM (el render local acredita AeroJAX mientras el pie dice OpenFOAM 14: cotejar el máster de HAL antes de citarlo) y la discrepancia de tests de Bernoulli (README 14/18 vs MEMORY 18/18: asociar cada afirmación de tests al informe de validación del corte entregado). Ambas se incorporan arriba. Ningún pase tocó repos, publicó ni programó nada.
