"""Módulo forense de respuestas: cómo responde el público a las publicaciones de candidatas vs. candidatos.

Subcomandos (se corren en este orden):
  metricas   Métricas deterministas desde los datos crudos: latencia de cada comentario respecto de su video,
             ráfagas tempranas (≤120 s y ≤5 min), densidad de respuestas, cobertura de comentarios,
             comentarios copiados entre cuentas, comentaristas que aparecen en varios actores, palabras frecuentes.
  lotes      Reparte los comentarios en ≤5 lotes JSONL para que subagentes los clasifiquen (sentimiento, odio,
             ataque de género y narrativa). Usa references/prompt_subagente_comentarios.md.
  consolidar Une la clasificación de los subagentes con las métricas, compara por género del actor
             y genera 07_resultados/forense.json + forense.xlsx.

Requiere 00_escenario/actores.csv con columnas: tiktok,nombre,genero(F/M),partido,cargo,distrito,rol,fuente,incluir
Indicadores inspirados en el marco FIMI (SEAE) y en la literatura de comportamiento inauténtico coordinado.
Todo son SEÑALES para revisión humana, no pruebas.
"""
import csv
import random
import re
import statistics as st
from collections import Counter, defaultdict

from common import SKILL_DIR, bitacora, escribir_json, items_crudos, leer_json, parser, proyecto_path
from filtro import normalizar

p = parser("Módulo forense de respuestas")
p.add_argument("accion", choices=["metricas", "lotes", "consolidar", "auditoria", "consistencia"])
p.add_argument("--n", type=int, default=100, help="auditoria: tamaño de la muestra (estratificada por género del actor)")
p.add_argument("--leer", action="store_true", help="auditoria: calcular acuerdo con la revisión humana")
p.add_argument("--lotes", type=int, default=5)
p.add_argument("--muestra", type=int, default=0, help="Clasificar solo M comentarios al azar (0 = todos)")
p.add_argument("--semilla", type=int, default=42)
p.add_argument("--ventana", type=int, default=120, help="Segundos de la ventana temprana principal")
p.add_argument("--plataforma", choices=["tiktok", "instagram"], default="tiktok")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
res_dir = proy / "07_resultados"
SUF = "" if a.plataforma == "tiktok" else "_instagram"
FORENSE_DIR = proy / "05_lotes" / f"forense{SUF}"
SALIDA_DIR = proy / "06_analisis" / f"forense{SUF}"

STOP = set("""a al algo como con de del el ella ellas ellos en es esa ese eso esta este esto ha hay la las le les lo los
mas me mi muy no nos o para pero por que se si sin sobre su sus te tu un una uno y ya yo the a an and are as at be but by
for from has have he her his i if in is it its me my no not of on or our she so that the their them they this to was we
were what who will with you your just like dont im its thats get got all can do one out up about would there more""".split())


def actores():
    f = proy / "00_escenario" / "actores.csv"
    if not f.exists():
        raise SystemExit("Falta 00_escenario/actores.csv (lista de candidatas y candidatos con su cuenta de TikTok).")
    col = a.plataforma
    with open(f, encoding="utf-8-sig") as fh:
        return {r[col].lstrip("@").strip().lower(): r for r in csv.DictReader(fh)
                if (r.get(col) or "").strip() and (r.get("incluir") or "si").strip().lower() in ("si", "sí", "yes", "1")
                and (r.get("forense") or "si").strip().lower() in ("si", "sí", "yes", "1")}


