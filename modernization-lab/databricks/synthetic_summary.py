# Databricks notebook source
"""Run in a development workspace only, after uploading the synthetic JSON array.
This notebook is a reference adapter; cloud execution is not claimed.
"""
# COMMAND ----------
dbutils.widgets.text("input_path", "", "Synthetic JSON path in an approved UC Volume")
input_path = dbutils.widgets.get("input_path")
if not input_path.startswith("/Volumes/") or ".." in input_path:
    raise ValueError("Choose a JSON file in an approved Unity Catalog Volume")

# COMMAND ----------
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, LongType, BooleanType
schema = StructType([StructField("kind", StringType()), StructField("status", StringType()),
                     StructField("attempts", LongType()), StructField("synthetic", BooleanType())])
requests = spark.read.schema(schema).option("multiLine", True).json(input_path)
invalid = requests.filter(
    F.col("synthetic").isNull() | (F.col("synthetic") != True)
    | F.col("kind").isNull() | ~F.col("kind").isin("summary", "retry-demo", "fail-demo")
    | F.col("status").isNull() | ~F.col("status").isin("pending", "retry", "succeeded", "dead")
    | F.col("attempts").isNull() | ~F.col("attempts").between(0, 3))
if invalid.limit(1).count():
    raise ValueError("Invalid or non-synthetic input; stop before producing a summary")
display(requests.groupBy("kind", "status").agg(F.count("*").alias("requests"), F.sum("attempts").alias("attempts")))
