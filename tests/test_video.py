"""Pruebas de integridad audiovisual sobre el vídeo MP4 y la portada."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image
import pytest

from ecuacion_continuidad.render import (
    COLOR_VINO,
    RAIZ_PROYECTO,
    RUTA_PORTADA_DEFAULT,
    RUTA_VIDEO_DEFAULT,
)


def _ffprobe_info(ruta_video: Path) -> dict:
    """Inspecciona los flujos y el contenedor del MP4 mediante `ffprobe`.

    Qué hace:
        Ejecuta `ffprobe` en formato JSON para extraer pistas de vídeo y audio.

    Parámetros:
        ruta_video: Ruta al archivo `.mp4` renderizado.

    Devuelve:
        Diccionario JSON devuelto por `ffprobe`.

    Lo no obvio:
        Falla con `CalledProcessError` si el archivo no es un contenedor válido.
    """
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(ruta_video),
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return json.loads(proc.stdout)


def _extraer_fotograma(ruta_video: Path, tiempo_s: float, destino_png: Path) -> Image.Image:
    """Extrae un fotograma exacto del vídeo H.264 usando FFmpeg.

    Qué hace:
        Decodifica el cuadro en `tiempo_s` segundos y lo devuelve en modo RGB.

    Parámetros:
        ruta_video: Ruta al archivo `.mp4`.
        tiempo_s: Marca temporal en segundos.
        destino_png: Ruta temporal de salida PNG.

    Devuelve:
        Objeto `PIL.Image.Image` RGB de `1080×1920`.

    Lo no obvio:
        Decodifica desde el MP4 real para verificar el archivo final codificado.
    """
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{tiempo_s:.4f}",
        "-i",
        str(ruta_video),
        "-frames:v",
        "1",
        str(destino_png),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return Image.open(destino_png).convert("RGB")


def test_video_existe_y_metadatos_ffprobe() -> None:
    """Comprueba 1080×1920, 30 fps, H.264, 45,0 s y pista AAC estéreo.

    Qué hace:
        Valida contenedor, duración, resolución, tasa de fotogramas y pistas del
        archivo `video/ecuacion-continuidad-9x16-v100.mp4`.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Exige exactamente una pista de vídeo H.264 y una pista de audio AAC.
    """
    assert RUTA_VIDEO_DEFAULT.is_file(), f"Falta el vídeo en {RUTA_VIDEO_DEFAULT}"
    info = _ffprobe_info(RUTA_VIDEO_DEFAULT)

    duracion = float(info["format"]["duration"])
    assert duracion == pytest.approx(45.0, abs=0.08)

    streams_v = [s for s in info["streams"] if s["codec_type"] == "video"]
    streams_a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    assert len(streams_v) == 1
    assert len(streams_a) == 1

    sv = streams_v[0]
    assert sv["codec_name"] == "h264"
    assert int(sv["width"]) == 1080
    assert int(sv["height"]) == 1920
    num, den = (int(x) for x in sv["r_frame_rate"].split("/"))
    assert num / den == pytest.approx(30.0, abs=0.01)

    sa = streams_a[0]
    assert sa["codec_name"] == "aac"
    assert int(sa["channels"]) == 2


def test_audio_cc0_real_no_silencio(tmp_path: Path) -> None:
    """Verifica que la pista AAC del vídeo contiene música real y sin clipping.

    Qué hace:
        Extrae el audio a PCM de 16 bits con FFmpeg y comprueba que la amplitud
        RMS supere `0,01` y no sature a escala completa.

    Parámetros:
        tmp_path: Carpeta temporal provista por pytest.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Salta los 44 bytes de cabecera WAV para analizar exclusivamente muestras PCM.
    """
    wav_tmp = tmp_path / "audio_check.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(RUTA_VIDEO_DEFAULT),
            "-vn",
            "-acodec",
            "pcm_s16le",
            str(wav_tmp),
        ],
        check=True,
        capture_output=True,
    )
    datos = np.frombuffer(wav_tmp.read_bytes()[44:], dtype=np.int16).astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(datos * datos)))
    assert rms > 0.01
    assert float(np.max(np.abs(datos))) <= 0.99


def test_gancho_en_movimiento_y_tarjeta_solo_al_final(tmp_path: Path) -> None:
    """Verifica movimiento desde el cuadro 0 y tarjeta vino solo en 42–45 s.

    Qué hace:
        Extrae fotogramas del MP4 en `0,0 s`, `1/30 s`, `41,5 s` y `43,5 s` para
        comprobar el movimiento del tapón desde el primer cuadro y el color vino
        exclusivo del cierre.

    Parámetros:
        tmp_path: Carpeta temporal provista por pytest.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Mide el cambio en la banda `[500:1050]` donde vive la tobera en el gancho.
    """
    f0 = _extraer_fotograma(RUTA_VIDEO_DEFAULT, 0.0, tmp_path / "f0.png")
    f1 = _extraer_fotograma(RUTA_VIDEO_DEFAULT, 1.0 / 30.0, tmp_path / "f1.png")
    f_antes = _extraer_fotograma(RUTA_VIDEO_DEFAULT, 41.5, tmp_path / "f415.png")
    f_card = _extraer_fotograma(RUTA_VIDEO_DEFAULT, 43.5, tmp_path / "f435.png")

    a0 = np.asarray(f0, dtype=np.int16)
    a1 = np.asarray(f1, dtype=np.int16)
    diff_tubo = float(np.mean(np.abs(a1[500:1050] - a0[500:1050])))
    assert diff_tubo > 0.15

    borde_antes = np.mean(np.asarray(f_antes)[20:50, 20:50], axis=(0, 1))
    assert np.linalg.norm(borde_antes - np.array(COLOR_VINO)) > 60.0

    borde_card = np.mean(np.asarray(f_card)[20:50, 20:50], axis=(0, 1))
    assert np.linalg.norm(borde_card - np.array(COLOR_VINO)) < 15.0


def test_portada_t30_existe_y_coincide(tmp_path: Path) -> None:
    """Comprueba la portada `video/ecuacion-continuidad-portada.png` en `t = 30 s`.

    Qué hace:
        Verifica dimensiones `1080×1920` RGB de la portada y la compara con el
        fotograma decodificado en `t = 30,0 s` del vídeo MP4.

    Parámetros:
        tmp_path: Carpeta temporal provista por pytest.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Admíte una pequeña diferencia por compresión H.264 frente al PNG sin pérdida.
    """
    assert RUTA_PORTADA_DEFAULT.is_file(), f"Falta la portada en {RUTA_PORTADA_DEFAULT}"
    portada = Image.open(RUTA_PORTADA_DEFAULT).convert("RGB")
    assert portada.size == (1080, 1920)

    f30 = _extraer_fotograma(RUTA_VIDEO_DEFAULT, 30.0, tmp_path / "f30.png")
    diff = float(np.mean(np.abs(np.asarray(portada, dtype=np.int16) - np.asarray(f30, dtype=np.int16))))
    assert diff < 6.0


def test_sin_creditos_externos_en_fuentes() -> None:
    """Comprueba ausencia de leyendas de crédito ajenas en el código de vídeo y audio.

    Qué hace:
        Revisa los módulos de `src/ecuacion_continuidad/` buscando cadenas no
        permitidas en pantalla o en la banda sonora.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Evalúa en minúsculas para detectar cualquier variante tipográfica.
    """
    for nombre in ("continuidad.py", "audio.py", "render.py"):
        texto = (
            (RAIZ_PROYECTO / "src" / "ecuacion_continuidad" / nombre)
            .read_text(encoding="utf-8")
            .lower()
        )
        assert "inspirado en" not in texto
        assert "mathemetica" not in texto
        assert "heroic age" not in texto
