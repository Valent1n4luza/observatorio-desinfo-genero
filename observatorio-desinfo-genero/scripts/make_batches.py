"""Reparte los registros incluidos en N lotes (máx. 5), uno por subagente.

Cada lote recibe copias de SUS registros, un asignacion.json con la lista exacta de IDs y un
INSTRUCCIONES.md listo para pasar al subagente. Opcional: muestra aleatoria con semilla registrada.
"""
import random
import shutil

from common import SKILL_DIR, bitacora, escribir_json, parser, proyecto_path, registros

p = parser("Crea lotes para subagentes")
p.add_argument("--lotes", type=int, default=5)
p.add_argument("--muestra", type=int, default=0, help="Tomar solo M registros al azar (0 = todos)")
p.add_argument("--semilla", type=int, default=42)
p.add_argument("--prompt", default="prompt_subagente.md", help="Plantilla de instrucciones en references/ (p. ej. prompt_subagente_avatares.md)")
p.add_argument("--rehacer", action="store_true", help="Borra 05_lotes/ previos (06_analisis/ no se toca)")
a = p.parse_args()
if not 1 <= a.lotes <= 5:
    raise SystemExit("Entre 1 y 5 lotes (regla del escenario: máximo 5 subagentes).")
proy = proyecto_path(a.proyecto)

lotes_dir = proy / "05_lotes"
previos = list(lotes_dir.glob("lote_*"))  # forense_* son de otro módulo y no se tocan
if previos:
    if not a.rehacer:
        raise SystemExit("Ya hay lotes en 05_lotes/. Usa --rehacer si la usuaria quiere rehacerlos.")
    for d in previos:
        shutil.rmtree(d)

regs = registros(proy, solo_incluidos=True)
total = len(regs)
if not regs:
    raise SystemExit("No hay registros incluidos. Corre prepare_records.py o revisa el filtro.")
ids = sorted(r["id"] for r in regs)
if a.muestra and a.muestra < total:
    ids = sorted(random.Random(a.semilla).sample(ids, a.muestra))

plantilla = (SKILL_DIR / "references" / a.prompt).read_text(encoding="utf-8")
codigos = SKILL_DIR / "references" / "libro_codigos.md"
escenario = proy / "00_escenario" / "escenario.md"
n = min(a.lotes, len(ids))
reparto = {k: ids[k - 1::n] for k in range(1, n + 1)}  # round-robin: lotes parejos

for k, lote_ids in reparto.items():
    d = lotes_dir / f"lote_{k}"
    (d / "registros").mkdir(parents=True)
    for vid in lote_ids:
        shutil.copy(proy / "04_registros" / f"{vid}.json", d / "registros" / f"{vid}.json")
    escribir_json(d / "asignacion.json", {"lote": f"lote_{k}", "n": len(lote_ids), "ids": lote_ids})
    salida = proy / "06_analisis" / f"lote_{k}"
    salida.mkdir(parents=True, exist_ok=True)
    instr = (plantilla.replace("{{LOTE}}", f"lote_{k}")
             .replace("{{N}}", str(len(lote_ids)))
             .replace("{{CARPETA_LOTE}}", str(d))
             .replace("{{CARPETA_SALIDA}}", str(salida))
             .replace("{{ESCENARIO}}", str(escenario))
             .replace("{{LIBRO_CODIGOS}}", str(codigos))
             .replace("{{PORTADAS}}", str(proy / "02_media" / "portadas")))
    (d / "INSTRUCCIONES.md").write_text(instr, encoding="utf-8")
    print(f"lote_{k}: {len(lote_ids)} registros → instrucciones en {d / 'INSTRUCCIONES.md'}")

bitacora(proy, "5-analisis", "lotes_creados", lotes=n, incluidos=total, asignados=len(ids),
         muestra=bool(a.muestra and a.muestra < total), semilla=a.semilla if a.muestra else None,
         por_lote={f"lote_{k}": len(v) for k, v in reparto.items()})
print(f"\n{len(ids)} de {total} registros incluidos asignados en {n} lotes" +
      (f" (muestra aleatoria, semilla {a.semilla})" if a.muestra and a.muestra < total else ""))
