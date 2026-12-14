"""Consolida los análisis de los subagentes, verifica citas, mide cobertura y genera Excel + resumen.json.

Correr DESPUÉS de coordination.py (si se quiere incluir esa hoja). No reanaliza contenido: solo cuenta,
valida y cruza lo que los subagentes escribieron contra los registros originales.
"""
import difflib
import re
from collections import Counter, defaultdict

from common import bitacora, escribir_json, leer_bitacora, leer_json, parser, proyecto_path, registros
from filtro import normalizar

p = parser("Consolida análisis")
a = p.parse_args()
proy = proyecto_path(a.proyecto)

NARR = {"N01": "Incompetencia / no apta", "N02": "Sexualización y cuerpo", "N03": "Moralidad y vida privada",
        "N04": "Identidad de género cuestionada", "N05": "\"Ideología de género\" y niñez",
        "N06": "Derechos reproductivos con falsedades", "N07": "Feminismo como amenaza o conspiración",
        "N08": "Personas trans como amenaza", "N09": "Títere / controlada", "N10": "Negación de la violencia de género",
        "N11": "Ilegitimidad electoral con marco de género", "N12": "Interseccional", "N13": "Amenaza e incitación",
        "N14": "Edadismo y capacidad cognitiva", "N15": "Criminalización y corrupción",
        "N16": "Violencia vicaria digital", "N17": "Insulto misógino genérico", "N18": "LGBTIQ+fobia",
        "N19": "Deshumanización por acusación de ser IA", "N99": "Emergente"}
REQUERIDOS = ["id", "relevante", "narrativas", "tipo_contenido", "emociones", "confianza"]

todos = {r["id"]: r for r in registros(proy)}
incluidos = [r for r in todos.values() if r["filtro"]["estado"] == "incluido"]


def limpio(t):
    return re.sub(r"[^a-z0-9 ]", "", normalizar(t))


def verificar(cita, reg):
    fuentes = [reg.get("texto") or "", " ".join(reg.get("hashtags") or []), ((reg.get("transcripcion") or {}).get("texto") or "")]
    fuentes += [c.get("texto") or "" for c in reg.get("comentarios") or []]
    base = limpio(" ".join(fuentes))
    c = limpio(cita)
    if not c.strip():
        return "vacia", 0.0
    if c in base:
        return "verificada", 1.0
    wc, wb = c.split(), base.split()
    mejor = 0.0
    n = len(wc)
    for i in range(0, max(1, len(wb) - n + 1)):
        r = difflib.SequenceMatcher(None, wc, wb[i:i + n]).ratio()
        if r > mejor:
            mejor = r
            if r > 0.95:
                break
    return ("aproximada" if mejor >= 0.8 else "no_encontrada"), round(mejor, 2)


# --- Leer asignaciones y análisis
cobertura, analisis, problemas, citas = [], {}, [], []
for asig_f in sorted((proy / "05_lotes").glob("lote_*/asignacion.json")):
    asig = leer_json(asig_f)
    lote = asig["lote"]
    out = proy / "06_analisis" / lote
    escritos = {f.stem: f for f in out.glob("*.json")} if out.exists() else {}
    validos = completos = 0
    for vid in asig["ids"]:
        f = escritos.get(vid)
        if not f:
            problemas.append({"lote": lote, "id": vid, "problema": "sin análisis (el subagente no escribió el archivo)"})
            continue
        try:
            an = leer_json(f)
        except Exception as e:
            problemas.append({"lote": lote, "id": vid, "problema": f"JSON inválido: {e}"}); continue
        falt = [k for k in REQUERIDOS if k not in an]
        if falt or str(an.get("id")) != vid:
            problemas.append({"lote": lote, "id": vid, "problema": f"esquema incompleto: faltan {falt}" if falt else "id no coincide"})
            if falt:
                continue
        validos += 1
        completos += bool(an.get("leido_completo"))
        an["lote"] = lote
        analisis[vid] = an
        for nar in an.get("narrativas") or []:
            for ev in nar.get("evidencia") or []:
                estado, score = verificar(ev.get("cita", ""), todos[vid])
                citas.append({"id": vid, "lote": lote, "codigo": nar.get("codigo"), "fuente": ev.get("fuente"),
                              "cita": ev.get("cita"), "traduccion_es": ev.get("traduccion_es"), "estado": estado, "similitud": score})
    extras = sorted(set(escritos) - set(asig["ids"]) - {"resumen_lote"})
    for e in extras:
        problemas.append({"lote": lote, "id": e, "problema": "análisis de un registro NO asignado a este lote"})
    cobertura.append({"lote": lote, "asignados": asig["n"], "analizados_validos": validos, "leidos_completos": completos,
                      "faltantes": asig["n"] - validos, "pct": round(100 * validos / asig["n"], 1) if asig["n"] else 0,
                      "resumen_lote": (out / "resumen_lote.md").exists()})

