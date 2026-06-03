# Notebook Template — DBDE Framework

> **Skill**: `skills/notebook-template.md`  
> **Propósito**: Estructura obligatoria para todos los notebooks del framework. Garantiza consistencia entre notebooks generados por diferentes agentes.

---

## Estructura obligatoria

Todo notebook del DBDE Framework debe seguir esta estructura en orden:

```
1. HEADER     — Identificación del notebook
2. IMPORTS    — Importaciones del framework
3. WIDGETS    — Parámetros de entrada
4. CONFIG     — FrameworkConfig desde widgets
5. PIPELINE   — Lógica de pipeline dentro de pipeline_run()
6. VERIFY     — Verificación post-ejecución
7. DISPLAY    — Resultados visibles
```

---

## Plantilla

```python
# Databricks notebook source
# =============================================================================
# NOTEBOOK:  <notebook_number>_<action>.py
# FEATURE:   <feature-name>
# SPEC:      openspec/changes/<change-id>/specs/<feature>.md
# CONTRACT:  openspec/changes/<change-id>/contract.md
# LAYER:     bronze | silver | gold
# AGENT:     <agent-name> | <model> | <date>
#
# Descripción: <one-line description of what this notebook does>
# Dependencias: <upstream notebooks or tables>
# =============================================================================

# =============================================================================
# SECTION 1: IMPORTS
# =============================================================================
from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator
from framework.src.quality import DataQualityRunner, DataQualityCheck, QualityAction
from framework.src.logging import pipeline_run, get_logger
from pyspark.sql import functions as F

logger = get_logger(__name__)

# =============================================================================
# SECTION 2: WIDGETS — Parámetros de entrada
# =============================================================================
dbutils.widgets.text("env", "dev", "Environment (dev|stg|prod)")
dbutils.widgets.text("catalog", "", "Unity Catalog name")
dbutils.widgets.text("source_path", "", "Source data path (S3/ADLS/GCS)")
dbutils.widgets.text("source_format", "json", "Source format (json|csv|parquet|delta)")
dbutils.widgets.text("target_table", "", "Target table (catalog.schema.table)")
dbutils.widgets.text("merge_keys", "", "Merge keys (comma-separated, Silver only)")
dbutils.widgets.text("pipeline_version", "1.0.0", "Pipeline version")
dbutils.widgets.text("fail_on_error", "false", "Fail pipeline on quality error")

# =============================================================================
# SECTION 3: CONFIG — FrameworkConfig from widgets
# =============================================================================
config = FrameworkConfig.from_widget()

# =============================================================================
# SECTION 4: PIPELINE — Main logic within pipeline_run() context
# =============================================================================
orch = PipelineOrchestrator(config)

with pipeline_run(config, "<task_name>") as run:
    # 4a. READ — Read source data
    # SPEC: <spec-reference> — <requirement>
    df = orch.read_source(
        source_path=config.source_path,
        source_format=config.source_format,
        schema_hints=config.schema_hints,
    )
    
    # 4b. TRANSFORM — Apply transformations
    # SPEC: <spec-reference> — <requirement>
    transformed_df = (df
        .withColumn("<column>", F.<function>(F.col("<source>")))
        .withColumn("_processed_at", F.current_timestamp())
        .withColumn("_pipeline_version", F.lit(config.pipeline_version))
    )
    
    # 4c. WRITE — Write to target
    # SPEC: <spec-reference> — <requirement>
    orch.write_target(
        df=transformed_df,
        target_table=config.target_table,
        merge_keys=config.merge_keys.split(",") if config.merge_keys else None,
    )
    
    # 4d. QUALITY — Run quality checks
    # CONTRACT: openspec/.../contract.md — Quality Rules
    checks = orch.standard_checks(layer=config.layer)
    runner = DataQualityRunner(config, checks)
    result = runner.run(spark.table(config.target_table))
    
    # 4e. METRICS — Log standard metrics
    run.log_metric("records_processed", result.total_records)
    run.log_metric("records_quarantined", result.quarantined_count)
    run.log_metric("quality_score", result.quality_score)
    run.log_param("target_table", config.target_table)
    
    # 4f. QUARANTINE — Route failed records
    if result.quarantined_count > 0:
        orch.write_quarantine(
            result.quarantine_df,
            quarantine_table=f"{config.target_table}_quarantine",
        )

# =============================================================================
# SECTION 5: VERIFY — Post-execution validation
# =============================================================================
target_df = spark.table(config.target_table)
total_rows = target_df.count()

print(f"✓ Target table: {config.target_table}")
print(f"✓ Records written: {total_rows}")
print(f"✓ Quality score: {result.quality_score:.4f}")
print(f"✓ Quarantined: {result.quarantined_count}")

# Verification checks
assert total_rows > 0, f"ERROR: Target table {config.target_table} is empty!"
assert result.quality_score >= config.quality_threshold, \
    f"ERROR: Quality score {result.quality_score:.4f} below threshold {config.quality_threshold}"

# =============================================================================
# SECTION 6: DISPLAY — Results preview
# =============================================================================
display(target_df.limit(10))
```

