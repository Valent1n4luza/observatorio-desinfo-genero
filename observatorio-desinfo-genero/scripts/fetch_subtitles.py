"""Usa los subtítulos automáticos de TikTok (ASR) que vienen en los datos de Apify como transcripción.

Alternativa gratuita cuando no se pueden descargar los videos (TikTok bloquea yt-dlp con 403). Los enlaces
caducan en horas, así que conviene correrlo apenas termina la recolección. Guarda 03_transcripciones/<id>.json
con modelo "tiktok-asr" (no Whisper) y el VTT original en 03_transcripciones/vtt/ para auditoría.
Los videos sin subtítulos quedan listados: se analizan solo con texto y hashtags.
"""
import re
import urllib.request

from common import ahora, bitacora, escribir_json, items_crudos, parametros, parser, proyecto_path

p = parser("Descarga subtítulos automáticos de TikTok")
p.add_argument("--solo-rango", action="store_true", help="Solo videos dentro de fecha_desde/fecha_hasta")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
prm = parametros(proy)
pref = [l.lower() for l in (prm.get("idiomas_esperados") or ["en", "es"])]
items, _ = items_crudos(proy)
d, h = prm.get("fecha_desde") or "", prm.get("fecha_hasta") or ""
salida = proy / "03_transcripciones"
(salida / "vtt").mkdir(parents=True, exist_ok=True)


def a_seg(t):
    hh, mm, ss = t.replace(",", ".").split(":") if t.count(":") == 2 else ("0", *t.split(":"))
    return round(int(hh) * 3600 + int(mm) * 60 + float(ss), 2)


ok = sin = fallo = ya = 0
faltantes = []
for vid, it in items.items():
    f = (it.get("createTimeISO") or "")[:10]
    if a.solo_rango and ((d and f < d) or (h and f > h)):
        continue
    if (salida / f"{vid}.json").exists():
        ya += 1
        continue
    links = (it.get("videoMeta") or {}).get("subtitleLinks") or []
    if not links:
        sin += 1
        faltantes.append(vid)
        continue
    links.sort(key=lambda l: next((i for i, x in enumerate(pref) if (l.get("language") or "").lower().startswith(x)), 99))
    l = links[0]
    try:
        req = urllib.request.Request(l["downloadLink"], headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.tiktok.com/"})
        vtt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    except Exception as e:
        fallo += 1
        faltantes.append(vid)
        continue
    (salida / "vtt" / f"{vid}.vtt").write_text(vtt, encoding="utf-8")
    segs = []
    for bloque in re.split(r"\n\s*\n", vtt):
        m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)\s*\n(.+)", bloque, re.S)
        if m:
            segs.append({"inicio": a_seg(m.group(1)), "fin": a_seg(m.group(2)), "texto": " ".join(m.group(3).split())})
    escribir_json(salida / f"{vid}.json", {
        "id": vid, "modelo": "tiktok-asr (subtítulos automáticos de TikTok)", "idioma": (l.get("language") or "")[:2],
        "fuente_subtitulo": l.get("sourceUnabbreviated") or l.get("source"), "texto": " ".join(s["texto"] for s in segs),
        "sin_voz": not segs, "segmentos": segs, "fecha": ahora()})
    ok += 1

bitacora(proy, "4-transcripcion", "subtitulos_tiktok", descargados=ok, sin_subtitulos=sin, fallos=fallo, ya_existian=ya,
         modelo="tiktok-asr")
print(f"Subtítulos: {ok} descargados · {sin} videos sin subtítulos · {fallo} fallos · {ya} ya transcritos")
