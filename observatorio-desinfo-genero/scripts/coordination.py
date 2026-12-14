"""Busca SEÑALES de comportamiento coordinado entre los registros incluidos (OSINT básico, replicable).

No prueba coordinación: marca patrones que merecen revisión humana. Umbrales en los argumentos, quedan en la bitácora.
Señales:
  1. texto_casi_identico: misma descripción/transcripción (Jaccard de shingles ≥ umbral) en cuentas distintas
  2. hashtags_identicos: misma combinación de ≥3 hashtags en ≥N cuentas distintas
  3. audio_compartido: mismo audio ORIGINAL (no tendencia general) usado por ≥N cuentas distintas
  4. rafaga_temporal: ≥N cuentas distintas publican con un hashtag común dentro de una ventana corta
  5. cuentas_repetidas: misma cuenta con muchas publicaciones en el conjunto
"""
import datetime as dt
import re
from collections import defaultdict
from itertools import combinations

from common import bitacora, escribir_json, parser, proyecto_path, registros
from filtro import normalizar

p = parser("Señales de coordinación")
p.add_argument("--jaccard", type=float, default=0.8)
p.add_argument("--min-cuentas", type=int, default=3)
p.add_argument("--ventana-min", type=int, default=60)
p.add_argument("--min-rafaga", type=int, default=5)
a = p.parse_args()
proy = proyecto_path(a.proyecto)
regs = registros(proy, solo_incluidos=True)


def autor(r):
    return (r.get("autor") or {}).get("usuario") or "?"


def shingles(t, k=4):
    w = re.findall(r"[a-z0-9]+", normalizar(t))
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def fecha(r):
    try:
        return dt.datetime.fromisoformat((r.get("fecha_publicacion") or "").replace("Z", "+00:00"))
    except ValueError:
        return None


senales = []

# 1. Texto casi idéntico
sh = {}
for r in regs:
    t = (r.get("texto") or "") + " " + ((r.get("transcripcion") or {}).get("texto") or "")
    s = shingles(t)
    if len(s) >= 5:
        sh[r["id"]] = s
por_id = {r["id"]: r for r in regs}
grupos, visto = [], set()
for x, y in combinations(sorted(sh), 2):
    if autor(por_id[x]) == autor(por_id[y]):
        continue
    j = len(sh[x] & sh[y]) / len(sh[x] | sh[y])
    if j >= a.jaccard:
        for g in grupos:
            if x in g or y in g:
                g.update([x, y]); break
        else:
            grupos.append({x, y})
for g in grupos:
    cuentas = sorted({autor(por_id[i]) for i in g})
    senales.append({"tipo": "texto_casi_identico", "fuerza": "media" if len(cuentas) < a.min_cuentas else "alta",
                    "ids": sorted(g), "cuentas": cuentas,
                    "detalle": f"{len(g)} publicaciones de {len(cuentas)} cuentas con texto ≥{a.jaccard:.0%} similar"})

# 2. Combinación idéntica de hashtags
combo = defaultdict(list)
for r in regs:
    hs = tuple(sorted({normalizar(h) for h in r.get("hashtags") or [] if h}))
    if len(hs) >= 3:
        combo[hs].append(r)
for hs, rs in combo.items():
    cuentas = sorted({autor(r) for r in rs})
    if len(cuentas) >= a.min_cuentas:
        senales.append({"tipo": "hashtags_identicos", "fuerza": "media", "ids": [r["id"] for r in rs], "cuentas": cuentas,
                        "detalle": f"Misma combinación de {len(hs)} hashtags: #{' #'.join(hs)}"})

# 3. Audio original compartido
audio = defaultdict(list)
for r in regs:
    au = r.get("audio") or {}
    if au.get("id") and au.get("original"):
        audio[au["id"]].append(r)
for aid, rs in audio.items():
    cuentas = sorted({autor(r) for r in rs})
    if len(cuentas) >= a.min_cuentas:
        fs = sorted(f for f in (fecha(r) for r in rs) if f)
        span = f", en {round((fs[-1]-fs[0]).total_seconds()/3600, 1)} h" if len(fs) > 1 else ""
        senales.append({"tipo": "audio_compartido", "fuerza": "media", "ids": [r["id"] for r in rs], "cuentas": cuentas,
                        "detalle": f"Audio original '{(rs[0].get('audio') or {}).get('nombre')}' usado por {len(cuentas)} cuentas{span}"})

