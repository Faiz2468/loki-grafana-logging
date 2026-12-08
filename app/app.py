import logging
import random
import time

from prometheus_client import Counter, Histogram, start_http_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s level=%(levelname)s msg=%(message)s",
)
log = logging.getLogger("sample-app")

ENDPOINTS = ["/login", "/checkout", "/search", "/profile"]

REQUESTS = Counter(
    "sample_app_requests_total",
    "Total simulated requests",
    ["endpoint", "status"],
)
LATENCY = Histogram(
    "sample_app_request_latency_seconds",
    "Simulated request latency in seconds",
    ["endpoint"],
    buckets=(0.05, 0.1, 0.25, 0.5, 0.75, 1.0),
)

start_http_server(8000)

while True:
    endpoint = random.choice(ENDPOINTS)
    latency_ms = random.randint(20, 900)
    roll = random.random()
    if roll < 0.10:
        status = "500"
        log.error("request failed endpoint=%s status=500 latency_ms=%d", endpoint, latency_ms)
    elif roll < 0.25:
        status = "200"
        log.warning("slow request endpoint=%s status=200 latency_ms=%d", endpoint, latency_ms)
    else:
        status = "200"
        log.info("request ok endpoint=%s status=200 latency_ms=%d", endpoint, latency_ms)
    REQUESTS.labels(endpoint=endpoint, status=status).inc()
    LATENCY.labels(endpoint=endpoint).observe(latency_ms / 1000)
    time.sleep(random.uniform(0.5, 2))