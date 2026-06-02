-- DBDE Framework — Unity Catalog Schema Setup
-- Run as workspace admin or catalog owner
-- Reference: https://docs.databricks.com/data-governance/unity-catalog/index.html

-- ─── Parameters (replace <ENV> with dev | stg | prod) ─────────────────────────
-- Catalog: main_<ENV>
-- Schemas per layer: bronze_<domain>, silver_<domain>, gold_<domain>, quarantine_<domain>

-- ═════════════════════════════════════════════════════════════════════════════
-- 1. CATALOG SETUP
-- ═════════════════════════════════════════════════════════════════════════════
CREATE CATALOG IF NOT EXISTS main_dev
  COMMENT 'DBDE Framework — Development environment catalog.';

CREATE CATALOG IF NOT EXISTS main_stg
  COMMENT 'DBDE Framework — Staging environment catalog.';

CREATE CATALOG IF NOT EXISTS main_prod
  COMMENT 'DBDE Framework — Production environment catalog.';


-- ═════════════════════════════════════════════════════════════════════════════
-- 2. SCHEMAS (per environment — repeat for stg/prod changing catalog prefix)
-- ═════════════════════════════════════════════════════════════════════════════

USE CATALOG main_dev;

-- Bronze schemas (raw data, append-only)
CREATE SCHEMA IF NOT EXISTS bronze_sales
  COMMENT 'Bronze layer: raw ingestion for Sales domain. Append-only. Source of truth for raw events.';

CREATE SCHEMA IF NOT EXISTS bronze_marketing
  COMMENT 'Bronze layer: raw ingestion for Marketing domain.';

-- Silver schemas (cleaned, conformed)
CREATE SCHEMA IF NOT EXISTS silver_sales
  COMMENT 'Silver layer: cleaned and conformed Sales domain data. Idempotent MERGE on primary keys.';

CREATE SCHEMA IF NOT EXISTS silver_marketing
  COMMENT 'Silver layer: cleaned and conformed Marketing domain data.';

-- Gold schemas (aggregated, analytics-ready)
CREATE SCHEMA IF NOT EXISTS gold_sales
  COMMENT 'Gold layer: aggregated Sales KPIs. Consumers: Genie Space, AI/BI dashboards, analysts.';

CREATE SCHEMA IF NOT EXISTS gold_marketing
  COMMENT 'Gold layer: aggregated Marketing metrics. Consumers: Genie Space, campaign dashboards.';

-- Quarantine schemas (failed quality records)
CREATE SCHEMA IF NOT EXISTS quarantine_sales
  COMMENT 'Quarantine: records that failed quality checks in the Sales domain. Review and reprocess.';

CREATE SCHEMA IF NOT EXISTS quarantine_marketing
  COMMENT 'Quarantine: records that failed quality checks in the Marketing domain.';

-- MLflow experiments schema
CREATE SCHEMA IF NOT EXISTS mlflow_experiments
  COMMENT 'MLflow tracking: pipeline run metrics, model experiments, and artifacts.';


-- ═════════════════════════════════════════════════════════════════════════════
-- 3. EXTERNAL LOCATIONS (Volumes for cloud storage access)
-- ═════════════════════════════════════════════════════════════════════════════

-- Raw data landing zone
CREATE EXTERNAL LOCATION IF NOT EXISTS raw_orders
  URL 's3://your-bucket/orders/'
  WITH (STORAGE CREDENTIAL your_storage_credential)
  COMMENT 'Raw orders landing zone — Auto Loader reads from here';

-- Checkpoints for Auto Loader streaming
CREATE EXTERNAL LOCATION IF NOT EXISTS checkpoints
  URL 's3://your-bucket/checkpoints/'
  WITH (STORAGE CREDENTIAL your_storage_credential)
  COMMENT 'Auto Loader checkpoint location';


-- ═════════════════════════════════════════════════════════════════════════════
-- 4. GRANTS (Unity Catalog RBAC)
-- ═════════════════════════════════════════════════════════════════════════════

-- Data Engineering team: full access to all layers
GRANT USE CATALOG ON CATALOG main_dev TO `data-engineering`;
GRANT CREATE SCHEMA, USE SCHEMA ON CATALOG main_dev TO `data-engineering`;

-- Data Analysts: read Silver and Gold only (no Bronze raw PII access)
GRANT USE CATALOG ON CATALOG main_dev TO `data-analysts`;
GRANT USE SCHEMA ON SCHEMA main_dev.silver_sales TO `data-analysts`;
GRANT USE SCHEMA ON SCHEMA main_dev.gold_sales TO `data-analysts`;
GRANT SELECT ON SCHEMA main_dev.silver_sales TO `data-analysts`;
GRANT SELECT ON SCHEMA main_dev.gold_sales TO `data-analysts`;

-- Genie Space service principal: read Gold only
GRANT USE CATALOG ON CATALOG main_dev TO `genie-sp`;
GRANT USE SCHEMA ON SCHEMA main_dev.gold_sales TO `genie-sp`;
GRANT SELECT ON SCHEMA main_dev.gold_sales TO `genie-sp`;

-- CI/CD service principal: deploy permissions
GRANT USE CATALOG ON CATALOG main_dev TO `cicd-sp`;
GRANT CREATE TABLE, MODIFY ON SCHEMA main_dev.bronze_sales TO `cicd-sp`;
GRANT CREATE TABLE, MODIFY ON SCHEMA main_dev.silver_sales TO `cicd-sp`;
GRANT CREATE TABLE, MODIFY ON SCHEMA main_dev.gold_sales TO `cicd-sp`;


-- ═════════════════════════════════════════════════════════════════════════════
-- 5. TABLE-LEVEL TAGS (PII / data classification)
-- ═════════════════════════════════════════════════════════════════════════════
-- Run after tables are created by the pipeline.
-- These ensure Databricks Unity Catalog lineage and audit show classification.

-- ALTER TABLE main_dev.silver_sales.orders
--   ALTER COLUMN customer_email SET TAGS ('pii' = 'true', 'classification' = 'confidential');
--
-- ALTER TABLE main_dev.silver_sales.orders
--   ALTER COLUMN customer_id SET TAGS ('pii' = 'false', 'classification' = 'internal');


-- ═════════════════════════════════════════════════════════════════════════════
-- 6. ROW-LEVEL SECURITY (example — restrict by region)
-- ═════════════════════════════════════════════════════════════════════════════
-- CREATE OR REPLACE ROW FILTER main_dev.silver_sales.region_filter
-- ON TABLE main_dev.silver_sales.orders
-- USING (
--   is_member('data-engineering')
--   OR region = current_user_region()
-- );
--
-- ALTER TABLE main_dev.silver_sales.orders
--   SET ROW FILTER main_dev.silver_sales.region_filter ON ();


-- ═════════════════════════════════════════════════════════════════════════════
-- 7. COLUMN MASKING (example — mask email for non-engineering users)
-- ═════════════════════════════════════════════════════════════════════════════
-- CREATE OR REPLACE FUNCTION main_dev.silver_sales.email_mask(email STRING)
-- RETURN
--   CASE WHEN is_member('data-engineering') THEN email
--        ELSE regexp_replace(email, '(.).+@', '$1***@')
--   END;
--
-- ALTER TABLE main_dev.silver_sales.orders
--   ALTER COLUMN customer_email SET MASK main_dev.silver_sales.email_mask;
