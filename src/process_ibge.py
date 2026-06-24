"""Download and process IBGE municipality → region hierarchy."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from src.config import IBGE_MUNICIPIOS_URL, IBGE_PROCESSED, PROCESSED_DIR
from src.utils import setup_logger

logger = setup_logger()


def _parse_municipio(m: dict[str, Any]) -> dict[str, Any]:
    micro = m.get("microrregiao") or {}
    meso  = micro.get("mesorregiao") or {}
    uf    = meso.get("UF") or {}
    reg   = uf.get("regiao") or {}

    imediata     = m.get("regiao-imediata") or {}
    intermediaria = imediata.get("regiao-intermediaria") or {}

    return {
        "co_municipio":         m.get("id"),
        "no_municipio":         m.get("nome"),
        "co_microrregiao":      micro.get("id"),
        "no_microrregiao":      micro.get("nome"),
        "co_mesorregiao":       meso.get("id"),
        "no_mesorregiao":       meso.get("nome"),
        "co_uf":                uf.get("id"),
        "sg_uf":                uf.get("sigla"),
        "no_uf":                uf.get("nome"),
        "co_regiao":            reg.get("id"),
        "sg_regiao":            reg.get("sigla"),
        "no_regiao":            reg.get("nome"),
        "co_regiao_imediata":       imediata.get("id"),
        "no_regiao_imediata":       imediata.get("nome"),
        "co_regiao_intermediaria":  intermediaria.get("id"),
        "no_regiao_intermediaria":  intermediaria.get("nome"),
    }


def process_ibge(force: bool = False) -> pd.DataFrame:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if IBGE_PROCESSED.exists() and not force:
        logger.info(f"[SKIP] IBGE já processado: {IBGE_PROCESSED}")
        return pd.read_csv(IBGE_PROCESSED, dtype={"co_municipio": str, "co_uf": str})

    logger.info(f"[IBGE] Baixando municípios via API…")
    try:
        resp = requests.get(IBGE_MUNICIPIOS_URL, timeout=120)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        raise RuntimeError(f"Falha ao acessar API IBGE: {exc}") from exc

    records = [_parse_municipio(m) for m in data]
    df = pd.DataFrame(records)

    # ensure municipality code is zero-padded 7-digit string
    df["co_municipio"] = df["co_municipio"].astype(str).str.zfill(7)
    df["co_uf"]        = df["co_uf"].astype(str).str.zfill(2)

    df.to_csv(IBGE_PROCESSED, index=False, encoding="utf-8")
    logger.info(f"[OK] IBGE: {len(df)} municípios salvos em {IBGE_PROCESSED}")
    return df
