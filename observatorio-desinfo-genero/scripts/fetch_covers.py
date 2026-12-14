"""Descarga las portadas (imagen fija) de los videos incluidos y detecta imágenes reutilizadas entre cuentas.

Sirve para el análisis visual (los subagentes pueden VER la portada) y para una señal objetiva de red:
la misma imagen o rostro en cuentas distintas, medida con huella perceptual (pHash). Los enlaces de
portada caducan en horas, así que conviene correrlo apenas termina la recolección.
Salida: 02_media/portadas/<id>.jpg, 02_media/portadas/huellas.json y una señal en 07_resultados/portadas_reutilizadas.json
"""
import json
import urllib.request
from itertools import combinations

from common import bitacora, escribir_json, items_crudos, parser, proyecto_path, registros

p = parser("Portadas y reutilización de imágenes")
p.add_argument("--umbral", type=int, default=8, help="Distancia de Hamming máxima entre pHash para considerar 'misma imagen'")
a = p.parse_args()
proy = proyecto_path(a.proyecto)

import imagehash
from PIL import Image

items, _ = items_crudos(proy)
incluidos = {r["id"]: r for r in registros(proy, solo_incluidos=True)}
dest = proy / "02_media" / "portadas"
dest.mkdir(parents=True, exist_ok=True)
huellas, ok, fallos = {}, 0, 0
for vid in incluidos:
    vm = (items.get(vid) or {}).get("videoMeta") or {}
    url = vm.get("originalCoverUrl") or vm.get("coverUrl")
    f = dest / f"{vid}.jpg"
    if not f.exists() and url:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.tiktok.com/"})
            data = urllib.request.urlopen(req, timeout=30).read()
            f.write_bytes(data)
            # normalizar a JPG legible (algunas portadas vienen en webp/heic)
            Image.open(f).convert("RGB").save(f, "JPEG", quality=88)
            ok += 1
        except Exception:
            fallos += 1
            f.unlink(missing_ok=True)
            continue
    if f.exists():
        try:
            huellas[vid] = str(imagehash.phash(Image.open(f)))
        except Exception:
            pass

escribir_json(dest / "huellas.json", huellas)
autor = {vid: (incluidos[vid].get("autor") or {}).get("usuario") for vid in huellas}
pares = []
for x, y in combinations(sorted(huellas), 2):
    if autor[x] != autor[y]:
        d = imagehash.hex_to_hash(huellas[x]) - imagehash.hex_to_hash(huellas[y])
        if d <= a.umbral:
            pares.append({"ids": [x, y], "cuentas": [autor[x], autor[y]], "distancia": int(d)})
grupos = []
for pr in pares:
    for g in grupos:
        if set(pr["ids"]) & g["ids"]:
            g["ids"] |= set(pr["ids"]); g["cuentas"] |= set(pr["cuentas"]); break
    else:
        grupos.append({"ids": set(pr["ids"]), "cuentas": set(pr["cuentas"])})
salida = [{"ids": sorted(g["ids"]), "cuentas": sorted(g["cuentas"]), "n_cuentas": len(g["cuentas"])} for g in grupos]
escribir_json(proy / "07_resultados" / "portadas_reutilizadas.json",
              {"umbral_hamming": a.umbral, "grupos": salida,
               "advertencia": "Imagen casi idéntica en cuentas distintas: señal de red o de reutilización de contenido; puede ser también un meme o una plantilla. Revisar a mano."})
bitacora(proy, "4-media", "portadas", descargadas=ok, fallos=fallos, con_huella=len(huellas), grupos_reutilizados=len(salida))
print(f"Portadas: {ok} nuevas, {fallos} fallos, {len(huellas)} con huella · grupos de imagen reutilizada entre cuentas: {len(salida)}")
for g in salida[:10]:
    print(f"  {g['n_cuentas']} cuentas: {g['cuentas']}")
