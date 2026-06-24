"""Entry-point: run the full ENEM 2025 school consolidation pipeline."""
import sys
from pathlib import Path

# make sure src/ is importable when running as a script from the project root
sys.path.insert(0, str(Path(__file__).parent))

from src.utils import setup_logger
from src.download_data import download_enem, download_censo
from src.extract_data import extract_enem, extract_censo
from src.process_ibge import process_ibge
from src.process_censo import process_censo
from src.process_enem import aggregate_enem
from src.build_consolidated_school_base import build_base, save_final

logger = setup_logger()


def run():
    logger.info("=" * 60)
    logger.info("  ENEM 2025 — Pipeline de consolidação por escola")
    logger.info("=" * 60)

    # 1 — download
    logger.info("[ETAPA 1/7] Download dos dados …")
    download_enem()
    download_censo()

    # 2 — extract
    logger.info("[ETAPA 2/7] Extração dos ZIPs …")
    enem_csv   = extract_enem()
    censo_csv  = extract_censo()

    # 3 — IBGE
    logger.info("[ETAPA 3/7] Processando municípios IBGE …")
    df_ibge = process_ibge()

    # 4 — Censo Escolar
    logger.info("[ETAPA 4/7] Processando Censo Escolar …")
    df_censo = process_censo(censo_csv)

    # 5 — ENEM aggregation
    logger.info("[ETAPA 5/7] Agregando microdados ENEM por escola …")
    df_enem = aggregate_enem(enem_csv)

    # 6 — consolidate
    logger.info("[ETAPA 6/7] Cruzando bases …")
    df_final = build_base(df_enem, df_censo, df_ibge)

    # 7 — save
    logger.info("[ETAPA 7/7] Salvando base final …")
    save_final(df_final)

    logger.info("=" * 60)
    logger.info("  Pipeline concluído com sucesso!")
    logger.info(f"  CSV     → data/final/enem_2025_escolas_consolidado.csv")
    logger.info(f"  Parquet → data/final/enem_2025_escolas_consolidado.parquet")
    logger.info("=" * 60)


if __name__ == "__main__":
    run()
