"""Ejecuta un plan aprobado en Apify y guarda el dataset original intacto en 01_crudo/.

Requiere --confirmo (solo después del "sí" explícito de la usuaria). Usa la API REST de Apify con urllib
(sin dependencias). Pasa maxTotalChargeUsd como tope duro de gasto.
"""
import json
import re
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

from common import bitacora, escribir_json, leer_json, parser, proyecto_path, sha256, token_apify, ahora

API = "https://api.apify.com/v2"

p = parser("Ejecuta la recolección en Apify")
p.add_argument("--plan", required=True, help="Archivo plan_*.json en 01_crudo/")
p.add_argument("--confirmo", action="store_true", help="La usuaria autorizó este gasto")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
plan_path = Path(a.plan) if Path(a.plan).is_absolute() else proy / "01_crudo" / Path(a.plan).name
plan = leer_json(plan_path)

if plan.get("supera_presupuesto"):
    raise SystemExit("El plan supera el presupuesto disponible. Ajusta parametros.json y vuelve a planificar.")
if not a.confirmo:
    raise SystemExit(f"No se ejecutó. Costo estimado US${plan['costo_estimado_max_usd']}. "
                     "Pide autorización a la usuaria y vuelve a correr con --confirmo.")
token = token_apify(proy)
if not token:
    raise SystemExit("Falta APIFY_TOKEN (ver references/apify.md).")


def llamar(metodo, url, cuerpo=None):
    req = urllib.request.Request(url, method=metodo, headers={"Authorization": f"Bearer {token}",
                                                             "Content-Type": "application/json"})
    data = json.dumps(cuerpo).encode() if cuerpo is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", "replace")[:800]
        raise SystemExit(f"Apify respondió {e.code}: {cuerpo}\n(Si fue al iniciar, el run no partió y no hubo cobro.)")


actor = plan["actor"].replace("/", "~")
q = urllib.parse.urlencode({"maxTotalChargeUsd": plan["tope_duro_usd"], "maxItems": plan["max_resultados"]})
run = llamar("POST", f"{API}/acts/{actor}/runs?{q}", plan["entrada"])["data"]
run_id = run["id"]
bitacora(proy, "3-recoleccion", "recoleccion_iniciada", run_id=run_id, plan=plan_path.name)
print(f"Run {run_id} iniciado. Esperando…")

while run["status"] in ("READY", "RUNNING"):
    time.sleep(15)
    run = llamar("GET", f"{API}/actor-runs/{run_id}")["data"]
    print(f"  estado: {run['status']}  items: {run.get('stats', {}).get('resultCount', '?')}")

ds = run["defaultDatasetId"]
items = llamar("GET", f"{API}/datasets/{ds}/items?format=json&clean=true")
sello = time.strftime("%Y%m%d_%H%M%S")
crudo = proy / "01_crudo" / f"tiktok_{sello}_{run_id}.json"
escribir_json(crudo, items)

# Apify guarda los comentarios de TODOS los videos de un run en un mismo dataset (la misma URL se repite en
# cada item). Se baja una vez, se guarda íntegro y se separa por video según videoWebUrl.
comentarios_archivos = []
urls = sorted({it["commentsDatasetUrl"] for it in items if it.get("commentsDatasetUrl")})
for i, url in enumerate(urls):
    try:
        com, offset = [], 0
        while True:  # paginado: datasets grandes
            sep = "&" if "?" in url else "?"
            pag = llamar("GET", f"{url}{sep}format=json&clean=true&limit=1000&offset={offset}")
            com += pag
            if len(pag) < 1000:
                break
            offset += 1000
        completo = proy / "01_crudo" / "comentarios" / f"_dataset_{run_id}_{i}.json"
        escribir_json(completo, com)
        comentarios_archivos.append(completo)
        por_video = {}
        for c in com:
            m = re.search(r"/video/(\d+)", c.get("videoWebUrl") or "")
            if m:
                por_video.setdefault(m.group(1), []).append(c)
        for vid, lista in por_video.items():
            cf = proy / "01_crudo" / "comentarios" / f"{vid}.json"
            escribir_json(cf, lista)
            comentarios_archivos.append(cf)
        print(f"  comentarios: {len(com)} en {len(por_video)} videos")
    except Exception as e:  # se reporta, no se esconde
        print(f"  no se pudieron bajar comentarios ({url[:60]}…): {e}")

errores = [it for it in items if it.get("error") or it.get("errorCode")]

manifiesto_path = proy / "01_crudo" / "manifiesto.json"
manifiesto = leer_json(manifiesto_path) if manifiesto_path.exists() else {"archivos": []}
manifiesto["archivos"].append({
    "archivo": crudo.name, "sha256": sha256(crudo), "run_id": run_id, "actor": plan["actor"],
    "actor_build": run.get("buildNumber"), "estado_run": run["status"], "items": len(items),
    "errores": len(errores), "comentarios_archivos": len(comentarios_archivos), "descargado": ahora(),
    "entrada": plan["entrada"],
})
escribir_json(manifiesto_path, manifiesto)
for f in [crudo, *comentarios_archivos]:
    try:
        f.chmod(0o444)  # solo lectura
    except Exception:
        pass

bitacora(proy, "3-recoleccion", "recoleccion_terminada", run_id=run_id, estado=run["status"], archivo=crudo.name,
         items=len(items), errores=len(errores), costo_usd=run.get("usageTotalUsd"), actor_build=run.get("buildNumber"))
print(f"\nEstado: {run['status']}  |  Items: {len(items)}  |  Con error: {len(errores)}  |  Costo Apify: US${run.get('usageTotalUsd')}")
print(f"Guardado (solo lectura): {crudo}")
if errores:
    from collections import Counter
    print("Errores:", dict(Counter(e.get("errorCode") or e.get("error") for e in errores)))
