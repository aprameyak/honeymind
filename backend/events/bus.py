from __future__ import annotations

import json
import os
from typing import Any


EVENTS_TOPIC = "honeypot.events"
POLICY_TOPIC = "honeypot.policy"


def kafka_enabled() -> bool:
    return os.getenv("KAFKA_ENABLED", "").strip().lower() in {"1", "true", "yes"}


def publish(topic: str, payload: dict[str, Any]) -> bool:
    if not kafka_enabled():
        return False
    try:
        from kafka import KafkaProducer
    except Exception:
        return False
    try:
        producer = KafkaProducer(
            bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "kafka:9092"),
            value_serializer=lambda value: json.dumps(value).encode(),
            request_timeout_ms=2000,
            api_version_auto_timeout_ms=2000,
        )
        producer.send(topic, payload)
        producer.flush(timeout=2)
        producer.close()
        return True
    except Exception:
        return False


def publish_event(payload: dict[str, Any]) -> bool:
    return publish(EVENTS_TOPIC, payload)


def publish_policy(payload: dict[str, Any]) -> bool:
    return publish(POLICY_TOPIC, payload)
