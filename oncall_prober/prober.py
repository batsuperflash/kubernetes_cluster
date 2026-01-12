import sys
import logging
import requests
import time
import signal
from environs import Env
from prometheus_client import start_http_server, Gauge, Counter, Histogram

# Метрики Prometheus
PROBER_API_CHECK_TOTAL = Counter(
    "prober_api_check_total", 
    "Total count of API checks to Oncall"
)
PROBER_API_CHECK_SUCCESS_TOTAL = Counter(
    "prober_api_check_success_total", 
    "Total count of successful API checks"
)
PROBER_API_CHECK_FAIL_TOTAL = Counter(
    "prober_api_check_fail_total", 
    "Total count of failed API checks"
)
PROBER_API_RESPONSE_TIME = Histogram(
    'prober_api_response_time_seconds',
    'Oncall API response time in seconds',
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0]
)
PROBER_HTTP_RESPONSE_CODE = Gauge(
    "prober_http_response_code",
    "HTTP response code from last API check"
)
PROBER_RESPONSE_SIZE_BYTES = Gauge(
    "prober_response_size_bytes",
    "Size of API response in bytes"
)
PROBER_USERS_COUNT = Gauge(
    "prober_users_count",
    "Number of users returned by API"
)
PROBER_API_AVAILABLE = Gauge(
    "prober_api_available",
    "API availability status (1 = available, 0 = unavailable)"
)

env = Env()
env.read_env()

class Config:
    oncall_api_url = env("ONCALL_API_URL", "http://oncall:8080/api/v0")
    scrape_interval = env.int("SCRAPE_INTERVAL", 30)
    log_level = env.log_level("LOG_LEVEL", logging.INFO)
    metrics_port = env.int("METRICS_PORT", 9081)

class OncallMonitor:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'oncall-prober/1.0',
            'Accept': 'application/json'
        })
        
    def check_oncall_api(self):
        """Проверяем доступность Oncall API"""
        PROBER_API_CHECK_TOTAL.inc()
        
        try:
            start_time = time.time()
            
            # Запрос к API Oncall
            response = self.session.get(
                f'{self.config.oncall_api_url}/users',
                timeout=10
            )
            
            response_time = time.time() - start_time
            PROBER_API_RESPONSE_TIME.observe(response_time)
            PROBER_HTTP_RESPONSE_CODE.set(response.status_code)
            PROBER_RESPONSE_SIZE_BYTES.set(len(response.content))
            
            if response.status_code == 200:
                users_data = response.json()
                if isinstance(users_data, list):
                    PROBER_USERS_COUNT.set(len(users_data))
                    PROBER_API_AVAILABLE.set(1)
                    PROBER_API_CHECK_SUCCESS_TOTAL.inc()
                    logging.info(f"API check successful: {len(users_data)} users, response time: {response_time:.3f}s")
                    return True
                else:
                    raise ValueError("Invalid response format: expected list")
            else:
                PROBER_API_AVAILABLE.set(0)
                PROBER_API_CHECK_FAIL_TOTAL.inc()
                logging.error(f"API returned error: {response.status_code}")
                return False
                
        except Exception as e:
            PROBER_API_AVAILABLE.set(0)
            PROBER_API_CHECK_FAIL_TOTAL.inc()
            logging.error(f"API check failed: {e}")
            return False

def main():
    config = Config()
    logging.basicConfig(
        level=config.log_level,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Обработчик для graceful shutdown
    def signal_handler(sig, frame):
        logging.info("Shutting down prober")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logging.info(f"Starting Oncall prober on port {config.metrics_port}")
    logging.info(f"Oncall API URL: {config.oncall_api_url}")
    logging.info(f"Scrape interval: {config.scrape_interval}s")
    
    # Запускаем HTTP сервер для метрик Prometheus
    start_http_server(config.metrics_port)
    
    monitor = OncallMonitor(config)
    
    # Основной цикл
    while True:
        monitor.check_oncall_api()
        time.sleep(config.scrape_interval)

if __name__ == "__main__":
    main()
    