if not cobertura:
    raise SystemExit("No hay lotes. Corre make_batches.py y los subagentes primero.")

# --- Agregados
rel = [an for an in analisis.values() if an.get("relevante")]
nrel = len(rel)


def pct(x, base):
    return round(100 * x / base, 1) if base else 0.0


cnt_n = Counter(n.get("codigo") for an in rel for n in an.get("narrativas") or [] if n.get("codigo"))
alcance = defaultdict(int)
for an in rel:
    vistas = (todos[an["id"]].get("metricas") or {}).get("reproducciones") or 0
    for c in {n.get("codigo") for n in an.get("narrativas") or []}:
        alcance[c] += vistas
por_postura = defaultdict(Counter)
for an in rel:
    for c in {n.get("codigo") for n in an.get("narrativas") or []}:
        por_postura[c][an.get("postura_autor") or "sin_dato"] += 1
narrativas = [{"codigo": c, "etiqueta": NARR.get(c, c), "n": k, "pct_relevantes": pct(k, nrel),
               "promueve": por_postura[c]["promueve"], "desmiente": por_postura[c]["desmiente"],
               "otras_posturas": k - por_postura[c]["promueve"] - por_postura[c]["desmiente"],
               "reproducciones": alcance[c],
               "ejemplos": [x["id"] for x in rel if c in {n.get("codigo") for n in x.get("narrativas") or []}][:5]}
              for c, k in cnt_n.most_common()]
emo = Counter((an.get("emociones") or {}).get("principal") for an in rel)
emo_sec = Counter(e for an in rel for e in (an.get("emociones") or {}).get("secundarias") or [])
tipos = Counter(an.get("tipo_contenido") for an in analisis.values())
blancos_t = Counter((an.get("blanco") or {}).get("tipo") for an in rel)
blancos_n = Counter((an.get("blanco") or {}).get("nombre") for an in rel
                    if (an.get("blanco") or {}).get("es_publico") and (an.get("blanco") or {}).get("nombre"))
recursos = Counter(r for an in rel for r in an.get("recursos") or [])
postura = Counter(an.get("postura_autor") for an in rel)
confianza = Counter(an.get("confianza") for an in analisis.values())
emergentes = [{"id": an["id"], "descripcion": an.get("narrativa_emergente")} for an in rel if an.get("narrativa_emergente")]
por_semana = defaultdict(lambda: Counter())
for an in rel:
    f = (todos[an["id"]].get("fecha_publicacion") or "")[:10]
    if f:
        import datetime as dt
        d = dt.date.fromisoformat(f)
        semana = (d - dt.timedelta(days=d.weekday())).isoformat()
        for c in {n.get("codigo") for n in an.get("narrativas") or []}:
            por_semana[semana][c] += 1
comentarios = Counter((an.get("respuesta_comentarios") or {}).get("emocion_predominante") for an in rel
                      if (an.get("respuesta_comentarios") or {}).get("analizado"))
est_citas = Counter(c["estado"] for c in citas)

coord_f = proy / "07_resultados" / "coordinacion.json"
coord = leer_json(coord_f) if coord_f.exists() else None
log = leer_bitacora(proy)
recol = [l for l in log if l.get("accion") == "recoleccion_terminada"]
transc = [l for l in log if l.get("accion") == "transcripcion"]

