"""
Модуль для настройки логирования с ротацией файлов.
"""
import logging
from logging.handlers import RotatingFileHandler
import os


def setup_logger(log_file: str, max_bytes: int, backup_count: int, level=logging.INFO, 
                 message_only=False):
    """
    Настраивает логгер с ротацией файлов.
    
    Args:
        log_file: Путь к файлу лога
        max_bytes: Максимальный размер файла в байтах
        backup_count: Количество резервных файлов
        level: Уровень логирования
        message_only: Если True, записывает только сообщение без префиксов
    
    Returns:
        Настроенный логгер
    """
    logger = logging.getLogger(log_file)
    logger.setLevel(level)
    
    # Удаляем существующие handlers, чтобы избежать дублирования
    logger.handlers.clear()
    
    # Создаём директорию для логов, если её нет
    log_dir = os.path.dirname(log_file) if os.path.dirname(log_file) else '.'
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Handler для ротации файлов
    handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    
    if message_only:
        # Для chat лога - только сообщение
        formatter = logging.Formatter('%(message)s')
    else:
        # Для error лога - стандартный формат
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger

