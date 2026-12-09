from pathlib import Path
from collections import defaultdict
import re

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"
MODELS_DIR = ROOT / "warehouse" / "dbt" / "models"

folders = [
    "01_dimensions",
    "02_facts",
    "03_kpi_views",
    "04_dashboard"
]

files = [
    file
    for folder in folders
    for file in sorted((SQL_DIR / folder).glob("*.sql"))
]

model_names = {file.stem for file in files}
sources = defaultdict(set)
generated = []

if len(files) != 20:
    raise RuntimeError(
        f"Expected 20 SQL definitions, found {len(files)}"
    )


def source_reference(dataset, table):

    sources[dataset].add(table)

    source_name = (
        "gold_base" if dataset == "gold" else dataset
    )

    return "{{ source('" + source_name + "', '" + table + "') }}"


def replace_reference(match):

    dataset = match.group(1)
    table = match.group(2)

    if dataset == "gold" and table in model_names:

        return "{{ ref('" + table + "') }}"

    return source_reference(dataset, table)


for file in files:

    ddl = file.read_text(encoding="utf-8-sig")
    name = file.stem

    if re.match(
        r"\s*CREATE\s+(?:OR\s+REPLACE\s+)?TABLE\b",
        ddl,
        re.I
    ):

        columns = re.findall(
            r"(?m)^[ \t]+([A-Za-z_]\w*)[ \t]+[A-Z][A-Z0-9_]*\b",
            ddl
        )

        if not columns:
            raise RuntimeError(f"No columns found: {name}")

        selection = ",\n    ".join(
            f"`{column}`" for column in columns
        )

        model = (
            "SELECT\n    "
            + selection
            + "\nFROM "
            + source_reference("gold", name)
        )

        model_type = "Base model"

    else:

        match = re.search(
            r"\bAS\s+(SELECT|WITH)\b",
            ddl,
            re.I
        )

        if not match:
            raise RuntimeError(f"View query not found: {name}")

        model = ddl[match.start(1):].strip().rstrip(";")

        model = re.sub(
            r"`medipulse-360\.(bronze|silver|gold)\.([A-Za-z_]\w*)`",
            replace_reference,
            model
        )

        model_type = "Analytical model"

    if "medipulse-360." in model:
        raise RuntimeError(f"Unconverted reference in {name}")

    generated.append(
        (file, model, model_type)
    )


for file, model, model_type in generated:

    destination = MODELS_DIR / file.parent.name

    destination.mkdir(parents=True, exist_ok=True)

    (destination / file.name).write_text(
        model + "\n",
        encoding="utf-8"
    )

    print(f"CREATED | {file.stem} | {model_type}")


yaml_lines = ["version: 2", "", "sources:"]

for dataset, tables in sorted(sources.items()):

    source_name = (
        "gold_base" if dataset == "gold" else dataset
    )

    yaml_lines.extend([
        f"  - name: {source_name}",
        "    database: medipulse-360",
        f"    schema: {dataset}",
        "    tables:"
    ])

    for table in sorted(tables):

        yaml_lines.append(f"      - name: {table}")

(MODELS_DIR / "sources.yml").write_text(
    "\n".join(yaml_lines) + "\n",
    encoding="utf-8"
)

print("=" * 60)
print("MEDIPULSE 360 - DBT MODEL GENERATION")
print("=" * 60)
print("Total models:", len(generated))
print("Source datasets:", len(sources))
print("Source tables:", sum(len(t) for t in sources.values()))
print("dbt sources configuration created")
print("ALL MODELS GENERATED SUCCESSFULLY")
print("=" * 60)
