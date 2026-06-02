# Estructura de Carpetas y Plantillas Markdown

## Estructura base

```text
repo/
├─ openspec/
│  ├─ changes/
│  │  └─ <change-id>/
│  │     ├─ proposal.md
│  │     ├─ design.md
│  │     ├─ tasks.md
│  │     ├─ testing.md
│  │     └─ specs/
│  │        └─ <feature>.md
│  └─ specs/
│     └─ system.md
├─ framework/
│  ├─ src/
│  │  ├─ config.py
│  │  ├─ pipeline.py
│  │  ├─ quality.py
│  │  ├─ logging.py
│  │  └─ contracts.py
│  ├─ tests/
│  └─ README.md
├─ databricks/
│  ├─ notebooks/
│  │  ├─ 01_ingest.py
│  │  ├─ 02_transform.py
│  │  ├─ 03_validate.py
│  │  └─ 04_publish.py
│  ├─ jobs/
│  ├─ pipelines/
│  ├─ sql/
│  ├─ dashboards/
│  └─ serving/
├─ docs/
│  ├─ architecture.md
│  ├─ decisions/
│  ├─ runbooks/
│  └─ data_contracts/
├─ mcp/
│  ├─ server.py
│  └─ tools/
├─ .claude/
├─ .codex/
├─ .cursor/
├─ .gemini/
├─ .opencode/
├─ .github/
└─ README.md
```

## Propósito de cada carpeta

### `openspec/`
Contiene la fuente de verdad de especificaciones, propuestas, diseños y tareas.

### `framework/`
Contiene el runtime reusable del framework de Data Engineering.

### `databricks/`
Contiene la implementación concreta sobre el workspace de Databricks.

### `docs/`
Contiene documentación de arquitectura, decisiones y operación.

### `mcp/`
Contiene el servidor MCP y herramientas expuestas a agentes.

### `.claude/`, `.codex/`, `.cursor/`, `.gemini/`, `.opencode/`
Contienen adaptadores de contexto para cada agente o IDE.

## Plantillas

### `openspec/changes/<change-id>/proposal.md`

```markdown
# Proposal

## Problema
Describe el problema a resolver.

## Objetivo
Describe el resultado esperado.

## Alcance
Indica qué entra y qué no entra.

## Impacto
Explica impacto técnico y de negocio.

## Riesgos
Lista riesgos principales.

## Criterios de aceptación
Enumera condiciones para aprobar el cambio.
```

### `openspec/changes/<change-id>/design.md`

```markdown
# Design

## Contexto
Resume el sistema actual.

## Arquitectura propuesta
Describe componentes y relaciones.

## Modelo de datos
Define fuentes, capas y consumidores.

## Estrategia de ejecución
Explica jobs, DLT, notebooks o bundles.

## Observabilidad
Define logs, métricas, lineage y alertas.

## Seguridad y gobierno
Explica UC, ACLs y clasificación.

## Decisiones
Lista decisiones técnicas relevantes.
```

### `openspec/changes/<change-id>/tasks.md`

```markdown
# Tasks

- [ ] T01: Validar alcance y dependencias
- [ ] T02: Definir contratos de datos
- [ ] T03: Implementar harness base
- [ ] T04: Construir ingestión bronze
- [ ] T05: Construir transformación silver
- [ ] T06: Publicar gold
- [ ] T07: Agregar pruebas
- [ ] T08: Validar despliegue
- [ ] T09: Crear PR
```

### `openspec/changes/<change-id>/testing.md`

```markdown
# Testing

## Unit tests
Define pruebas unitarias del framework.

## Data quality tests
Define checks de nulos, duplicados, tipos y cardinalidad.

## Integration tests
Define validación de pipelines y jobs.

## Regression tests
Define casos para evitar rupturas futuras.

## Acceptance criteria
Define qué se considera listo para producción.
```

### `openspec/specs/<feature>.md`

