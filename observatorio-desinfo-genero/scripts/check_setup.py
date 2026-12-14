"""Revisa que el equipo tenga lo necesario: Python, librerías, ffmpeg, GPU y token de Apify."""
import importlib
import shutil

from common import BASE_DEFAULT, parser, token_apify

parser("Revisa dependencias del observatorio", proyecto=False).parse_args()

ok = True
print(f"Carpeta de proyectos: {BASE_DEFAULT}  ({'existe' if BASE_DEFAULT.exists() else 'NO existe, se crea con init_project.py'})")

for mod, pip in [("openpyxl", "openpyxl"), ("yt_dlp", "yt-dlp"), ("faster_whisper", "faster-whisper")]:
    try:
        importlib.import_module(mod)
        print(f"[ok] {mod}")
    except ImportError:
        ok = False
        print(f"[FALTA] {mod}  ->  pip install {pip}")

print(f"[{'ok' if shutil.which('ffmpeg') else 'FALTA'}] ffmpeg")
try:
    import ctranslate2
    n = ctranslate2.get_cuda_device_count()
    if n:
        try:
            import nvidia.cublas  # noqa: F401
        except ImportError:
            print("[FALTA] librerías CUDA para Whisper en GPU -> pip install nvidia-cublas-cu12 nvidia-cudnn-cu12")
    print(f"[ok] GPU CUDA: {n}" if n else "[aviso] Sin GPU CUDA: Whisper funcionará en CPU (más lento; usa --modelo base o small)")
except Exception:
    pass

if token_apify():
    print("[ok] APIFY_TOKEN encontrado (no se muestra)")
else:
    ok = False
    print(f"[FALTA] APIFY_TOKEN. Crea {BASE_DEFAULT / '.env'} con la línea APIFY_TOKEN=tu_token  (ver references/apify.md)")

print("\nTodo listo." if ok else "\nHay pendientes (arriba). Las fases sin Apify pueden probarse igual.")
