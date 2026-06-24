"""Read Censo Escolar schools file and produce a clean schools lookup table."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from src.config import (
    CENSO_CSV_ENCODING,
    CENSO_CSV_SEPARATOR,
    CENSO_PROCESSED,
    CENSO_SCHOOL_COLS,
    DEP_MAP,
    LOC_MAP,
    PROCESSED_DIR,
    SIT_MAP,
)
from src.utils import setup_logger

logger = setup_logger()


def _detect_col(df_cols: list[str], candidates: list[str]) -> Optional[str]:
    upper = {c.upper(): c for c in df_cols}
    for cand in candidates:
        if cand.upper() in upper:
            return upper[cand.upper()]
    return None


def process_censo(csv_path: Optional[Path], force: bool = False) -> Optional[pd.DataFrame]:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if CENSO_PROCESSED.exists() and not force:
        logger.info(f"[SKIP] Censo já processado: {CENSO_PROCESSED}")
        return pd.read_csv(CENSO_PROCESSED, dtype={"co_escola": str, "co_municipio": str})

    if csv_path is None or not csv_path.exists():
        logger.warning("Arquivo do Censo Escolar não disponível. Continuando sem dados cadastrais.")
        return None

    logger.info(f"[CENSO] Lendo {csv_path} …")

    # Censo Escolar schools file can be large; read only needed columns
    try:
        raw = pd.read_csv(
            csv_path,
            sep=CENSO_CSV_SEPARATOR,
            encoding="utf-8",
            encoding_errors="replace",
            low_memory=True,
        )
    except Exception as exc:
        logger.error(f"Erro lendo Censo CSV: {exc}")
        return None

    logger.info(f"  {len(raw):,} escolas lidas do Censo")
    raw.columns = [c.upper().strip() for c in raw.columns]

    col_map = {
        "co_escola":             _detect_col(list(raw.columns), ["CO_ENTIDADE", "CO_ESCOLA"]),
        "no_escola":             _detect_col(list(raw.columns), ["NO_ENTIDADE", "NO_ESCOLA"]),
        "co_municipio":          _detect_col(list(raw.columns), ["CO_MUNICIPIO"]),
        "no_municipio":          _detect_col(list(raw.columns), ["NO_MUNICIPIO"]),
        "co_uf":                 _detect_col(list(raw.columns), ["CO_UF"]),
        "sg_uf":                 _detect_col(list(raw.columns), ["SG_UF"]),
        "tp_dependencia":        _detect_col(list(raw.columns), ["TP_DEPENDENCIA"]),
        "tp_localizacao":        _detect_col(list(raw.columns), ["TP_LOCALIZACAO"]),
        "tp_situacao":           _detect_col(list(raw.columns), ["TP_SITUACAO_FUNCIONAMENTO"]),
        "latitude":              _detect_col(list(raw.columns), ["NU_LATITUDE", "LATITUDE"]),
        "longitude":             _detect_col(list(raw.columns), ["NU_LONGITUDE", "LONGITUDE"]),
    }

    # build output only with available columns
    out: dict[str, "pd.Series"] = {}
    for dest, src in col_map.items():
        if src:
            out[dest] = raw[src]
        else:
            out[dest] = pd.NA

    df = pd.DataFrame(out)
    df["co_escola"]    = df["co_escola"].astype(str).str.strip()
    df["co_municipio"] = df["co_municipio"].astype(str).str.strip().str.zfill(7)

    # decode categorical codes to labels
    if "tp_dependencia" in df.columns and df["tp_dependencia"].notna().any():
        df["dependencia_administrativa"] = (
            pd.to_numeric(df["tp_dependencia"], errors="coerce")
            .map(DEP_MAP)
        )
    else:
        df["dependencia_administrativa"] = pd.NA

    if "tp_localizacao" in df.columns and df["tp_localizacao"].notna().any():
        df["localizacao"] = (
            pd.to_numeric(df["tp_localizacao"], errors="coerce")
            .map(LOC_MAP)
        )
    else:
        df["localizacao"] = pd.NA

    if "tp_situacao" in df.columns and df["tp_situacao"].notna().any():
        df["situacao_funcionamento"] = (
            pd.to_numeric(df["tp_situacao"], errors="coerce")
            .map(SIT_MAP)
        )
    else:
        df["situacao_funcionamento"] = pd.NA

    # clean lat/lon
    for col in ("latitude", "longitude"):
        df[col] = (
            df[col].astype(str)
            .str.replace(",", ".", regex=False)
            .pipe(pd.to_numeric, errors="coerce")
        )
        # Brazil bounding box sanity check
        if col == "latitude":
            df.loc[~df[col].between(-35, 6), col] = pd.NA
        else:
            df.loc[~df[col].between(-74, -28), col] = pd.NA

    keep = [
        "co_escola", "no_escola", "co_municipio", "no_municipio", "co_uf", "sg_uf",
        "dependencia_administrativa", "localizacao", "situacao_funcionamento",
        "latitude", "longitude",
    ]
    df = df[[c for c in keep if c in df.columns]].drop_duplicates("co_escola")

    df.to_csv(CENSO_PROCESSED, index=False, encoding="utf-8")
    n_coords = df[["latitude", "longitude"]].notna().all(axis=1).sum()
    logger.info(
        f"[OK] Censo: {len(df):,} escolas salvas em {CENSO_PROCESSED} "
        f"({n_coords:,} com coordenadas)"
    )
    return df
