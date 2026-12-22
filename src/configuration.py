"""Configuracion central. Todo parametro ajustable vive en config.yaml o en
models/production/production.json (lo que decide el entrenamiento)."""
from __future__ import annotations
import json
import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "models"
PRODUCTION_FILE = MODELS_DIR / "production" / "production.json"


def load_config(path: str | Path | None = None) -> dict:
    with open(path or ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def raw_data_path(cfg: dict | None = None) -> Path:
    """Carpeta de la fuente (solo lectura). QUANTIX_RAW_PATH tiene prioridad."""
    cfg = cfg or load_config()
    return Path(os.environ.get("QUANTIX_RAW_PATH") or cfg["data"]["raw_path"])


def load_production() -> dict:
    """Barreras, orden de variables, umbrales y modelo elegido en el entrenamiento."""
    if not PRODUCTION_FILE.exists():
        raise FileNotFoundError(
            f"No existe {PRODUCTION_FILE}. Ejecute el notebook maestro para generar los modelos.")
    return json.loads(PRODUCTION_FILE.read_text(encoding="utf-8"))
