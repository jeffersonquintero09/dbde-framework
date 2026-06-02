# DBDE Framework — Documento de Arquitectura Formal

## 1. Propósito

Definir un framework portable de Data Engineering para Databricks, orientado a agentes de IA, que permita diseñar, implementar, probar y desplegar soluciones end-to-end bajo un enfoque spec-driven y harness engineering.

El framework debe funcionar en:
- cualquier IDE compatible con agentes,
- consola / CLI,
- Genie Code como cliente MCP,
- y cualquier otra herramienta que pueda consumir archivos locales o un servidor MCP.

## 2. Objetivos de arquitectura

- Separar claramente intención, implementación y despliegue.
- Mantener trazabilidad completa entre spec, diseño, tareas, código, pruebas y producción.
- Evitar dependencia de un IDE o agente específico.
- Permitir que múltiples agentes trabajen sobre el mismo repositorio sin perder contexto.
- Alinear el desarrollo con el ciclo de vida de Databricks: ingesta, transformación, calidad, observabilidad y despliegue.

## 3. Principios de diseño

### 3.1 Portabilidad
La lógica del framework no debe vivir en una herramienta puntual. El repositorio debe contener la fuente de verdad del proyecto y adaptadores mínimos por agente o IDE.

### 3.2 Spec-driven first
Ningún cambio entra a implementación sin:
- propuesta,
- especificación,
- diseño técnico,
- tareas,
- y criterios de validación.

### 3.3 Harness engineering
La ejecución del sistema debe estar encapsulada en componentes reutilizables:
- configuración,
- pipeline,
- validación de calidad,
- logging / observabilidad,
- y contratos de entrada/salida.

### 3.4 Governed delivery
Cada feature debe poder promoverse por etapas:
- desarrollo,
- validación,
- staging,
- producción.

### 3.5 Data platform native
El framework debe usar patrones nativos de Databricks:
- Delta Lake,
- Unity Catalog,
- DLT cuando aplique,
- Jobs / Workflows,
- Asset Bundles,
- MLflow,
- y, cuando sea necesario, serving / Genie Space.

## 4. Arquitectura por capas

### 4.1 Capa de interfaz de agente
Esta capa contiene la configuración específica para cada entorno de trabajo.

Ejemplos:
- `CLAUDE.md`
- `.codex/`
- `.cursor/rules`
- `AGENTS.md`
- `.gemini/`
- `.claude/skills/`

Responsabilidad:
- instruir al agente,
- definir convenciones,
- exponer comandos locales,
- y mapear el trabajo al framework sin duplicar lógica.

### 4.2 Capa de especificación
Esta capa es la fuente de verdad funcional del sistema.

Artefactos típicos:
- `proposal.md`
- `spec.md`
- `design.md`
- `tasks.md`
- `testing.md`

Responsabilidad:
- capturar el alcance,
- formalizar requerimientos,
- describir el diseño,
- dividir el trabajo,
- y declarar criterios de aceptación.

### 4.3 Capa de harness engineering
Esta capa contiene la lógica reusable del proyecto, desacoplada de la solución de negocio.

Componentes típicos:
- `config.py`
- `pipeline.py`
- `quality.py`
- `logging.py`

Responsabilidad:
- parametrizar entornos,
- ejecutar pipelines,
- validar calidad,
- centralizar observabilidad,
- y estandarizar comportamiento entre features.

### 4.4 Capa de medallion
Esta capa representa el modelo de datos y el flujo de maduración.

#### Bronze
- ingesta raw,
- append-only,
- cuarentena de errores,
- preservación de historial.

#### Silver
- limpieza,
- conformación,
- idempotencia,
- reglas de negocio base.

#### Gold
- agregaciones,
- datasets para BI,
- datasets para Genie Space,
- y consumo por serving o analítica avanzada.

### 4.5 Capa de orquestación y despliegue
Esta capa materializa la entrega en Databricks.

Componentes:
- DLT pipelines,
- Databricks Jobs,
- Asset Bundles,
- GitHub Actions o CI equivalente.

Responsabilidad:
- programar ejecución,
- validar antes del merge,
- desplegar por ambiente,
- y promover a producción con controles.

### 4.6 Capa de observabilidad y gobierno
Esta capa asegura auditabilidad y control.

Componentes:
- Unity Catalog,
- MLflow Tracking,
- lineage,
- tags,
- ACLs,
- clasificación de datos,
- métricas de calidad.

