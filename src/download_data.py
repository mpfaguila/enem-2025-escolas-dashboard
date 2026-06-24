"""Download ENEM and Censo Escolar ZIPs from INEP."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import requests

from src.config import (
    CENSO_URLS,
    CENSO_ZIP,
    ENEM_RAW_DIR,
    ENEM_URL,
    ENEM_ZIP,
    CENSO_RAW_DIR,
)
from src.utils import human_size, setup_logger

logger = setup_logger()

CHUNK = 8 * 1024 * 1024  # 8 MB


def _download_file(url: str, dest: Path, label: str) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1_000_000:
        logger.info(f"[SKIP] {label} já existe em {dest} ({human_size(dest.stat().st_size)})")
        return dest

    logger.info(f"[DOWNLOAD] {label}  →  {url}")
    t0 = time.time()
    try:
        resp = requests.get(url, stream=True, timeout=60)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Falha ao baixar {label}: {exc}") from exc

    total = int(resp.headers.get("content-length", 0))
    downloaded = 0
    last_pct = -1

    with open(dest, "wb") as fh:
        for chunk in resp.iter_content(chunk_size=CHUNK):
            if chunk:
                fh.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = int(downloaded / total * 100)
                    if pct // 10 != last_pct // 10:
                        last_pct = pct
                        logger.info(
                            f"  {label}: {pct}% "
                            f"({human_size(downloaded)} / {human_size(total)})"
                        )

    elapsed = time.time() - t0
    logger.info(
        f"[OK] {label} baixado: {human_size(dest.stat().st_size)} em {elapsed:.0f}s"
    )
    return dest


def download_enem() -> Path:
    return _download_file(ENEM_URL, ENEM_ZIP, "Microdados ENEM 2025")


def download_censo() -> Optional[Path]:
    """Try each candidate URL until one succeeds; return None if all fail."""
    for url in CENSO_URLS:
        try:
            return _download_file(url, CENSO_ZIP, "Censo Escolar 2025")
        except RuntimeError as exc:
            logger.warning(f"URL não funcionou: {url}  ({exc})")
    logger.error(
        "Não foi possível baixar o Censo Escolar 2025 automaticamente. "
        "Baixe manualmente em https://www.gov.br/inep/pt-br/acesso-a-informacao/"
        "dados-abertos/microdados/censo-escolar e salve em data/raw/censo_escolar/"
    )
    return None
