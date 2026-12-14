import logging
import os
from pathlib import Path


def configure_logging(app_data_directory: str) -> logging.Logger:
    Path(app_data_directory).mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("NetGuard")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    log_path = os.path.join(app_data_directory, "netguard.log")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s"
    ))
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger.addHandler(console_handler)
    return logger