Responsabilidad:
- controlar acceso,
- rastrear linaje,
- registrar experimentos,
- y mantener evidencia operativa.

## 5. Flujo end-to-end

### Fase 0. Descubrimiento
Se define el problema, el dominio de datos, las fuentes, los consumidores, los SLA y las restricciones.

### Fase 1. Propuesta
Se crea una propuesta formal con el cambio solicitado, el objetivo y el alcance.

### Fase 2. Especificación
Se formalizan requisitos y escenarios en lenguaje verificable.

### Fase 3. Diseño
Se define la arquitectura técnica, el modelo de datos y la estrategia de ejecución.

### Fase 4. Planificación
Se descompone el trabajo en tareas pequeñas y trazables.

### Fase 5. Implementación
El agente o equipo escribe el código siguiendo el spec y el design.

### Fase 6. Verificación
Se ejecutan pruebas funcionales, de datos, de integración y de regresión.

### Fase 7. Promoción
Se crea PR, se revisa y se despliega por ambiente hasta producción.

### Fase 8. Archivo
Se cierra el cambio, se archiva la feature y se actualiza la spec viva.

## 6. Contratos mínimos del framework

### 6.1 Contrato funcional
Cada feature debe declarar:
- objetivo,
- inputs,
- outputs,
- reglas de negocio,
- dependencias,
- criterios de aceptación.

### 6.2 Contrato técnico
Cada componente debe declarar:
- configuración,
- interfaces,
- entornos soportados,
- retries,
- logging,
- y manejo de errores.

### 6.3 Contrato de datos
Cada dataset debe declarar:
- esquema,
- claves,
- particionado,
- expectativas,
- tratamiento de nulos,
- y reglas de deduplicación.

## 7. Integración con agentes

### 7.1 IDEs y CLIs
El framework debe soportar agentes como:
- Claude Code,
- Codex,
- Cursor,
- OpenCode,
- Gemini CLI,
- Genie Code,
- y otros equivalentes.

### 7.2 Modo archivo local
El agente lee las instrucciones del repo y opera sobre los markdowns del framework.

### 7.3 Modo MCP
El agente consulta o ejecuta capacidades del workspace mediante un servidor MCP.

### 7.4 Modo híbrido
El flujo ideal combina:
- contexto local,
- especificación del repo,
- y herramientas Databricks expuestas por MCP.

## 8. Convención de gobernanza

### 8.1 Regla principal
Ninguna implementación debe existir sin spec aprobada.

### 8.2 Regla de trazabilidad
Toda tarea debe mapear a una sección del spec y a una verificación concreta.

### 8.3 Regla de calidad
Ningún cambio se considera listo sin pruebas y validación de datos.

### 8.4 Regla de promoción
Ningún despliegue a producción ocurre sin aprobación de CI/CD y evidencia de ejecución.

## 9. Resultado esperado

Al finalizar una feature, el repositorio debe contener:
- spec actualizada,
- diseño técnico,
- tareas cerradas,
- pruebas ejecutadas,
- notebooks documentados,
- pipeline desplegado,
- y PR trazable hacia producción.

## 10. Ajustes recomendados respecto al diagrama original

El diagrama propuesto se fortalece con los siguientes ajustes:

1. **Separar explícitamente la capa de contratos de datos**  
   Además de spec y tasks, conviene declarar contratos de esquema, expectativas y calidad como artefacto independiente.

2. **Agregar una capa de estado / trazabilidad de agente**  
   Cada ejecución del agente debería dejar evidencia de contexto, decisiones, comandos usados y resultado.

3. **Incluir promoción por ambientes**  
   No solo “deploy”; también dev, staging y prod como estados explícitos.

4. **Formalizar observabilidad desde el inicio**  
   MLflow, lineage, logs y métricas deben considerarse parte del framework, no un agregado posterior.

5. **Mantener el framework runtime separado del spec layer**  
   El código reusable del framework no debe mezclarse con la implementación de una feature concreta.

## 11. Conclusión

Este framework convierte Databricks en una plataforma operable por agentes, pero gobernada por especificaciones. La combinación de:
- spec-driven development,
- harness engineering,
- medallion architecture,
- y una capa de agente portable

permite construir proyectos end-to-end con trazabilidad, repetibilidad y control de calidad.
