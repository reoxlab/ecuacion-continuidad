# Ecuación de continuidad (`ecuacion-continuidad`) v1.0.0

Simulación numérica 1D en Python/NumPy y vídeo vertical 9:16 (`1080×1920`, `30 fps`, `45,0 s`) para **Reox Lab** sobre la ecuación de continuidad:

$$\frac{\partial \rho}{\partial t} + \nabla\cdot(\rho\mathbf{v}) = 0$$

- **Herramienta acreditada:** Simulado con Python (NumPy, Pillow y FFmpeg), banda sonora propia sintetizada CC0 1.0.
- **Referencia visual de estudio:** Reel de `@mathemetica` (`https://www.instagram.com/reel/Dg7myvioods/`). Todas las cifras del proyecto se calculan y miden directamente en este repositorio.

## Física y método numérico

Se modela una misma tobera convergente suave $C^1$ de longitud $L = 2{,}00\text{ m}$ con diámetro de entrada $D_1 = 0{,}20\text{ m}$ ($A_1 = 0{,}031416\text{ m}^2$) y garganta $D_2 = 0{,}10\text{ m}$ ($A_2 = 0{,}007854\text{ m}^2$), lo que da un cociente exacto de áreas $A_1 / A_2 = 4{,}00$:

1. **Agua incompresible ($\rho = 998{,}0\text{ kg/m}^3$ constante):**
   - Caudal fijo $Q = A_1 v_1 = 0{,}015708\text{ m}^3/\text{s}$ ($v_1 = 0{,}50\text{ m/s}$), de modo que $v(x) = Q / A(x)$ sube a $v_2 = 2{,}00\text{ m/s}$ en la garganta.
   - Un tapón marcador rojo de longitud inicial $0{,}16\text{ m}$ se advecta mediante Runge-Kutta de 4.º orden (RK4, $\Delta t = 0{,}001\text{ s}$) y su volumen se mide en cada instante integrando $A(x)$ por cuadratura de Gauss-Legendre.
2. **Gas compresible ($\rho(x, t)$ variable, $\rho_0 = 1{,}20\text{ kg/m}^3$):**
   - Esquema conservativo de volúmenes finitos 1D *upwind* ($N = 200$ celdas, $\Delta x = 0{,}01\text{ m}$, $\Delta t = 0{,}001\text{ s}$, $\text{CFL}_{\max} = 0{,}30$) para $\partial(\rho A)/\partial t + \partial(\rho A v)/\partial x = 0$.
   - Caso transitorio: pulsos periódicos de densidad ($\Delta\rho = 0{,}30\text{ kg/m}^3$, $T = 1{,}20\text{ s}$) más una oleada gaussiana de bomba ($\Delta\rho = 0{,}60\text{ kg/m}^3$ en $t = 2{,}40\text{ s}$) midiendo en vivo el balance de masa de la caja frente al flujo neto acumulado.
   - Caso estacionario: relajación desde densidad uniforme hasta comprobar la constancia de $\rho_1 A_1 v_1 = \rho_2 A_2 v_2$.

## Cifras medidas (`out/mediciones.json`)

| Magnitud medida | Valor medido | Umbral declarado |
|---|---:|---:|
| Cociente de áreas $A_1 / A_2$ | `4,00` | — |
| Velocidades agua $v_1 \to v_2$ | `0,50 → 2,00 m/s` | — |
| Cociente de velocidades $v_2 / v_1$ | `4,00` | error rel. `< 1 × 10⁻⁶` |
| Estiramiento medido del tapón rojo | `0,16 → 0,64 m` (`4,00×`) | — |
| Error rel. máx. volumen del tapón | `1,72 × 10⁻⁶` | `< 1 × 10⁻⁵` |
| Rango de densidad del gas $\rho(x,t)$ | `0,96 – 1,81 kg/m³` | `CFL_máx = 0,30 < 1` |
| Masa en la caja (inicial / pico / final) | `42,89 / 60,72 / 48,43 g` | — |
| Error rel. balance de masa en caja | `2,02 × 10⁻¹⁴` | `< 1 × 10⁻¹¹` |
| Estacionario compresible $\rho_1 A_1 v_1 = \rho_2 A_2 v_2$ | `0,022619 kg/s` (desvío `2,94 × 10⁻¹⁴`) | `< 1 × 10⁻⁶` |

## Estructura del repositorio

- [src/ecuacion_continuidad/continuidad.py](src/ecuacion_continuidad/continuidad.py): geometría de la tobera, simulación de agua (RK4 + cuadratura), simulación de gas (volúmenes finitos *upwind* + verificación estacionaria) y exportación de [out/mediciones.json](out/mediciones.json).
- [src/ecuacion_continuidad/audio.py](src/ecuacion_continuidad/audio.py): síntesis propia CC0 1.0 de pista estéreo de `45,0 s`.
- [src/ecuacion_continuidad/render.py](src/ecuacion_continuidad/render.py): renderizado fotograma a fotograma en Pillow + NumPy y codificación FFmpeg (H.264 + AAC) más portada en `t = 30,0 s`.
- [tests/test_continuidad.py](tests/test_continuidad.py) y [tests/test_video.py](tests/test_video.py): pruebas físicas, numéricas y de integridad audiovisual.
- [video/ecuacion-continuidad-9x16-v100.mp4](video/ecuacion-continuidad-9x16-v100.mp4) y [video/ecuacion-continuidad-portada.png](video/ecuacion-continuidad-portada.png): entregables finales.

## Ejecución y pruebas

```bash
PYTHONPATH=src .venv/bin/python -c "from ecuacion_continuidad import ejecutar_y_guardar_mediciones; ejecutar_y_guardar_mediciones()"
PYTHONPATH=src .venv/bin/python -m ecuacion_continuidad.render
.venv/bin/pytest -v
```
