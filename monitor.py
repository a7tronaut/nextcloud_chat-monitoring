"""
Модуль для мониторинга чата Nextcloud Talk.
"""
import requests
import time
import logging
from typing import Optional, Dict, Any, List
from requests.auth import HTTPBasicAuth


class NextcloudChatMonitor:
    """
    Класс для мониторинга чата Nextcloud Talk в реальном времени.
    """
    
    def __init__(self, base_url: str, room_token: str, username: str, 
                 app_password: str, timeout: int = 30, retry_delay: int = 5,
                 chat_logger=None, error_logger=None):
        """
        Инициализация монитора чата.
        
        Args:
            base_url: Базовый URL Nextcloud
            room_token: Токен комнаты
            username: Имя пользователя для Basic Auth
            app_password: App-password для Basic Auth
            timeout: Timeout для polling в секундах
            retry_delay: Задержка перед повторной попыткой при ошибке
            chat_logger: Логгер для сообщений чата
            error_logger: Логгер для ошибок
        """
        self.base_url = base_url.rstrip('/')
        self.room_token = room_token
        self.username = username
        self.app_password = app_password
        self.timeout = timeout
        self.retry_delay = retry_delay
        
        self.api_endpoint = f"{self.base_url}/ocs/v2.php/apps/spreed/api/v1/chat/{room_token}"
        self.auth = HTTPBasicAuth(username, app_password)
        self.headers = {
            'Accept': 'application/json',
            'OCS-APIRequest': 'true'
        }
        
        self.last_known_message_id = 0
        self.running = False
        
        self.logger = chat_logger or logging.getLogger('chat_monitor')
        self.error_logger = error_logger or logging.getLogger('errors')
    
    def connect(self) -> bool:
        """
        Инициализация подключения к API.
        
        Returns:
            True если подключение успешно, False иначе
        """
        try:
            # Первый запрос для получения текущего состояния
            response = self._make_request()
            if response:
                # Получаем последний ID сообщения из ответа
                if 'ocs' in response and 'data' in response['ocs']:
                    messages = response['ocs']['data']
                    if messages and len(messages) > 0:
                        # Находим максимальный ID
                        max_id = max(msg.get('id', 0) for msg in messages if isinstance(msg, dict))
                        self.last_known_message_id = max_id
                return True
            return False
        except Exception as e:
            self.error_logger.error(f"Ошибка при подключении: {e}", exc_info=True)
            return False
    
    def _make_request(self, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Выполняет HTTP запрос к API.
        
        Args:
            params: Дополнительные параметры запроса
        
        Returns:
            JSON ответ или None при ошибке
        """
        try:
            request_params = {
                'lookIntoFuture': '1',
                'setReadMarker': '0',
                'timeout': str(self.timeout)
            }
            
            if params:
                request_params.update(params)
            
            if self.last_known_message_id > 0:
                request_params['lastKnownMessageId'] = str(self.last_known_message_id)
            
            response = requests.get(
                self.api_endpoint,
                auth=self.auth,
                headers=self.headers,
                params=request_params,
                timeout=self.timeout + 10  # Небольшой запас для timeout
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.error_logger.error(f"Ошибка HTTP запроса: {e}", exc_info=True)
            return None
        except Exception as e:
            self.error_logger.error(f"Неожиданная ошибка при запросе: {e}", exc_info=True)
            return None
    
    def get_new_messages(self) -> List[Dict[str, Any]]:
        """
        Получает новые сообщения через long polling.
        
        Returns:
            Список новых сообщений
        """
        response = self._make_request()
        
        if not response:
            return []
        
        try:
            # Извлекаем сообщения из ответа OCS API
            if 'ocs' in response and 'data' in response['ocs']:
                messages = response['ocs']['data']
                
                if not isinstance(messages, list):
                    return []
                
                # Фильтруем только новые сообщения
                new_messages = []
                for msg in messages:
                    if isinstance(msg, dict):
                        msg_id = msg.get('id', 0)
                        if msg_id > self.last_known_message_id:
                            new_messages.append(msg)
                            self.last_known_message_id = max(self.last_known_message_id, msg_id)
                
                return new_messages
        except Exception as e:
            self.error_logger.error(f"Ошибка при обработке ответа: {e}", exc_info=True)
        
        return []
    
    def process_message(self, message: Dict[str, Any]) -> None:
        """
        Обрабатывает и логирует сообщение.
        
        Args:
            message: Словарь с данными сообщения
        """
        try:
            # Пропускаем системные сообщения
            if message.get('systemMessage'):
                return
            
            # Извлекаем данные сообщения
            actor_name = message.get('actorDisplayName', message.get('actorId', 'Unknown'))
            message_text = message.get('message', '')
            timestamp = message.get('timestamp', int(time.time()))
            
            # Форматируем timestamp
            time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp))
            
            # Логируем сообщение
            log_entry = f"[{time_str}] [{actor_name}] {message_text}"
            self.logger.info(log_entry)
            
        except Exception as e:
            self.error_logger.error(f"Ошибка при обработке сообщения: {e}", exc_info=True)
    
    def run(self) -> None:
        """
        Основной цикл мониторинга.
        """
        self.running = True
        
        if not self.connect():
            self.error_logger.error("Не удалось подключиться к API")
            return
        
        self.logger.info("Мониторинг чата запущен")
        
        while self.running:
            try:
                messages = self.get_new_messages()
                
                for message in messages:
                    self.process_message(message)
                
                # Небольшая задержка перед следующим запросом
                time.sleep(0.5)
                
            except KeyboardInterrupt:
                self.running = False
                break
            except Exception as e:
                self.error_logger.error(f"Ошибка в цикле мониторинга: {e}", exc_info=True)
                if self.running:
                    time.sleep(self.retry_delay)
    
    def stop(self) -> None:
        """
        Останавливает мониторинг.
        """
        self.running = False
        self.logger.info("Мониторинг чата остановлен")

