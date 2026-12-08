import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

DB_DIR = BASE / "data" / "alerts"
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "medipulse_alerts.db"


def get_connection():

    connection = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")

    return connection


def initialize_database():

    connection = get_connection()

    connection.executescript("""

        CREATE TABLE IF NOT EXISTS alerts (
            alert_id TEXT PRIMARY KEY,
            rule_name TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            severity TEXT NOT NULL
                CHECK (severity IN ('Warning', 'Critical')),
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            observed_value REAL,
            threshold_value REAL,
            recipient_role TEXT NOT NULL,
            source TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open'
                CHECK (
                    status IN (
                        'Open',
                        'Acknowledged',
                        'Resolved'
                    )
                ),
            is_test INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            acknowledged_at TEXT,
            acknowledged_by TEXT,
            resolved_at TEXT
        );

        CREATE TABLE IF NOT EXISTS notifications (
            notification_id TEXT PRIMARY KEY,
            alert_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            recipient TEXT NOT NULL,
            delivery_status TEXT NOT NULL
                CHECK (
                    delivery_status IN (
                        'Pending',
                        'Sent',
                        'Failed'
                    )
                ),
            attempt_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            sent_at TEXT,
            error_message TEXT,
            FOREIGN KEY (alert_id)
                REFERENCES alerts(alert_id)
        );

        CREATE TABLE IF NOT EXISTS alert_audit (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id TEXT NOT NULL,
            action TEXT NOT NULL,
            performed_by TEXT NOT NULL,
            previous_status TEXT,
            new_status TEXT,
            details TEXT,
            action_time TEXT NOT NULL,
            FOREIGN KEY (alert_id)
                REFERENCES alerts(alert_id)
        );

        CREATE INDEX IF NOT EXISTS idx_alert_status
        ON alerts(status);

        CREATE INDEX IF NOT EXISTS idx_alert_severity
        ON alerts(severity);

        CREATE INDEX IF NOT EXISTS idx_alert_created
        ON alerts(created_at);

        CREATE INDEX IF NOT EXISTS idx_alert_dedup
        ON alerts(rule_name, entity_id, is_test, created_at);

        CREATE INDEX IF NOT EXISTS idx_notification_status
        ON notifications(delivery_status);

        CREATE INDEX IF NOT EXISTS idx_audit_alert
        ON alert_audit(alert_id);

    """)

    connection.commit()

    tables = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    print("=" * 60)
    print("MEDIPULSE 360 - ALERT DATABASE")
    print("=" * 60)

    print("\nDatabase created successfully")
    print("Database location:", DB_PATH)

    print("\nAVAILABLE TABLES")

    for table in tables:

        name = table["name"]

        count = connection.execute(
            f"SELECT COUNT(*) FROM {name}"
        ).fetchone()[0]

        print(f"{name}: {count} records")

    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    print("\nDatabase integrity:", integrity)
    print("Total tables:", len(tables))

    connection.close()

    print("=" * 60)
    print("ALERT DATABASE INITIALIZATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    initialize_database()