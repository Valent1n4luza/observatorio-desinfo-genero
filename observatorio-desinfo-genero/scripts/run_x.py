"""Recolección en X (Twitter) con el actor xquik/x-tweet-scraper.

A diferencia de TikTok, la búsqueda de X SÍ entiende operadores booleanos (OR, "frase", -palabra, since:, until:,
lang:, -filter:retweets), así que las consultas de `parametros.json → busquedas_x` se pasan tal cual.

Guarda el dataset original intacto (01_crudo/x_crudo_*.json) y una versión convertida al formato interno
(01_crudo/plataforma_x_*.json) para que prepare_records, los subagentes, consolidate y coordination funcionen igual.
Requiere --confirmo después de la autorización de la usuaria.
"""
import datetime as dt
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from common import ahora, bitacora, escribir_json, leer_bitacora, leer_json, parametros, parser, proyecto_path, sha256, token_apify

ACTOR = "xquik~x-tweet-scraper"
PRECIO = 0.00015  # US$ por tweet según la página (nov-2026); la prueba real costó bastante menos
MINIMO = 0.50

p = parser("Recolección en X")
p.add_argument("--por-consulta", type=int, default=300, help="Máximo de tweets por consulta")
p.add_argument("--confirmo", action="store_true")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
prm = parametros(proy)
consultas = [q for q in prm.get("busquedas_x", []) if q.strip()]
if not consultas:
    raise SystemExit("parametros.json no tiene 'busquedas_x' (lista de consultas con sintaxis de búsqueda de X).")
max_items = len(consultas) * a.por_consulta
costo = round(max_items * PRECIO * 1.3, 3)
gastado = sum(l.get("costo_usd") or 0 for l in leer_bitacora(proy))
pres = float(prm.get("presupuesto_max_usd", 0))
print(f"{len(consultas)} consultas × hasta {a.por_consulta} tweets = {max_items} · costo estimado máx. US${costo} · gastado US${round(gastado, 3)} de US${pres}")
if costo + gastado > pres:
    raise SystemExit("⚠ Supera el presupuesto del escenario.")
if not a.confirmo:
    for q in consultas:
        print("  ", q)
    raise SystemExit("No se ejecutó. Pide autorización y vuelve a correr con --confirmo.")

token = token_apify(proy)


def llamar(m, u, b=None):
    r = urllib.request.Request(u, method=m, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                               data=json.dumps(b).encode() if b is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Apify respondió {e.code}: {e.read().decode('utf-8', 'replace')[:600]}")


def iso(s):
    try:
        return dt.datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y").astimezone(dt.timezone.utc)
    except (TypeError, ValueError):
        return None


crudos, convertidos, costo_total = [], [], 0.0
for q in consultas:  # una ejecución por consulta: así cada tweet queda asociado a la consulta que lo trajo
    entrada = {"searchTerms": [q], "maxItems": a.por_consulta, "queryType": "Latest", "outputPreset": "flat"}
    qs = urllib.parse.urlencode({"maxTotalChargeUsd": MINIMO, "maxItems": a.por_consulta})
    run = llamar("POST", f"https://api.apify.com/v2/acts/{ACTOR}/runs?{qs}", entrada)["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(8)
        run = llamar("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}")["data"]
    items = llamar("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items?format=json&clean=true&limit=5000")
    costo_total += run.get("usageTotalUsd") or 0
    print(f"  {run['status']} · {len(items):4d} tweets · {q[:90]}")
    for t in items:
        t["_consulta"] = q
        crudos.append(t)
        f = iso(t.get("createdAt"))
        fa = iso(t.get("authorCreatedAt"))
        convertidos.append({
            "id": f"x{t.get('id')}", "text": t.get("text") or "", "textLanguage": t.get("lang"),
            "createTimeISO": f.strftime("%Y-%m-%dT%H:%M:%S.000Z") if f else "", "createTime": int(f.timestamp()) if f else None,
            "webVideoUrl": t.get("url") or t.get("twitterUrl"),
            "authorMeta": {"name": t.get("authorUsername"), "nickName": t.get("authorName"), "fans": t.get("authorFollowers"),
                           "following": t.get("authorFollowing"), "verified": t.get("authorIsBlueVerified") or t.get("authorVerified"),
                           "signature": t.get("authorDescription"), "video": t.get("authorStatusesCount"), "id": t.get("authorId"),
                           "cuenta_creada": fa.strftime("%Y-%m-%d") if fa else None},
            "playCount": t.get("viewCount"), "diggCount": t.get("likeCount"), "shareCount": t.get("retweetCount"),
            "commentCount": t.get("replyCount"), "collectCount": t.get("bookmarkCount"),
            "hashtags": [{"name": h.get("text") or h.get("tag")} for h in ((t.get("entities") or {}).get("hashtags") or [])],
            "searchQuery": q, "isAd": False, "_plataforma": "x", "_es_respuesta": t.get("isReply"),
            "_es_cita": t.get("isQuoteStatus"), "_conversacion": t.get("conversationId"),
        })

sello = time.strftime("%Y%m%d_%H%M%S")
crudo = proy / "01_crudo" / f"x_crudo_{sello}.json"
conv = proy / "01_crudo" / f"plataforma_x_{sello}.json"
escribir_json(crudo, crudos)
escribir_json(conv, convertidos)
man_p = proy / "01_crudo" / "manifiesto.json"
man = leer_json(man_p) if man_p.exists() else {"archivos": []}
man["archivos"] += [{"archivo": crudo.name, "sha256": sha256(crudo), "actor": ACTOR, "items": len(crudos), "consultas": consultas,
                     "descargado": ahora()},
                    {"archivo": conv.name, "sha256": sha256(conv), "actor": f"{ACTOR} (convertido)", "items": len(convertidos)}]
escribir_json(man_p, man)
try:
    crudo.chmod(0o444)
except Exception:
    pass
bitacora(proy, "3-recoleccion", "recoleccion_x", consultas=len(consultas), tweets=len(crudos), costo_usd=round(costo_total, 4),
         archivo=crudo.name)
print(f"Total: {len(crudos)} tweets · costo real US${round(costo_total, 4)} · {crudo.name}")
