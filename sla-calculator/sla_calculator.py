import sys
import logging
import signal
import time
from datetime import datetime, timedelta
from prometheus_client import start_http_server, Gauge
import requests

# Конфигурация
SAGE_URL = "https://sage.sre-ab.ru/mage/api/search"
# SAGE_TOKEN = "eyJraWQiOiI2REFFREQ5Q0M5RUIxMDcyQUVDQTE4Qzg1RjMwNERFRDdGMEEyNDkxRERDRTYyNDk5RjlDRTkzRjlEOEJEODI1IiwidHlwIjoiSldUIiwiYWxnIjoiUlMyNTYifQ.eyJpc3MiOiJtYW51bCIsImV4cCI6MTc2MzM4NjIxOCwiaWF0IjoxNzYyNzgxMzU4LCJncm91cCI6WyJzYWdlX2FiMV9wZXJ0c2V2Il0sInVwbiI6ImFiMV9wZXJ0c2V2QGtleWNsb2FrLmxvY2FsaG9zdCIsInBlcm1pc3Npb25zIjpbXSwiY2xpZW50SWQiOiJzYXVyb24iLCJqdGkiOiI4NGMwZmM1Yy0yNWVkLTQ4YmMtOTI1OS0wNjJjNjQ3Mzk4NzQiLCJzdWIiOiIwNjU0ZmI0OC03ZmIxLTRkYTAtYTdmZC03OThhZmZmMjQ4ZGMiLCJlbWFpbCI6ImFiMV9wZXJ0c2V2QGtleWNsb2FrLmxvY2FsaG9zdCJ9.XSvIo1GJqkvn8MnfYzLUoGX79qhafYQrzuo6QKudzwta5Yn0PTwjkQrbaa09eC9o0GSk6RIlULbU73eWWhy0oRyaZ_OHKQ4dlvwM5F5hlSyb45vbDrbj9oT48JZOI6NCqNK4CpDvBjQFllmY9SHkGEUWvaRIy3saQtZguJOGC_683X9b81cj96WsR9xKFhc0YRiq9ZBgnmbwqbwI9AVH5lctU2cuZKNfezAlw2ORZ01tELTL_7UsuT-wY6O_IixzSK-IJRaB1okBv8MLx3WQdCwJgvMryDxe_yqgXCaMGo8GeuSW24mOvKGV_AcrzHZWb77xnK1jsVPRk-R5R1kkGA"
SAGE_TOKEN = "eyJraWQiOiI2REFFREQ5Q0M5RUIxMDcyQUVDQTE4Qzg1RjMwNERFRDdGMEEyNDkxRERDRTYyNDk5RjlDRTkzRjlEOEJEODI1IiwidHlwIjoiSldUIiwiYWxnIjoiUlMyNTYifQ.eyJpc3MiOiJtYW51bCIsImV4cCI6NDEwMjQ0NDgwMCwiaWF0IjoxNzYzNjMzMDI4LCJncm91cCI6WyJzYWdlX2FiMV90YXJhYnJpbmEiXSwidXBuIjoiYWIxX3RhcmFicmluYUBrZXljbG9hay5sb2NhbGhvc3QiLCJwZXJtaXNzaW9ucyI6W10sImNsaWVudElkIjoibmV3X3Rva2VuIiwianRpIjoiOTZiY2MwNWUtNzI1OC00NzJjLWJiMjQtN2FiYzQzMjY3NTgzIn0.vLpeF5pQL5hx9Kbd-DBUq7cnKkyyG2x6cdPpRoUuL9HDxYdvTuiYUMGb3wVPMtw3ucmWCk8084CVX4DVUCwQZIRd4UD90viBniqEwhdiKXXedFG4DFIwixOI_jd2P_LDlZu8U7DF80E99r9mUy1ToS54leZixINvO01G6k49r4JcfGd4A7lvt4K3x8Lpl6N1oIT6sEOiH-RDigSDRM9QYWVSHhd-CeeCJWM0xf-xZHRwVh7xvet6vSMcFxdPfl1nj-UDZPxndTm72ii6Oz5XZ5hWNxwImo-B-5zgoTqt8VZsw3SndSDB5hxPnjEUyKGUhcG1RI5vMksQw8CPvO_Rsw"
SCRAPE_INTERVAL = 300  # 5 минут
METRICS_PORT = 8080

# Prometheus метрики SLA
SLA_AVAILABILITY = Gauge('oncall_sla_availability', 'OnCall API Availability SLA', ['time_window'])
SLA_RESPONSE_TIME = Gauge('oncall_sla_response_time', 'OnCall API Response Time SLA', ['time_window'])
SLA_ERROR_RATE = Gauge('oncall_sla_error_rate', 'OnCall API Error Rate SLA', ['time_window'])
SLA_USERS_COUNT = Gauge('oncall_sla_users_count', 'OnCall Users Count')
SLA_SAGE_STATUS = Gauge('oncall_sla_sage_status', 'Sage API connection status')

