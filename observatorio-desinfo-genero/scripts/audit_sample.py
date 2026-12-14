"""Muestra aleatoria (semilla registrada) para auditoría humana y cálculo de acuerdo.

1) Sin --leer: crea 08_auditoria/muestra_auditoria.xlsx con el registro original al lado de la
   clasificación del subagente y columnas vacías para que la usuaria marque acuerdo.
2) Con --leer: lee lo que la usuaria marcó y calcula % de acuerdo por dimensión.
"""
import random

from common import bitacora, escribir_json, leer_json, parser, proyecto_path, registros

p = parser("Muestra de auditoría humana")
p.add_argument("--n", type=int, default=20)
p.add_argument("--semilla", type=int, default=7)
p.add_argument("--leer", action="store_true")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
xlsx = proy / "08_auditoria" / "muestra_auditoria.xlsx"
COLS_H = ["acuerdo_relevancia (si/no)", "acuerdo_narrativas (si/parcial/no)", "acuerdo_emocion (si/no)",
          "acuerdo_tipo (si/no)", "comentario_auditora"]

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

if a.leer:
    ws = load_workbook(xlsx).active
    cab = [c.value for c in ws[1]]
    res = {}
    for col in COLS_H[:4]:
        i = cab.index(col)
        vals = [str(r[i].value).strip().lower() for r in ws.iter_rows(min_row=2) if r[i].value not in (None, "")]
        si = sum(v in ("si", "sí", "s", "yes") for v in vals)
        parcial = sum(v.startswith("parc") for v in vals)
        res[col.split(" ")[0]] = {"revisados": len(vals), "si": si, "parcial": parcial,
                                  "pct_acuerdo": round(100 * (si + 0.5 * parcial) / len(vals), 1) if vals else None}
    escribir_json(proy / "08_auditoria" / "acuerdo_humano.json", res)
    bitacora(proy, "6-auditoria", "acuerdo_humano", **{k: v["pct_acuerdo"] for k, v in res.items()},
             revisados=max(v["revisados"] for v in res.values()))
    for k, v in res.items():
        print(f"{k}: {v['pct_acuerdo']}% de acuerdo ({v['revisados']} revisados)")
    raise SystemExit(0)

analisis = {}
for f in (proy / "06_analisis").glob("lote_*/*.json"):
    if f.stem != "resumen_lote":
        try:
            analisis[f.stem] = leer_json(f)
        except Exception:
            pass
if not analisis:
    raise SystemExit("No hay análisis todavía.")
regs = {r["id"]: r for r in registros(proy)}
ids = sorted(analisis)
muestra = sorted(random.Random(a.semilla).sample(ids, min(a.n, len(ids))))

wb = Workbook()
ws = wb.active
ws.title = "Auditoria"
cols = ["id", "url", "texto", "transcripcion", "relevante", "narrativas", "citas", "emocion", "tipo_contenido",
        "blanco", "confianza", "notas_subagente"] + COLS_H
ws.append(cols)
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor="C0392B" if c.value in COLS_H else "5B2A86")
    c.alignment = Alignment(wrap_text=True, vertical="top")
for vid in muestra:
    an, r = analisis[vid], regs.get(vid, {})
    ws.append([vid, r.get("url"), r.get("texto"), ((r.get("transcripcion") or {}).get("texto") or "")[:3000],
               an.get("relevante"), ", ".join(f"{n.get('codigo')} {n.get('etiqueta','')}" for n in an.get("narrativas") or []),
               " | ".join(e.get("cita", "") for n in an.get("narrativas") or [] for e in n.get("evidencia") or []),
               (an.get("emociones") or {}).get("principal"), an.get("tipo_contenido"),
               f"{(an.get('blanco') or {}).get('tipo')}: {(an.get('blanco') or {}).get('nombre')}", an.get("confianza"),
               an.get("notas")] + [""] * len(COLS_H))
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
for col, w in zip("ABCDEFGHIJKLMNOPQ", [22, 28, 45, 60, 9, 30, 50, 14, 22, 25, 10, 35, 14, 16, 14, 14, 40]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "B2"
wb.save(xlsx)
bitacora(proy, "6-auditoria", "muestra_creada", n=len(muestra), de=len(ids), semilla=a.semilla, ids=muestra)
print(f"Muestra de {len(muestra)} de {len(ids)} análisis (semilla {a.semilla}): {xlsx}")
print("La usuaria completa las columnas rojas y luego: audit_sample.py --proyecto ... --leer")
