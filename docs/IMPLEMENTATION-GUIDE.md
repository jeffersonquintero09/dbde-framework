# DBDE Framework — Guía Completa de Implementación

> **Versión**: 2.1.0  
> **Última actualización**: 2026-06-02  
> **Audiencia**: Data Engineers, Arquitectos de Datos, DevOps  
> **Basado en**: DBDE Framework + mejores prácticas de [databricks-solutions/ai-dev-kit](https://github.com/databricks-solutions/ai-dev-kit) + [Gentleman-Programming/gentle-ai](https://github.com/Gentleman-Programming/gentle-ai) + [Reflection SDD (Peng Qian)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)

---

## Índice

1. [Escenario A: Proyecto nuevo desde cero](#escenario-a-proyecto-nuevo-desde-cero)
2. [Escenario B: Conectar a proyecto existente](#escenario-b-conectar-a-proyecto-existente)
3. [Conexión con Data Lakes](#conexión-con-data-lakes-s3-adls-gcs)
4. [Configuración de Jobs y Tareas](#configuración-de-jobs-y-tareas)
5. [Flujo SDD Completo (con Reflection Harness)](#flujo-sdd-completo-con-reflection-harness)
6. [Referencia rápida de comandos](#referencia-rápida-de-comandos)

---

## Escenario A: Proyecto nuevo desde cero

### A.1 — Prerrequisitos de infraestructura

Antes de tocar código, asegura que la infraestructura Databricks está lista:

| # | Requisito | Cómo verificarlo |
|---|---|---|
| 1 | **Databricks Account Console** acceso admin | `https://accounts.cloud.databricks.com` |
| 2 | **Unity Catalog** habilitado en el workspace | Workspace → Catalog Explorer → ¿ves `main`? |
| 3 | **SQL Warehouse** creado (Serverless recomendado) | SQL Warehouses → `dbde-sql-warehouse` |
| 4 | **Cluster o Serverless** para notebooks | Compute → Serverless o cluster interactivo |
| 5 | **Databricks CLI** instalado y autenticado | `databricks --version` ≥ 0.295.0 |
| 6 | **Service Principal** para CI/CD | Account Console → Service Principals → `gha-deploy` |
| 7 | **Python 3.11+** local | `python --version` |
| 8 | **uv** package manager | `uv --version` |

```powershell
# Windows: verificar prerequisitos
python --version
databricks --version
uv --version

# Instalar Databricks CLI si falta
irm https://raw.githubusercontent.com/databricks/setup-cli/main/install.ps1 | iex

# Autenticar
databricks configure --profile dbde-dev
```

### A.2 — Bootstrap del framework

```powershell
# 1. Clonar o copiar el framework
git clone https://github.com/tu-org/dbde-framework.git mi-proyecto
cd mi-proyecto

# 2. Instalar dependencias Python
uv pip install -r framework/requirements.txt
uv pip install pytest pytest-cov ruff black

# 3. Verificar que los tests pasan
pytest framework/tests/ -v
```

### A.3 — Configurar Unity Catalog

Ejecuta `databricks/sql/create_schemas.sql` adaptado a tu dominio. Esto crea:

```
<catalog>/
├── bronze_<domain>/     ← raw data (append-only)
├── silver_<domain>/     ← cleaned data (MERGE on PK)
├── gold_<domain>/       ← aggregations (BI/Genie)
├── quarantine_<domain>/ ← rejected records
└── mlflow_experiments/  ← experiment tracking
```

```bash
# Ejecutar el SQL de inicialización
databricks sql execute --warehouse-id <ID> --file databricks/sql/create_schemas.sql
```

### A.4 — Configurar credenciales y Data Lake

Ver [Conexión con Data Lakes](#conexión-con-data-lakes-s3-adls-gcs).

### A.5 — Configurar variables de entorno

Edita `databricks/bundles/databricks.yml` con los valores de tu proyecto:

```yaml
variables:
  catalog:
    description: "Unity Catalog name"
    default: "main_dev"
  
  bronze_schema:
    default: "bronze_sales"
  
  silver_schema:
    default: "silver_sales"
  
  gold_schema:
    default: "gold_sales"
  
  orders_source_path:
    description: "S3/ADLS/GCS path for raw orders"
    default: "s3://raw-sales/orders/"
  
  pipeline_version:
    default: "1.0.0"
```

### A.6 — Configurar secrets en Databricks

```bash
# Crear scope para el framework
databricks secrets create-scope --scope dbde-secrets

# Agregar credenciales de storage (S3, ADLS, GCS)
databricks secrets put --scope dbde-secrets --key s3-access-key
databricks secrets put --scope dbde-secrets --key s3-secret-key

# Agregar token para CI/CD
databricks secrets put --scope dbde-secrets --key cicd-token
```

### A.7 — Definir tu dominio con OpenSpec

```bash
# Con tu agente de IA, inicia SDD:
/sdd:propose "Ingesta de orders desde S3 a Bronze layer"

# Esto genera:
# openspec/changes/YYYYMMDD-orders-bronze-ingestion/
#   ├── proposal.md
#   ├── specs/orders-ingestion.md
#   ├── design.md  (con diagrama Mermaid)
#   ├── tasks.md   (con traceability table)
#   └── testing.md
```

### A.8 — Implementar la ingesta Bronze

Usando el patrón de `databricks/notebooks/01_ingest.py`:

```python
# Databricks notebook source
# MAGIC %run ./framework/setup

from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator
from framework.src.quality import DataQualityRunner
from framework.src.logging import pipeline_run

# 1. Configuración desde widgets
config = FrameworkConfig.from_widget()

# 2. Schema hints (mejores prácticas ai-dev-kit)
ORDERS_SCHEMA_HINTS = """
    order_id STRING,
    customer_id STRING,
    order_date STRING,
    status STRING,
    amount DOUBLE,
    currency STRING
"""

# 3. Pipeline orchestration
orch = PipelineOrchestrator(config)

with pipeline_run(config, "ingest_bronze") as run:
    # Auto Loader — trigger(availableNow=True) para batch
    df = orch.ingest_bronze(
        source_path=config.source_path,
        source_format="json",
        target_table=f"{config.bronze_table}",
        checkpoint_path=f"dbfs:/dbde/checkpoints/{config.domain}/{config.env}/",
        schema_hints=ORDERS_SCHEMA_HINTS,
    )
    
    # 4. Quality checks
    runner = DataQualityRunner(config, orch.bronze_standard_checks())
    result = runner.run(df)
    
    # 5. Write to Bronze + Quarantine
    orch.write_bronze(result.passed_df, config.bronze_table)
    orch.write_quarantine(result.quarantine_df, f"{config.bronze_table}_quarantine")
    
    # 6. MLflow metrics
    run.log_metric("records_processed", result.total_records)
    run.log_metric("records_quarantined", result.quarantined_count)
    run.log_metric("quality_score", result.quality_score)
```

### A.9 — Implementar transformación Silver

```python
# Databricks notebook source
# MAGIC %run ./framework/setup

from pyspark.sql import functions as F
from framework.src.pipeline import PipelineOrchestrator

config = FrameworkConfig.from_widget()
orch = PipelineOrchestrator(config)

with pipeline_run(config, "transform_silver") as run:
    source_df = spark.table(config.bronze_table)
    
    # Transformación: casting, normalización, audit columns
    silver_df = (source_df
        .withColumn("order_id", F.col("order_id").cast("string"))
        .withColumn("amount", F.col("amount").cast("decimal(18,2)"))
        .withColumn("status", F.lower(F.col("status")))
        .withColumn("_processed_at", F.current_timestamp())
        .withColumn("_pipeline_version", F.lit(config.pipeline_version))
    )
    
    # Idempotent MERGE on primary key
    orch.upsert_to_delta(
        df=silver_df,
        target_table=config.silver_table,
        merge_keys=["order_id"],
    )
    
    # Quality check
    runner = DataQualityRunner(config, orch.silver_standard_checks())
    result = runner.run(spark.table(config.silver_table))
    run.log_metric("quality_score", result.quality_score)
```

### A.10 — Implementar Gold + Genie Space

```python
# Databricks notebook source
config = FrameworkConfig.from_widget()

with pipeline_run(config, "publish_gold") as run:
    silver = spark.table(config.silver_table)
    
    # Gold aggregation — preservar dimensiones clave (mejores prácticas ai-dev-kit)
    gold_df = (silver
        .filter(F.col("status").isin("confirmed", "shipped", "delivered"))
        .groupBy("order_date", "status", "currency")
        .agg(
            F.count("order_id").alias("order_count"),
            F.sum("amount").alias("total_revenue"),
            F.avg("amount").alias("avg_order_value"),
        )
        .withColumn("_processed_at", F.current_timestamp())
    )
    
    # Full overwrite para Gold
    gold_df.write.mode("overwrite").saveAsTable(config.gold_table)
    
    # Genie Space: comentar tabla y columnas
    spark.sql(f"""
        COMMENT ON TABLE {config.gold_table} IS
        'Daily revenue aggregation by order date, status, and currency.
         Source: {config.silver_table}. Updated daily by 06:00 UTC.'
    """)
    
    display(gold_df.limit(10))
```

### A.11 — Deploy con Asset Bundles

```bash
# Validar configuración
cd databricks/bundles
databricks bundle validate --target dev

# Deploy a dev
databricks bundle deploy --target dev

# Smoke test: ejecutar el job
databricks bundle run --target dev orders_pipeline_job
```

### A.12 — Configurar CI/CD en GitHub

1. Agregar secrets al repositorio:
   - `DATABRICKS_HOST_DEV`
   - `DATABRICKS_TOKEN_DEV`
   - `DATABRICKS_HOST_STG`
   - `DATABRICKS_TOKEN_STG`
   - `DATABRICKS_HOST_PROD`
   - `DATABRICKS_TOKEN_PROD`

2. Push a `main` activa CI automáticamente
3. Para deploy manual: `gh workflow run deploy.yml --ref main -f target=stg`

---

## Escenario B: Conectar a proyecto existente

### B.1 — Inventario inicial

```sql
-- Catálogo de tablas existentes
SELECT 
    table_catalog,
    table_schema,
    table_name,
    table_type,
    data_source_format
FROM information_schema.tables
WHERE table_schema NOT IN ('information_schema');

-- Jobs existentes
-- Desde CLI:
-- databricks jobs list
```

Documentar en tabla de inventario:

| Recurso | Tipo | Dueño | Acción | Prioridad |
|---|---|---|---|---|
| `prod.bronze.orders_raw` | Tabla existente | Data Eng | Migrar owner al framework | Alta |
| `prod.silver.orders` | Tabla existente | Data Eng | Agregar contratos + calidad | Alta |
| `weekly_report_job` | Job existente | BI | Envolver en MLflow | Media |
| `legacy_ingestion.py` | Notebook | Legacy | Reemplazar con 01_ingest.py | Baja |

### B.2 — Instalar el framework como librería

```bash
# Opción 1: Wheel en Databricks Workspace
cd framework
uv build --wheel
databricks fs cp dist/dbde_framework-1.0.0-py3-none-any.whl dbfs:/dbde/wheels/

# Opción 2: Instalar desde notebook
# %pip install /dbfs/dbde/wheels/dbde_framework-1.0.0-py3-none-any.whl
```

### B.3 — Envolver pipelines existentes con MLflow

**Fase 1: Solo logging (sin cambios en la lógica)**

```python
# En tu notebook existente, agrega esto:
from framework.src.config import FrameworkConfig
from framework.src.logging import pipeline_run

config = FrameworkConfig(
    env="prod",
    catalog="main_prod",
    domain="sales",
    pipeline_version="legacy-2.3.1",
)

with pipeline_run(config, "process_orders") as run:
    # --- TU LÓGICA EXISTENTE NO SE TOCA ---
    spark.read.table("source.orders").write.mode("overwrite").saveAsTable("silver.orders")
    # --- FIN LÓGICA EXISTENTE ---
    
    # Solo métricas
    df = spark.table("silver.orders")
    run.log_metric("record_count", df.count())
```

**Fase 2: Agregar calidad en modo WARN (no bloquea)**

```python
from framework.src.quality import DataQualityRunner, DataQualityCheck, QualityAction

checks = [
    DataQualityCheck("order_id_not_null", "order_id", "not_null", QualityAction.WARN),
    DataQualityCheck("amount_positive", "amount", "range", QualityAction.WARN,
                     min_value=0, max_value=999999.99),
]

runner = DataQualityRunner(config, checks)
result = runner.run(df)

print(f"⚠ Quality score: {result.quality_score:.2f}")
print(f"⚠ Potentially quarantined: {result.quarantine_df.count()} records")
```

**Fase 3: Graduar a QUARANTINE y luego FAIL**

```python
# Semana 1-2: WARN
# Semana 3: QUARANTINE (registros malos van a quarantine table)
# Semana 4+: FAIL (pipeline se detiene si calidad baja)
```

### B.4 — Unificar despliegue con Asset Bundles

1. Crear `databricks/bundles/databricks.yml`
2. Referenciar jobs existentes por ID sin modificarlos:

```yaml
resources:
  jobs:
    legacy_order_import:
      name: "[${bundle.target}] Legacy Order Import"
      existing_job_id: "123456789"  # ID del job existente
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: "UTC"
```

3. Gradualmente reemplazar notebooks legacy con los del framework.

### B.5 — Adoptar SDD solo para cambios nuevos

```
REGLA: Todo cambio NUEVO → pasa por /sdd:propose primero
        Lo que YA existe → no se migra, solo se envuelve
```

---

## Conexión con Data Lakes (S3, ADLS, GCS)

### Patrón general: Credential → External Location → Table/Volume

El patrón recomendado (del ai-dev-kit) para conectar storage externo:

```mermaid
flowchart LR
    A[Storage Credential] --> B[External Location]
    B --> C1[External Table]
    B --> C2[External Volume]
    C1 --> D[Unity Catalog Queries]
    C2 --> E[File Ingestion / Auto Loader]
    
    style A fill:#4a9,color:#fff
    style B fill:#49a,color:#fff
    style C1 fill:#c8a000,color:#000
    style C2 fill:#c8a000,color:#000
```

### AWS S3

```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.catalog import VolumeType

w = WorkspaceClient()

# Paso 1: Crear Storage Credential (IAM Role)
w.storage_credentials.create(
    name="dbde-s3-cred",
    aws_iam_role={"role_arn": "arn:aws:iam::123456789:role/dbde-databricks-role"},
    comment="DBDE Framework S3 access"
)

# Paso 2: Crear External Location
w.external_locations.create(
    name="dbde-s3-raw-data",
    url="s3://raw-sales-data/",
    credential_name="dbde-s3-cred",
    comment="Raw sales data landing zone"
)

# Paso 3a: Crear External Table (para queries directas)
spark.sql("""
    CREATE TABLE main_dev.bronze_sales.orders_external
    LOCATION 's3://raw-sales-data/orders/'
    USING parquet
""")

# Paso 3b: Crear External Volume (para file staging)
w.volumes.create(
    catalog_name="main_dev",
    schema_name="bronze_sales",
    name="orders_landing",
    volume_type=VolumeType.EXTERNAL,
    storage_location="s3://raw-sales-data/orders/",
    comment="Landing zone for orders JSON files"
)

# Paso 4: Usar en Auto Loader
df = (spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "dbfs:/dbde/checkpoints/orders_raw/")
    .load("s3://raw-sales-data/orders/")
)
```

### Azure Data Lake Storage (ADLS)

```python
# Paso 1: Storage Credential con Azure Managed Identity
w.storage_credentials.create(
    name="dbde-adls-cred",
    azure_managed_identity={
        "access_connector_id": "/subscriptions/.../resourceGroups/.../providers/Microsoft.Databricks/accessConnectors/dbde-connector"
    },
    comment="DBDE Framework ADLS access"
)

# Paso 2: External Location
w.external_locations.create(
    name="dbde-adls-raw-data",
    url="abfss://raw@dbdedatalake.dfs.core.windows.net/",
    credential_name="dbde-adls-cred",
)

# Paso 3: External Volume
w.volumes.create(
    catalog_name="main_dev",
    schema_name="bronze_sales",
    name="orders_landing",
    volume_type=VolumeType.EXTERNAL,
    storage_location="abfss://raw@dbdedatalake.dfs.core.windows.net/orders/",
)

# Paso 4: Auto Loader
df = (spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "dbfs:/dbde/checkpoints/orders_raw/")
    .option("cloudFiles.useNotifications", "true")  # ADLS Gen2 notifications
    .load("abfss://raw@dbdedatalake.dfs.core.windows.net/orders/")
)
```

### Google Cloud Storage (GCS)

```python
# Paso 1: Storage Credential con GCP Service Account
w.storage_credentials.create(
    name="dbde-gcs-cred",
    gcp_service_account_key={
        "private_key_id": "...",
        "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n",
        "client_email": "dbde-sa@project.iam.gserviceaccount.com"
    },
)

# Paso 2: External Location
w.external_locations.create(
    name="dbde-gcs-raw-data",
    url="gs://dbde-raw-sales/",
    credential_name="dbde-gcs-cred",
)

# Paso 3: Auto Loader
df = (spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "dbfs:/dbde/checkpoints/orders_raw/")
    .load("gs://dbde-raw-sales/orders/")
)
```

### Variables de entorno para secrets (nunca hardcodear)

```python
# ✅ CORRECTO: Usar dbutils.secrets o env vars
access_key = dbutils.secrets.get("dbde-secrets", "s3-access-key")
storage_path = os.environ.get("SOURCE_PATH", "s3://default-bucket/")

# ❌ INCORRECTO: NUNCA hardcodear credenciales
# access_key = "AKIA1234567890ABCDEF"  # PROHIBIDO
```

---

## Configuración de Jobs y Tareas

### Estructura del Job multi-tarea

```yaml
# databricks/jobs/orders_pipeline_job.yml
resources:
  jobs:
    orders_pipeline:
      name: "[${bundle.target}] Orders Pipeline"
      
      schedule:
        quartz_cron_expression: "0 0 4 * * ?"  # 04:00 UTC diario
        timezone_id: "UTC"
        pause_status: ${if(bundle.target == "prod", "UNPAUSED", "PAUSED")}
      
      email_notifications:
        on_failure:
          - data-engineering@company.com
        on_duration_warning_threshold_exceeded:
          - data-leads@company.com
      
      job_clusters:
        - job_cluster_key: main_cluster
          new_cluster:
            spark_version: "15.4.x-scala2.12"
            node_type_id: ${var.cluster_node_type}
            autoscale:
              min_workers: ${var.min_workers}
              max_workers: ${var.max_workers}
            spark_conf:
              spark.databricks.delta.autoCompact.enabled: "true"
              spark.databricks.delta.optimizeWrite.enabled: "true"
      
      tasks:
        # Task 1: Bronze ingestion
        - task_key: ingest_bronze
          description: "Ingest raw orders from S3 to Bronze layer"
          job_cluster_key: main_cluster
          notebook_task:
            notebook_path: databricks/notebooks/01_ingest.py
            base_parameters:
              env: ${bundle.target}
              catalog: ${var.catalog}
              source_path: ${var.orders_source_path}
              source_format: json
              target_table: ${var.catalog}.${var.bronze_schema}.orders_raw
              pipeline_version: ${var.pipeline_version}
          timeout_seconds: 3600
          max_retries: 2
          min_retry_interval_millis: 300000
          retry_on_timeout: true
        
        # Task 2: Silver transformation (depende de ingest)
        - task_key: transform_silver
          description: "Clean and conform orders to Silver layer"
          depends_on:
            - task_key: ingest_bronze
          job_cluster_key: main_cluster
          notebook_task:
            notebook_path: databricks/notebooks/02_transform.py
            base_parameters:
              env: ${bundle.target}
              catalog: ${var.catalog}
              source_table: ${var.catalog}.${var.bronze_schema}.orders_raw
              target_table: ${var.catalog}.${var.silver_schema}.orders
              merge_keys: order_id
              pipeline_version: ${var.pipeline_version}
          timeout_seconds: 3600
        
        # Task 3: Validation (depende de silver)
        - task_key: validate
          description: "Cross-layer quality validation"
          depends_on:
            - task_key: transform_silver
          job_cluster_key: main_cluster
          notebook_task:
            notebook_path: databricks/notebooks/03_validate.py
            base_parameters:
              env: ${bundle.target}
              catalog: ${var.catalog}
              bronze_table: ${var.catalog}.${var.bronze_schema}.orders_raw
              silver_table: ${var.catalog}.${var.silver_schema}.orders
              fail_on_error: "true"
          timeout_seconds: 1800
        
        # Task 4: Gold publishing (depende de validate)
        - task_key: publish_gold
          description: "Aggregate to Gold layer for BI consumption"
          depends_on:
            - task_key: validate
          job_cluster_key: main_cluster
          notebook_task:
            notebook_path: databricks/notebooks/04_publish.py
            base_parameters:
              env: ${bundle.target}
              catalog: ${var.catalog}
              silver_table: ${var.catalog}.${var.silver_schema}.orders
              gold_table: ${var.catalog}.${var.gold_schema}.daily_revenue
          timeout_seconds: 1800
```

### Agregar una nueva tarea al job existente

```yaml
# Solo agregas un bloque en `tasks:`:
- task_key: ingest_customers
  description: "Ingest customer data from CRM"
  depends_on: []  # Sin dependencia, corre en paralelo con orders
  job_cluster_key: main_cluster
  notebook_task:
    notebook_path: databricks/notebooks/01_ingest_customers.py
    base_parameters:
      env: ${bundle.target}
      catalog: ${var.catalog}
      source_path: ${var.customers_source_path}
      source_format: csv
      target_table: ${var.catalog}.${var.bronze_schema}.customers_raw
```

### Variables de bundle para parametrizar

```yaml
# Agregar en databricks/bundles/databricks.yml
variables:
  customers_source_path:
    description: "Source path for CRM customer data"
    default: "s3://raw-crm/customers/"
  
  cluster_node_type:
    description: "Worker node type"
    default: "i3.xlarge"
  
  min_workers:
    default: 2
  
  max_workers:
    default: 10
```

---

## Flujo SDD Completo (con Reflection Harness)

> **Reflection Harness** — basado en [Reflection SDD (Peng Qian, 2026)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)
> **Fuente**: [qtalen/agentic-ai-playground — 15_OpenSpec_Reflection_Harness](https://github.com/qtalen/agentic-ai-playground/tree/v0.15.1/15_OpenSpec_Reflection_Harness)

### El workflow con Reflection Harness

```mermaid
flowchart TD
    INIT[sdd-init] --> EXPLORE[sdd-explore]
    EXPLORE --> BRIEF[explore-brief.md]
    BRIEF --> PROPOSE[sdd-propose]
    PROPOSE --> REFLECT1[🔍 @sdd-reflector\nLLM diferente]
    REFLECT1 -->|🔴 Issues| FIX1[Arreglar]
    FIX1 --> REFLECT1
    REFLECT1 -->|✅ PASS| FREEZE1[❄️ FREEZE]
    FREEZE1 --> DESIGN[sdd-design]
    DESIGN --> REFLECT2[🔍 @sdd-reflector]
    REFLECT2 -->|🔴| FIX2[Arreglar]
    FIX2 --> REFLECT2
    REFLECT2 -->|✅| FREEZE2[❄️ FREEZE]
    FREEZE2 --> SPECS[sdd-spec]
    SPECS --> REFLECT3[🔍 @sdd-reflector]
    REFLECT3 -->|🔴| FIX3[Arreglar]
    FIX3 --> REFLECT3
    REFLECT3 -->|✅| FREEZE3[❄️ FREEZE]
    FREEZE3 --> TASKS[sdd-tasks]
    TASKS --> REFLECT4[🔍 @sdd-reflector]
    REFLECT4 -->|🔴| FIX4[Arreglar]
    FIX4 --> REFLECT4
    REFLECT4 -->|✅| APPLY
    APPLY[sdd-apply] --> VERIFY[sdd-verify]
    VERIFY -->|PASS| ARCHIVE[sdd-archive]
    VERIFY -->|FAIL| APPLY
    ARCHIVE --> DONE[✅ Change completado]
    
    style REFLECT1 fill:#c8a000,color:#000
    style REFLECT2 fill:#c8a000,color:#000
    style REFLECT3 fill:#c8a000,color:#000
    style REFLECT4 fill:#c8a000,color:#000
    style FREEZE1 fill:#49a,color:#fff
    style FREEZE2 fill:#49a,color:#fff
    style FREEZE3 fill:#49a,color:#fff
    style DONE fill:#4a9,color:#fff
```

### Reglas clave del Reflection Harness

| Regla | Valor | Descripción |
|---|---|---|
| **Batched Creation** | 1 artifact at a time | proposal → design → specs → tasks (en orden estricto) |
| **MAX_ROUNDS** | 5 | Si un lote no pasa en 5 rondas → escalar a humano |
| **Single-round pass** | Si 🔴 Outstanding vacío → freeze | No se necesitan 2 rondas limpias consecutivas |
| **Frozen = immutable** | Decision-level content | Adiciones declarativas (mappings, scenarios) permitidas |
| **LLM diferente** | Reflector ≠ Principal | Revisión cross-model para mayor efectividad |
| **Review log** | `review-log.md` | Append después de cada ronda de revisión |

### Batched Creation + Freeze (CRÍTICO)

NUNCA crees todos los artefactos de una vez:

| # | Artefacto | Revisa contra | Freeze después |
|---|---|---|---|
| 1 | `proposal.md` | `explore-brief.md` | ✅ |
| 2 | `specs/*.md` | proposal frozen | ✅ |
| 3 | `design.md` | proposal + specs frozen | ✅ |
| 4 | **`contract.md`** ⬅ NEW | specs + design frozen | ✅ |
| 5 | `tasks.md` | todos frozen | ✅ |

### Severity Levels

| 🔴 Blocker | 🟡 Should Fix | 💡 Suggestion |
|---|---|---|
| Causaría fallo de implementación o rework | Reduce riesgo de implementación | Mejora calidad sin afectar corrección |
| Bloquea el freeze | No bloquea | Opcional |

### Nuevos artefactos

| Archivo | Fase | Contenido |
|---|---|---|
| `explore-brief.md` | Después de explore | Alternativas rechazadas, mappings completos, data flows, issues pendientes |
| `review-log.md` | Después de cada reflect | Issues 🔴 Fixed, 🟡 Addressed, 🔴 Outstanding por lote y ronda |

### Comandos slash disponibles

| Comando | Propósito | Modo |
|---|---|---|
| `/sdd:propose <feature>` | Crear propuesta de cambio | Sub-agente |
| `/sdd:spec` | Formalizar especificación (RFC 2119) | Sub-agente |
| `/sdd:design` | Generar diseño técnico con diagramas | Sub-agente |
| `/sdd:plan` | Desglosar diseño en tareas atómicas | Sub-agente |
| `/sdd:implement` | Implementar una tarea del plan | Sub-agente |
| `/sdd:test` | Generar y ejecutar tests unitarios | Sub-agente |
| `/sdd:reflect` | Activar reflection harness manualmente | `@sdd-reflector` (LLM diferente) |
| `/sdd:review` | Verificar implementación contra spec | Sub-agente |
| `/sdd:archive` | Archivar change completado | Sub-agente |

### Modos de persistencia (basado en gentle-ai)

| Modo | Descripción | Cuándo usarlo |
|---|---|---|
| **openspec** | Archivos en `openspec/changes/` | Equipos, PRs, git history |
| **engram** | Memoria persistente (no archivos) | Solo, iteración rápida |
| **hybrid** | Ambos: archivos + memoria | Mejor de ambos mundos |
| **none** | Solo en contexto, sin persistir | Exploración, experimentos |

### Result Contract (cada fase devuelve)

```json
{
  "status": "done | blocked | partial",
  "executive_summary": "Una línea de lo logrado",
  "artifacts": ["paths o topic_keys escritos"],
  "next_recommended": "siguiente fase recomendada",
  "risks": "riesgos o decisiones pendientes",
  "skill_resolution": "paths-injected | none"
}
```

---

## Referencia rápida de comandos

### Databricks CLI

```bash
# Autenticación
databricks configure --profile dbde-dev

# Validar bundle
databricks bundle validate --target dev

# Deploy
databricks bundle deploy --target dev
databricks bundle deploy --target stg  # requiere aprobación
databricks bundle deploy --target prod  # requiere aprobación

# Ejecutar job
databricks bundle run --target dev orders_pipeline_job

# Listar jobs
databricks jobs list

# Ejecutar SQL
databricks sql execute --warehouse-id <ID> --query "SELECT COUNT(*) FROM main_dev.silver_sales.orders"

# Secrets
databricks secrets create-scope --scope dbde-secrets
databricks secrets put --scope dbde-secrets --key <key>
databricks secrets list --scope dbde-secrets

# Unity Catalog
databricks catalogs list
databricks schemas list --catalog main_dev
databricks tables list --catalog main_dev --schema bronze_sales
```

### Python (framework runtime)

```python
from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator
from framework.src.quality import DataQualityRunner, DataQualityCheck, QualityAction
from framework.src.logging import pipeline_run

# Config
config = FrameworkConfig(env="dev", catalog="main_dev", domain="sales")
config = FrameworkConfig.from_widget()  # desde notebook widgets

# Pipeline
orch = PipelineOrchestrator(config)
df = orch.ingest_bronze(source_path="s3://...", target_table="...", ...)
orch.upsert_to_delta(df, "table", ["pk_col"])
orch.write_bronze(df, "table")
orch.write_quarantine(df, "table")

# Quality
checks = [
    DataQualityCheck("name", "column", "not_null", QualityAction.QUARANTINE),
    DataQualityCheck("range", "amount", "range", QualityAction.FAIL,
                     min_value=0, max_value=999999.99),
]
runner = DataQualityRunner(config, checks)
result = runner.run(df)

# Logging
with pipeline_run(config, "task_name") as run:
    run.log_metric("key", value)
    run.log_param("key", value)
```

### pytest

```bash
# Correr todos los tests
pytest framework/tests/ -v

# Correr con cobertura
pytest framework/tests/ --cov=framework/src --cov-report=term-missing

# Solo tests de contratos
pytest framework/tests/test_contracts.py -v
```

### Ruff / Black (linting)

```bash
ruff check framework/ mcp/
ruff format framework/ mcp/
black --check framework/ mcp/
```

---

## Tabla de decisión: ¿Qué enfoque uso?

| Situación | Enfoque recomendado |
|---|---|
| Proyecto completamente nuevo | Escenario A (greenfield) |
| Ya tengo pipelines funcionando | Escenario B (migración gradual) |
| Quiero agregar un nuevo dominio | OpenSpec `/sdd:propose` → Sub-agentes |
| Quiero cambiar una tabla existente | `/sdd:propose` con breaking change policy |
| Error en pipeline | `docs/runbooks/pipeline-failure.md` |
| Datos malos en producción | `docs/runbooks/data-quality-failure.md` |
| No sé por dónde empezar | `docs/decisions/ADR-*.md` (leer ADRs) |
| Quiero conectar a S3/ADLS/GCS | Seguir sección "Conexión con Data Lakes" |
| Quiero agregar un job | Editar `jobs/*.yml` + `databricks.yml` |

---

## Referencias externas

- [Databricks AI Dev Kit](https://github.com/databricks-solutions/ai-dev-kit) — Herramientas, MCP server, skills
- [Gentleman AI](https://github.com/Gentleman-Programming/gentle-ai) — SDD workflow, Engram memory, multi-agent orchestration
- [Databricks Asset Bundles](https://docs.databricks.com/dev-tools/bundles/index.html)
- [Unity Catalog](https://docs.databricks.com/data-governance/unity-catalog/index.html)
- [Delta Live Tables / SDP](https://docs.databricks.com/delta-live-tables/index.html)
- [Auto Loader](https://docs.databricks.com/ingestion/auto-loader/index.html)
