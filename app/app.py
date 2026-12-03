import logging
import random
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s level=%(levelname)s msg=%(message)s",
)
log = logging.getLogger("sample-app")

ENDPOINTS = ["/login", "/checkout", "/search", "/profile"]

while True:
    endpoint = random.choice(ENDPOINTS)
    latency_ms = random.randint(20, 900)
    roll = random.random()
    if roll < 0.10:
        log.error("request failed endpoint=%s status=500 latency_ms=%d", endpoint, latency_ms)
    elif roll < 0.25:
        log.warning("slow request endpoint=%s status=200 latency_ms=%d", endpoint, latency_ms)
    else:
        log.info("request ok endpoint=%s status=200 latency_ms=%d", endpoint, latency_ms)
    time.sleep(random.uniform(0.5, 2))