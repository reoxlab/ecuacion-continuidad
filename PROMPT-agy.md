# Encargo agy — ecuacion-continuidad v1.0.0

Lee SPEC.md completo en este directorio y GUIA.md (guía de marca
Reox Lab, sobre todo el esqueleto maestro de vídeo). Construye el
proyecto entero en este repo, rama dev. Referencia visual de
estructura y acabado: /home/rixuko/formula-euler y
/home/rixuko/bola-hierro-hielo (solo lectura, no los modifiques).

Entrega obligatoria:
- Simulación Python/NumPy 1D según SPEC: agua incompresible en tubo
  que se estrecha (diámetro entrada 0,20 m, garganta 0,10 m,
  cociente de áreas 4) con tapón marcador advectado que se estira
  conservando volumen medido; gas compresible con continuidad 1D
  en volúmenes finitos upwind, pulsos de densidad a la entrada y
  balance de masa de la caja medido. Todas las cifras se miden en
  el repo y quedan en un JSON de mediciones; prohibido copiar o
  forzar cifras. Si algo no sale, se reporta tal cual.
- Tests en verde: conservación de masa con error relativo pequeño
  y umbral declarado, cociente de velocidades igual al cociente de
  áreas, producto rho por A por v constante en estacionario
  compresible, propiedades del vídeo.
- Vídeo video/ecuacion-continuidad-9x16-v100.mp4: 45,0 s,
  1080x1920, 30 fps, audio real con música propia CC0 1.0
  sintetizada, render PIL mas numpy mas ffmpeg. Esqueleto maestro:
  0-3 s gancho con el tapón estirándose y pregunta breve, sin
  código; 3-10 s tubo recto velocidad constante; 10-20 s
  estrechamiento y subida de velocidad; 20-24 s fragmento fijo de
  1 a 6 líneas clave de código real sobre la simulación; 24-36 s
  contraste agua contra gas misma tobera y escala; 36-42 s
  veredicto con cifras medidas; 42-45 s tarjeta final vino única.
  Logo v2 de assets/logo-v2.png en cabecera desde el fotograma 0,
  pastilla «Simulado con Python», español, unidades SI, coma
  decimal, una cifra por plano, simulación llenando el cuadro
  9:16 con la geometría del tubo grande, sin leyenda de crédito,
  tarjeta de suscripción solo al final.
- Portada video/ecuacion-continuidad-portada.png en t igual a 30 s.
- README.md en español con física, método, cifras medidas y
  herramienta citada; INFORME.md con HEAD, tests, md5 del vídeo,
  cifras medidas y bloqueos si los hay.
- Toda función comentada en español: qué hace, parámetros, qué
  devuelve y lo no obvio.
- Commit en dev y push a origin/dev (Gitea ya creado). Nunca main.
- No publiques nada, no crees crons, no toques otros repos.

Al terminar imprime un resumen con: cifras medidas clave, tests,
md5 del vídeo, HEAD y estado del push.
