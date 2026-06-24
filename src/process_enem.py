"""Aggregate ENEM 2025 microdata to school level.

ENEM 2025 structure (new):
  RESULTADOS_2025.csv — scores, presence, CO_ESCOLA, CO_MUNICIPIO_ESC, SG_UF_ESC
  PARTICIPANTES_2025.csv — demographics / IN_TREINEIRO (different key, not joined here)

Everything needed for school aggregation is in RESULTADOS_2025.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import (
    ENEM_CSV_ENCODING,
    ENEM_CSV_SEPARATOR,
    NOTA_COLS,
    PRESENCA_COLS,
    SCHOOL_COL_OPTIONS,
)
from src.utils import setup_logger

logger = setup_logger()

try:
    import polars as pl
    POLARS_AVAILABLE = True
except ImportError:
    POLARS_AVAILABLE = False
    logger.warning("Polars não instalado — usando DuckDB.")

try:
    import duckdb
    DUCKDB_AVAILABLE = True
except ImportError:
    DUCKDB_AVAILABLE = False


def _detect_col(columns: list[str], candidates: list[str]) -> str | None:
    upper = {c.upper(): c for c in columns}
    for cand in candidates:
        if cand.upper() in upper:
            return upper[cand.upper()]
    return None


def _detect_school_col(columns: list[str]) -> str:
    col = _detect_col(columns, SCHOOL_COL_OPTIONS)
    if col is None:
        raise ValueError(
            f"Coluna de escola não encontrada.\n"
            f"Candidatos: {SCHOOL_COL_OPTIONS}\n"
            f"Primeiras colunas do arquivo: {columns[:20]}"
        )
    return col


def _resolve_nota_cols(columns: list[str]) -> dict[str, str]:
    upper = {c.upper(): c for c in columns}
    resolved = {}
    for key, name in NOTA_COLS.items():
        if name.upper() in upper:
            resolved[key] = upper[name.upper()]
    missing = [k for k in NOTA_COLS if k not in resolved]
    if missing:
        raise ValueError(f"Colunas de nota não encontradas: {[NOTA_COLS[k] for k in missing]}")
    return resolved


def _resolve_presenca_cols(columns: list[str]) -> dict[str, str | None]:
    upper = {c.upper(): c for c in columns}
    return {k: upper.get(v.upper()) for k, v in PRESENCA_COLS.items()}


def _extra_school_cols(columns: list[str]) -> dict[str, str | None]:
    """RESULTADOS_2025 already carries school municipality/UF — grab them."""
    wanted = {
        "co_municipio_esc": ["CO_MUNICIPIO_ESC", "CO_MUNICIPIO_PROVA"],
        "no_municipio_esc": ["NO_MUNICIPIO_ESC", "NO_MUNICIPIO_PROVA"],
        "sg_uf_esc":        ["SG_UF_ESC", "SG_UF_PROVA"],
        "co_uf_esc":        ["CO_UF_ESC", "CO_UF_PROVA"],
        "tp_dep_adm":       ["TP_DEPENDENCIA_ADM_ESC"],
        "tp_localiz":       ["TP_LOCALIZACAO_ESC"],
        "tp_sit_func":      ["TP_SIT_FUNC_ESC"],
    }
    upper = {c.upper(): c for c in columns}
    return {dest: upper.get(cands[0].upper()) or next(
        (upper[c.upper()] for c in cands if c.upper() in upper), None)
        for dest, cands in wanted.items()}


# ── Polars path ───────────────────────────────────────────────────────────────

def _aggregate_polars(csv_path: Path) -> pd.DataFrame:
    logger.info(f"[ENEM/Polars] Lendo {csv_path.name} ({csv_path.stat().st_size/1e9:.2f} GB) …")

    lf = pl.scan_csv(
        str(csv_path),
        separator=ENEM_CSV_SEPARATOR,
        encoding=ENEM_CSV_ENCODING,
        infer_schema_length=100_000,
        null_values=["", "NA", "nan"],
        low_memory=True,
        ignore_errors=True,
    )

    cols = lf.collect_schema().names()
    logger.info(f"  {len(cols)} colunas detectadas")

    school_col   = _detect_school_col(cols)
    nota_map     = _resolve_nota_cols(cols)
    presenca_map = _resolve_presenca_cols(cols)
    extra_map    = _extra_school_cols(cols)
    logger.info(f"  Coluna escola: {school_col}")

    # ── filter expression ─────────────────────────────────────────────────────
    expr = (
        pl.col(school_col).is_not_null()
        & (pl.col(school_col).cast(pl.Utf8).str.strip_chars() != "")
        & (pl.col(school_col).cast(pl.Utf8).str.strip_chars() != "0")
    )
    for pres_col in presenca_map.values():
        if pres_col:
            expr = expr & (pl.col(pres_col) == 1)
    for nota_col in nota_map.values():
        expr = expr & pl.col(nota_col).is_not_null() & (pl.col(nota_col).cast(pl.Float64) > 0)

    # ── columns to select ─────────────────────────────────────────────────────
    select_cols = list(dict.fromkeys(
        [school_col]
        + list(nota_map.values())
        + [c for c in presenca_map.values() if c]
        + [c for c in extra_map.values() if c]
    ))

    lf_f = lf.select(select_cols).filter(expr)

    # per-student mean
    nota_exprs = [pl.col(c).cast(pl.Float64) for c in nota_map.values()]
    lf_f = lf_f.with_columns(
        (sum(nota_exprs) / len(nota_exprs)).alias("_media_aluno")
    )

    logger.info("  Agregando por escola …")

    # first-value aggregation for categorical school columns
    first_aggs = []
    for dest, src in extra_map.items():
        if src:
            first_aggs.append(pl.col(src).first().alias(dest))

    agg_exprs = [
        pl.len().alias("qtd_alunos_validos"),
        pl.col(nota_map["lc"]).cast(pl.Float64).mean().alias("media_lc"),
        pl.col(nota_map["ch"]).cast(pl.Float64).mean().alias("media_ch"),
        pl.col(nota_map["cn"]).cast(pl.Float64).mean().alias("media_cn"),
        pl.col(nota_map["mt"]).cast(pl.Float64).mean().alias("media_mt"),
        pl.col(nota_map["redacao"]).cast(pl.Float64).mean().alias("media_redacao"),
        pl.col("_media_aluno").mean().alias("media_geral"),
        pl.col("_media_aluno").median().alias("mediana_geral"),
        pl.col("_media_aluno").std().alias("desvio_padrao_geral"),
        pl.col("_media_aluno").min().alias("min_geral"),
        pl.col("_media_aluno").max().alias("max_geral"),
        pl.col("_media_aluno").quantile(0.25).alias("percentil_25_geral"),
        pl.col("_media_aluno").quantile(0.75).alias("percentil_75_geral"),
    ] + first_aggs

    df = lf_f.group_by(school_col).agg(agg_exprs).collect().to_pandas()
    df = df.rename(columns={school_col: "co_escola"})
    return df


# ── DuckDB fallback ───────────────────────────────────────────────────────────

def _aggregate_duckdb(csv_path: Path) -> pd.DataFrame:
    logger.info(f"[ENEM/DuckDB] Lendo {csv_path.name} …")
    import duckdb

    fp = str(csv_path).replace("\\", "/")
    con = duckdb.connect()

    peek = con.execute(
        f"SELECT * FROM read_csv('{fp}', header=true, sep=';', "
        f"encoding='utf-8', ignore_errors=true, sample_size=5000) LIMIT 1"
    ).df()
    cols = list(peek.columns)
    logger.info(f"  {len(cols)} colunas detectadas via DuckDB")

    school_col   = _detect_school_col(cols)
    nota_map     = _resolve_nota_cols(cols)
    presenca_map = _resolve_presenca_cols(cols)
    extra_map    = _extra_school_cols(cols)

    pres_where = " AND ".join(
        f'"{v}" = 1' for v in presenca_map.values() if v
    )
    nota_where = " AND ".join(
        f'"{v}" IS NOT NULL AND TRY_CAST("{v}" AS DOUBLE) > 0' for v in nota_map.values()
    )
    where_parts = [
        f'"{school_col}" IS NOT NULL',
        f'"{school_col}" <> \'\'',
        f'"{school_col}" <> \'0\'',
    ]
    if pres_where:
        where_parts.append(pres_where)
    if nota_where:
        where_parts.append(nota_where)

    media_expr = "(" + " + ".join(
        f'TRY_CAST("{v}" AS DOUBLE)' for v in nota_map.values()
    ) + f") / {len(nota_map)}"

    first_selects = ", ".join(
        f'FIRST("{src}") AS {dest}' for dest, src in extra_map.items() if src
    )

    q = f"""
    WITH base AS (
        SELECT
            CAST("{school_col}" AS VARCHAR) AS co_escola,
            {media_expr} AS _media,
            {", ".join(f'TRY_CAST("{v}" AS DOUBLE) AS {k}' for k, v in nota_map.items())}
            {(',' + ', '.join(f'"{src}"' for src in extra_map.values() if src)) if any(extra_map.values()) else ''}
        FROM read_csv('{fp}', header=true, sep=';', encoding='utf-8',
                      ignore_errors=true, sample_size=200000)
        WHERE {' AND '.join(where_parts)}
    )
    SELECT
        co_escola,
        COUNT(*) AS qtd_alunos_validos,
        AVG(lc) AS media_lc, AVG(ch) AS media_ch,
        AVG(cn) AS media_cn, AVG(mt) AS media_mt,
        AVG(redacao) AS media_redacao,
        AVG(_media) AS media_geral,
        MEDIAN(_media) AS mediana_geral,
        STDDEV(_media) AS desvio_padrao_geral,
        MIN(_media) AS min_geral, MAX(_media) AS max_geral,
        QUANTILE_CONT(_media, 0.25) AS percentil_25_geral,
        QUANTILE_CONT(_media, 0.75) AS percentil_75_geral
        {(',' + first_selects) if first_selects else ''}
    FROM base
    GROUP BY co_escola
    """
    df = con.execute(q).df()
    con.close()
    return df


# ── public entry point ────────────────────────────────────────────────────────

def aggregate_enem(csv_path: Path) -> pd.DataFrame:
    """Return one row per school with all computed metrics."""
    try:
        if POLARS_AVAILABLE:
            df = _aggregate_polars(csv_path)
        elif DUCKDB_AVAILABLE:
            df = _aggregate_duckdb(csv_path)
        else:
            raise RuntimeError("Instale polars ou duckdb: pip install polars")
    except Exception as exc:
        if DUCKDB_AVAILABLE and POLARS_AVAILABLE:
            logger.warning(f"Polars falhou ({exc}); tentando DuckDB …")
            df = _aggregate_duckdb(csv_path)
        else:
            raise

    df["co_escola"] = df["co_escola"].astype(str).str.strip()
    # zero-pad to 8 digits if numeric
    mask_num = df["co_escola"].str.match(r"^\d+$")
    df.loc[mask_num, "co_escola"] = df.loc[mask_num, "co_escola"].str.zfill(8)
    df = df[df["co_escola"].str.len() >= 5]

    # decode dependency / location from RESULTADOS columns if present
    from src.config import DEP_MAP, LOC_MAP, SIT_MAP
    if "tp_dep_adm" in df.columns:
        df["dependencia_administrativa"] = pd.to_numeric(
            df["tp_dep_adm"], errors="coerce").map(DEP_MAP)
        df.drop(columns=["tp_dep_adm"], inplace=True)
    if "tp_localiz" in df.columns:
        df["localizacao"] = pd.to_numeric(
            df["tp_localiz"], errors="coerce").map(LOC_MAP)
        df.drop(columns=["tp_localiz"], inplace=True)
    if "tp_sit_func" in df.columns:
        df["situacao_funcionamento"] = pd.to_numeric(
            df["tp_sit_func"], errors="coerce").map(SIT_MAP)
        df.drop(columns=["tp_sit_func"], inplace=True)

    # normalise municipality code
    if "co_municipio_esc" in df.columns:
        df = df.rename(columns={
            "co_municipio_esc": "co_municipio",
            "no_municipio_esc": "no_municipio",
            "sg_uf_esc":        "sg_uf",
            "co_uf_esc":        "co_uf",
        })
        df["co_municipio"] = (
            pd.to_numeric(df["co_municipio"], errors="coerce")
            .astype("Int64").astype(str).str.zfill(7)
        )

    n_total  = len(df)
    n_alunos = int(df["qtd_alunos_validos"].sum())
    logger.info(f"[OK] ENEM: {n_total:,} escolas | {n_alunos:,} alunos válidos")
    return df