resumen = {
    "escenario": proy.name,
    "embudo": {
        "registros_unicos": len(todos),
        "incluidos_filtro": len(incluidos),
        "excluidos_filtro": len(todos) - len(incluidos),
        "con_transcripcion": sum(1 for r in todos.values() if r.get("transcripcion")),
        "asignados_a_lotes": sum(c["asignados"] for c in cobertura),
        "analizados_validos": len(analisis),
        "leidos_completos": sum(c["leidos_completos"] for c in cobertura),
        "relevantes": nrel,
        "pct_analizado_de_incluidos": pct(len(analisis), len(incluidos)),
    },
    "cobertura_por_lote": cobertura,
    "problemas": problemas,
    "citas": {"total": len(citas), **dict(est_citas), "pct_verificadas": pct(est_citas["verificada"] + est_citas["aproximada"], len(citas))},
    "narrativas": narrativas,
    "narrativas_emergentes": emergentes,
    "emociones": [{"emocion": e, "n": k, "pct_relevantes": pct(k, nrel)} for e, k in emo.most_common() if e],
    "emociones_secundarias": [{"emocion": e, "n": k} for e, k in emo_sec.most_common()],
    "tipo_contenido": [{"tipo": t, "n": k, "pct_analizados": pct(k, len(analisis))} for t, k in tipos.most_common() if t],
    "blancos_tipo": [{"tipo": t, "n": k} for t, k in blancos_t.most_common() if t],
    "blancos_publicos": [{"nombre": t, "n": k} for t, k in blancos_n.most_common(20)],
    "recursos": [{"recurso": t, "n": k, "pct_relevantes": pct(k, nrel)} for t, k in recursos.most_common()],
    "postura_autor": [{"postura": t, "n": k} for t, k in postura.most_common() if t],
    "confianza": dict(confianza),
    "respuesta_comentarios": [{"emocion": e, "n": k} for e, k in comentarios.most_common() if e],
    "narrativas_por_semana": {s: dict(c) for s, c in sorted(por_semana.items())},
    "coordinacion": {"n_senales": len(coord["senales"]), "por_tipo": dict(Counter(s["tipo"] for s in coord["senales"])),
                     "advertencia": coord["advertencia"]} if coord else None,
    "metodologia": {
        "recolecciones": [{k: l.get(k) for k in ("fecha", "run_id", "items", "errores", "costo_usd", "actor_build")} for l in recol],
        "costo_total_usd": round(sum(l.get("costo_usd") or 0 for l in recol), 4),
        "transcripcion": transc[-1] if transc else None,
        "lotes": next((l for l in reversed(log) if l.get("accion") == "lotes_creados"), None),
        "filtro": next((l.get("filtro") for l in reversed(log) if l.get("accion") == "registros_preparados"), None),
    },
}
escribir_json(proy / "07_resultados" / "resumen.json", resumen)
escribir_json(proy / "08_auditoria" / "verificacion_citas.json", citas)
escribir_json(proy / "08_auditoria" / "problemas_cobertura.json", problemas)

# --- Excel
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

wb = Workbook()
HEAD = PatternFill("solid", fgColor="5B2A86")


