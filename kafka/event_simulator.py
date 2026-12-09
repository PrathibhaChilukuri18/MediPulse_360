import csv
import json
import random
import time
import uuid
import logging
import os

from pathlib import Path
from datetime import datetime, timezone
from kafka import KafkaProducer


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "silver"
STATE_DIR = ROOT / "data" / "streaming" / "state"
LOG_DIR = ROOT / "logs"

STATE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

STATE_FILE = STATE_DIR / "operational_state.json"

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


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def load_csv(filename):
    with open(
        DATA_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


patients = load_csv("patients.csv")


def save_state(state):

    temporary = STATE_FILE.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2)
        file.flush()
        os.fsync(file.fileno())

    for attempt in range(60):

        try:
            os.replace(temporary, STATE_FILE)
            return

        except PermissionError:

            if attempt == 59:
                raise

            time.sleep(0.5)


def load_state():

    if STATE_FILE.exists():

        with open(STATE_FILE, encoding="utf-8") as file:
            state = json.load(file)

        logging.info("Previous operational state restored")

        return state

    beds = load_csv("beds.csv")

    state = {
        "session_id": uuid.uuid4().hex,
        "started_at": timestamp(),
        "beds": {
            bed["bed_id"]: bed
            for bed in beds
        },
        "waiting_queue": [],
        "pending_events": []
    }

    save_state(state)

    logging.info("New operational state initialized")

    return state


def create_event(state, event_type, details):

    return {
        "event_id": (
            f"OPS-{state['session_id']}-{uuid.uuid4().hex}"
        ),
        "event_type": event_type,
        "timestamp": timestamp(),
        "source": "medipulse_simulator",
        "schema_version": 1,
        **details
    }


def enqueue_event(state, topic, event, key):

    state["pending_events"].append({
        "topic": topic,
        "key": key,
        "event": event
    })


def publish_pending(state, producer):

    while state["pending_events"]:

        item = state["pending_events"][0]

        metadata = producer.send(
            item["topic"],
            key=item["key"],
            value=item["event"]
        ).get(timeout=30)

        logging.info(
            "Topic=%s | Event=%s | Partition=%s | Offset=%s",
            item["topic"],
            item["event"]["event_id"],
            metadata.partition,
            metadata.offset
        )

        state["pending_events"].pop(0)

        save_state(state)


def emergency_arrival(state):

    active_patients = {
        bed["patient_id"]
        for bed in state["beds"].values()
        if bed["status"] == "Occupied"
    }

    active_patients.update(
        item["patient_id"]
        for item in state["waiting_queue"]
    )

    eligible = [
        patient for patient in patients
        if patient["patient_id"] not in active_patients
    ]

    if not eligible:
        return

    patient = random.choice(eligible)

    details = {
        "visit_id": "LIVE-" + uuid.uuid4().hex[:12],
        "patient_id": patient["patient_id"],
        "department_id": "D001",
        "severity": random.choices(
            ["Low", "Moderate", "High", "Critical"],
            weights=[25, 45, 25, 5]
        )[0],
        "status": "Waiting"
    }

    event = create_event(
        state,
        "emergency_arrival",
        details
    )

    state["waiting_queue"].append(event)

    enqueue_event(
        state,
        "emergency_arrivals",
        event,
        event["visit_id"]
    )


