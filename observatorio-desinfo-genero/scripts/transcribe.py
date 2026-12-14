"""Transcribe con Whisper local (faster-whisper). Usa GPU si existe.

Una transcripción por video en 03_transcripciones/<id>.json, con modelo, idioma detectado y segmentos con
tiempos, para poder citar el minuto exacto. Ya transcritos se saltan (reanudable).
"""
import time

from common import ahora, bitacora, escribir_json, leer_json, parser, proyecto_path

p = parser("Transcribe audios con Whisper")
p.add_argument("--modelo", default=None,
               help="tiny|base|small|medium|large-v3. Por defecto: large-v3 con GPU, small sin GPU")
p.add_argument("--idioma", default=None, help="Forzar idioma (ej. en, pt, es). Por defecto lo detecta.")
p.add_argument("--limite", type=int, default=0, help="Transcribir solo N (para revisar calidad primero)")
a = p.parse_args()
proy = proyecto_path(a.proyecto)

man_path = proy / "02_media" / "manifiesto_media.json"
if not man_path.exists():
    raise SystemExit("No hay media descargada. Corre download_media.py primero.")
man = leer_json(man_path)
salida = proy / "03_transcripciones"
pend = [(vid, m) for vid, m in man.items() if m.get("estado") == "ok" and not (salida / f"{vid}.json").exists()]
if a.limite:
    pend = pend[: a.limite]
print(f"{len(pend)} por transcribir con Whisper '{a.modelo}'.")
if not pend:
    raise SystemExit(0)

import os
import site
from pathlib import Path

# En Windows, las DLL de CUDA instaladas con pip (nvidia-cublas-cu12, nvidia-cudnn-cu12) no están en PATH.
for sp in site.getsitepackages() + [site.getusersitepackages()]:
    for bin_dir in Path(sp).glob("nvidia/*/bin"):
        os.add_dll_directory(str(bin_dir))
        os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]

import ctranslate2
from faster_whisper import WhisperModel

import subprocess

import numpy as np


def audio_ffmpeg(ruta):
    """Decodifica con ffmpeg a 16 kHz mono float32 (evita incompatibilidades de PyAV)."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(ruta), "-f", "s16le", "-ac", "1",
                          "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


gpu = ctranslate2.get_cuda_device_count() > 0
a.modelo = a.modelo or ("large-v3" if gpu else "small")
modelo = WhisperModel(a.modelo, device="cuda" if gpu else "cpu", compute_type="float16" if gpu else "int8")
print(f"Dispositivo: {'GPU' if gpu else 'CPU'}")

from common import parametros

esperados = [i.lower() for i in parametros(proy).get("idiomas_esperados") or []]


def transcribir(audio):
    """Si el idioma detectado no está entre los esperados del escenario, se retranscribe forzando el esperado
    más probable y se marca idioma_dudoso para revisión."""
    segs, info = modelo.transcribe(audio, language=a.idioma, vad_filter=True, beam_size=5)
    dudoso = False
    if not a.idioma and esperados and info.language not in esperados:
        probs = dict(info.all_language_probs or [])
        forzado = max(esperados, key=lambda l: probs.get(l, 0))
        segs, info = modelo.transcribe(audio, language=forzado, vad_filter=True, beam_size=5)
        dudoso = True
    out = [{"inicio": round(s.start, 2), "fin": round(s.end, 2), "texto": s.text.strip()} for s in segs]
    info.dudoso = dudoso
    return out, info


hechos = fallos = 0
t0 = time.time()
for vid, m in pend:
    try:
        audio = audio_ffmpeg(proy / "02_media" / m["archivo"])
        try:
            segmentos, info = transcribir(audio)
        except RuntimeError as e:
            if not gpu:
                raise
            print(f"  GPU no disponible ({str(e)[:80]}); sigo en CPU. Para GPU: pip install nvidia-cublas-cu12 nvidia-cudnn-cu12")
            gpu = False
            modelo = WhisperModel(a.modelo, device="cpu", compute_type="int8")
            segmentos, info = transcribir(audio)
        escribir_json(salida / f"{vid}.json", {
            "id": vid, "modelo": f"faster-whisper/{a.modelo}", "dispositivo": "cuda" if gpu else "cpu",
            "idioma": info.language, "prob_idioma": round(info.language_probability, 3),
            "duracion_s": round(info.duration, 1), "texto": " ".join(s["texto"] for s in segmentos),
            "sin_voz": not segmentos, "idioma_dudoso": getattr(info, "dudoso", False), "segmentos": segmentos, "fecha": ahora(),
        })
        hechos += 1
        print(f"  [{hechos}/{len(pend)}] {vid}  {info.language}  {round(info.duration)}s")
    except Exception as e:
        fallos += 1
        escribir_json(salida / f"{vid}.error.json", {"id": vid, "error": str(e)[:300], "fecha": ahora()})
        print(f"  FALLO {vid}: {e}")

bitacora(proy, "4-transcripcion", "transcripcion", modelo=f"faster-whisper/{a.modelo}", transcritos=hechos,
         fallos=fallos, segundos=round(time.time() - t0), gpu=gpu, idioma_forzado=a.idioma)
print(f"Transcritos: {hechos}  |  Fallos: {fallos}  |  {round(time.time()-t0)} s")
