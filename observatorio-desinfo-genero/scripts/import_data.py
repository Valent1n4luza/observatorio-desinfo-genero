"""Importa datos recolectados SIN Apify (a mano, con otras herramientas o compartidos por otra organización).

Acepta un CSV (o JSON con la misma estructura) de publicaciones y, opcionalmente, uno de comentarios, con las
columnas de assets/plantillas/importar_publicaciones.csv e importar_comentarios.csv. Solo `id`, `url` y `texto` son
obligatorias; el resto se deja vacío si no se tiene.

Qué hace:
  - Copia los archivos originales tal cual a 01_crudo/importado/ con su SHA-256 en el manifiesto (cadena de custodia).
  - Los convierte al formato interno, para que prepare_records, la transcripción, los subagentes,
    consolidate, coordination y forense funcionen igual que con datos de Apify.
  - Si una fila trae `archivo_video` (ruta a un video o audio local), lo copia a 02_media/ para transcribirlo con Whisper.

Uso:
  python import_data.py --proyecto <p> --publicaciones datos.csv [--comentarios comentarios.csv] [--fuente "descripción"]
"""
import csv
import datetime as dt
import json
import shutil
from pathlib import Path

from common import ahora, bitacora, escribir_json, leer_json, parser, proyecto_path, sha256

p = parser("Importa datos recolectados sin Apify")
p.add_argument("--publicaciones", required=True)
p.add_argument("--comentarios", default="")
p.add_argument("--fuente", default="", help="Cómo se recolectaron (va a la bitácora y la metodología)")
a = p.parse_args()
proy = proyecto_path(a.proyecto)


def leer_tabla(ruta):
    ruta = Path(ruta)
    if ruta.suffix.lower() == ".json":
        return leer_json(ruta)
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return int(float(str(v).replace(",", ""))) if str(v).strip() else None
    except ValueError:
        return None


def iso(v):
    v = (v or "").strip()
    if not v:
        return "", None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                "%Y-%m-%d", "%d-%m-%Y %H:%M", "%d-%m-%Y", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            d = dt.datetime.strptime(v, fmt)
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), int(d.timestamp())
        except ValueError:
            continue
    raise SystemExit(f"Fecha no reconocida: {v!r}. Usa AAAA-MM-DD o AAAA-MM-DD HH:MM (UTC).")


sello = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
dest = proy / "01_crudo" / "importado"
dest.mkdir(parents=True, exist_ok=True)
man_p = proy / "01_crudo" / "manifiesto.json"
man = leer_json(man_p) if man_p.exists() else {"archivos": []}
originales = []
for ruta in [a.publicaciones, a.comentarios]:
    if ruta:
        copia = dest / f"{sello}_{Path(ruta).name}"
        shutil.copy(ruta, copia)
        originales.append(copia)
        man["archivos"].append({"archivo": f"importado/{copia.name}", "sha256": sha256(copia), "actor": "importacion_manual",
                                "fuente": a.fuente, "descargado": ahora()})

pubs = leer_tabla(a.publicaciones)
items, media_n = [], 0
media_man_p = proy / "02_media" / "manifiesto_media.json"
media_man = leer_json(media_man_p) if media_man_p.exists() else {}
for i, r in enumerate(pubs, 2):
    falt = [c for c in ("id", "url", "texto") if not str(r.get(c) or "").strip()]
    if falt:
        raise SystemExit(f"Fila {i}: faltan columnas obligatorias {falt}")
    fecha, ts = iso(r.get("fecha"))
    vid = str(r["id"]).strip()
    items.append({
        "id": vid, "text": r.get("texto") or "", "createTimeISO": fecha, "createTime": ts, "webVideoUrl": r["url"].strip(),
        "authorMeta": {"name": (r.get("autor") or "").lstrip("@"), "nickName": r.get("autor_nombre") or "",
                       "fans": num(r.get("seguidores_autor")), "verified": str(r.get("autor_verificado") or "").lower() in ("si", "sí", "true", "1")},
        "playCount": num(r.get("reproducciones")), "diggCount": num(r.get("likes")), "shareCount": num(r.get("compartidos")),
        "commentCount": num(r.get("comentarios")),
        "hashtags": [{"name": h.strip().lstrip("#")} for h in (r.get("hashtags") or "").replace(";", ",").split(",") if h.strip()],
        "musicMeta": {"musicId": r.get("audio_id") or None, "musicName": r.get("audio_nombre") or None,
                      "musicOriginal": str(r.get("audio_original") or "").lower() in ("si", "sí", "true", "1")},
        "searchQuery": r.get("busqueda_origen") or "importado",
        "_plataforma": (r.get("plataforma") or "otra").lower(), "_importado": True,
    })
    archivo = (r.get("archivo_video") or "").strip()
    if archivo:
        src = Path(archivo)
        if not src.exists():
            print(f"  aviso: no existe {archivo} (fila {i}); se importa sin video")
        else:
            copia = proy / "02_media" / f"{vid}{src.suffix}"
            shutil.copy(src, copia)
            media_man[vid] = {"estado": "ok", "archivo": copia.name, "sha256": sha256(copia), "url": r["url"], "fecha": ahora(),
                              "origen": "importado"}
            media_n += 1

crudo = proy / "01_crudo" / f"tiktok_importado_{sello}.json"  # mismo patrón que lee items_crudos()
escribir_json(crudo, items)
man["archivos"].append({"archivo": crudo.name, "sha256": sha256(crudo), "actor": "importacion_manual (convertido)",
                        "items": len(items), "fuente": a.fuente, "descargado": ahora()})
if media_n:
    escribir_json(media_man_p, media_man)

n_com = 0
if a.comentarios:
    por_post = {}
    for i, c in enumerate(leer_tabla(a.comentarios), 2):
        pid = str(c.get("post_id") or "").strip()
        if not pid or not str(c.get("texto") or "").strip():
            raise SystemExit(f"Comentarios, fila {i}: faltan post_id o texto")
        fecha, ts = iso(c.get("fecha"))
        por_post.setdefault(pid, []).append({
            "cid": str(c.get("comentario_id") or f"{pid}_{i}"), "text": c["texto"], "createTimeISO": fecha, "createTime": ts,
            "uniqueId": (c.get("autor") or "").lstrip("@"), "diggCount": num(c.get("likes")) or 0,
            "repliesToId": c.get("responde_a") or None, "videoWebUrl": "",  # ya vienen agrupados por publicación
        })
    for pid, lista in por_post.items():
        escribir_json(proy / "01_crudo" / "comentarios" / f"{pid}.json", lista)
        n_com += len(lista)

escribir_json(man_p, man)
bitacora(proy, "3-recoleccion", "importacion_manual", publicaciones=len(items), comentarios=n_com, videos_locales=media_n,
         fuente=a.fuente, archivos=[o.name for o in originales])
print(f"Importadas {len(items)} publicaciones, {n_com} comentarios y {media_n} videos locales.")
print("Siguiente: prepare_records.py (y transcribe.py si hay videos).")
