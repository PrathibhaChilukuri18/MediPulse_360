import json
import uuid
from datetime import datetime, timezone
from kafka import KafkaProducer

producer = KafkaProducer(
    bootstrap_servers=["127.0.0.1:9092"],
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    acks="all",
    retries=5
)

valid_event = {
    "event_id": str(uuid.uuid4()),
    "event_type": "emergency_arrival",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "source": "validation_test",
    "schema_version": 1,
    "visit_id": "TEST-" + uuid.uuid4().hex[:12],
    "patient_id": "P00001",
    "department_id": "D001",
    "severity": "High",
    "status": "Waiting"
}

# Send one valid event
producer.send(
    "emergency_arrivals", value=valid_event
).get(timeout=30)

print("Valid event sent")

# Send the same event again
producer.send(
    "emergency_arrivals", value=valid_event
).get(timeout=30)

print("Duplicate event sent")

# Send an invalid event
invalid_event = valid_event.copy()
invalid_event["event_id"] = str(uuid.uuid4())
invalid_event["patient_id"] = None
invalid_event["severity"] = "Unknown"

producer.send(
    "emergency_arrivals", value=invalid_event
).get(timeout=30)

print("Invalid event sent")

producer.flush()
producer.close()

print("\nALL THREE TEST EVENTS SENT")