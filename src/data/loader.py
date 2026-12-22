"""Lectura de la fuente Vantage en modo estrictamente de solo lectura."""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def inventory(folder: Path) -> pd.DataFrame:
    """Nombre, tamano, fecha de modificacion y SHA256 de cada CSV."""
    files = sorted(Path(folder).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No hay archivos CSV en {folder}")
    rows = []
    for p in files:
        st = p.stat()
        rows.append({"file": p.name, "bytes": st.st_size,
                     "modified_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds"),
                     "sha256": sha256_file(p)})
    return pd.DataFrame(rows)


def read_raw(folder: Path) -> pd.DataFrame:
    """Une los CSV mensuales en memoria. No escribe nada en la carpeta de origen."""
    parts = []
    for p in sorted(Path(folder).glob("*.csv")):
        d = pd.read_csv(p)
        d["source_file"] = p.name
        parts.append(d)
    if not parts:
        raise FileNotFoundError(f"No hay archivos CSV en {folder}")
    return pd.concat(parts, ignore_index=True)
