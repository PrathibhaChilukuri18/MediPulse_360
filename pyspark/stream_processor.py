from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, from_json, current_timestamp,
    to_timestamp, when, to_date,
    coalesce, lit
)
from pyspark.sql.types import (
    StructType, StructField,
    StringType, IntegerType
)

spark = (
    SparkSession.builder
    .appName("MediPulse360Streaming")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

schema = StructType([
    StructField("event_id", StringType()),
    StructField("event_type", StringType()),
    StructField("timestamp", StringType()),
    StructField("source", StringType()),
    StructField("schema_version", IntegerType()),
    StructField("visit_id", StringType()),
    StructField("patient_id", StringType()),
    StructField("department_id", StringType()),
    StructField("ward_id", StringType()),
    StructField("bed_id", StringType()),
    StructField("severity", StringType()),
    StructField("status", StringType()),
    StructField("previous_status", StringType())
])

topics = (
    "emergency_arrivals,"
    "admissions,"
    "discharges,"
    "bed_status_changes"
)

raw_stream = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "kafka:29092")
    .option("subscribe", topics)
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "true")
    .load()
)

parsed_stream = raw_stream.select(
    col("topic"),
    col("partition"),
    col("offset"),
    col("timestamp").alias("kafka_timestamp"),
    col("value").cast("string").alias("raw_json"),
    from_json(
        col("value").cast("string"),
        schema
    ).alias("event")
)

events = parsed_stream.select(
    "topic",
    "partition",
    "offset",
    "kafka_timestamp",
    "raw_json",
    "event.*"
)

events = (
    events
    .withColumn(
        "event_timestamp",
        to_timestamp(col("timestamp"))
    )
    .withColumn(
        "processed_at",
        current_timestamp()
    )
    .withColumn(
        "event_date",
        to_date(col("event_timestamp"))
    )
)

expected_type = (
    when(
        col("topic") == "emergency_arrivals",
        "emergency_arrival"
    )
    .when(col("topic") == "admissions", "admission")
    .when(col("topic") == "discharges", "discharge")
    .when(
        col("topic") == "bed_status_changes",
        "bed_status_change"
    )
)

valid_condition = (
    col("event_id").isNotNull()
    & (col("event_id") != "")
    & col("event_timestamp").isNotNull()
    & (col("schema_version") == 1)
    & (col("event_type") == expected_type)
    & col("patient_id").isNotNull()
    & col("visit_id").isNotNull()
    & col("department_id").isNotNull()
    & (
        (
            (col("event_type") == "emergency_arrival")
            & col("severity").isin(
                "Low", "Moderate", "High", "Critical"
            )
            & (col("status") == "Waiting")
        )
        |
        (
            (col("event_type") == "admission")
            & col("bed_id").isNotNull()
            & (col("status") == "Admitted")
        )
        |
        (
            (col("event_type") == "discharge")
            & col("bed_id").isNotNull()
            & (col("status") == "Discharged")
        )
        |
        (
            (col("event_type") == "bed_status_change")
            & col("bed_id").isNotNull()
            & (
                (
                    (col("previous_status") == "Available")
                    & (col("status") == "Occupied")
                )
                |
                (
                    (col("previous_status") == "Occupied")
                    & (col("status") == "Available")
                )
            )
        )
    )
)

validated = events.withColumn(
    "validation_status",
    when(
        coalesce(valid_condition, lit(False)),
        "Valid"
    ).otherwise("Invalid")
)

valid_events = (
    validated
    .filter(col("validation_status") == "Valid")
    .withWatermark("event_timestamp", "24 hours")
    .dropDuplicatesWithinWatermark(["event_id"])
)

invalid_events = validated.filter(
    col("validation_status") == "Invalid"
)

bronze_query = (
    raw_stream
    .select(
        "topic",
        "partition",
        "offset",
        "timestamp",
        col("value").cast("string").alias("raw_json")
    )
    .writeStream
    .format("parquet")
    .outputMode("append")
    .option(
        "path",
        "/project/data/streaming/bronze"
    )
    .option(
        "checkpointLocation",
        "/project/data/checkpoints/bronze"
    )
    .trigger(processingTime="10 seconds")
    .start()
)

silver_query = (
    valid_events.writeStream
    .format("parquet")
    .outputMode("append")
    .partitionBy("event_date")
    .option(
        "path",
        "/project/data/streaming/silver"
    )
    .option(
        "checkpointLocation",
        "/project/data/checkpoints/silver"
    )
    .trigger(processingTime="10 seconds")
    .start()
)

invalid_query = (
    invalid_events.writeStream
    .format("parquet")
    .outputMode("append")
    .option(
        "path",
        "/project/data/streaming/quarantine"
    )
    .option(
        "checkpointLocation",
        "/project/data/checkpoints/quarantine"
    )
    .trigger(processingTime="10 seconds")
    .start()
)

print("=" * 60)
print("MEDIPULSE 360 STREAMING PIPELINE STARTED")
print("Listening to all four Kafka topics")
print("Bronze, Silver and Quarantine pipelines active")
print("=" * 60)

spark.streams.awaitAnyTermination()