---

## Checklist de validación del notebook

Antes de considerar un notebook completo, verificar:

- [ ] **Header** presente con FEATURE, SPEC, CONTRACT, LAYER
- [ ] **Widgets** declarados con valores default válidos
- [ ] **FrameworkConfig.from_widget()** usado (no hardcoded config)
- [ ] **pipeline_run()** context manager envuelve toda la lógica
- [ ] **SPEC comments** (`# SPEC: <ref> — <req>`) vinculan código a spec
- [ ] **CONTRACT comments** (`# CONTRACT: <ref> — <rule>`) vinculan código a quality rules
- [ ] **Métricas MLflow** logueadas (records_processed, quality_score, records_quarantined)
- [ ] **Verificación post-ejecución** con asserts o prints
- [ ] **NUNCA hardcoded credentials** — usar dbutils.secrets o env vars
- [ ] **Audit columns** presentes en todas las escrituras (`_processed_at`, `_pipeline_version`)

---

## Variantes por capa

### Bronze (01_ingest)

```python
# Diferencias específicas de Bronze:
df = orch.ingest_bronze(
    source_path=config.source_path,
    source_format=config.source_format,
    target_table=config.target_table,
    checkpoint_path=f"dbfs:/dbde/checkpoints/{config.domain}/{config.env}/",
    schema_hints=config.schema_hints,
)
checks = orch.bronze_standard_checks()  # Not-null + range checks
# Audit columns: _source, _ingested_at, _file_path, _ingested_date, _pipeline_version
```

### Silver (02_transform)

```python
# Diferencias específicas de Silver:
checks = orch.silver_standard_checks()  # PK uniqueness + referential integrity + domain validation
orch.upsert_to_delta(df, target_table, merge_keys=["pk_col"])  # MERGE, no append
# Audit columns: _processed_at, _pipeline_version, _quality_score
```

### Gold (04_publish)

```python
# Diferencias específicas de Gold:
df.write.mode("overwrite").saveAsTable(target_table)  # Full overwrite
spark.sql(f"COMMENT ON TABLE {target_table} IS '<description for Genie Space>'")
# Audit columns: _processed_at, _pipeline_version
# No quality checks — inherited from Silver validation
```

---

## Reglas para agentes

1. **NUNCA generes un notebook sin el header** con FEATURE/SPEC/CONTRACT/LAYER
2. **SIEMPRE usa la plantilla** — no improvises estructura
3. **SIEMPRE referencia spec sections** con `# SPEC: <ref>` comments
4. **SIEMPRE loguea métricas** aunque el pipeline sea trivial
5. **NUNCA uses `collect()`** en DataFrames grandes — usa `display()` o `limit()`
6. **NUNCA hardcodees `mode("overwrite")` en Silver** — debe ser MERGE

---

## Referencias

- `databricks/notebooks/01_ingest.py` — Ejemplo Bronze
- `databricks/notebooks/02_transform.py` — Ejemplo Silver
- `databricks/notebooks/04_publish.py` — Ejemplo Gold
- `framework/src/pipeline.py` — PipelineOrchestrator API
- `skills/data-engineering.md` — Patrones de medallion
- For DLT notebooks: See `skills/databricks-patterns.md` and `.claude/skills/databricks-spark-declarative-pipelines/SKILL.md` for API details
