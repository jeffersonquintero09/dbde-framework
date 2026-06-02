# SKILL: Data Analysis — Exploratory and Statistical Patterns
# Applies to: Agents performing EDA, profiling, or statistical analysis on Databricks

## Purpose
Standard patterns for data exploration, profiling, and statistical analysis using PySpark and Databricks.

---

## 1. Data Profiling

```python
from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col, count, countDistinct, sum, avg, min, max,
    stddev, percentile_approx, isnull
)

def profile_dataframe(df: DataFrame, sample_fraction: float = 0.1) -> dict:
    """
    Generate a comprehensive profile of a DataFrame.
    Uses sampling for large datasets to keep it fast.
    """
    sample = df.sample(fraction=min(sample_fraction, 1.0)) if df.count() > 1_000_000 else df
    total_rows = df.count()

    profile = {"total_rows": total_rows, "columns": {}}

    for field in df.schema.fields:
        col_name = field.name
        col_type = str(field.dataType)

        null_count = sample.filter(isnull(col(col_name))).count()
        distinct_count = sample.select(countDistinct(col_name)).collect()[0][0]

        col_profile = {
            "type": col_type,
            "null_count": null_count,
            "null_rate": round(null_count / max(sample.count(), 1), 4),
            "distinct_count": distinct_count,
            "cardinality": "high" if distinct_count > 1000 else "low",
        }

        # Numeric stats
        if "IntegerType" in col_type or "LongType" in col_type or \
           "DoubleType" in col_type or "DecimalType" in col_type:
            stats = sample.select(
                min(col_name).alias("min"),
                max(col_name).alias("max"),
                avg(col_name).alias("mean"),
                stddev(col_name).alias("std"),
                percentile_approx(col_name, 0.5).alias("median"),
            ).collect()[0]
            col_profile.update({
                "min": stats["min"], "max": stats["max"],
                "mean": stats["mean"], "std": stats["std"],
                "median": stats["median"],
            })

        profile["columns"][col_name] = col_profile

    return profile


# Quick display in notebook
def display_profile(df: DataFrame):
    """Print a readable profile for notebook exploration."""
    profile = profile_dataframe(df)
    print(f"Total rows: {profile['total_rows']:,}")
    print(f"{'Column':<30} {'Type':<20} {'Null%':>6} {'Distinct':>10}")
    print("-" * 70)
    for col_name, info in profile["columns"].items():
        print(f"{col_name:<30} {info['type']:<20} "
              f"{info['null_rate']*100:>5.1f}% {info['distinct_count']:>10,}")
```

---

## 2. Distribution Analysis

```python
from pyspark.sql.functions import col, count, round as spark_round, percentile_approx

def value_distribution(df: DataFrame, column: str, top_n: int = 20):
    """Top-N value frequency distribution."""
    return (
        df.groupBy(column)
        .agg(count("*").alias("frequency"))
        .withColumn("pct", spark_round(col("frequency") * 100 / df.count(), 2))
        .orderBy(col("frequency").desc())
        .limit(top_n)
    )

def numeric_distribution(df: DataFrame, column: str):
    """Percentile distribution for numeric columns."""
    percentiles = [0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
    result = df.select(
        percentile_approx(column, percentiles).alias("percentiles")
    ).collect()[0]["percentiles"]
    return dict(zip([f"p{int(p*100)}" for p in percentiles], result))
```

---

## 3. Correlation Analysis

```python
from pyspark.ml.stat import Correlation
from pyspark.ml.feature import VectorAssembler

def compute_correlations(df: DataFrame, numeric_cols: list[str]) -> dict:
    """Compute Pearson correlation matrix for numeric columns."""
    assembler = VectorAssembler(inputCols=numeric_cols, outputCol="features",
                                handleInvalid="skip")
    df_vec = assembler.transform(df.select(numeric_cols)).select("features")

    matrix = Correlation.corr(df_vec, "features").collect()[0]["pearson(features)"]

    result = {}
    for i, col_a in enumerate(numeric_cols):
        for j, col_b in enumerate(numeric_cols):
            if i < j:
                key = f"{col_a}_{col_b}"
                result[key] = round(float(matrix[i, j]), 4)

    return result
```

---

## 4. Time Series Analysis

```python
from pyspark.sql.functions import date_trunc, sum, count, lag
from pyspark.sql.window import Window

def time_series_summary(df: DataFrame, date_col: str, value_col: str,
                         grain: str = "day") -> DataFrame:
    """
    Aggregate and compute period-over-period growth.
    grain: 'day' | 'week' | 'month'
    """
    w = Window.orderBy("period")

    return (
        df
        .withColumn("period", date_trunc(grain, col(date_col)).cast("date"))
        .groupBy("period")
        .agg(
            sum(value_col).alias("total"),
            count("*").alias("record_count"),
        )
        .withColumn("prev_total", lag("total", 1).over(w))
        .withColumn("growth_pct",
            (col("total") - col("prev_total")) / col("prev_total") * 100
        )
        .orderBy("period")
    )
```

---

## 5. Anomaly Detection (simple)

```python
from pyspark.sql.functions import abs as spark_abs, stddev, avg, col

def detect_outliers_zscore(df: DataFrame, column: str,
                            threshold: float = 3.0) -> DataFrame:
    """
    Z-score outlier detection. Flags rows where |z| > threshold.
    threshold=3.0 → flag top/bottom ~0.3% as anomalies.
    """
    stats = df.select(
        avg(column).alias("mean"),
        stddev(column).alias("std")
    ).collect()[0]

    mean_val = stats["mean"]
    std_val = stats["std"] or 1.0  # Avoid division by zero

    return df.withColumn(
        "z_score", (col(column) - mean_val) / std_val
    ).withColumn(
        "is_outlier", spark_abs(col("z_score")) > threshold
    )
```

---

## 6. Notebook Best Practices

```python
# Use display() for rich visualization in Databricks notebooks
display(df.orderBy("date").limit(100))

# Use spark.sql for ad-hoc exploration
spark.sql("""
    SELECT
        status,
        COUNT(*) as count,
        ROUND(AVG(amount), 2) as avg_amount,
        SUM(amount) as total_amount
    FROM main_dev.silver_sales.orders
    GROUP BY status
    ORDER BY count DESC
""").display()

# Profile with built-in Databricks Data Explorer
# After display(), click "+" to add visualizations

# For large tables: always sample first
df_sample = spark.read.table("main_prod.silver_sales.orders").sample(0.01)
display(df_sample.describe())
```
