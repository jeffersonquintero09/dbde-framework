# SKILL: Spark Optimization — Performance Patterns for Databricks
# Applies to: All agents writing PySpark or SQL on Databricks
# Version: Spark 3.5+ / Databricks Runtime 15.x

## Purpose
Performance patterns to avoid common Spark anti-patterns and maximize Databricks efficiency.

---

## 1. Shuffle Optimization

```python
# Set shuffle partitions based on data size
# Rule: ~128MB per partition after shuffle
spark.conf.set("spark.sql.shuffle.partitions", "auto")  # DBR 15+: adaptive default

# For small joins: broadcast smaller table (< 100MB)
from pyspark.sql.functions import broadcast

result = large_df.join(broadcast(small_df), "key")

# Avoid: joining without broadcast on small lookup tables
# BAD: orders.join(status_lookup, "status_code")  # shuffle 10B rows for a 200-row lookup
# GOOD: orders.join(broadcast(status_lookup), "status_code")
```

---

## 2. Predicate Pushdown and Partition Pruning

```python
# ALWAYS filter on partition column first — enables partition pruning
df = spark.read.table("main_prod.bronze_sales.orders_raw") \
    .filter("_ingested_date >= '2024-01-01'") \   # partition pruning: reads only matching partitions
    .filter("order_id IS NOT NULL")

# BAD: reading all partitions then filtering
df = spark.read.table("...").filter("status = 'confirmed'")  # status is not partition key
```

---

## 3. OPTIMIZE and Z-ORDER

Run after large writes to improve read performance:

```sql
-- Compact small files and co-locate related data
OPTIMIZE main_prod.silver_sales.orders
ZORDER BY (order_id, customer_id);

-- For time-series data: Z-ORDER by date for time-range queries
OPTIMIZE main_prod.gold_sales.daily_revenue
ZORDER BY (date);
```

**Rules:**
- Run `OPTIMIZE` weekly on Silver/Gold tables (or after large backfills)
- Z-ORDER by the column(s) most used in WHERE and JOIN conditions
- Never Z-ORDER on partition columns (already pruned)
- Automate via Databricks Lakehouse Monitoring or VACUUM schedule

---

## 4. Cache Strategy

```python
# Cache when a DataFrame is used multiple times in the same job
df_silver = spark.read.table("...orders").cache()
df_silver.count()  # Force materialization

try:
    # Multiple downstream uses
    valid = df_silver.filter("amount > 0")
    quarantine = df_silver.filter("amount <= 0")
    ...
finally:
    df_silver.unpersist()  # Always release

# Avoid: caching DataFrames used only once
# Avoid: caching tables > 10GB in memory (use disk spill instead)
```

---

## 5. Window Functions (avoid full shuffles)

```python
from pyspark.sql.functions import row_number, lag, lead
from pyspark.sql.window import Window

# Deduplicate: keep latest record per key
w = Window.partitionBy("order_id").orderBy(col("_ingested_at").desc())
df_deduped = df.withColumn("rn", row_number().over(w)).filter("rn = 1").drop("rn")

# Running total
w_running = Window.partitionBy("customer_id").orderBy("order_date") \
    .rowsBetween(Window.unboundedPreceding, Window.currentRow)

df = df.withColumn("cumulative_spend", spark_sum("amount").over(w_running))
```

---

## 6. Adaptive Query Execution (AQE)

Databricks enables AQE by default. Ensure these are set:

```python
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
```

For data-skewed joins (e.g. one customer_id = 90% of data):

```python
# Add salt to skewed key, then aggregate
from pyspark.sql.functions import concat, lit, (rand() * 10).cast("int").alias("salt")

df_salted = large_df.withColumn("join_key", concat("customer_id", lit("_"), (rand() * 10).cast("int")))
```

---

## 7. Delta Lake Write Optimization

```python
# Batch upsert: repartition to match target file size before merge
df.repartition(10, "order_date") \
  .write.format("delta") \
  .mode("overwrite") \
  .option("dataChange", "false") \   # No data change = skip CDF + faster
  .saveAsTable("...")

# Streaming: set trigger mode appropriately
.trigger(availableNow=True)          # Batch: process all available files once
.trigger(processingTime="5 minutes") # Micro-batch: real-time streaming

# Always enable Photon for compute-heavy transforms
# (Set in cluster config: runtime_engine: PHOTON)
```

---

## 8. Anti-Patterns to Avoid

| Anti-pattern                           | Fix                                            |
|----------------------------------------|------------------------------------------------|
| `collect()` on large DataFrame         | Use `show()`, `display()`, or aggregations     |
| UDF instead of built-in functions      | Use `pyspark.sql.functions.*` whenever possible|
| `for` loop over DataFrame rows         | Use `map`, `withColumn`, or SQL expressions    |
| Cross join (cartesian product)         | Always specify join condition; use broadcast   |
| Reading entire table to count rows     | Use `DESCRIBE DETAIL` or `COUNT` via SQL       |
| Writing many small files               | Repartition before write; run OPTIMIZE after   |
| Nested DataFrames / struct explosions  | Flatten early with `select` + `col("a.b")`    |

---

## 9. Photon-Optimized Operations

Photon accelerates these operations significantly:

- Joins (hash, sort-merge, broadcast)
- Delta MERGE INTO
- Aggregations (group by, window)
- Delta OPTIMIZE and Z-ORDER
- SQL scans with predicates

**Enable Photon in cluster config:**
```yaml
runtime_engine: PHOTON
```

---

## 10. Memory Tuning

```python
# Increase driver memory for large collects
spark.conf.set("spark.driver.memory", "8g")

# Increase executor memory for shuffle-heavy jobs
spark.conf.set("spark.executor.memory", "16g")
spark.conf.set("spark.memory.fraction", "0.8")

# Spill to disk for skewed workloads
spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "256m")
```
