"""dbde init — Project initialization wizard."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dbde_cli.config import DBDEConfig, save_config, DatabricksConfig, UnityCatalogConfig, AgentConfig, SkillsConfig, SDDConfig, ReflectionConfig, QualityConfig, ObservabilityConfig, DeploymentConfig, DeployTarget

console = Console()


@click.command()
@click.option("--project", "-p", help="Project name")
@click.option("--workspace", "-w", help="Databricks workspace URL")
@click.option("--catalog-dev", help="Unity Catalog for dev")
@click.option("--catalog-stg", help="Unity Catalog for staging")
@click.option("--catalog-prod", help="Unity Catalog for prod")
@click.option("--template", "-t", type=click.Choice(["basic", "medallion-full", "iot-streaming", "agent-rag"]), default="medallion-full", help="Project template")
@click.option("--reflector-model", default="gemini-2.0-flash", help="Reflection agent model (DIFFERENT from primary)")
def init(project, workspace, catalog_dev, catalog_stg, catalog_prod, template, reflector_model):
    """Initialize a new DBDE Framework project with interactive wizard."""

    console.print()
    console.print(Panel.fit(
        "[bold cyan]DBDE Framework[/bold cyan] — Project Setup Wizard\n"
        "[dim]Data Engineering Framework for Databricks[/dim]",
        border_style="cyan"
    ))

    # ── Step 1: Workspace ─────────────────────────────────────────────────────
    console.print("\n[bold][1/5][/bold] Databricks Workspace")
    if not workspace:
        workspace = click.prompt("  Workspace URL", default="https://adb-xxxx.azuredatabricks.net")
    console.print(f"  [green]✓[/green] Workspace: {workspace}")

    # ── Step 2: Unity Catalog ──────────────────────────────────────────────────
    console.print("\n[bold][2/5][/bold] Unity Catalog")
    if not catalog_dev:
        catalog_dev = click.prompt("  Catalog (dev)", default="dev_catalog")
    if not catalog_stg:
        catalog_stg = click.prompt("  Catalog (staging)", default="staging_catalog")
    if not catalog_prod:
        catalog_prod = click.prompt("  Catalog (prod)", default="prod_catalog")
    console.print(f"  [green]✓[/green] Dev: {catalog_dev} | Staging: {catalog_stg} | Prod: {catalog_prod}")

    # ── Step 3: Agents ─────────────────────────────────────────────────────────
    console.print("\n[bold][3/5][/bold] Agent Detection")
    detected = _detect_agents(Path.cwd())
    console.print(f"  [green]✓[/green] Detected: {', '.join(detected) if detected else 'none'}")

    if not project:
        project = click.prompt("  Project name", default=Path.cwd().name)

    # ── Step 4: Reflection Harness ─────────────────────────────────────────────
    console.print("\n[bold][4/5][/bold] Reflection Harness")
    enable_reflection = click.confirm("  Enable cross-model reflection review?", default=True)
    if enable_reflection:
        console.print(f"  [green]✓[/green] Reflector model: {reflector_model}")
    else:
        console.print("  [yellow]○[/yellow] Reflection disabled")

    # ── Step 5: Template ───────────────────────────────────────────────────────
    console.print("\n[bold][5/5][/bold] Project Template")
    console.print(f"  [green]✓[/green] Template: {template}")

    # ── Build config ───────────────────────────────────────────────────────────
    config = DBDEConfig(
        version="1.0",
        project=project,
        databricks=DatabricksConfig(workspace=workspace),
        unity_catalog=UnityCatalogConfig(
            dev=catalog_dev, staging=catalog_stg, prod=catalog_prod
        ),
        agents=AgentConfig(primary=detected[0] if detected else "claude-code", configured=detected),
        skills=SkillsConfig(),
        sdd=SDDConfig(template=template),
        reflection=ReflectionConfig(enabled=enable_reflection, model=reflector_model),
        quality=QualityConfig(),
        observability=ObservabilityConfig(),
        deployment=DeploymentConfig(),
    )

    config_path = Path.cwd() / ".dbde.yaml"
    save_config(config)

    # ── Summary ────────────────────────────────────────────────────────────────
    console.print()
    table = Table(title="Configuration Summary")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Project", config.project)
    table.add_row("Workspace", config.databricks.workspace)
    table.add_row("Catalog (dev/stg/prod)", f"{catalog_dev} / {catalog_stg} / {catalog_prod}")
    table.add_row("Agents", ", ".join(detected))
    table.add_row("Reflection", "enabled" if enable_reflection else "disabled")
    table.add_row("Template", template)
    table.add_row("Config file", str(config_path))
    console.print(table)

    console.print(f"\n[bold green]✓ Project ready![/bold green]")
    console.print(f"  Next: [cyan]dbde skills install[/cyan] — Install AI Dev Kit + DBDE skills")
    console.print(f"  Next: [cyan]dbde doctor[/cyan] — Validate project setup\n")


def _detect_agents(project_path: Path) -> list[str]:
    """Detect which agents have configuration directories."""
    agents = []
    markers = {
        "claude-code": [".claude", "CLAUDE.md"],
        "cursor": [".cursor", ".cursor/rules"],
        "opencode": ["opencode.json"],
        "gemini": [".gemini"],
        "codex": [".codex"],
        "windsurf": [".windsurf"],
        "kimi": [".kimi"],
        "kiro": [".kiro"],
        "qwen": [".qwen"],
    }
    for name, paths in markers.items():
        if any((project_path / p).exists() for p in paths):
            agents.append(name)
    return agents if agents else ["claude-code"]
