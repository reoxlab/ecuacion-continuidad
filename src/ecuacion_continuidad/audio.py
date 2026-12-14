"""Síntesis propia CC0 1.0 de música ambiente armónica para el vídeo 9:16.

Genera una pista estéreo de 45,0 s exactos (44 100 Hz, 16 bits PCM) mediante
síntesis aditiva de colchón armónico y pulso rítmico suave en Do menor / Mi♭
mayor, alineada con las siete fases del esqueleto maestro (0, 3, 10, 20, 24,
36 y 42 s), sin voces ni material de terceros.
"""

from __future__ import annotations

from pathlib import Path
import wave
import numpy as np


def _midi_a_hz(nota_midi: float) -> float:
    """Convierte un índice MIDI a frecuencia en hercios (La4 = 440 Hz).

    Qué hace:
        Aplica la escala temperada estándar `440 * 2^((m - 69)/12)`.

    Parámetros:
        nota_midi: Número de nota MIDI; admite valores decimales para
            introducir microdesafinaciones estéreo.

    Devuelve:
        Frecuencia fundamental en hercios.

    Lo no obvio:
        Permitir `float` facilita crear amplitud estéreo cálida sin efectos
        externos ni reverberación pesada.
    """
    return 440.0 * (2.0 ** ((nota_midi - 69.0) / 12.0))