```markdown
# Feature Spec

## Contexto
Describe el problema de negocio.

## Requerimientos
Lista requerimientos funcionales y no funcionales.

## Escenarios
Describe escenarios GIVEN / WHEN / THEN.

## Entradas
Define fuentes y parámetros.

## Salidas
Define datasets, tablas o artefactos esperados.

## Criterios de aceptación
Define condiciones verificables.
```

### `framework/src/config.py`

```python
from dataclasses import dataclass

@dataclass
class FrameworkConfig:
    environment: str
    catalog: str
    schema: str
    source_path: str
    checkpoint_path: str

def bronze_config() -> FrameworkConfig:
    return FrameworkConfig(
        environment='dev',
        catalog='main',
        schema='bronze',
        source_path='/mnt/raw',
        checkpoint_path='/mnt/checkpoints/bronze',
    )

def silver_config() -> FrameworkConfig:
    return FrameworkConfig(
        environment='dev',
        catalog='main',
        schema='silver',
        source_path='/mnt/bronze',
        checkpoint_path='/mnt/checkpoints/silver',
    )
```

### `framework/src/pipeline.py`

```python
def read_source(config):
    # Lee la fuente de datos según la configuración del entorno.
    raise NotImplementedError

def write_bronze(df, config):
    # Escribe datos raw en Bronze.
    raise NotImplementedError

def write_silver(df, config):
    # Escribe datos conformados en Silver.
    raise NotImplementedError
```

### `framework/src/quality.py`

```python
def validate_not_null(df, column_name: str):
    # Valida que una columna no tenga nulos.
    raise NotImplementedError

def assert_quality(df, rules):
    # Ejecuta un conjunto de reglas de calidad.
    raise NotImplementedError
```

### `framework/src/logging.py`

```python
def get_logger(name: str):
    # Retorna un logger estándar del framework.
    raise NotImplementedError

def log_mlflow_run(params, metrics, tags):
    # Registra el run en MLflow.
    raise NotImplementedError
```

### `framework/src/contracts.py`

```python
from dataclasses import dataclass
from typing import List

@dataclass
class DataContract:
    name: str
    columns: List[str]
    primary_key: List[str]
    expectations: List[str]
```

### `databricks/notebooks/01_ingest.py`

```python
# Databricks notebook source
# Objetivo: ingesta hacia Bronze
# Entradas: fuente raw
# Salidas: tabla bronze + quarantine
```

### `databricks/notebooks/02_transform.py`

```python
# Databricks notebook source
# Objetivo: transformación hacia Silver
# Entradas: bronze
# Salidas: tabla silver
```

### `databricks/notebooks/03_validate.py`

```python
# Databricks notebook source
# Objetivo: validación de calidad
# Entradas: silver
# Salidas: reporte de calidad
```

### `databricks/notebooks/04_publish.py`

```python
# Databricks notebook source
# Objetivo: publicación de Gold
# Entradas: silver
# Salidas: gold / datasets de consumo
```

### `docs/architecture.md`

```markdown
# Architecture

## Overview
Describe el sistema completo.

## Layers
Describe interfaz de agente, spec, framework, medallion y despliegue.

## Data flow
Describe el flujo de datos de extremo a extremo.

## Deployment
Describe el mecanismo de release.

## Governance
Describe control, trazabilidad y observabilidad.
```

### `mcp/server.py`

```python
# Servidor MCP para exponer capacidades del framework y de Databricks a agentes.
```

## Convenciones

### Nomenclatura
- `proposal.md`, `design.md`, `tasks.md`, `testing.md`
- nombres cortos, consistentes y trazables

### Orden de trabajo
1. proposal
2. spec
3. design
4. tasks
5. implementation
6. testing
7. PR
8. archive

### Regla de separación
El runtime del framework debe estar separado del contenido específico de cada feature.

### Regla de portabilidad
Todo agente debe poder operar solo leyendo el repositorio y, si hace falta, consultando MCP.

## Recomendación práctica

Usa este repositorio como un sistema de tres planos:
- **OpenSpec** para gobernar la intención,
- **framework/** para encapsular la reutilización técnica,
- **databricks/** para concretar la solución operativa.
