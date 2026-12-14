"""Utilidades compartidas: rutas del proyecto, bitácora, lectura de .env, hashes."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

BASE_DEFAULT = Path(os.environ.get("OBSERVATORIO_DIR") or Path.home() / "Documents" / "Observatorio-Desinformacion-Genero")
SKILL_DIR = Path(__file__).resolve().parent.parent

CARPETAS = [
    "00_escenario", "01_crudo", "02_media", "03_transcripciones", "04_registros",
    "05_lotes", "06_analisis", "07_resultados", "08_auditoria", "09_reporte",
]

# Consolas de Windows: forzar UTF-8 para acentos.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def ahora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def parser(desc: str, proyecto: bool = True) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=desc)
    if proyecto:
        p.add_argument("--proyecto", required=True, help="Carpeta del escenario")
    return p


def proyecto_path(arg: str) -> Path:
    p = Path(arg)
    if not p.is_absolute() and not p.exists():
        p = BASE_DEFAULT / arg
    if not (p / "00_escenario").exists():
        sys.exit(f"ERROR: {p} no parece un escenario (falta 00_escenario/). Usa init_project.py.")
    return p


def bitacora(proyecto: Path, fase: str, accion: str, **datos) -> None:
    linea = {"fecha": ahora(), "fase": fase, "accion": accion, **datos}
    with open(proyecto / "bitacora.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(linea, ensure_ascii=False) + "\n")


def leer_bitacora(proyecto: Path) -> list[dict]:
    f = proyecto / "bitacora.jsonl"
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def leer_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def escribir_json(path: Path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def token_apify(proyecto: Path | None = None) -> str | None:
    if os.environ.get("APIFY_TOKEN"):
        return os.environ["APIFY_TOKEN"]
    candidatos = [BASE_DEFAULT / ".env"]
    if proyecto:
        candidatos.insert(0, proyecto.parent / ".env")
    for env in candidatos:
        if env.exists():
            for linea in env.read_text(encoding="utf-8").splitlines():
                if linea.strip().startswith("APIFY_TOKEN="):
                    return linea.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def parametros(proyecto: Path) -> dict:
    return leer_json(proyecto / "00_escenario" / "parametros.json")


def items_crudos(proyecto: Path) -> tuple[dict, list[dict]]:
    """Lee todos los datasets de 01_crudo/ (TikTok). Devuelve ({id: item}, errores).

    Un mismo video puede venir de varias búsquedas: se guarda una vez y se acumulan sus orígenes
    en item['_origenes'] y el archivo crudo en item['_archivo_crudo'].
    """
    por_id, errores = {}, []
    archivos = sorted((proyecto / "01_crudo").glob("tiktok_*.json")) + sorted((proyecto / "01_crudo").glob("plataforma_*.json"))
    for f in archivos:
        for it in leer_json(f):
            if it.get("error") or it.get("errorCode") or not it.get("id"):
                errores.append({**it, "_archivo_crudo": f.name})
                continue
            origen = it.get("searchQuery") or it.get("input") or (it.get("authorMeta") or {}).get("name") or "?"
            if isinstance(origen, dict):
                origen = json.dumps(origen, ensure_ascii=False)
            vid = str(it["id"])
            if vid in por_id:
                if origen not in por_id[vid]["_origenes"]:
                    por_id[vid]["_origenes"].append(origen)
            else:
                por_id[vid] = {**it, "_origenes": [origen], "_archivo_crudo": f.name}
    return por_id, errores


def registros(proyecto: Path, solo_incluidos: bool = False) -> list[dict]:
    out = []
    for f in sorted((proyecto / "04_registros").glob("*.json")):
        if f.name.startswith("comentarios"):  # tablas del módulo forense, no registros
            continue
        r = leer_json(f)
        if solo_incluidos and r.get("filtro", {}).get("estado") != "incluido":
            continue
        out.append(r)
    return out