def admission(state):

    if not state["waiting_queue"]:
        return

    available = [
        bed for bed in state["beds"].values()
        if bed["status"] == "Available"
    ]

    if not available:
        return

    patient = state["waiting_queue"][0]

    preferred = [
        bed for bed in available
        if bed["department_id"] == patient["department_id"]
    ]

    bed = random.choice(preferred or available)

    details = {
        "visit_id": patient["visit_id"],
        "patient_id": patient["patient_id"],
        "department_id": bed["department_id"],
        "ward_id": bed["ward_id"],
        "bed_id": bed["bed_id"]
    }

    event = create_event(
        state,
        "admission",
        {**details, "status": "Admitted"}
    )

    enqueue_event(
        state,
        "admissions",
        event,
        details["visit_id"]
    )

    bed.update({
        **details,
        "status": "Occupied",
        "occupied_since": event["timestamp"],
        "released_at": ""
    })

    bed_event = create_event(
        state,
        "bed_status_change",
        {
            **details,
            "previous_status": "Available",
            "status": "Occupied"
        }
    )

    enqueue_event(
        state,
        "bed_status_changes",
        bed_event,
        bed["bed_id"]
    )

    state["waiting_queue"].pop(0)


def discharge(state):

    occupied = [
        bed for bed in state["beds"].values()
        if bed["status"] == "Occupied"
    ]

    if not occupied:
        return

    bed = random.choice(occupied)

    details = {
        "visit_id": bed["visit_id"],
        "patient_id": bed["patient_id"],
        "department_id": bed["department_id"],
        "ward_id": bed["ward_id"],
        "bed_id": bed["bed_id"]
    }

    event = create_event(
        state,
        "discharge",
        {**details, "status": "Discharged"}
    )

    enqueue_event(
        state,
        "discharges",
        event,
        details["visit_id"]
    )

    bed_event = create_event(
        state,
        "bed_status_change",
        {
            **details,
            "previous_status": "Occupied",
            "status": "Available"
        }
    )

    enqueue_event(
        state,
        "bed_status_changes",
        bed_event,
        bed["bed_id"]
    )

    bed.update({
        "status": "Available",
        "visit_id": "",
        "patient_id": "",
        "occupied_since": "",
        "released_at": event["timestamp"]
    })


def get_counts(state):

    beds = list(state["beds"].values())

    return {
        "total": len(beds),
        "available": sum(
            bed["status"] == "Available"
            for bed in beds
        ),
        "occupied": sum(
            bed["status"] == "Occupied"
            for bed in beds
        ),
        "maintenance": sum(
            bed["status"] == "Maintenance"
            for bed in beds
        ),
        "waiting": len(state["waiting_queue"])
    }


def display_counts(state):

    counts = get_counts(state)

    logging.info(
        "Total beds=%s | Available=%s | Occupied=%s "
        "| Maintenance=%s | Waiting patients=%s",
        counts["total"],
        counts["available"],
        counts["occupied"],
        counts["maintenance"],
        counts["waiting"]
    )


def main():

    state = load_state()

    producer = KafkaProducer(
        bootstrap_servers=["127.0.0.1:9092"],
        value_serializer=lambda value: (
            json.dumps(value).encode("utf-8")
        ),
        key_serializer=lambda key: key.encode("utf-8"),
        acks="all",
        retries=5,
        enable_idempotence=True,
        max_in_flight_requests_per_connection=5
    )

    try:

        print("=" * 60)
        print("MEDIPULSE 360 - STATEFUL EVENT SIMULATOR")
        print("=" * 60)
        print("Session:", state["session_id"])
        print("Persistent state:", STATE_FILE)
        print("=" * 60)

        display_counts(state)

        publish_pending(state, producer)

        while True:

            counts = get_counts(state)

            actions = [emergency_arrival]
            weights = [40]

            if counts["waiting"] and counts["available"]:
                actions.append(admission)
                weights.append(
                    60 if counts["waiting"] >= 5 else 40
                )

            if counts["occupied"]:
                actions.append(discharge)
                weights.append(25)

            action = random.choices(
                actions,
                weights=weights
            )[0]

            action(state)

            save_state(state)

            publish_pending(state, producer)

            display_counts(state)

            time.sleep(random.randint(2, 5))

    except KeyboardInterrupt:

        logging.info("Simulator stopped safely")

    except Exception:

        logging.exception("Simulator failed")
        raise

    finally:

        producer.close(timeout=10)


if __name__ == "__main__":
    main()