"""Join ENEM + Censo Escolar + IBGE and produce the final consolidated base."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from src.config import ANO, FINAL_CSV, FINAL_PARQUET, FINAL_DIR
from src.utils import setup_logger

logger = setup_logger()


def _rank_col(df: pd.DataFrame, score_col: str, group_col: Optional[str], out_col: str) -> pd.Series:
    if group_col:
        return (
            df.groupby(group_col)[score_col]
            .rank(method="min", ascending=False, na_option="bottom")
            .astype("Int64")
        )
    return (
        df[score_col]
        .rank(method="min", ascending=False, na_option="bottom")
        .astype("Int64")
    )


def build_base(
    df_enem: pd.DataFrame,
    df_censo: Optional[pd.DataFrame],
    df_ibge: pd.DataFrame,
) -> pd.DataFrame:

    logger.info("[BUILD] Iniciando cruzamento das bases …")

    df = df_enem.copy()

    # ── join Censo Escolar ────────────────────────────────────────────────────
    if df_censo is not None and not df_censo.empty:
        df_censo = df_censo.copy()
        df_censo["co_escola"] = df_censo["co_escola"].astype(str).str.strip().str.zfill(8)

        # Columns that may already exist in df (from ENEM RESULTADOS) and will
        # also come from Censo — drop ENEM versions so Censo is authoritative.
        censo_school_cols = [c for c in df_censo.columns if c != "co_escola"]
        overlap = [c for c in censo_school_cols if c in df.columns]
        if overlap:
            df = df.drop(columns=overlap)

        df = df.merge(df_censo, on="co_escola", how="left")
        n_with_name  = df["no_escola"].notna().sum()
        n_with_coord = df[["latitude", "longitude"]].notna().all(axis=1).sum()
        logger.info(
            f"  Censo: {n_with_name:,}/{len(df):,} escolas com nome | "
            f"{n_with_coord:,} com coordenadas"
        )
    else:
        # Only add Censo-exclusive columns that ENEM doesn't supply
        # (do NOT overwrite co_municipio / sg_uf that came from RESULTADOS_2025.csv)
        censo_only = ["no_escola", "latitude", "longitude"]
        for col in censo_only:
            if col not in df.columns:
                df[col] = pd.NA
        # Censo columns not present in ENEM output
        for col in ["dependencia_administrativa", "localizacao", "situacao_funcionamento"]:
            if col not in df.columns:
                df[col] = pd.NA

    # fill missing school name
    df["no_escola"] = df["no_escola"].fillna("Nome não encontrado no Censo Escolar")

    # ── join IBGE ─────────────────────────────────────────────────────────────
    df_ibge = df_ibge.copy()
    df_ibge["co_municipio"] = df_ibge["co_municipio"].astype(str).str.strip()

    # co_municipio may come from ENEM RESULTADOS (7-digit IBGE code) or Censo
    if "co_municipio" not in df.columns or df["co_municipio"].isna().all():
        logger.warning("co_municipio não disponível — join IBGE pulado.")
    if "co_municipio" in df.columns:
        df["co_municipio"] = (
            df["co_municipio"].astype(str).str.strip()
        )
        df = df.merge(
            df_ibge[[
                "co_municipio", "no_municipio", "sg_uf", "no_uf",
                "no_regiao", "sg_regiao",
                "no_mesorregiao", "no_microrregiao",
                "no_regiao_intermediaria", "no_regiao_imediata",
                "co_uf",
            ]].rename(columns={
                "no_municipio":            "no_municipio_ibge",
                "sg_uf":                   "sg_uf_ibge",
                "no_uf":                   "no_uf",
                "no_regiao":               "regiao",
                "sg_regiao":               "sg_regiao",
                "no_mesorregiao":          "mesorregiao",
                "no_microrregiao":         "microrregiao",
                "no_regiao_intermediaria": "regiao_intermediaria",
                "no_regiao_imediata":      "regiao_imediata",
            }),
            on="co_municipio",
            how="left",
            suffixes=("", "_ibge"),
        )
        # ALWAYS use IBGE name: API JSON is UTF-8 and has correct accents.
        # ENEM/Censo names come from Latin-1 files read as UTF-8, causing garbled accents.
        df["no_municipio"] = df.pop("no_municipio_ibge")

        if "sg_uf" not in df.columns:
            df["sg_uf"] = df.pop("sg_uf_ibge")
        else:
            df["sg_uf"] = df["sg_uf"].fillna(df.pop("sg_uf_ibge"))

    # ── add metadata ──────────────────────────────────────────────────────────
    df["ano"] = ANO

    # ── rankings ──────────────────────────────────────────────────────────────
    df["ranking_brasil_media_geral"]    = _rank_col(df, "media_geral", None, "")
    df["ranking_uf_media_geral"]        = _rank_col(df, "media_geral", "sg_uf", "")
    df["ranking_municipio_media_geral"] = _rank_col(df, "media_geral", "co_municipio", "")

    # ── round numeric columns ─────────────────────────────────────────────────
    float_cols = [
        "media_lc", "media_ch", "media_cn", "media_mt", "media_redacao",
        "media_geral", "mediana_geral", "desvio_padrao_geral",
        "min_geral", "max_geral", "percentil_25_geral", "percentil_75_geral",
        "latitude", "longitude",
    ]
    for col in float_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(2)

    # ── canonical column order ────────────────────────────────────────────────
    final_cols = [
        "ano", "co_escola", "no_escola",
        "co_municipio", "no_municipio", "sg_uf", "no_uf", "co_uf",
        "regiao", "sg_regiao", "mesorregiao", "microrregiao",
        "regiao_intermediaria", "regiao_imediata",
        "dependencia_administrativa", "localizacao", "situacao_funcionamento",
        "latitude", "longitude",
        "qtd_alunos_validos",
        "media_lc", "media_ch", "media_cn", "media_mt", "media_redacao", "media_geral",
        "mediana_geral", "desvio_padrao_geral",
        "min_geral", "max_geral", "percentil_25_geral", "percentil_75_geral",
        "ranking_brasil_media_geral", "ranking_uf_media_geral",
        "ranking_municipio_media_geral",
    ]
    present = [c for c in final_cols if c in df.columns]
    extra   = [c for c in df.columns if c not in final_cols]
    df = df[present + extra]

    # diagnostics
    n_total  = len(df)
    n_coords = df[["latitude", "longitude"]].notna().all(axis=1).sum()
    n_no_coord = n_total - n_coords
    logger.info(
        f"[BUILD] Total de escolas: {n_total:,} | "
        f"com coords: {n_coords:,} | sem coords: {n_no_coord:,}"
    )
    return df


def save_final(df: pd.DataFrame) -> None:
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(FINAL_CSV, index=False, encoding="utf-8-sig")
    logger.info(f"[SAVE] CSV  → {FINAL_CSV}  ({len(df):,} linhas)")

    try:
        import pyarrow  # noqa: F401
        df.to_parquet(FINAL_PARQUET, index=False, engine="pyarrow")
        logger.info(f"[SAVE] Parquet → {FINAL_PARQUET}")
    except ImportError:
        logger.warning("pyarrow não instalado; Parquet não gerado.")
