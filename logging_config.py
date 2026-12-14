"""Настройка протоколирования приложения «Поликлиника»."""

import logging
import os
from pathlib import Path


def setup_logging(level=None):
    """Настраивает запись сообщений в файл и консоль."""

    level_name = (
        level or os.getenv("CLINIC_LOG_LEVEL", "INFO")
    ).upper()

    levels = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "WARN": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }

    if level_name not in levels:
        raise ValueError(
            "Неверный уровень логирования. "
            "Используйте INFO или DEBUG."
        )

    numeric_level = levels[level_name]

    if numeric_level == logging.DEBUG:
        file_name = "clinic_debug.log"
    else:
        file_name = "clinic_info.log"

    log_path = Path(__file__).resolve().parent / file_name

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Удаляем предыдущие обработчики,
    # чтобы сообщения не дублировались.
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | "
        "%(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(
        log_path,
        mode="a",
        encoding="utf-8"
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    logging.getLogger(__name__).info(
        "Протоколирование запущено. Уровень: %s. Файл: %s",
        level_name,
        file_name,
    )