def hoja(nombre, cols, filas, anchos=None):
    ws = wb.create_sheet(nombre[:31])
    ws.append(cols)
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), HEAD, Alignment(wrap_text=True, vertical="top")
    for f in filas:
        ws.append([", ".join(map(str, v)) if isinstance(v, (list, tuple, set)) else v for v in f])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i, w in enumerate(anchos or [18] * len(cols), 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    return ws


wb.remove(wb.active)
filas = []
for vid, r in sorted(todos.items()):
    an = analisis.get(vid, {})
    m = r.get("metricas") or {}
    filas.append([vid, r.get("url"), (r.get("fecha_publicacion") or "")[:16], (r.get("autor") or {}).get("usuario"),
                  (r.get("autor") or {}).get("seguidores"), m.get("reproducciones"), m.get("likes"), m.get("compartidos"),
                  m.get("comentarios"), (r.get("texto") or "")[:500], r.get("hashtags"),
                  ((r.get("transcripcion") or {}).get("texto") or "")[:1500], (r.get("transcripcion") or {}).get("idioma"),
                  r["filtro"]["estado"], r["filtro"].get("motivo"), an.get("lote"), an.get("relevante"),
                  [n.get("codigo") for n in an.get("narrativas") or []], an.get("tipo_contenido"),
                  (an.get("blanco") or {}).get("tipo"), (an.get("blanco") or {}).get("nombre"),
                  (an.get("emociones") or {}).get("principal"), (an.get("emociones") or {}).get("intensidad"),
                  an.get("recursos"), an.get("postura_autor"), an.get("confianza"), an.get("notas"),
                  r.get("origen_busquedas")])
hoja("Registros", ["id", "url", "fecha", "cuenta", "seguidores", "reproducciones", "likes", "compartidos", "comentarios",
                   "texto", "hashtags", "transcripcion", "idioma", "filtro", "motivo_exclusion", "lote", "relevante",
                   "narrativas", "tipo_contenido", "blanco_tipo", "blanco_nombre", "emocion", "intensidad", "recursos",
                   "postura", "confianza", "notas", "busquedas_origen"], filas,
     [22, 30, 16, 18, 11, 13, 10, 11, 11, 50, 25, 60, 8, 10, 22, 8, 9, 14, 22, 14, 20, 14, 9, 25, 11, 10, 40, 25])
hoja("Narrativas", ["codigo", "narrativa", "n", "% de relevantes", "promueve", "desmiente", "otras", "reproducciones sumadas", "ids ejemplo"],
     [[n["codigo"], n["etiqueta"], n["n"], n["pct_relevantes"], n["promueve"], n["desmiente"], n["otras_posturas"],
       n["reproducciones"], n["ejemplos"]] for n in narrativas],
     [9, 40, 8, 14, 10, 10, 8, 20, 60])
hoja("Emociones", ["emocion principal", "n", "% de relevantes"],
     [[e["emocion"], e["n"], e["pct_relevantes"]] for e in resumen["emociones"]], [22, 8, 14])
hoja("Tipo y blancos", ["dimension", "valor", "n"],
     [["tipo_contenido", t["tipo"], t["n"]] for t in resumen["tipo_contenido"]] +
     [["blanco_tipo", b["tipo"], b["n"]] for b in resumen["blancos_tipo"]] +
     [["blanco_publico", b["nombre"], b["n"]] for b in resumen["blancos_publicos"]] +
     [["recurso", x["recurso"], x["n"]] for x in resumen["recursos"]], [16, 40, 8])
hoja("Citas verificadas", ["id", "lote", "narrativa", "fuente", "cita", "traduccion_es", "estado", "similitud"],
     [[c["id"], c["lote"], c["codigo"], c["fuente"], c["cita"], c["traduccion_es"], c["estado"], c["similitud"]] for c in citas],
     [22, 8, 9, 12, 60, 50, 14, 9])
hoja("Cobertura", ["lote", "asignados", "analizados validos", "leidos completos", "faltantes", "%", "resumen_lote"],
     [[c["lote"], c["asignados"], c["analizados_validos"], c["leidos_completos"], c["faltantes"], c["pct"], c["resumen_lote"]]
      for c in cobertura] + [[]] + [["EMBUDO", k, v] for k, v in resumen["embudo"].items()] + [[]] +
     [["PROBLEMA", x["lote"], x["id"], x["problema"]] for x in problemas], [16, 22, 18, 16, 10, 8, 50])
if coord:
    hoja("Coordinacion", ["tipo", "fuerza", "detalle", "cuentas", "ids"],
         [[s["tipo"], s["fuerza"], s["detalle"], s["cuentas"], s["ids"]] for s in coord["senales"]], [20, 9, 70, 40, 60])
hoja("Metodologia (bitacora)", ["fecha", "fase", "accion", "detalle"],
     [[l.get("fecha"), l.get("fase"), l.get("accion"),
       "; ".join(f"{k}={v}" for k, v in l.items() if k not in ("fecha", "fase", "accion"))] for l in log], [24, 16, 24, 120])
xlsx = proy / "07_resultados" / "observatorio.xlsx"
wb.save(xlsx)

bitacora(proy, "6-consolidacion", "consolidado", analizados=len(analisis), relevantes=nrel, problemas=len(problemas),
         citas=len(citas), citas_no_encontradas=est_citas["no_encontrada"])
e = resumen["embudo"]
print(f"Embudo: {e['registros_unicos']} únicos → {e['incluidos_filtro']} incluidos → {e['asignados_a_lotes']} asignados → "
      f"{e['analizados_validos']} analizados ({e['pct_analizado_de_incluidos']}% de incluidos) → {e['relevantes']} relevantes")
for c in cobertura:
    print(f"  {c['lote']}: {c['analizados_validos']}/{c['asignados']} ({c['pct']}%)")
print(f"Citas: {len(citas)}  verificadas {est_citas['verificada']}, aproximadas {est_citas['aproximada']}, "
      f"NO encontradas {est_citas['no_encontrada']}")
if problemas:
    print(f"⚠ {len(problemas)} problemas de cobertura (ver 08_auditoria/problemas_cobertura.json)")
print(f"Excel: {xlsx}")
