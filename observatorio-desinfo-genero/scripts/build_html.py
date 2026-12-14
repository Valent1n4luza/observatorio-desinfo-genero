"""Arma 09_reporte/reporte.html: panel visual autocontenido (sin internet) con resumen.json + reportes ES/EN.

Los números salen SOLO de resumen.json; la prosa de reporte_es.md / reporte_en.md. Funciona offline y
se puede abrir con doble clic.
"""
import html
import json
import re

from common import SKILL_DIR, bitacora, leer_json, parser, proyecto_path

p = parser("Genera reporte HTML")
a = p.parse_args()
proy = proyecto_path(a.proyecto)
resumen = leer_json(proy / "07_resultados" / "resumen.json")
coord_f = proy / "07_resultados" / "coordinacion.json"
coord = leer_json(coord_f) if coord_f.exists() else {"senales": []}
acuerdo_f = proy / "08_auditoria" / "acuerdo_humano.json"
acuerdo = leer_json(acuerdo_f) if acuerdo_f.exists() else None


def md(texto: str) -> str:
    """Markdown mínimo → HTML (títulos, listas, negrita, cursiva, enlaces, citas, párrafos)."""
    out, lista = [], False
    for linea in texto.splitlines():
        l = html.escape(linea)
        l = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", l)
        l = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", l)
        l = re.sub(r"\[(.+?)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', l)
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        es_item = re.match(r"^\s*[-*]\s+(.*)", l)
        if lista and not es_item:
            out.append("</ul>"); lista = False
        if m:
            n = min(len(m.group(1)) + 1, 5)
            out.append(f"<h{n}>{m.group(2)}</h{n}>")
        elif es_item:
            if not lista:
                out.append("<ul>"); lista = True
            out.append(f"<li>{es_item.group(1)}</li>")
        elif l.startswith("&gt;"):
            out.append(f"<blockquote>{l[4:].strip()}</blockquote>")
        elif l.strip():
            out.append(f"<p>{l}</p>")
    if lista:
        out.append("</ul>")
    return "\n".join(out)


textos = {}
for idioma in ("es", "en"):
    f = proy / "09_reporte" / f"reporte_{idioma}.md"
    textos[idioma] = md(f.read_text(encoding="utf-8")) if f.exists() else ""

plantilla = (SKILL_DIR / "assets" / "report_template.html").read_text(encoding="utf-8")
datos = {"resumen": resumen, "coordinacion": coord.get("senales", [])[:40], "acuerdo": acuerdo, "textos": textos}
salida = plantilla.replace("__TITULO__", html.escape(resumen.get("escenario", "Observatorio"))).replace(
    "__DATOS__", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/"))
out = proy / "09_reporte" / "reporte.html"
out.write_text(salida, encoding="utf-8")
bitacora(proy, "7-reporte", "html_generado", archivo="09_reporte/reporte.html",
         con_texto_es=bool(textos["es"]), con_texto_en=bool(textos["en"]))
print(f"Reporte HTML: {out}")
