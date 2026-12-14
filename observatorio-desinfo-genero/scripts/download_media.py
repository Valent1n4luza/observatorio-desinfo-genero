"""Descarga los videos de TikTok al PC con yt-dlp (gratis) para preservarlos y transcribirlos.

Guarda 02_media/<id>.<ext> y 02_media/manifiesto_media.json con SHA-256, para cadena de custodia.
Los que fallen quedan registrados con su motivo.
"""
from common import ahora, bitacora, escribir_json, items_crudos, leer_json, parser, proyecto_path, sha256

p = parser("Descarga media con yt-dlp")
p.add_argument("--solo-audio", action="store_true", help="Baja solo audio (más liviano; pierde el video como evidencia)")
p.add_argument("--limite", type=int, default=0, help="Descargar solo N (para probar)")
p.add_argument("--solo-rango", action="store_true", help="Solo videos dentro de fecha_desde/fecha_hasta de parametros.json")
a = p.parse_args()
proy = proyecto_path(a.proyecto)

import yt_dlp

items, _ = items_crudos(proy)
media = proy / "02_media"
man_path = media / "manifiesto_media.json"
man = leer_json(man_path) if man_path.exists() else {}

pendientes = [i for i in items.values() if str(i["id"]) not in man or man[str(i["id"])].get("estado") != "ok"]
if a.solo_rango:
    from common import parametros
    prm = parametros(proy)
    d, h = prm.get("fecha_desde") or "", prm.get("fecha_hasta") or ""
    pendientes = [i for i in pendientes if (not d or (i.get("createTimeISO") or "")[:10] >= d)
                  and (not h or (i.get("createTimeISO") or "")[:10] <= h)]
if a.limite:
    pendientes = pendientes[: a.limite]
print(f"{len(items)} videos en crudo, {len(pendientes)} por descargar.")

opts = {
    "outtmpl": str(media / "%(id)s.%(ext)s"),
    "quiet": True, "no_warnings": True, "noprogress": True,
    "format": "bestaudio/best" if a.solo_audio else "best[ext=mp4]/best",
    "retries": 3,
}
ok = fallos = 0
with yt_dlp.YoutubeDL(opts) as ydl:
    for it in pendientes:
        vid = str(it["id"])
        url = it.get("webVideoUrl") or it.get("submittedVideoUrl")
        if it.get("isSlideshow"):
            man[vid] = {"estado": "omitido", "motivo": "slideshow (imágenes, sin audio de voz)", "fecha": ahora()}
            continue
        try:
            info = ydl.extract_info(url, download=True)
            archivo = media / f"{info['id']}.{info['ext']}"
            if not archivo.exists():
                archivo = next(media.glob(f"{vid}.*"))
            man[vid] = {"estado": "ok", "archivo": archivo.name, "sha256": sha256(archivo), "url": url, "fecha": ahora()}
            ok += 1
        except Exception as e:
            man[vid] = {"estado": "fallo", "motivo": str(e)[:300], "url": url, "fecha": ahora()}
            fallos += 1
        escribir_json(man_path, man)

escribir_json(man_path, man)
bitacora(proy, "4-media", "descarga_media", descargados=ok, fallos=fallos, solo_audio=a.solo_audio,
         total_ok=sum(1 for m in man.values() if m["estado"] == "ok"))
print(f"Descargados ahora: {ok}  |  Fallos: {fallos}  |  Total OK: {sum(1 for m in man.values() if m['estado']=='ok')}")
if fallos:
    print("Ver motivos en 02_media/manifiesto_media.json")
