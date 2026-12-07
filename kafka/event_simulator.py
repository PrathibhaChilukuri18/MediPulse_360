import csv
import json
import random
import time
import uuid
import logging
from pathlib import Path
from datetime import datetime, timezone
from kafka import KafkaProducer

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "silver"
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "event_simulator.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)


def load_data(filename):
    with open(
        DATA_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


patients = load_data("patients.csv")
departments = load_data("departments.csv")
beds = load_data("beds.csv")

available_beds = {
    bed["bed_id"]: bed
    for bed in beds
    if bed["status"] == "Available"
}

occupied_beds = {
    bed["bed_id"]: bed
    for bed in beds
    if bed["status"] == "Occupied"
}

producer = KafkaProducer(
    bootstrap_servers=["127.0.0.1:9092"],
    value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    key_serializer=lambda key: key.encode("utf-8"),
    acks="all",
    retries=5,
    enable_idempotence=True,
    max_in_flight_requests_per_connection=5
)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def create_event(event_type, details):
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": timestamp(),
        "source": "medipulse_simulator",
        "schema_version": 1,
        **details
    }


def publish(topic, event, key):
    metadata = producer.send(
        topic,
        key=key,
        value=event
    ).get(timeout=30)

    logging.info(
        "Topic=%s | Event=%s | Partition=%s | Offset=%s",
        topic,
        event["event_id"],
        metadata.partition,
        metadata.offset
    )


def emergency_arrival():
    patient = random.choice(patients)
    visit_id = "LIVE-" + uuid.uuid4().hex[:12]

    event = create_event(
        "emergency_arrival",
        {
            "visit_id": visit_id,
            "patient_id": patient["patient_id"],
            "department_id": "D001",
            "severity": random.choices(
                ["Low", "Moderate", "High", "Critical"],
                weights=[25, 45, 25, 5]
            )[0],
            "status": "Waiting"
        }
    )

    publish("emergency_arrivals", event, visit_id)


def admission():
    if not available_beds:
        logging.warning("No available beds")
        return

    bed_id = random.choice(list(available_beds))
    bed = available_beds[bed_id]
    patient = random.choice(patients)

    visit_id = "LIVE-" + uuid.uuid4().hex[:12]

    details = {
        "visit_id": visit_id,
        "patient_id": patient["patient_id"],
        "department_id": bed["department_id"],
        "ward_id": bed["ward_id"],
        "bed_id": bed_id
    }

    event = create_event(
        "admission",
        {**details, "status": "Admitted"}
    )

    publish("admissions", event, visit_id)

    occupied_beds[bed_id] = {
        **bed,
        **details,
        "status": "Occupied"
    }

    del available_beds[bed_id]

    bed_event = create_event(
        "bed_status_change",
        {
            **details,
            "previous_status": "Available",
            "status": "Occupied"
        }
    )

    publish("bed_status_changes", bed_event, bed_id)


def discharge():
    if not occupied_beds:
        logging.warning("No occupied beds")
        return

    bed_id = random.choice(list(occupied_beds))
    bed = occupied_beds[bed_id]

    details = {
        "visit_id": bed["visit_id"],
        "patient_id": bed["patient_id"],
        "department_id": bed["department_id"],
        "ward_id": bed["ward_id"],
        "bed_id": bed_id
    }

    event = create_event(
        "discharge",
        {**details, "status": "Discharged"}
    )

    publish("discharges", event, bed["visit_id"])

    available_beds[bed_id] = {
        **bed,
        "status": "Available",
        "visit_id": "",
        "patient_id": ""
    }

    del occupied_beds[bed_id]

    bed_event = create_event(
        "bed_status_change",
        {
            **details,
            "previous_status": "Occupied",
            "status": "Available"
        }
    )

    publish("bed_status_changes", bed_event, bed_id)


def main():
    logging.info("MediPulse 360 event simulator started")
    logging.info("Available beds: %s", len(available_beds))
    logging.info("Occupied beds: %s", len(occupied_beds))

    try:
        while True:
            action = random.choices(
                [emergency_arrival, admission, discharge],
                weights=[45, 30, 25]
            )[0]

            action()

            logging.info(
                "Available beds=%s | Occupied beds=%s",
                len(available_beds),
                len(occupied_beds)
            )

            time.sleep(random.randint(2, 5))

    except KeyboardInterrupt:
        logging.info("Simulator stopped by user")

    except Exception:
        logging.exception("Simulator failed")
        raise

    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()