def _epoch(iso):
    import datetime as dt
    try:
        return int(dt.datetime.fromisoformat((iso or "").replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def cargar_instagram():
    act = actores()
    # Solo las publicaciones cuyos comentarios se pidieron (según el manifiesto), no todas las bajadas.
    man_p = proy / "01_crudo" / "manifiesto.json"
    pedidas = set()
    for e in (leer_json(man_p)["archivos"] if man_p.exists() else []):
        if e["archivo"].startswith("instagram_comentarios_"):
            for u in e.get("entrada", {}).get("directUrls", []):
                m = re.search(r"/(?:p|reel)/([^/?#]+)", u)
                if m:
                    pedidas.add(m.group(1))
    posts = {}
    for f in sorted((proy / "01_crudo").glob("instagram_posts_*.json")):
        for x in leer_json(f):
            h = (x.get("ownerUsername") or "").lower()
            if h in act and x.get("shortCode") and (not pedidas or x["shortCode"] in pedidas):
                posts[x["shortCode"]] = {"id": x["shortCode"], "actor": h, "url": x.get("url"), "t": _epoch(x.get("timestamp")),
                                         "fecha": x.get("timestamp"), "comentarios_reportados": x.get("commentsCount") or 0,
                                         "reproducciones": x.get("videoPlayCount") or x.get("videoViewCount") or 0,
                                         "likes": max(x.get("likesCount") or 0, 0), "texto": (x.get("caption") or "")[:300]}
    filas, vistos = [], set()
    for f in sorted((proy / "01_crudo").glob("instagram_comentarios_*.json")):
        for c in leer_json(f):
            m = re.search(r"/(?:p|reel)/([^/?#]+)", c.get("postUrl") or c.get("commentUrl") or c.get("inputUrl") or "")
            if not m or m.group(1) not in posts or not c.get("id") or c["id"] in vistos:
                continue
            vistos.add(c["id"])
            v = posts[m.group(1)]
            t = _epoch(c.get("timestamp"))
            autor = c.get("ownerUsername") or (c.get("owner") or {}).get("username")
            filas.append({"cid": str(c["id"]), "video": v["id"], "actor": v["actor"], "genero_actor": act[v["actor"]].get("genero", "").upper(),
                          "partido_actor": act[v["actor"]].get("partido", ""), "autor": autor, "texto": c.get("text") or "",
                          "fecha": c.get("timestamp"), "latencia_s": (t - v["t"]) if t and v["t"] else None,
                          "likes": c.get("likesCount") or 0, "es_respuesta": False,
                          "es_del_actor": (autor or "").lower() == v["actor"]})
    return act, posts, filas


def cargar():
    if a.plataforma == "instagram":
        return cargar_instagram()
    act = actores()
    videos, _ = items_crudos(proy)
    filas = []
    por_video = {}
    for vid, v in videos.items():
        handle = ((v.get("authorMeta") or {}).get("name") or "").lower()
        if handle not in act:
            continue
        por_video[vid] = {"id": vid, "actor": handle, "url": v.get("webVideoUrl"), "t": v.get("createTime"),
                          "fecha": v.get("createTimeISO"), "comentarios_reportados": v.get("commentCount") or 0,
                          "reproducciones": v.get("playCount") or 0, "likes": v.get("diggCount") or 0,
                          "texto": (v.get("text") or "")[:300]}
        cf = proy / "01_crudo" / "comentarios" / f"{vid}.json"
        for c in (leer_json(cf) if cf.exists() else []):
            if not c.get("cid") or (c.get("videoWebUrl") and vid not in c["videoWebUrl"]):
                continue
            lat = (c.get("createTime") or 0) - (v.get("createTime") or 0) if c.get("createTime") and v.get("createTime") else None
            filas.append({"cid": str(c["cid"]), "video": vid, "actor": handle, "genero_actor": act[handle].get("genero", "").upper(),
                          "partido_actor": act[handle].get("partido", ""), "autor": c.get("uniqueId") or c.get("uid"),
                          "texto": c.get("text") or "", "fecha": c.get("createTimeISO"), "latencia_s": lat,
                          "likes": c.get("diggCount") or 0, "es_respuesta": bool(c.get("repliesToId")),
                          "es_del_actor": (c.get("uniqueId") or "").lower() == handle})
    return act, por_video, filas


def pct(x, n):
    return round(100 * x / n, 1) if n else 0.0


if a.accion == "metricas":
    act, vids, coms = cargar()
    coms_pub = [c for c in coms if not c["es_del_actor"]]
    por_actor = defaultdict(list)
    for c in coms_pub:
        por_actor[c["actor"]].append(c)
    vids_actor = defaultdict(list)
    for v in vids.values():
        vids_actor[v["actor"]].append(v)

    tabla = []
    for h, info in act.items():
        cs, vs = por_actor.get(h, []), vids_actor.get(h, [])
        lats = [c["latencia_s"] for c in cs if c["latencia_s"] is not None and c["latencia_s"] >= 0]
        rep = sum(v["comentarios_reportados"] for v in vs)
        # Ráfaga temprana: máximo de comentarios de autores distintos en la ventana inicial de cada video
        rafagas = []
        for v in vs:
            tempranos = {c["autor"] for c in cs if c["video"] == v["id"] and c["latencia_s"] is not None and 0 <= c["latencia_s"] <= a.ventana}
            rafagas.append(len(tempranos))
        tabla.append({
            "tiktok": h, "nombre": info.get("nombre"), "genero": info.get("genero", "").upper(), "partido": info.get("partido"),
            "cargo": info.get("cargo"), "distrito": info.get("distrito"), "rol": info.get("rol"),
            "videos": len(vs), "comentarios_reportados": rep, "comentarios_recolectados": len(cs),
            "cobertura_pct": pct(len(cs), rep), "densidad_por_video": round(rep / len(vs), 1) if vs else 0,
            "reproducciones": sum(v["reproducciones"] for v in vs),
            "latencia_mediana_s": round(st.median(lats)) if lats else None,
            f"pct_en_{a.ventana}s": pct(sum(l <= a.ventana for l in lats), len(lats)),
            "pct_en_5min": pct(sum(l <= 300 for l in lats), len(lats)),
            "rafaga_max_autores_ventana": max(rafagas) if rafagas else 0,
            "comentaristas_unicos": len({c["autor"] for c in cs}),
        })

    # Comentarios copiados (mismo texto normalizado, ≥3 autores distintos)
    copias = defaultdict(list)
    for c in coms_pub:
        t = re.sub(r"\s+", " ", normalizar(c["texto"])).strip()
        if len(t) >= 15:
            copias[t].append(c)
    copypaste = [{"texto": cs[0]["texto"][:200], "autores": len({c["autor"] for c in cs}), "actores": sorted({c["actor"] for c in cs}),
                  "n": len(cs), "cids": [c["cid"] for c in cs][:30]}
                 for t, cs in copias.items() if len({c["autor"] for c in cs}) >= 3]
    copypaste.sort(key=lambda x: -x["autores"])

    # Comentaristas presentes en varios actores (posibles cuentas dedicadas)
    autor_actores = defaultdict(set)
    autor_n = Counter()
    for c in coms_pub:
        autor_actores[c["autor"]].add(c["actor"])
        autor_n[c["autor"]] += 1
    cruzados = [{"autor": au, "actores": sorted(s), "n_actores": len(s), "comentarios": autor_n[au],
                 "generos_atacados": sorted({act[x].get("genero", "").upper() for x in s})}
                for au, s in autor_actores.items() if len(s) >= 3]
    cruzados.sort(key=lambda x: (-x["n_actores"], -x["comentarios"]))

    # Palabras frecuentes por género del actor
    palabras = {}
    for g in ("F", "M"):
        cnt = Counter(w for c in coms_pub if c["genero_actor"] == g
                      for w in re.findall(r"[a-záéíóúñü']{3,}", c["texto"].lower()) if w not in STOP)
        palabras[g] = cnt.most_common(60)

    escribir_json(proy / "04_registros" / f"comentarios{SUF}.json", coms_pub)
    out = {"ventana_s": a.ventana, "actores": tabla, "copypaste": copypaste[:100], "comentaristas_cruzados": cruzados[:200],
           "palabras_por_genero": palabras, "n_videos": len(vids), "n_comentarios": len(coms_pub),
           "advertencia": "TikTok entrega comentarios ordenados por relevancia, no cronológicamente: si la cobertura es "
                          "menor a 100%, las métricas de latencia subestiman los comentarios tempranos. Señales, no pruebas."}
    escribir_json(res_dir / f"forense_metricas{SUF}.json", out)
    bitacora(proy, "forense", "metricas", videos=len(vids), comentarios=len(coms_pub), actores=len(tabla), ventana_s=a.ventana,
             copypaste=len(copypaste), cruzados=len(cruzados))
    print(f"{len(vids)} videos, {len(coms_pub)} comentarios de público, {len(tabla)} actores")
    for t in tabla:
        print(f"  {t['genero']} @{t['tiktok']}: {t['videos']} videos, {t['comentarios_recolectados']}/{t['comentarios_reportados']} "
              f"comentarios ({t['cobertura_pct']}%), mediana {t['latencia_mediana_s']} s, ≤{a.ventana}s {t[f'pct_en_{a.ventana}s']}%")
    print(f"Copypaste: {len(copypaste)}  |  Comentaristas en ≥3 actores: {len(cruzados)}")

elif a.accion == "lotes":
    import shutil
    coms = leer_json(proy / "04_registros" / f"comentarios{SUF}.json")
    if FORENSE_DIR.exists():
        shutil.rmtree(FORENSE_DIR)
    ids = [c["cid"] for c in coms]
    if a.muestra and a.muestra < len(ids):
        ids = set(random.Random(a.semilla).sample(ids, a.muestra))
        coms = [c for c in coms if c["cid"] in ids]
    n = max(1, min(a.lotes, 5))
    plantilla = (SKILL_DIR / "references" / "prompt_subagente_comentarios.md").read_text(encoding="utf-8")
    act = actores()
    for k in range(1, n + 1):
        sub = coms[k - 1::n]
        d = FORENSE_DIR / f"lote_{k}"
        d.mkdir(parents=True)
        # Al subagente NO se le dice el género del actor: así su juicio no se sesga hacia la hipótesis.
        lineas = [{"cid": c["cid"], "cargo": act[c["actor"]].get("cargo") or "candidatura", "texto": c["texto"]} for c in sub]
        # Partes de ≤120 comentarios: el subagente procesa y escribe una parte a la vez (evita saltos por contexto largo)
        partes = [lineas[i:i + 120] for i in range(0, len(lineas), 120)] or [[]]
        for j, parte in enumerate(partes, 1):
            (d / f"comentarios_parte_{j:02d}.jsonl").write_text(
                "\n".join(__import__("json").dumps(x, ensure_ascii=False) for x in parte), encoding="utf-8")
        escribir_json(d / "asignacion.json", {"lote": f"lote_{k}", "n": len(sub), "cids": [c["cid"] for c in sub]})
        (SALIDA_DIR / f"lote_{k}").mkdir(parents=True, exist_ok=True)
        (d / "INSTRUCCIONES.md").write_text(
            plantilla.replace("{{LOTE}}", f"lote_{k}").replace("{{N}}", str(len(sub))).replace("{{PARTES}}", str(len(partes)))
            .replace("{{ENTRADA}}", str(d))
            .replace("{{SALIDA}}", str(SALIDA_DIR / f"lote_{k}"))
            .replace("{{LIBRO_CODIGOS}}", str(SKILL_DIR / "references" / "libro_codigos.md")), encoding="utf-8")
        print(f"lote_{k}: {len(sub)} comentarios → {d / 'INSTRUCCIONES.md'}")
    bitacora(proy, "forense", "lotes_comentarios", lotes=n, comentarios=len(coms), muestra=bool(a.muestra), semilla=a.semilla)

elif a.accion == "consistencia":
    # Prueba test-retest: un subagente NUEVO reclasifica una muestra; se mide acuerdo y kappa de Cohen.
    import json
    dir_in = FORENSE_DIR / "consistencia"
    dir_out = SALIDA_DIR / "consistencia"
    clas = {}
    for f in SALIDA_DIR.glob("lote_*/clasificacion*.jsonl"):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                o = json.loads(ln); clas[str(o["cid"])] = o
    if not a.leer:
        coms = {c["cid"]: c for c in leer_json(proy / "04_registros" / f"comentarios{SUF}.json")}
        act = actores()
        muestra = random.Random(a.semilla).sample(sorted(clas), min(a.n, len(clas)))
        dir_in.mkdir(parents=True, exist_ok=True); dir_out.mkdir(parents=True, exist_ok=True)
        (dir_in / "comentarios_parte_01.jsonl").write_text("\n".join(json.dumps(
            {"cid": c, "cargo": act[coms[c]["actor"]].get("cargo") or "candidatura", "texto": coms[c]["texto"]}, ensure_ascii=False)
            for c in muestra), encoding="utf-8")
        escribir_json(dir_in / "asignacion.json", {"lote": "consistencia", "n": len(muestra), "cids": muestra, "semilla": a.semilla})
        plantilla = (SKILL_DIR / "references" / "prompt_subagente_comentarios.md").read_text(encoding="utf-8")
        (dir_in / "INSTRUCCIONES.md").write_text(plantilla.replace("{{LOTE}}", "consistencia").replace("{{N}}", str(len(muestra)))
            .replace("{{PARTES}}", "1").replace("{{ENTRADA}}", str(dir_in)).replace("{{SALIDA}}", str(dir_out))
            .replace("{{LIBRO_CODIGOS}}", str(SKILL_DIR / "references" / "libro_codigos.md")), encoding="utf-8")
        bitacora(proy, "forense", "consistencia_preparada", n=len(muestra), semilla=a.semilla)
        print(f"Muestra de {len(muestra)} → lanzar un subagente nuevo con: Lee y cumple {dir_in / 'INSTRUCCIONES.md'}")
        raise SystemExit(0)
    seg = {}
    for f in dir_out.glob("clasificacion*.jsonl"):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                o = json.loads(ln); seg[str(o["cid"])] = o

    def kappa(pares):
        n = len(pares)
        if not n:
            return None
        po = sum(x == y for x, y in pares) / n
        cats = {v for p_ in pares for v in p_}
        pe = sum((sum(x == c for x, _ in pares) / n) * (sum(y == c for _, y in pares) / n) for c in cats)
        return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0

    res = {}
    comunes = [c for c in seg if c in clas]
    for campo in ("sentimiento", "odio", "ataque_genero"):
        pares = [(str(clas[c].get(campo)), str(seg[c].get(campo))) for c in comunes]
        res[campo] = {"n": len(pares), "pct_acuerdo": pct(sum(x == y for x, y in pares), len(pares)), "kappa_cohen": kappa(pares)}
    escribir_json(proy / "08_auditoria" / f"consistencia{SUF}.json", res)
    bitacora(proy, "forense", "consistencia_resultado", **{k: v["pct_acuerdo"] for k, v in res.items()},
             kappas={k: v["kappa_cohen"] for k, v in res.items()})
    for k, v in res.items():
        print(f"{k}: acuerdo {v['pct_acuerdo']}% · kappa {v['kappa_cohen']} (n={v['n']})")

elif a.accion == "auditoria":
    import json
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    xlsx = proy / "08_auditoria" / f"auditoria_comentarios{SUF}.xlsx"
    H = ["acuerdo_sentimiento (si/no)", "acuerdo_odio (si/no)", "acuerdo_ataque_genero (si/no)", "comentario_auditora"]
    if a.leer:
        ws = load_workbook(xlsx).active
        cab = [c.value for c in ws[1]]
        res = {}
        for col in H[:3]:
            i = cab.index(col)
            v = [str(r[i].value).strip().lower() for r in ws.iter_rows(min_row=2) if r[i].value not in (None, "")]
            res[col.split(" ")[0]] = {"revisados": len(v), "pct_acuerdo": pct(sum(x in ("si", "sí", "s", "yes") for x in v), len(v))}
        escribir_json(proy / "08_auditoria" / f"acuerdo_comentarios{SUF}.json", res)
        bitacora(proy, "forense", "acuerdo_humano_comentarios", **{k: v["pct_acuerdo"] for k, v in res.items()})
        for k, v in res.items():
            print(f"{k}: {v['pct_acuerdo']}% ({v['revisados']} revisados)")
        raise SystemExit(0)
    coms = {c["cid"]: c for c in leer_json(proy / "04_registros" / f"comentarios{SUF}.json")}
    clas = {}
    for f in SALIDA_DIR.glob("lote_*/clasificacion*.jsonl"):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                o = json.loads(ln); clas[str(o["cid"])] = o
    rng = random.Random(a.semilla)
    muestra = []
    for g in ("F", "M"):  # mitad y mitad; se sobrerrepresentan los marcados como odio o género para auditarlos
        ids = [c for c in clas if coms.get(c, {}).get("genero_actor") == g]
        marcados = [c for c in ids if clas[c].get("odio") or clas[c].get("ataque_genero")]
        resto = [c for c in ids if c not in marcados]
        k = a.n // 2
        sel = rng.sample(marcados, min(len(marcados), k // 3))
        sel += rng.sample(resto, min(len(resto), k - len(sel)))
        muestra += sel
    rng.shuffle(muestra)
    wb = Workbook(); ws = wb.active; ws.title = "Auditoria"
    cols = ["cid", "texto", "sentimiento", "odio", "ataque_genero", "narrativas", "nota_subagente"] + H
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="C0392B" if c.value in H else "5B2A86")
    for cid in muestra:  # sin cuenta ni género del actor: auditoría también ciega
        o = clas[cid]
        ws.append([cid, coms[cid]["texto"], o.get("sentimiento"), o.get("odio"), o.get("ataque_genero"),
                   ", ".join(o.get("narrativas") or []), o.get("nota")] + [""] * len(H))
    for col, w in zip("ABCDEFGHIJK", [22, 70, 12, 8, 12, 12, 30, 14, 12, 16, 40]):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(xlsx)
    bitacora(proy, "forense", "muestra_auditoria_comentarios", n=len(muestra), semilla=a.semilla)
    print(f"Muestra de {len(muestra)} comentarios (mitad de cuentas de mujeres y mitad de hombres, ciega): {xlsx}")

else:  # consolidar
    import json
    met = leer_json(res_dir / f"forense_metricas{SUF}.json")
    coms = {c["cid"]: c for c in leer_json(proy / "04_registros" / f"comentarios{SUF}.json")}
    clas, cobertura, problemas = {}, [], []
    for asig_f in sorted(FORENSE_DIR.glob("lote_*/asignacion.json")):
        asig = leer_json(asig_f)
        hechos = {}
        for f in sorted((SALIDA_DIR / asig["lote"]).glob("clasificacion*.jsonl")):
            for ln in f.read_text(encoding="utf-8").splitlines():
                if not ln.strip():
                    continue
                try:
                    o = json.loads(ln)
                    hechos[str(o["cid"])] = o
                except Exception:
                    problemas.append({"lote": asig["lote"], "linea": ln[:120]})
        validos = [c for c in asig["cids"] if c in hechos]
        extra = set(hechos) - set(asig["cids"])
        clas.update({c: hechos[c] for c in validos})
        cobertura.append({"lote": asig["lote"], "asignados": asig["n"], "clasificados": len(validos),
                          "pct": pct(len(validos), asig["n"]), "fuera_de_asignacion": len(extra)})

    grupos = defaultdict(lambda: Counter())
    por_actor = defaultdict(lambda: Counter())
    tempranos = defaultdict(lambda: Counter())
    narr = defaultdict(Counter)
    for cid, o in clas.items():
        c = coms.get(cid)
        if not c:
            continue
        g, h = c["genero_actor"], c["actor"]
        for dest in (grupos[g], por_actor[h]):
            dest["n"] += 1
            dest["negativo"] += o.get("sentimiento") == "negativo"
            dest["odio"] += bool(o.get("odio"))
            dest["ataque_genero"] += bool(o.get("ataque_genero"))
        if c["latencia_s"] is not None and 0 <= c["latencia_s"] <= met["ventana_s"]:
            tempranos[g]["n"] += 1
            tempranos[g]["negativo"] += o.get("sentimiento") == "negativo"
        for cod in o.get("narrativas") or []:
            narr[g][cod] += 1

    def resumen(cn):
        return {"n": cn["n"], "pct_negativo": pct(cn["negativo"], cn["n"]), "pct_odio": pct(cn["odio"], cn["n"]),
                "pct_ataque_genero": pct(cn["ataque_genero"], cn["n"])}

    for t in met["actores"]:
        t.update({f"clas_{k}": v for k, v in resumen(por_actor[t["tiktok"]]).items()})
    out = {**met, "cobertura_clasificacion": cobertura, "problemas": problemas,
           "por_genero": {g: resumen(c) for g, c in grupos.items()},
           "tempranos_por_genero": {g: {"n": c["n"], "pct_negativo": pct(c["negativo"], c["n"])} for g, c in tempranos.items()},
           "narrativas_en_comentarios": {g: dict(c.most_common()) for g, c in narr.items()}}
    escribir_json(res_dir / f"forense{SUF}.json", out)

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook(); wb.remove(wb.active)

    def hoja(nombre, filas):
        ws = wb.create_sheet(nombre[:31])
        if not filas:
            return
        cols = list(filas[0].keys())
        ws.append(cols)
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="5B2A86")
        for f in filas:
            ws.append([", ".join(map(str, v)) if isinstance(v, (list, set, tuple)) else v for v in (f.get(k) for k in cols)])
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions

    hoja("Actores", met["actores"])
    hoja("Por genero", [{"genero": g, **v, "tempranos_n": out["tempranos_por_genero"].get(g, {}).get("n"),
                         "tempranos_pct_negativo": out["tempranos_por_genero"].get(g, {}).get("pct_negativo")}
                        for g, v in out["por_genero"].items()])
    hoja("Comentarios", [{**{k: c[k] for k in ("cid", "actor", "genero_actor", "partido_actor", "autor", "fecha", "latencia_s", "likes", "texto")},
                          **{k: (clas.get(cid) or {}).get(k) for k in ("sentimiento", "odio", "ataque_genero", "narrativas", "idioma")}}
                         for cid, c in coms.items()])
    hoja("Copypaste", met["copypaste"])
    hoja("Comentaristas cruzados", met["comentaristas_cruzados"])
    hoja("Palabras", [{"genero": g, "palabra": w, "n": n} for g, lst in met["palabras_por_genero"].items() for w, n in lst])
    hoja("Cobertura", cobertura)
    wb.save(res_dir / f"forense{SUF}.xlsx")
    bitacora(proy, "forense", "consolidado", clasificados=len(clas), comentarios=len(coms),
             por_genero={g: v["pct_negativo"] for g, v in out["por_genero"].items()})
    print(f"Clasificados {len(clas)} de {len(coms)} comentarios")
    for g, v in out["por_genero"].items():
        print(f"  Actores {g}: n={v['n']}  negativo {v['pct_negativo']}%  odio {v['pct_odio']}%  ataque de género {v['pct_ataque_genero']}%")
    for c in cobertura:
        print(f"  {c['lote']}: {c['clasificados']}/{c['asignados']} ({c['pct']}%)")
    print(f"Excel: {res_dir / f'forense{SUF}.xlsx'}")
