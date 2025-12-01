# Сервис мониторинга Nextcloud Talk чата

Python-сервис для мониторинга чата Nextcloud Talk в реальном времени и записи всех сообщений в лог.

## Требования

- Python 3.8+
- Доступ к Nextcloud с правами на чтение чата
- App-password для аутентификации

## Получение App-Password для Nextcloud

**ВАЖНО:** Для работы с Nextcloud API нужен **app-password** (не обычный пароль пользователя).

### Как создать app-password:

1. Войдите в Nextcloud: https://nextcloud.virtonix.in
2. Откройте настройки профиля (правый верхний угол → Настройки)
3. Перейдите в раздел **"Безопасность"** (Security)
4. Найдите секцию **"Устройства и сессии"** или **"App passwords"**
5. Нажмите **"Создать новый app password"** или **"Generate new app password"**
6. Введите название (например: "Chat Monitor")
7. Скопируйте сгенерированный пароль (он показывается только один раз!)

**Пример app-password:** `abcd-efgh-ijkl-mnop` (формат: 4 группы по 4 символа)

### Альтернативный способ через API:

```bash
curl -u "ваш_логин:ваш_обычный_пароль" \
  -X POST \
  "https://nextcloud.virtonix.in/index.php/settings/personal/security/apppassword" \
  -d "name=ChatMonitor"
```

## Установка

1. Установите зависимости:

```bash
pip install -r requirements.txt
```

2. Настройте конфигурацию в файле `config.yaml`:

```yaml
nextcloud:
  base_url: "https://nextcloud.virtonix.in"
  room_token: "vrhyttdc"
  username: "ваш_логин"  # ваш логин в Nextcloud
  app_password: "abcd-efgh-ijkl-mnop"  # app-password из шага выше
```

3. Альтернативно, установите переменные окружения:

```bash
export NEXTCLOUD_USERNAME="ваш_логин"
export NEXTCLOUD_APP_PASSWORD="abcd-efgh-ijkl-mnop"
```

**Примечание:** Если оставить `username` и `app_password` пустыми в `config.yaml`, программа попытается найти их в переменных окружения или в файле `/home/akronixadmin/sip-bridge/.env` (переменные `NEXTCLOUD_USERNAME` и `NEXTCLOUD_APP_PASSWORD`).

## Запуск

```bash
python main.py
```

Для остановки нажмите `Ctrl+C`.

## Формат логов

Сообщения записываются в файл `chat_monitor.log` в формате:

```
[2025-12-01 15:30:45] [Иван Петров] Привет, как дела?
```

Ошибки записываются в файл `errors.log`.

## Конфигурация

Все настройки находятся в файле `config.yaml`:

- `nextcloud.base_url` - URL вашего Nextcloud сервера
- `nextcloud.room_token` - Токен комнаты для мониторинга
- `logging.chat_log_file` - Имя файла для логов сообщений
- `logging.error_log_file` - Имя файла для логов ошибок
- `logging.max_log_size_mb` - Максимальный размер лог-файла в МБ
- `logging.backup_count` - Количество резервных файлов
- `polling.timeout` - Timeout для long polling в секундах
- `polling.retry_delay` - Задержка перед повторной попыткой при ошибке

## Особенности

- Long polling для получения сообщений в реальном времени
- Автоматический реконнект при потере соединения
- Ротация лог-файлов для предотвращения переполнения диска
- Graceful shutdown по SIGINT/SIGTERM
- Пропуск системных сообщений

