from google.cloud import bigquery
from pathlib import Path

client = bigquery.Client(project="medipulse-360")

query = """
SELECT
    table_name,
    table_type,
    ddl
FROM `medipulse-360.gold.INFORMATION_SCHEMA.TABLES`
ORDER BY table_name
"""

folders = {
    "dimensions": "sql/01_dimensions",
    "facts": "sql/02_facts",
    "kpis": "sql/03_kpi_views",
    "dashboard": "sql/04_dashboard",
    "validation": "sql/05_validation"
}

for folder in folders.values():
    Path(folder).mkdir(parents=True, exist_ok=True)

count = 0

for row in client.query(query).result():

    name = row.table_name

    if name.startswith("dim_"):
        folder = folders["dimensions"]

    elif name.startswith("fact_"):
        folder = folders["facts"]

    elif name.startswith("kpi_"):
        folder = folders["kpis"]

    elif name == "executive_dashboard":
        folder = folders["dashboard"]

    else:
        continue

    if not row.ddl:
        print(f"Missing definition: {name}")
        continue

    file_path = Path(folder) / f"{name}.sql"

    file_path.write_text(
        row.ddl.rstrip().rstrip(";") + ";\n",
        encoding="utf-8"
    )

    print(f"Exported: {file_path}")
    count += 1

print("-" * 50)
print(f"Total SQL definitions exported: {count}")