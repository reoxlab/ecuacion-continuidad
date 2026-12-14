# Informe de entrega — Ecuación de continuidad (`v1.0.0`)

## Estado del repositorio y entrega

- **Rama:** `dev` (`origin/dev` en `ssh://git@192.168.1.113:2222/fpena/ecuacion-continuidad.git`, nunca `main`)
- **HEAD del commit de implementación (simulación, audio, render, vídeo, portada, JSON y tests):** `67c4e57d974486915797db0429c8042e58805a43` (el commit siguiente en `dev` añade este `INFORME.md` para dejar `git status` limpio)
- **Bloqueos:** ninguno

## Resultado de los tests (`pytest`)

Ejecutado tras el último renderizado con `.venv/bin/pytest -v`: **13/13 tests en verde (`13 passed in 2,85 s`)**:

- `tests/test_continuidad.py`:
  - `test_geometria_tobera_y_cociente_areas` — PASSED
  - `test_agua_cociente_velocidades_igual_cociente_areas` — PASSED
  - `test_agua_conservacion_volumen_tapon_medido` — PASSED
  - `test_gas_conservacion_masa_caja_transitoria` — PASSED
  - `test_gas_estacionario_rho_a_v_constante` — PASSED
  - `test_mediciones_json_coherentes_con_simulacion` — PASSED
  - `test_fragmento_nucleo_tecnico_real_y_ancho` — PASSED
  - `test_formato_coma_decimal` — PASSED
- `tests/test_video.py`:
  - `test_video_existe_y_metadatos_ffprobe` — PASSED
  - `test_audio_cc0_real_no_silencio` — PASSED
  - `test_gancho_en_movimiento_y_tarjeta_solo_al_final` — PASSED
  - `test_portada_t30_existe_y_coincide` — PASSED
  - `test_sin_creditos_externos_en_fuentes` — PASSED

## Verificación del vídeo y portada

- **Vídeo:** `video/ecuacion-continuidad-9x16-v100.mp4`
  - **MD5:** `6e681d5c6b247a80f044f1ce0fb1a2e9`
  - **Tamaño:** `4607275` bytes (`4,4 MiB`)
  - **Metadatos `ffprobe`:** `h264`, `1080×1920`, `30/1` fps, `1350` fotogramas, duración exacta `45.000000` s; pista de audio `aac` estéreo a `44100` Hz (música propia sintetizada CC0 1.0 en `audio.py`, sin voz)
- **Portada (`t = 30,0 s`):** `video/ecuacion-continuidad-portada.png`
  - **MD5:** `93ad3a2d2b3b5d037be34dddffa17b49`
  - **Resolución:** `1080×1920` RGB, verificada contra el fotograma `t = 30,0 s` decodificado del MP4

## Cifras medidas clave (`out/mediciones.json`)

- **Tobera:** $L = 2{,}00\text{ m}$, $D_1 = 0{,}20\text{ m}$ ($A_1 = 0{,}031416\text{ m}^2$), $D_2 = 0{,}10\text{ m}$ ($A_2 = 0{,}007854\text{ m}^2$), cociente de áreas $A_1 / A_2 = 4{,}00$.
- **Agua incompresible ($\rho = 998{,}0\text{ kg/m}^3$):**
  - Caudal $Q = 0{,}015708\text{ m}^3/\text{s}$ ($15{,}71\text{ L/s}$, flujo másico $15{,}68\text{ kg/s}$).
  - Velocidades: $v_1 = 0{,}50\text{ m/s}$ en entrada, $v_2 = 2{,}00\text{ m/s}$ en garganta; cociente medido $v_2 / v_1 = 4{,}00$ (umbral $< 10^{-6}$).
  - Tapón marcador advectado (RK4, $\Delta t = 0{,}001\text{ s}$): longitud inicial $0{,}16\text{ m}$, longitud en garganta $0{,}64\text{ m}$ (factor de estiramiento $4{,}00\times$), volumen $0{,}005027\text{ m}^3$, error relativo máximo de volumen medido `1,7168 × 10⁻⁶` (umbral declarado `1 × 10⁻⁵`).
- **Gas compresible transitorio (volúmenes finitos 1D upwind, $N = 200$, $\Delta t = 0{,}001\text{ s}$, $\text{CFL}_{\max} = 0{,}30$):**
  - Velocidad de $0{,}60\text{ m/s}$ a $3{,}00\text{ m/s}$; densidad base $1{,}20\text{ kg/m}^3$, pulsos $\Delta\rho = 0{,}30\text{ kg/m}^3$ ($T = 1{,}20\text{ s}$) + oleada de bomba $\Delta\rho = 0{,}60\text{ kg/m}^3$ en $t = 2{,}40\text{ s}$.
  - Densidad medida en dominio: $\rho_{\min} = 0{,}96\text{ kg/m}^3$, $\rho_{\max} = 1{,}815\text{ kg/m}^3$.
  - Masa total en la caja: inicial `0,042888 kg` (`42,89 g`), pico `0,060717 kg` (`60,72 g`), final `0,048434 kg` (`48,43 g`).
  - Error relativo máximo de balance de masa (`M_dentro` vs flujo neto acumulado): `2,0237 × 10⁻¹⁴` (umbral declarado `1 × 10⁻¹¹`).
- **Gas estacionario ($\rho_1 A_1 v_1 = \rho_2 A_2 v_2$):**
  - $\rho_1 = 1{,}20\text{ kg/m}^3$, $\rho_2 = 0{,}96\text{ kg/m}^3$, flujo másico medido $0{,}022619\text{ kg/s}$ en entrada y garganta.
  - Error relativo medido en garganta y máximo en todo el dominio: `2,9450 × 10⁻¹⁴` (umbral declarado `1 × 10⁻⁶`).
