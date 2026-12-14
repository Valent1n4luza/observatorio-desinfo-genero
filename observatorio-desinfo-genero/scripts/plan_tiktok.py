"""Arma el input del actor clockworks/tiktok-scraper desde parametros.json y estima costo.

No ejecuta nada ni gasta dinero: solo escribe 01_crudo/plan_<fecha>.json para que la usuaria lo apruebe.
"""
import datetime as dt

from common import bitacora, escribir_json, leer_bitacora, parametros, parser, proyecto_path

ACTOR = "clockworks/tiktok-scraper"
# Precio observado en el piloto 13-11-2026: US$0,149 por 50 resultados (incluye inicio del actor).
# La página anuncia US$0,0017/resultado; usamos el observado para no subestimar. Verificar si cambia.
PRECIO_RESULTADO = 0.003
PRECIO_COMENTARIO = 0.0012  # observado en prueba 13-11-2026 (~US$0,001 por comentario)
MARGEN = 1.3  # filtros de fecha y eventos extra se cobran aparte
MINIMO_APIFY = 0.50  # Apify no acepta un tope por run menor a US$0,50

p = parser("Plan de recolección TikTok")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
prm = parametros(proy)

busquedas = [b for b in prm.get("busquedas", []) if b.strip()]
hashtags = [h.lstrip("#").strip() for h in prm.get("hashtags", []) if h.strip()]
perfiles = [x.lstrip("@").strip() for x in prm.get("perfiles", []) if x.strip()]
actores_csv = proy / "00_escenario" / "actores.csv"
if not perfiles and not busquedas and not hashtags and actores_csv.exists():  # módulo forense: perfiles desde la lista de actores
    import csv
    with open(actores_csv, encoding="utf-8-sig") as f:
        perfiles = [r["tiktok"].lstrip("@").strip() for r in csv.DictReader(f) if (r.get("tiktok") or "").strip()
                    and (r.get("incluir") or "si").strip().lower() in ("si", "sí", "yes", "1")]
n = int(prm.get("resultados_por_busqueda", 30))
if not (busquedas or hashtags or perfiles):
    raise SystemExit("parametros.json no tiene busquedas, hashtags ni perfiles.")

entrada = {
    "resultsPerPage": n,
    "shouldDownloadVideos": False,  # se descargan gratis en el PC con yt-dlp
    "shouldDownloadCovers": False,
    "shouldDownloadSlideshowImages": False,
    "excludePinnedPosts": False,
}
if busquedas:
    entrada["searchQueries"] = busquedas
if hashtags:
    entrada["hashtags"] = hashtags
if perfiles:
    entrada["profiles"] = perfiles
    entrada["profileSorting"] = "latest"
if prm.get("fecha_desde"):
    entrada["oldestPostDateUnified"] = prm["fecha_desde"]
if prm.get("fecha_hasta"):
    entrada["newestPostDate"] = prm["fecha_hasta"]
if int(prm.get("comentarios_por_video", 0)) > 0:
    entrada["commentsPerPost"] = int(prm["comentarios_por_video"])
if prm.get("pais_proxy"):
    entrada["proxyCountryCode"] = prm["pais_proxy"]

fuentes = len(busquedas) + len(hashtags) + len(perfiles)
max_resultados = fuentes * n
max_comentarios = max_resultados * int(prm.get("comentarios_por_video", 0))
costo = (max_resultados * PRECIO_RESULTADO + max_comentarios * PRECIO_COMENTARIO) * MARGEN

gastado = sum(l.get("costo_usd") or 0 for l in leer_bitacora(proy))  # todo gasto registrado (TikTok, Instagram, pruebas)
presupuesto = float(prm.get("presupuesto_max_usd", 0))
disponible = round(presupuesto - gastado, 4)

plan = {
    "actor": ACTOR,
    "entrada": entrada,
    "fuentes": fuentes,
    "max_resultados": max_resultados,
    "max_comentarios": max_comentarios,
    "costo_estimado_max_usd": round(costo, 3),
    "presupuesto_total_usd": presupuesto,
    "gastado_previo_usd": round(gastado, 4),
    "disponible_usd": disponible,
    # Apify exige maxTotalChargeUsd >= 0.50; el límite real de resultados lo pone maxItems.
    "tope_duro_usd": max(MINIMO_APIFY, round(costo, 3)),
    "precios_referencia": {"resultado": PRECIO_RESULTADO, "comentario": PRECIO_COMENTARIO, "margen": MARGEN},
    "supera_presupuesto": max(MINIMO_APIFY, costo) > disponible,
    "creado": dt.datetime.now().isoformat(timespec="seconds"),
}
nombre = f"plan_{dt.datetime.now():%Y%m%d_%H%M%S}.json"
escribir_json(proy / "01_crudo" / nombre, plan)
bitacora(proy, "2-plan", "plan_creado", archivo=f"01_crudo/{nombre}", costo_estimado_usd=plan["costo_estimado_max_usd"],
         max_resultados=max_resultados)

print(f"Plan: 01_crudo/{nombre}")
print(f"  Búsquedas: {busquedas}\n  Hashtags: {hashtags}\n  Perfiles: {perfiles}")
print(f"  Hasta {n} resultados por fuente → máximo {max_resultados} videos" + (f" + {max_comentarios} comentarios" if max_comentarios else ""))
print(f"  Costo estimado máximo: US${plan['costo_estimado_max_usd']}  |  Disponible: US${disponible} de US${presupuesto}")
print(f"  Tope duro que se pasará a Apify: US${plan['tope_duro_usd']} (Apify exige mínimo US$0,50; el límite real es maxItems={max_resultados})")
if plan["supera_presupuesto"]:
    print("  ⚠ SUPERA el presupuesto disponible: reducir resultados_por_busqueda o fuentes, o subir el tope en reglas.md.")
