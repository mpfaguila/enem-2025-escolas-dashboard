"""Central configuration for the ENEM 2025 school pipeline."""
from pathlib import Path

# ── directories ──────────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent.parent
DATA_DIR      = BASE_DIR / "data"
RAW_DIR       = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FINAL_DIR     = DATA_DIR / "final"
LOGS_DIR      = BASE_DIR / "logs"

# ENEM raw
ENEM_RAW_DIR      = RAW_DIR / "enem"
ENEM_ZIP          = ENEM_RAW_DIR / "microdados_enem_2025.zip"
ENEM_EXTRACTED    = ENEM_RAW_DIR / "extracted"

# Censo Escolar raw
CENSO_RAW_DIR    = RAW_DIR / "censo_escolar"
CENSO_ZIP        = CENSO_RAW_DIR / "microdados_censo_escolar_2025.zip"
CENSO_EXTRACTED  = CENSO_RAW_DIR / "extracted"

# processed intermediate files
IBGE_PROCESSED   = PROCESSED_DIR / "ibge_municipios_regioes.csv"
CENSO_PROCESSED  = PROCESSED_DIR / "escolas_censo_2025.csv"

# final outputs
FINAL_CSV     = FINAL_DIR / "enem_2025_escolas_consolidado.csv"
FINAL_PARQUET = FINAL_DIR / "enem_2025_escolas_consolidado.parquet"

# ── download URLs ────────────────────────────────────────────────────────────
ENEM_URL = "https://download.inep.gov.br/microdados/microdados_enem_2025.zip"

CENSO_URLS = [
    "https://download.inep.gov.br/dados/microdados/censo_escolar/2025/microdados_censo_escolar_da_educacao_basica_2025.zip",
    "https://download.inep.gov.br/microdados/censo_escolar/2025/microdados_censo_escolar_2025.zip",
    "https://download.inep.gov.br/dados/microdados/censo_escolar/2025/censo_escolar_2025.zip",
]

IBGE_MUNICIPIOS_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"

# ── ENEM column mappings ─────────────────────────────────────────────────────
# possible column names for school identifier (may vary across years)
SCHOOL_COL_OPTIONS = [
    "CO_ESCOLA",              # ENEM 2025 — RESULTADOS_2025.csv
    "CO_ESCOLA_EDUCACENSO",   # ENEM até 2024
    "CO_ESCOLA_TP",
]

NOTA_COLS = {
    "lc":       "NU_NOTA_LC",
    "ch":       "NU_NOTA_CH",
    "cn":       "NU_NOTA_CN",
    "mt":       "NU_NOTA_MT",
    "redacao":  "NU_NOTA_REDACAO",
}

PRESENCA_COLS = {
    "lc": "TP_PRESENCA_LC",
    "ch": "TP_PRESENCA_CH",
    "cn": "TP_PRESENCA_CN",
    "mt": "TP_PRESENCA_MT",
}

TREINEIRO_COL     = "IN_TREINEIRO"
STATUS_REDACAO_COL = "TP_STATUS_REDACAO"

# Censo Escolar schools file column mappings
CENSO_SCHOOL_COLS = {
    "co_entidade":    "CO_ENTIDADE",
    "no_entidade":    "NO_ENTIDADE",
    "co_municipio":   "CO_MUNICIPIO",
    "no_municipio":   "NO_MUNICIPIO",
    "co_uf":          "CO_UF",
    "sg_uf":          "SG_UF",
    "tp_dependencia": "TP_DEPENDENCIA",
    "tp_localizacao": "TP_LOCALIZACAO",
    "tp_situacao":    "TP_SITUACAO_FUNCIONAMENTO",
    "latitude":       "NU_LATITUDE",
    "longitude":      "NU_LONGITUDE",
}

DEP_MAP = {1: "Federal", 2: "Estadual", 3: "Municipal", 4: "Privada"}
LOC_MAP = {1: "Urbana", 2: "Rural"}
SIT_MAP = {1: "Em atividade", 2: "Paralisada", 3: "Extinta em ano anterior",
           4: "Extinta em anos anteriores"}

# ── processing parameters ────────────────────────────────────────────────────
MIN_ALUNOS_DEFAULT  = 10
ANO                 = 2025
ENEM_CSV_ENCODING   = "utf8-lossy"
ENEM_CSV_SEPARATOR  = ";"
CENSO_CSV_ENCODING  = "utf8-lossy"
CENSO_CSV_SEPARATOR = ";"