# Глобальные переменные для хранения истории
metric_history = {
    'prober_api_check_total': [],
    'prober_api_check_success_total': [],
    'prober_api_check_fail_total': []  # ДОБАВИЛ для error rate
}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s') # формат логирования
logger = logging.getLogger(__name__)

class SageClient:
    def __init__(self):
        self.headers = {
            'Authorization': f'Bearer {SAGE_TOKEN}',
            'Content-Type': 'application/json',
            'Source': 'oncall-sla-monitoring',
            'accept': '*/*'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def get_metric_value(self, metric_name): #get_metric_value  (reset image)
        """
        Простой запрос текущего значения метрики из Sage API
        """
        try:
            # Формируем временной диапазон (последний час)
            end_time = datetime.utcnow() # Текущее время UTC
            start_time = end_time - timedelta(hours=1)

            # Формируем запрос
            query = {
                "query": f"pql {{__name__=\"{metric_name}\"}}",
                "size": 10,
                "startTime": start_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "endTime": end_time.strftime("%Y-%m-%dT%H:%M:%SZ")
            }

            logger.info(f"🔍 Запрашиваем метрику: {metric_name}")
            
            # Отправляем запрос к Sage API
            response = self.session.post(
                SAGE_URL,
                json=query,
                timeout=30
            )

            logger.info(f"📡 Статус ответа: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Извлекаем данные из ответа
                if 'hits' in data and isinstance(data['hits'], list) and len(data['hits']) > 0:
                    # Берем последнюю запись (самую актуальную)
                    latest_hit = data['hits'][-1]
                    value = latest_hit.get('value')
                    
                    if value is not None:
                        logger.info(f"✅ {metric_name} = {value}")
                        SLA_SAGE_STATUS.set(1)
                        return float(value)
                    else:
                        logger.warning("⚠️ В записи нет значения value")
                else:
                    logger.warning("⚠️ Нет данных в ответе")
            
            # Если что-то пошло не так
            logger.error(f"❌ Ошибка запроса: {response.status_code} - {response.text}")
            SLA_SAGE_STATUS.set(0)
            return None
            
        except Exception as e:
            logger.error(f"💥 Ошибка при запросе к Sage: {e}")
            SLA_SAGE_STATUS.set(0)
            return None

def calculate_rate_from_history(metric_name, current_value, window_minutes=60):
    """
    Ручной расчет rate метрики на основе истории значений
    """
    try:
        current_time = datetime.utcnow()
        
        # Добавляем текущее значение в историю
        metric_history[metric_name].append({
            'timestamp': current_time,
            'value': current_value
        })
        
        # Удаляем старые значения (старше указанного окна)
        cutoff_time = current_time - timedelta(minutes=window_minutes)
        metric_history[metric_name] = [
            point for point in metric_history[metric_name] 
            if point['timestamp'] > cutoff_time
        ]
        
        logger.info(f"📊 История {metric_name}: {len(metric_history[metric_name])} точек")
        
        # Для расчета rate нужно минимум 2 точки
        if len(metric_history[metric_name]) < 2:
            logger.info(f"ℹ️ Недостаточно данных для расчета rate ({metric_name})")
            return 0.0
        
        # Берем самую старую и самую новую точку из истории
        oldest_point = metric_history[metric_name][0]
        newest_point = metric_history[metric_name][-1]
        
        # Вычисляем разницу во времени и значениях
        time_diff = (newest_point['timestamp'] - oldest_point['timestamp']).total_seconds()
        value_diff = newest_point['value'] - oldest_point['value']
        
        logger.info(f"📈 {metric_name}: разница значений = {value_diff}, время = {time_diff:.1f} сек")
        
        if time_diff > 0:
            rate = value_diff / time_diff  # Изменение в секунду
            logger.info(f"📈 {metric_name} rate = {rate:.6f}/сек")
            return rate
        else:
            logger.warning("⚠️ Разница во времени = 0 секунд")
            return 0.0
            
    except Exception as e:
        logger.error(f"💥 Ошибка расчета rate для {metric_name}: {e}")
        return 0.0

def calculate_availability():
    """
    Расчет доступности API
    """
    sage_client = SageClient()
    
    # Получаем текущие значения метрик
    total_current = sage_client.get_metric_value("prober_api_check_total")
    success_current = sage_client.get_metric_value("prober_api_check_success_total")
    
    if total_current is None or success_current is None:
        logger.error("❌ Не удалось получить значения метрик для расчета доступности")
        return None
    
    # Расчет rate за последний час
    total_rate = calculate_rate_from_history("prober_api_check_total", total_current, 60)
    success_rate = calculate_rate_from_history("prober_api_check_success_total", success_current, 60)
    
    logger.info(f"📊 Success rate: {success_rate:.6f}/сек, Total rate: {total_rate:.6f}/сек")
    
    # Расчет доступности
    if total_rate > 0:
        availability = (success_rate / total_rate) * 100
        logger.info(f"📊 Доступность за 1 час: {availability:.2f}%")
        return availability
    else:
        logger.warning("⚠️ Total rate = 0, нельзя рассчитать доступность")
        return None

def calculate_response_time():
    """
    Расчет времени ответа API
    """
    sage_client = SageClient()
    
    # Получаем текущее значение времени ответа
    response_time = sage_client.get_metric_value("prober_api_response_time_seconds")
    
    if response_time is not None:
        logger.info(f"⏱️ Время ответа API: {response_time:.3f} секунд")
        return response_time
    else:
        logger.warning("⚠️ Не удалось получить время ответа API")
        return None

def calculate_error_rate():
    """
    Расчет процента ошибок API
    """
    sage_client = SageClient()
    
    # Получаем текущие значения метрик
    total_current = sage_client.get_metric_value("prober_api_check_total")
    fail_current = sage_client.get_metric_value("prober_api_check_fail_total")
    
    if total_current is None or fail_current is None:
        logger.error("❌ Не удалось получить значения метрик для расчета ошибок")
        return None
    
    # Расчет rate за последний час
    total_rate = calculate_rate_from_history("prober_api_check_total", total_current, 60)
    fail_rate = calculate_rate_from_history("prober_api_check_fail_total", fail_current, 60)  # ИСПРАВИЛ - добавил историю для fail
    
    logger.info(f"📊 Fail rate: {fail_rate:.6f}/сек, Total rate: {total_rate:.6f}/сек")
    
    # Расчет процента ошибок
    if total_rate > 0:
        error_rate = (fail_rate / total_rate) * 100
        logger.info(f"❌ Процент ошибок за 1 час: {error_rate:.2f}%")
        return error_rate
    else:
        logger.warning("⚠️ Total rate = 0, нельзя рассчитать процент ошибок")
        return None

def calculate_users_count():
    """
    Получение количества пользователей
    """
    sage_client = SageClient()
    
    # Получаем текущее количество пользователей
    users_count = sage_client.get_metric_value("prober_users_count")
    
    if users_count is not None:
        logger.info(f"👥 Количество пользователей: {users_count}")
        return users_count
    else:
        logger.warning("⚠️ Не удалось получить количество пользователей")
        return None

def main():
    """
    Главная функция приложения
    """
    # Запускаем HTTP сервер для Prometheus
    start_http_server(METRICS_PORT)
    logger.info(f"🚀 SLA Calculator запущен на порту {METRICS_PORT}")
    logger.info(f"🔗 Sage URL: {SAGE_URL}")
    logger.info(f"⏰ Интервал сбора: {SCRAPE_INTERVAL} секунд")
    logger.info("📈 Используется РУЧНОЙ расчет rate на основе истории")
    
    # Обработчики для graceful shutdown
    def shutdown(signum, frame):
        logger.info("🛑 Остановка SLA Calculator...")
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    # Основной цикл работы
    iteration = 0
    while True:
        iteration += 1
        try:
            logger.info(f"🔄 Итерация #{iteration}")
            
            # 1. Расчет доступности
            availability = calculate_availability()
            if availability is not None:
                SLA_AVAILABILITY.labels(time_window='1h').set(availability)
                logger.info(f"✅ Доступность сохранена: {availability:.2f}%")
            else:
                logger.warning("❌ Не удалось рассчитать доступность")
            
            # 2. Расчет времени ответа
            response_time = calculate_response_time()
            if response_time is not None:
                SLA_RESPONSE_TIME.labels(time_window='5m').set(response_time)
                logger.info(f"✅ Время ответа сохранено: {response_time:.3f}с")
            else:
                logger.warning("❌ Не удалось получить время ответа")
            
            # 3. Расчет процента ошибок
            error_rate = calculate_error_rate()
            if error_rate is not None:
                SLA_ERROR_RATE.labels(time_window='1h').set(error_rate)
                logger.info(f"✅ Процент ошибок сохранен: {error_rate:.2f}%")
            else:
                logger.warning("❌ Не удалось рассчитать процент ошибок")
            
            # 4. Получение количества пользователей
            users_count = calculate_users_count()
            if users_count is not None:
                SLA_USERS_COUNT.set(users_count)
                logger.info(f"✅ Количество пользователей сохранено: {users_count}")
            else:
                logger.warning("❌ Не удалось получить количество пользователей")
                
        except Exception as e:
            logger.error(f"💥 Ошибка в основном цикле: {e}")

        # Ожидание перед следующей итерацией
        time.sleep(SCRAPE_INTERVAL)

if __name__ == "__main__":
    main()