# SPEC — Ecuación de continuidad v1.0.0

## Contexto

Vídeo nuevo Reox Lab. Reel fuente: Instagram
`https://www.instagram.com/reel/Dg7myvioods/` de **mathemetica**
(@mathemetica), publicado 14 dic 2026 05:53 CST, 16 s, leído
por conector 14 dic 2026 12:04. Tema: la ecuación de
continuidad, ∂ρ/∂t + ∇·(ρv) = 0. Arriba, agua en un tubo que
se estrecha: las líneas de flujo se juntan, un tapón rojo se
estira conservando su volumen y la velocidad sube en el
cociente de áreas. Abajo, gas en la misma tobera: pulsos y una
oleada de la bomba cambian la densidad, y la masa en la caja
cambia en lo que entra menos lo que sale. En estacionario,
ρ₁A₁v₁ = ρ₂A₂v₂.

No teníamos vídeo de continuidad (Venturi, 12 ene, y Bernoulli,
13 ene, la usan de paso, pero no es el tema).

**Agendado lun 5 abr 2027 19:00 CST en las 5 redes** (primer
hueco libre entre semana tras superficies-cuadricas, 2 abr;
aprobado por Francisco 14 dic 2026 12:05).

Repo: `/home/rixuko/ecuacion-continuidad` (rama `dev`, remoto
`origin` Gitea `fpena/ecuacion-continuidad`, espejo GitHub
`reoxlab/ecuacion-continuidad`). Todo en SAL-9000 (Magi si
Francisco está en casa al construir).

## La física

- Continuidad: ∂ρ/∂t + ∇·(ρv) = 0. La masa no aparece ni
  desaparece; lo que cambia dentro es lo que cruza la frontera.
- Incompresible (agua, ρ constante): ∇·v = 0, y en un tubo
  A₁v₁ = A₂v₂. Donde el tubo se estrecha, la velocidad sube
  exactamente en el cociente de áreas; un tapón de fluido se
  estira y se adelgaza conservando su volumen.
- Compresible (gas, ρ variable): en estacionario
  ρ₁A₁v₁ = ρ₂A₂v₂; en transitorio, la masa dentro de un volumen
  de control cambia en el flujo que entra menos el que sale.
- **Valores a fijar en el repo**: geometría del tubo (p. ej.
  diámetro de entrada 0,20 m y garganta 0,10 m, cociente de
  áreas 4), caudal y velocidades resultantes en m/s; en el caso
  gas, amplitud y periodo de los pulsos de densidad. Todas las
  cifras se miden en el repo; prohibido copiar cifras del reel
  (el reel no da números, solo la relación).

## Simulación: Python

- Modelo 1D en Python (NumPy). Perfil de área A(x) suave a lo
  largo del tubo; caso incompresible con v(x) = Q/A(x) y un
  tapón marcador cuyos frente y cola se advectan con v(x),
  para ver el estiramiento con volumen constante medido.
- Caso compresible: continuidad 1D ∂ρ/∂t + ∂(ρv)/∂x = 0 con
  esquema de volúmenes finitos (upwind), pulsos de densidad a
  la entrada; balance de masa de la caja medido en vivo (masa
  dentro contra flujo neto acumulado) como verificación en
  pantalla.
- Tests: conservación de masa (error relativo pequeño, umbral
  a fijar en el repo), cociente de velocidades igual al
  cociente de áreas en el caso incompresible, y
  ρ₁A₁v₁ = ρ₂A₂v₂ en el estacionario compresible.
- Render offline fotograma a fotograma (pygame o matplotlib, a
  fijar en el repo), ensamblado con ffmpeg a 30 fps. Toda
  función comentada en español.

## Esqueleto maestro

45,0 s, 1080×1920, 30 fps. Logo v2 circuito dorado en
cabecera desde el fotograma 0; pastilla «Simulado con Python»;
español y unidades SI; una cifra por plano; sin leyenda de
crédito (la fuente queda solo en este SPEC y el README);
tarjeta de suscripción solo al final. La simulación llena el
cuadro 9:16 y la geometría del tubo va un poco más grande en
pantalla. Audio obligatorio, música propia CC0 1.0.

Fases: 0–3 s gancho, el tapón estirándose al entrar al
estrechamiento con pregunta breve, cero código; 3–10 s
referencia, tubo recto y velocidad constante; 10–20 s cambio,
el tubo se estrecha y la velocidad sube; 20–24 s núcleo,
fragmento fijo de 1–6 líneas clave (la continuidad o
A₁v₁ = A₂v₂) sobre la simulación; 24–36 s contraste, agua
contra gas en la misma tobera y misma escala; 36–42 s
veredicto; 42–45 s tarjeta final.

## Entrega y publicación

- Entrega: `out/ecuacion-continuidad-9x16-v100.mp4` (45,0 s) y
  portada t=30 s.
- Publicación lun 5 abr 2027 19:00 CST en las 5 redes, con
  #cfd en los textos (vídeo de fluidos). Crons se crean tras
  verificar: IG/Threads 5 abr 19:00; FB/YT y X programar
  lun 8 mar 2027 19:00/19:15. TikTok en tanda posterior.
- Repos se crean cuando llegue su turno; cada repo necesita el
  sí expreso de Francisco DESPUÉS de su aviso de control de
  riesgo.
