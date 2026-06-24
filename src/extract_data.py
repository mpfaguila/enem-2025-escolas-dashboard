"""Extract ZIPs and auto-detect the relevant CSV files."""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Optional

from src.config import (
    CENSO_EXTRACTED,
    CENSO_ZIP,
    ENEM_EXTRACTED,
    ENEM_ZIP,
)
from src.utils import setup_logger

logger = setup_logger()


def _extract_zip(zip_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    logger.info(f"[EXTRACT] {zip_path.name}  →  {dest}")
    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.namelist()
        logger.info(f"  {len(members)} arquivos no ZIP")
        zf.extractall(dest)
    logger.info(f"[OK] Extração concluída em {dest}")


def _find_csv(root: Path, keywords: list[str]) -> Optional[Path]:
    """Return the first CSV whose name (upper) contains any keyword."""
    for csv in sorted(root.rglob("*.csv")):
        name = csv.name.upper()
        if any(k.upper() in name for k in keywords):
            return csv
    # fallback: largest CSV in tree
    csvs = sorted(root.rglob("*.csv"), key=lambda p: p.stat().st_size, reverse=True)
    return csvs[0] if csvs else None


def extract_enem() -> Path:
    if not ENEM_ZIP.exists():
        raise FileNotFoundError(
            f"ZIP do ENEM não encontrado: {ENEM_ZIP}\n"
            "Execute download_enem() primeiro."
        )
    _extract_zip(ENEM_ZIP, ENEM_EXTRACTED)
    # ENEM 2025: RESULTADOS_2025.csv; anos anteriores: MICRODADOS_ENEM_XXXX.csv
    csv = _find_csv(ENEM_EXTRACTED, ["RESULTADOS_2025", "MICRODADOS_ENEM"])
    if csv is None:
        raise FileNotFoundError(
            f"Nenhum CSV do ENEM encontrado em {ENEM_EXTRACTED}. "
            "Verifique o conteúdo do ZIP."
        )
    logger.info(f"[ENEM CSV] Detectado: {csv}")
    return csv


def extract_censo() -> Optional[Path]:
    if not CENSO_ZIP.exists():
        logger.warning(
            f"ZIP do Censo não encontrado: {CENSO_ZIP}. "
            "Pipeline continuará sem dados cadastrais do Censo."
        )
        return None
    _extract_zip(CENSO_ZIP, CENSO_EXTRACTED)
    csv = _find_csv(CENSO_EXTRACTED, ["Tabela_Escola", "ESCOLAS"])
    if csv is None:
        logger.warning(
            f"Arquivo ESCOLAS.CSV não encontrado em {CENSO_EXTRACTED}."
        )
        return None
    logger.info(f"[CENSO CSV] Detectado: {csv}")
    return csv
