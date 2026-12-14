"""Une metadatos crudos + transcripción + comentarios en un registro normalizado por publicación.

Aplica el filtro booleano y el rango de fechas de parametros.json. Nada se borra: los excluidos quedan
en 04_registros/ con filtro.estado = "excluido" y su motivo, y se cuentan en la cobertura.
"""
from collections import Counter

from common import bitacora, escribir_json, items_crudos, leer_json, parametros, parser, proyecto_path
from filtro import Filtro

p = parser("Normaliza registros y aplica filtro")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
prm = parametros(proy)
filtro = Filtro(prm.get("filtro_booleano", "") or "")
desde, hasta = prm.get("fecha_desde") or "", prm.get("fecha_hasta") or ""

items, errores = items_crudos(proy)
media_man = proy / "02_media" / "manifiesto_media.json"
media = leer_json(media_man) if media_man.exists() else {}
estados = Counter()

for vid, it in items.items():
    au = it.get("authorMeta") or {}
    mu = it.get("musicMeta") or {}
    vm = it.get("videoMeta") or {}
    tr_path = proy / "03_transcripciones" / f"{vid}.json"
    tr = leer_json(tr_path) if tr_path.exists() else None
    com_path = proy / "01_crudo" / "comentarios" / f"{vid}.json"
    comentarios = [
        {"texto": c.get("text"), "fecha": c.get("createTimeISO"), "likes": c.get("diggCount"),
         "respuestas": c.get("replyCommentTotal")}
        for c in (leer_json(com_path) if com_path.exists() else [])
        if not c.get("videoWebUrl") or vid in c["videoWebUrl"]
    ]
    hashtags = [h.get("name") if isinstance(h, dict) else h for h in it.get("hashtags") or []]
    texto = it.get("text") or ""
    fecha = it.get("createTimeISO") or ""

    motivo = None
    if desde and fecha and fecha[:10] < desde:
        motivo = f"fecha {fecha[:10]} anterior a {desde}"
    elif hasta and fecha and fecha[:10] > hasta:
        motivo = f"fecha {fecha[:10]} posterior a {hasta}"
    cumple, hallados = filtro.evaluar(" ".join([texto, " ".join(hashtags), (tr or {}).get("texto", "")]))
    if not motivo and not cumple:
        motivo = "no cumple filtro_booleano"
    estado = "excluido" if motivo else "incluido"
    estados[estado] += 1

    registro = {
        "id": vid,
        "plataforma": it.get("_plataforma") or "tiktok",
        "url": it.get("webVideoUrl"),
        "fecha_publicacion": fecha,
        "autor": {
            "usuario": au.get("name"), "nombre": au.get("nickName"), "verificado": au.get("verified"),
            "seguidores": au.get("fans"), "siguiendo": au.get("following"), "videos": au.get("video"),
            "bio": au.get("signature"), "privado": au.get("privateAccount"), "id": au.get("id"),
            "cuenta_creada": au.get("cuenta_creada"),
        },
        "texto": texto,
        "idioma_texto": it.get("textLanguage"),
        "hashtags": hashtags,
        "menciones": it.get("mentions") or [],
        "audio": {"id": mu.get("musicId"), "nombre": mu.get("musicName"), "autor": mu.get("musicAuthor"),
                  "original": mu.get("musicOriginal")},
        "metricas": {"reproducciones": it.get("playCount"), "likes": it.get("diggCount"),
                     "compartidos": it.get("shareCount"), "comentarios": it.get("commentCount"),
                     "guardados": it.get("collectCount")},
        "duracion_s": vm.get("duration"),
        "es_anuncio": it.get("isAd"), "es_patrocinado": it.get("isSponsored"), "es_slideshow": it.get("isSlideshow"),
        "origen_busquedas": it["_origenes"],
        "transcripcion": None if not tr else {"texto": tr["texto"], "idioma": tr["idioma"], "modelo": tr["modelo"],
                                              "sin_voz": tr.get("sin_voz"), "segmentos": tr["segmentos"]},
        "estado_media": (media.get(vid) or {}).get("estado", "no_descargado"),
        "comentarios": comentarios,
        "fuente": {"archivo_crudo": it["_archivo_crudo"]},
        "filtro": {"estado": estado, "motivo": motivo, "terminos_hallados": hallados,
                   "expresion": filtro.expr},
    }
    escribir_json(proy / "04_registros" / f"{vid}.json", registro)

sin_tr = sum(1 for vid in items if not (proy / "03_transcripciones" / f"{vid}.json").exists())
bitacora(proy, "4-registros", "registros_preparados", unicos=len(items), errores_crudo=len(errores),
         incluidos=estados["incluido"], excluidos=estados["excluido"], sin_transcripcion=sin_tr,
         filtro=filtro.expr, fecha_desde=desde, fecha_hasta=hasta)
print(f"Registros únicos: {len(items)}  (items con error en crudo: {len(errores)})")
print(f"Incluidos: {estados['incluido']}  |  Excluidos: {estados['excluido']}  |  Sin transcripción: {sin_tr}")