# 4. Ráfagas temporales por hashtag
por_tag = defaultdict(list)
for r in regs:
    f = fecha(r)
    if f:
        for h in {normalizar(h) for h in r.get("hashtags") or [] if h}:
            por_tag[h].append((f, r))
ventana = dt.timedelta(minutes=a.ventana_min)
for h, lst in por_tag.items():
    lst.sort(key=lambda x: x[0])
    i = 0
    mejor = []
    for j in range(len(lst)):
        while lst[j][0] - lst[i][0] > ventana:
            i += 1
        bloque = lst[i:j + 1]
        if len({autor(r) for _, r in bloque}) > len({autor(r) for _, r in mejor}):
            mejor = bloque
    cuentas = sorted({autor(r) for _, r in mejor})
    if len(cuentas) >= a.min_rafaga:
        senales.append({"tipo": "rafaga_temporal", "fuerza": "baja" if len(cuentas) < 2 * a.min_rafaga else "media",
                        "ids": [r["id"] for _, r in mejor], "cuentas": cuentas,
                        "detalle": f"{len(cuentas)} cuentas publicaron con #{h} en {a.ventana_min} min "
                                   f"(desde {mejor[0][0].isoformat(timespec='minutes')})"})

# 5. Cuentas con muchas publicaciones
por_autor = defaultdict(list)
for r in regs:
    por_autor[autor(r)].append(r)
for c, rs in sorted(por_autor.items(), key=lambda x: -len(x[1])):
    if len(rs) >= max(3, len(regs) // 20):
        au = rs[0].get("autor") or {}
        senales.append({"tipo": "cuenta_repetida", "fuerza": "baja", "ids": [r["id"] for r in rs], "cuentas": [c],
                        "detalle": f"@{c}: {len(rs)} publicaciones en el conjunto; {au.get('seguidores')} seguidores, "
                                   f"{au.get('videos')} videos en total"})

# 6. Cuentas recién creadas (solo si la plataforma entrega la fecha de creación de la cuenta, p. ej. X)
nuevas = []
for r in regs:
    cc, f = (r.get("autor") or {}).get("cuenta_creada"), fecha(r)
    if cc and f:
        try:
            dias = (f.date() - dt.date.fromisoformat(cc)).days
        except ValueError:
            continue
        if 0 <= dias <= 90:
            nuevas.append((r, dias))
if nuevas:
    cuentas = sorted({autor(r) for r, _ in nuevas})
    con_fecha = sum(1 for r in regs if (r.get("autor") or {}).get("cuenta_creada"))
    senales.append({"tipo": "cuentas_nuevas", "fuerza": "media" if len(cuentas) >= a.min_cuentas else "baja",
                    "ids": [r["id"] for r, _ in nuevas], "cuentas": cuentas,
                    "detalle": f"{len(nuevas)} de {con_fecha} publicaciones ({round(100*len(nuevas)/con_fecha,1)}%) vienen de "
                               f"{len(cuentas)} cuentas creadas ≤90 días antes de publicar"})

resultado = {"umbrales": vars(a) | {"proyecto": str(proy)}, "n_registros": len(regs), "senales": senales,
             "advertencia": "Señales para revisión humana. Patrones similares ocurren de forma orgánica (tendencias, "
                            "audios virales, plantillas). No constituyen prueba de coordinación ni de automatización."}
escribir_json(proy / "07_resultados" / "coordinacion.json", resultado)
conteo = defaultdict(int)
for s in senales:
    conteo[s["tipo"]] += 1
bitacora(proy, "6-consolidacion", "coordinacion", senales=dict(conteo), umbrales={k: v for k, v in vars(a).items() if k != "proyecto"})
print(f"{len(senales)} señales en {len(regs)} registros: {dict(conteo)}")
for s in senales[:15]:
    print(f"  [{s['tipo']}/{s['fuerza']}] {s['detalle']}")
