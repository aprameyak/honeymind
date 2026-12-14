from __future__ import annotations

import json
import os

import httpx

from events.bus import EVENTS_TOPIC, kafka_enabled


def consume_once(limit: int = 50) -> int:
    if not kafka_enabled():
        return 0
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        EVENTS_TOPIC,
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "kafka:9092"),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        group_id="honeymind-backend",
        consumer_timeout_ms=1000,
        value_deserializer=lambda value: json.loads(value.decode()),
    )
    written = 0
    ingest = os.getenv("BACKEND_INGEST_URL", "http://127.0.0.1:8000/ingest/events")
    token = os.getenv("INGEST_TOKEN", "")
    headers = {"x-ingest-token": token} if token else {}
    try:
        for message in consumer:
            httpx.post(ingest, json=message.value, headers=headers, timeout=5.0)
            written += 1
            if written >= limit:
                break
    finally:
        consumer.close()
    return written


if __name__ == "__main__":
    print(consume_once())