def _colchon_fluido(
    t_local: np.ndarray,
    acorde_midi: tuple[int, ...],
    duracion_s: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Sintetiza un colchón armónico continuo para un bloque del guion.

    Qué hace:
        Combina armónicos senoidales suaves con ligera modulación lenta de
        amplitud y separación estéreo simétrica para simular flujo continuo.

    Parámetros:
        t_local: Arreglo temporal relativo al inicio del bloque en segundos.
        acorde_midi: Tupla de notas MIDI del acorde del segmento.
        duracion_s: Duración del segmento en segundos.

    Devuelve:
        Tupla `(izq, der)` con las muestras del colchón en ambos canales.

    Lo no obvio:
        Las ventanas de coseno alzado al inicio y al final evitan chasquidos en
        las fronteras de cambio de acorde.
    """
    izq = np.zeros_like(t_local, dtype=np.float64)
    der = np.zeros_like(t_local, dtype=np.float64)

    ataque = min(0.75, duracion_s * 0.25)
    salida = min(0.95, duracion_s * 0.30)
    env = np.ones_like(t_local, dtype=np.float64)

    m_in = t_local < ataque
    env[m_in] = 0.5 * (1.0 - np.cos(np.pi * t_local[m_in] / ataque))
    m_out = t_local > (duracion_s - salida)
    env[m_out] = 0.5 * (1.0 - np.cos(np.pi * (duracion_s - t_local[m_out]) / salida))

    respiro = 0.92 + 0.08 * np.sin(2.0 * np.pi * 0.35 * t_local)

    for idx, midi in enumerate(acorde_midi):
        desv = 0.022 if (idx % 2 == 0) else -0.022
        f_l = _midi_a_hz(midi - desv)
        f_r = _midi_a_hz(midi + desv)
        o_l = (
            1.0 * np.sin(2.0 * np.pi * f_l * t_local)
            + 0.16 * np.sin(2.0 * np.pi * (2.0 * f_l) * t_local)
            + 0.04 * np.sin(2.0 * np.pi * (3.0 * f_l) * t_local)
        )
        o_r = (
            1.0 * np.sin(2.0 * np.pi * f_r * t_local)
            + 0.16 * np.sin(2.0 * np.pi * (2.0 * f_r) * t_local)
            + 0.04 * np.sin(2.0 * np.pi * (3.0 * f_r) * t_local)
        )
        peso = 1.0 / (1.0 + 0.16 * idx)
        izq += peso * o_l
        der += peso * o_r

    escala = 1.0 / max(1, len(acorde_midi))
    return izq * env * respiro * escala, der * env * respiro * escala


def _nota_pulso_suave(
    t_rel: np.ndarray,
    freq_hz: float,
    pan: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Genera una nota pulsada breve con envolvente exponencial limpia.

    Qué hace:
        Produce una nota cálida tipo marimba/campana suave que acompaña el
        movimiento del fluido y los pulsos del gas en el contraste.

    Parámetros:
        t_rel: Tiempo transcurrido desde el disparo de la nota en segundos.
        freq_hz: Frecuencia fundamental de la nota en Hz.
        pan: Posición estéreo en `[-1, 1]`.

    Devuelve:
        Tupla `(izq, der)` de la nota panoramizada.

    Lo no obvio:
        Un ataque de 10 ms suprime transitorios bruscos en el espectrograma.
    """
    env = (1.0 - np.exp(-t_rel / 0.010)) * np.exp(-t_rel / 0.45)
    onda = (
        np.sin(2.0 * np.pi * freq_hz * t_rel)
        + 0.20 * np.sin(2.0 * np.pi * (2.0 * freq_hz) * t_rel) * np.exp(-t_rel / 0.18)
    ) * env
    g_l = np.sqrt(0.5 * (1.0 - pan))
    g_r = np.sqrt(0.5 * (1.0 + pan))
    return onda * g_l, onda * g_r


def sintetizar_pista_cc0(
    duracion_s: float = 45.0,
    sr: int = 44100,
) -> np.ndarray:
    """Sintetiza la pista musical estéreo CC0 1.0 completa de 45,0 s.

    Qué hace:
        Construye la progresión armónica sincronizada con el esqueleto maestro
        (gancho, referencia, estrechamiento, núcleo, contraste, veredicto y
        tarjeta final), aplica envolvente maestra y normaliza el pico a `0,58`.

    Parámetros:
        duracion_s: Duración exacta de la pista en segundos (45,0 s).
        sr: Frecuencia de muestreo en Hz (44 100 Hz).

    Devuelve:
        Arreglo `np.ndarray` de forma `(n_muestras, 2)` en rango `[-1, 1]`.

    Lo no obvio:
        El ritmo de pulso pasa suavemente de `0,60 s` a `0,45 s` en el tramo de
        contraste (24–36 s) para acompañar la dinámica de pulsos del gas.
    """
    n_muestras = int(round(duracion_s * sr))
    izq = np.zeros(n_muestras, dtype=np.float64)
    der = np.zeros(n_muestras, dtype=np.float64)

    segmentos = [
        (0.0, 3.0, (48, 55, 58, 63)),     # Cm7 (gancho)
        (3.0, 10.0, (51, 58, 62, 67)),    # Ebmaj7 (referencia)
        (10.0, 15.0, (44, 51, 55, 60)),   # Abmaj7 (estrechamiento inicio)
        (15.0, 20.0, (46, 53, 58, 62)),   # Bbadd9 (aceleración en garganta)
        (20.0, 24.0, (48, 55, 60, 63)),   # Cmadd9 (núcleo técnico)
        (24.0, 30.0, (41, 48, 55, 60)),   # Fm9 (contraste agua vs gas 1)
        (30.0, 36.0, (46, 53, 58, 63)),   # Bb6/9 (contraste agua vs gas 2)
        (36.0, 42.0, (43, 50, 55, 59)),   # Gsus4 -> G (veredicto)
        (42.0, 45.0, (48, 55, 58, 63)),   # Cm7 (tarjeta final)
    ]

    for t0, t1, acorde in segmentos:
        i0 = int(round(t0 * sr))
        i1 = min(n_muestras, int(round(t1 * sr)))
        if i1 <= i0:
            continue
        t_local = np.arange(i1 - i0, dtype=np.float64) / sr
        c_l, c_r = _colchon_fluido(t_local, acorde, t1 - t0)
        izq[i0:i1] += 0.65 * c_l
        der[i0:i1] += 0.65 * c_r

        if t0 < 42.0:
            paso = 0.45 if (24.0 <= t0 < 36.0) else 0.60
            k = 0
            while t0 + k * paso < min(t1, 41.6):
                t_nota = t0 + k * paso
                j0 = int(round(t_nota * sr))
                dur_nota = min(1.2, duracion_s - t_nota)
                j1 = min(n_muestras, j0 + int(round(dur_nota * sr)))
                if j1 > j0:
                    nota = acorde[k % len(acorde)] + 12
                    pan = -0.30 if (k % 2 == 0) else 0.30
                    t_rel = np.arange(j1 - j0, dtype=np.float64) / sr
                    n_l, n_r = _nota_pulso_suave(t_rel, _midi_a_hz(nota), pan)
                    peso_pulso = 0.22 if (10.0 <= t0 < 36.0) else 0.18
                    izq[j0:j1] += peso_pulso * n_l
                    der[j0:j1] += peso_pulso * n_r
                k += 1

    t_total = np.arange(n_muestras, dtype=np.float64) / sr
    env_maestra = np.ones(n_muestras, dtype=np.float64)
    m_in = t_total < 0.7
    env_maestra[m_in] = np.sin(0.5 * np.pi * t_total[m_in] / 0.7) ** 2
    m_out = t_total > (duracion_s - 2.4)
    env_maestra[m_out] = (
        np.cos(0.5 * np.pi * (t_total[m_out] - (duracion_s - 2.4)) / 2.4) ** 2
    )

    izq *= env_maestra
    der *= env_maestra

    pico = max(float(np.max(np.abs(izq))), float(np.max(np.abs(der))), 1e-9)
    escala = 0.58 / pico
    estereo = np.stack([izq * escala, der * escala], axis=1)
    return np.clip(estereo, -1.0, 1.0)


def guardar_wav_cc0(
    ruta_salida: Path,
    duracion_s: float = 45.0,
    sr: int = 44100,
) -> Path:
    """Sintetiza la banda sonora CC0 1.0 y la guarda en un archivo WAV PCM.

    Qué hace:
        Ejecuta `sintetizar_pista_cc0`, convierte a enteros de 16 bits con signo
        y escribe el WAV estéreo en `ruta_salida`.

    Parámetros:
        ruta_salida: Ruta destino del archivo `.wav`.
        duracion_s: Duración exacta en segundos.
        sr: Frecuencia de muestreo en Hz.

    Devuelve:
        `Path` al archivo `.wav` escrito.

    Lo no obvio:
        Crea automáticamente los directorios padre si no existen.
    """
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    audio = sintetizar_pista_cc0(duracion_s=duracion_s, sr=sr)
    pcm = (audio * 32767.0).astype(np.int16)
    with wave.open(str(ruta_salida), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return ruta_salida
