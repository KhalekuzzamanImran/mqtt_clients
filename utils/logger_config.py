import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logger(
    name: str = __name__,
    log_dir: str = "logs",
    log_file: str = "app.log",
    console_level: int = logging.INFO,
    file_level: int = logging.ERROR,
    max_bytes: int = 5_000_000,
    backup_count: int = 5
) -> logging.Logger:
    """
    Configure and return a logger with console + rotating file handlers.

    Args:
        name: Logger name (usually __name__).
        log_dir: Directory for log files.
        log_file: Log file name.
        console_level: Logging level for console output.
        file_level: Logging level for file output.
        max_bytes: Max file size before rotation (bytes).
        backup_count: Number of rotated logs to keep.
    """

    # Ensure log directory exists
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Prevent adding multiple handlers if setup_logger is called again
    if logger.handlers:
        return logger

    # --- Formatters ---
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )

    # --- Console Handler ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)

    # --- Rotating File Handler ---
    file_handler = RotatingFileHandler(
        log_path / log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8"
    )
    file_handler.setLevel(file_level)
    file_handler.setFormatter(formatter)

    # --- Add Handlers ---
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
