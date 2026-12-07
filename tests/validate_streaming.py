import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, get_json_object

spark = (
    SparkSession.builder
    .appName("MediPulseStreamingValidation")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

base = "/project/data/streaming"

bronze = spark.read.parquet(f"{base}/bronze")
silver = spark.read.parquet(f"{base}/silver")
quarantine = spark.read.parquet(f"{base}/quarantine")

bronze_count = bronze.count()
silver_count = silver.count()
invalid_count = quarantine.count()

duplicate_count = (
    silver.groupBy("event_id")
    .count()
    .filter(col("count") > 1)
    .count()
)

valid_raw = bronze.join(
    quarantine.select("topic", "partition", "offset"),
    ["topic", "partition", "offset"],
    "left_anti"
)

raw_ids = valid_raw.withColumn(
    "event_id",
    get_json_object(col("raw_json"), "$.event_id")
)

duplicates_removed = (
    raw_ids.groupBy("event_id")
    .count()
    .filter(col("count") > 1)
    .selectExpr("sum(count - 1) AS removed")
    .first()["removed"] or 0
)

unexpected_invalid = quarantine.filter(
    col("source").isNull() |
    (col("source") != "validation_test")
).count()

test_valid = silver.filter(
    col("source") == "validation_test"
).count()

test_invalid = quarantine.filter(
    col("source") == "validation_test"
).count()

missing_events = (
    raw_ids.select("event_id").distinct()
    .join(
        silver.select("event_id").distinct(),
        "event_id",
        "left_anti"
    ).count()
)

checks = {
    "Raw events received": bronze_count > 0,
    "Valid events processed": silver_count > 0,
    "No duplicate event IDs in Silver": duplicate_count == 0,
    "All four topics processed":
        silver.select("topic").distinct().count() == 4,
    "No unexpected invalid events": unexpected_invalid == 0,
    "Duplicate removal verified": duplicates_removed > 0,
    "Invalid event quarantine verified": test_invalid > 0,
    "Recovery test events processed": test_valid > 0,
    "No missing valid event IDs": missing_events == 0,
    "Record counts reconciled":
        bronze_count == (
            silver_count + invalid_count + duplicates_removed
        )
}

print("\n" + "=" * 60)
print("MEDIPULSE 360 FINAL STREAMING VALIDATION")
print("=" * 60)

print(f"Bronze records      : {bronze_count}")
print(f"Silver records      : {silver_count}")
print(f"Quarantined records : {invalid_count}")
print(f"Duplicates removed  : {duplicates_removed}")
print(f"Remaining duplicates: {duplicate_count}")

silver.groupBy("topic").count().orderBy("topic").show(
    truncate=False
)

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

report = {
    "bronze_records": bronze_count,
    "silver_records": silver_count,
    "quarantined_records": invalid_count,
    "duplicates_removed": duplicates_removed,
    "remaining_duplicates": duplicate_count,
    "checks": checks,
    "all_passed": all(checks.values())
}

with open(
    "/project/docs/streaming_validation_report.json",
    "w"
) as file:
    json.dump(report, file, indent=4)

print("=" * 60)

if all(checks.values()):
    print("ALL STREAMING VALIDATION CHECKS PASSED")
else:
    print("SOME CHECKS REQUIRE REVIEW")

print("Validation report saved in docs folder")

spark.stop()