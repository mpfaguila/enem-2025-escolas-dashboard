"""Logging setup and shared helpers."""
import logging
import sys
from pathlib import Path

from src.config import LOGS_DIR


def setup_logger(name: str = "enem_pipeline") -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / "pipeline.log"

    fmt = logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(fmt)

    # force utf-8 on Windows console to avoid cp1252 errors
    stream = open(sys.stdout.fileno(), mode="w", encoding="utf-8", buffering=1, closefd=False) \
        if hasattr(sys.stdout, "fileno") else sys.stdout
    console_handler = logging.StreamHandler(stream)
    console_handler.setFormatter(fmt)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    return logger


def human_size(n_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n_bytes < 1024:
            return f"{n_bytes:.1f} {unit}"
        n_bytes /= 1024
    return f"{n_bytes:.1f} TB"


def ensure_dirs(*paths: Path) -> None:
    for p in paths:
        p.mkdir(parents=True, exist_ok=True)
