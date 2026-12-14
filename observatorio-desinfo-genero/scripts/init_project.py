"""Crea la carpeta de un escenario nuevo con su estructura y plantillas."""
import re
import shutil

from common import BASE_DEFAULT, CARPETAS, SKILL_DIR, bitacora, parser

p = parser("Crea un escenario de monitoreo", proyecto=False)
p.add_argument("--nombre", required=True, help="Nombre corto, ej. eeuu-candidatas-2026")
p.add_argument("--pais", default="", help="País o contexto (se usa la plantilla de references/contextos si existe)")
p.add_argument("--base", default=str(BASE_DEFAULT))
a = p.parse_args()

slug = re.sub(r"[^a-z0-9-]+", "-", a.nombre.lower()).strip("-")
from pathlib import Path
proy = Path(a.base) / slug
if proy.exists():
    raise SystemExit(f"Ya existe {proy}. Para retomarlo, usa esa carpeta; no se sobrescribe nada.")

for c in CARPETAS:
    (proy / c).mkdir(parents=True)
plantillas = SKILL_DIR / "assets" / "plantillas"
for f in ["escenario.md", "parametros.json", "reglas.md"]:
    shutil.copy(plantillas / f, proy / "00_escenario" / f)

ctx = SKILL_DIR / "references" / "contextos" / f"{a.pais.lower()}.md"
if a.pais and ctx.exists():
    shutil.copy(ctx, proy / "00_escenario" / f"contexto_base_{a.pais.lower()}.md")

bitacora(proy, "1-escenario", "proyecto_creado", nombre=slug, pais=a.pais)
print(f"Escenario creado en: {proy}")
print("Siguiente: completar 00_escenario/escenario.md, parametros.json y reglas.md con la usuaria.")
