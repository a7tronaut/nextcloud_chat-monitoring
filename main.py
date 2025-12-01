#!/usr/bin/env python3
"""
Точка входа для сервиса мониторинга Nextcloud Talk чата.
"""
import signal
import sys
import yaml
import os
import logging
from pathlib import Path
from monitor import NextcloudChatMonitor
from logger import setup_logger


def load_config(config_path: str = 'config.yaml') -> dict:
    """
    Загружает конфигурацию из YAML файла.
    
    Args:
        config_path: Путь к файлу конфигурации
    
    Returns:
        Словарь с конфигурацией
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"Ошибка: файл конфигурации {config_path} не найден")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Ошибка при чтении конфигурации: {e}")
        sys.exit(1)


def get_env_credentials() -> tuple:
    """
    Получает credentials из переменных окружения или .env файла sip-bridge.
    
    Returns:
        Кортеж (username, app_password) или (None, None)
    """
    # Пробуем получить из переменных окружения
    username = os.getenv('NEXTCLOUD_USERNAME') or os.getenv('NC_USERNAME')
    app_password = os.getenv('NEXTCLOUD_APP_PASSWORD') or os.getenv('NC_APP_PASSWORD')
    
    # Если не найдено, пробуем прочитать из .env файла sip-bridge
    if not username or not app_password:
        env_path = Path('/home/akronixadmin/sip-bridge/.env')
        if env_path.exists():
            try:
                with open(env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith('NEXTCLOUD_USERNAME=') or line.startswith('NC_USERNAME='):
                            username = line.split('=', 1)[1].strip('"\'')
                        elif line.startswith('NEXTCLOUD_APP_PASSWORD=') or line.startswith('NC_APP_PASSWORD='):
                            app_password = line.split('=', 1)[1].strip('"\'')
            except Exception as e:
                print(f"Предупреждение: не удалось прочитать .env файл: {e}")
    
    return username, app_password


def main():
    """Основная функция."""
    # Загружаем конфигурацию
    config = load_config()
    
    # Получаем credentials
    username = config['nextcloud'].get('username') or get_env_credentials()[0]
    app_password = config['nextcloud'].get('app_password') or get_env_credentials()[1]
    
    if not username or not app_password:
        print("Ошибка: не указаны username и app_password для Nextcloud")
        print("Укажите их в config.yaml или в переменных окружения:")
        print("  NEXTCLOUD_USERNAME, NEXTCLOUD_APP_PASSWORD")
        sys.exit(1)
    
    # Настраиваем логирование
    log_config = config['logging']
    max_log_size = log_config['max_log_size_mb'] * 1024 * 1024  # Конвертируем в байты
    
    chat_logger = setup_logger(
        log_config['chat_log_file'],
        max_log_size,
        log_config['backup_count'],
        logging.INFO,
        message_only=True
    )
    
    error_logger = setup_logger(
        log_config['error_log_file'],
        max_log_size,
        log_config['backup_count'],
        logging.ERROR
    )
    
    # Создаём монитор
    nc_config = config['nextcloud']
    poll_config = config['polling']
    
    monitor = NextcloudChatMonitor(
        base_url=nc_config['base_url'],
        room_token=nc_config['room_token'],
        username=username,
        app_password=app_password,
        timeout=poll_config['timeout'],
        retry_delay=poll_config['retry_delay'],
        chat_logger=chat_logger,
        error_logger=error_logger
    )
    
    # Настраиваем обработчики сигналов для graceful shutdown
    def signal_handler(sig, frame):
        """Обработчик сигналов для остановки мониторинга."""
        print("\nПолучен сигнал остановки. Завершение работы...")
        monitor.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Выводим информацию о запуске
    print(f"Мониторинг чата запущен. Токен комнаты: {nc_config['room_token']}")
    
    # Запускаем мониторинг
    try:
        monitor.run()
    except Exception as e:
        error_logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()

