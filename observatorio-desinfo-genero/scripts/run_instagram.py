"""Recolección en Instagram (actor apify/instagram-scraper) para el módulo forense.

Tres pasos, cada uno requiere --confirmo después de la autorización de la usuaria:
  buscar       Busca perfiles por nombre (columna `nombre` de actores.csv sin `instagram`) para verificar cuentas.
               Devuelve candidatos de cuenta; la verificación (bio, verificado, seguidores) la hace Claude/usuaria.
  posts        Últimas publicaciones de cada cuenta `instagram` de actores.csv (incluir=si), desde --desde.
  comentarios  Comentarios de esas publicaciones, los MÁS NUEVOS primero (isNewestComments), hasta --por-post.

Guarda todo íntegro en 01_crudo/instagram_*.json con SHA-256 en el manifiesto, y registra en la bitácora.
Sin --confirmo solo muestra el input y el costo estimado.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from common import ahora, bitacora, escribir_json, leer_bitacora, leer_json, parametros, parser, proyecto_path, sha256, token_apify

ACTOR = "apify~instagram-scraper"
PRECIO = 0.0023  # US$ por resultado en plan Starter (página del actor, nov-2026); plan gratuito: 0.0027
MINIMO = 0.50

p = parser("Recolección Instagram")
p.add_argument("paso", choices=["buscar", "posts", "comentarios"])
p.add_argument("--por-perfil", type=int, default=4, help="Publicaciones por perfil")
p.add_argument("--desde", default="", help="Solo publicaciones desde esta fecha (AAAA-MM-DD)")
p.add_argument("--hasta", default="", help="comentarios: solo publicaciones hasta esta fecha inclusive (AAAA-MM-DD)")
p.add_argument("--posts-por-actor", type=int, default=0, help="comentarios: máximo de publicaciones por actor dentro del rango (las más cercanas a --hasta)")
p.add_argument("--por-post", type=int, default=60, help="Comentarios por publicación")
p.add_argument("--complementar", action="store_true",
               help="comentarios: las publicaciones ya pedidas antes cuentan para --posts-por-actor y no se vuelven a pagar")
p.add_argument("--omitir-completas", type=int, default=0,
               help="comentarios: no volver a pedir publicaciones ya pedidas cuyo commentsCount <= N (ya están completas)")
p.add_argument("--cuentas", default="", help="posts: limitar a estas cuentas (separadas por coma)")
p.add_argument("--confirmo", action="store_true")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
token = token_apify(proy)

with open(proy / "00_escenario" / "actores.csv", encoding="utf-8-sig") as f:
    actores = [r for r in csv.DictReader(f) if (r.get("incluir") or "").strip().lower() in ("si", "sí")
               and (r.get("forense") or "si").strip().lower() in ("si", "sí")]

if a.paso == "buscar":
    nombres = [r["nombre"] for r in actores if not (r.get("instagram") or "").strip()]
    entrada = {"search": ", ".join(nombres), "searchType": "user", "searchLimit": 2, "resultsType": "details", "resultsLimit": 1}
    max_items = len(nombres) * 2
elif a.paso == "posts":
    cuentas = [r["instagram"].lstrip("@").strip() for r in actores if (r.get("instagram") or "").strip()]
    if a.cuentas:
        pedidas = {c.strip().lstrip("@").lower() for c in a.cuentas.split(",")}
        cuentas = [c for c in cuentas if c.lower() in pedidas]
    entrada = {"directUrls": [f"https://www.instagram.com/{c}/" for c in cuentas], "resultsType": "posts",
               "resultsLimit": a.por_perfil, "skipPinnedPosts": True}
    if a.desde:
        entrada["onlyPostsNewerThan"] = a.desde
    max_items = len(cuentas) * a.por_perfil
else:
    posts = []
    for f in sorted((proy / "01_crudo").glob("instagram_posts_*.json")):
        posts += [x for x in leer_json(f) if x.get("url") and not x.get("error")]
    from collections import defaultdict
    validas = {r["instagram"].lstrip("@").strip().lower() for r in actores if (r.get("instagram") or "").strip()}
    por_actor = defaultdict(dict)
    for x in posts:
        f = (x.get("timestamp") or "")[:10]
        if ((x.get("ownerUsername") or "").lower() in validas and (x.get("commentsCount") or 0) > 0 and not x.get("isCommentsDisabled")
                and (not a.desde or f >= a.desde) and (not a.hasta or f <= a.hasta)):
            por_actor[x["ownerUsername"].lower()][x["url"]] = x
    ya = set()
    if a.complementar:
        man_p = proy / "01_crudo" / "manifiesto.json"
        for e in (leer_json(man_p)["archivos"] if man_p.exists() else []):
            if e["archivo"].startswith("instagram_comentarios_"):
                ya.update(e.get("entrada", {}).get("directUrls", []))
    urls = []
    for h, d in sorted(por_actor.items()):
        lst = sorted(d.values(), key=lambda x: x.get("timestamp") or "", reverse=True)
        elegidas = lst[: a.posts_por_actor] if a.posts_por_actor else lst
        if a.complementar:  # completar la cuota con publicaciones nuevas, más cercanas a --hasta primero
            previas = [x for x in lst if x["url"] in ya]
            nuevas = [x for x in lst if x["url"] not in ya]
            elegidas = nuevas[: max(0, a.posts_por_actor - len(previas))] if a.posts_por_actor else nuevas
        urls += [x["url"] for x in elegidas]
    if a.complementar:
        print(f"Ya pedidas antes (no se repiten): {len(ya)}")
    if a.omitir_completas:
        man_p = proy / "01_crudo" / "manifiesto.json"
        previas = {u for e in (leer_json(man_p)["archivos"] if man_p.exists() else [])
                   if e["archivo"].startswith("instagram_comentarios_") for u in e.get("entrada", {}).get("directUrls", [])}
        cc = {x["url"]: x.get("commentsCount") or 0 for x in posts}
        antes = len(urls)
        urls = [u for u in urls if not (u in previas and cc.get(u, 0) <= a.omitir_completas)]
        print(f"Omitidas por ya estar completas: {antes - len(urls)}")
    sin = sorted(validas - set(por_actor))
    print(f"Publicaciones seleccionadas: {len(urls)} de {len(por_actor)} actores" + (f" · SIN publicaciones en rango: {sin}" if sin else ""))
    entrada = {"directUrls": urls, "resultsType": "comments", "resultsLimit": a.por_post, "isNewestComments": True}
    conteo = {x["url"]: x.get("commentsCount") or 0 for x in posts}
    esperados = sum(min(conteo.get(u, a.por_post), a.por_post) for u in urls)
    completos = sum(conteo.get(u, 0) <= a.por_post for u in urls)
    print(f"Comentarios esperados (según commentsCount): {esperados} · publicaciones con cobertura completa: {completos}/{len(urls)}")
    max_items = int(esperados * 1.1) + 20  # margen por comentarios nuevos desde que se bajaron las publicaciones

costo = round(max_items * PRECIO * 1.15, 3)
gastado = sum(l.get("costo_usd") or 0 for l in leer_bitacora(proy) if l.get("costo_usd"))
presupuesto = float(parametros(proy).get("presupuesto_max_usd", 0))
print(f"Paso {a.paso}: hasta {max_items} resultados · costo estimado máx. US${costo} · gastado US${round(gastado, 3)} de US${presupuesto}")
if costo + gastado > presupuesto:
    raise SystemExit("⚠ Supera el presupuesto del escenario. Reduce --por-perfil / --por-post o ajusta reglas.md.")
if not a.confirmo:
    print(json.dumps(entrada, ensure_ascii=False)[:1500])
    raise SystemExit("No se ejecutó. Pide autorización y vuelve a correr con --confirmo.")


def llamar(metodo, url, cuerpo=None):
    req = urllib.request.Request(url, method=metodo, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                                 data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Apify respondió {e.code}: {e.read().decode('utf-8', 'replace')[:600]}")


q = urllib.parse.urlencode({"maxTotalChargeUsd": max(MINIMO, costo), "maxItems": max_items})
run = llamar("POST", f"https://api.apify.com/v2/acts/{ACTOR}/runs?{q}", entrada)["data"]
print(f"Run {run['id']} iniciado…")
while run["status"] in ("READY", "RUNNING"):
    time.sleep(15)
    run = llamar("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}")["data"]
    print(f"  estado: {run['status']}")
items, offset = [], 0
while True:
    pag = llamar("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items?format=json&clean=true&limit=1000&offset={offset}")
    items += pag
    if len(pag) < 1000:
        break
    offset += 1000

crudo = proy / "01_crudo" / f"instagram_{a.paso}_{time.strftime('%Y%m%d_%H%M%S')}_{run['id']}.json"
escribir_json(crudo, items)
man_p = proy / "01_crudo" / "manifiesto.json"
man = leer_json(man_p) if man_p.exists() else {"archivos": []}
man["archivos"].append({"archivo": crudo.name, "sha256": sha256(crudo), "run_id": run["id"], "actor": ACTOR, "estado_run": run["status"],
                        "items": len(items), "descargado": ahora(), "entrada": entrada})
escribir_json(man_p, man)
try:
    crudo.chmod(0o444)
except Exception:
    pass
bitacora(proy, "3-recoleccion", f"instagram_{a.paso}", run_id=run["id"], estado=run["status"], items=len(items),
         costo_usd=run.get("usageTotalUsd"), archivo=crudo.name)
print(f"Estado {run['status']} · {len(items)} resultados · costo real US${run.get('usageTotalUsd')} · {crudo.name}")
if a.paso == "buscar":
    for it in items:
        print(f"  @{it.get('username')} | {it.get('fullName')} | verif={it.get('verified')} | seg={it.get('followersCount')} | "
              f"{(it.get('biography') or '')[:80]!r}")
