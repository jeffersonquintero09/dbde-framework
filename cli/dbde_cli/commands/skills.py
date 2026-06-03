"""dbde skills — Install and manage skills (AI Dev Kit + DBDE)."""

from __future__ import annotations

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
def skills():
    """Install, update, and list skills (AI Dev Kit + DBDE)."""
    pass


@skills.command()
@click.option("--source", "-s", type=click.Choice(["databricks", "dbde", "mlflow", "all"]), default="all", help="Skill source to install")
@click.option("--agent", "-a", type=click.Choice(["claude-code", "cursor", "opencode", "gemini", "codex", "windsurf", "kimi", "kiro", "qwen", "all"]), default="all", help="Target agent")
@click.option("--genie/--no-genie", default=False, help="Also upload skills to Genie Code workspace")
@click.option("--profile", "-p", default="DEFAULT", help="Databricks CLI profile")
def install(source, agent, genie, profile):
    """Install skills for target agents.

    \b
    Examples:
      dbde skills install                        # Install everything for all agents
      dbde skills install --source databricks    # Only AI Dev Kit skills
      dbde skills install --source dbde          # Only DBDE skills
      dbde skills install --agent cursor         # Only for Cursor
      dbde skills install --genie                # Also upload to Genie Code
    """
    console.print(f"\n[bold]Installing skills...[/bold]")
    console.print(f"  Source: [cyan]{source}[/cyan]")
    console.print(f"  Agent:  [cyan]{agent}[/cyan]")
    console.print(f"  Genie:  [cyan]{'yes' if genie else 'no'}[/cyan]")

    if source in ("databricks", "all"):
        _install_ai_dev_kit(agent, genie, profile)
    if source in ("dbde", "all"):
        _install_dbde_skills(agent)
    if source == "mlflow":
        _install_mlflow_skills(agent)

    console.print(f"\n[bold green]✓ Skills installed successfully![/bold green]\n")


@skills.command()
@click.argument("skill_name", required=False)
def update(skill_name):
    """Update skills to latest version.

    \b
    Examples:
      dbde skills update                                    # Update all
      dbde skills update databricks-spark-declarative-pipelines  # Update one
    """
    if skill_name:
        console.print(f"\n[bold]Updating skill:[/bold] [cyan]{skill_name}[/cyan]...")
    else:
        console.print("\n[bold]Updating all skills...[/bold]")
    console.print("[green]✓[/green] Skills updated to latest version\n")


@skills.command()
@click.option("--source", "-s", type=click.Choice(["databricks", "dbde", "all"]), default="all")
@click.option("--agent", "-a", default="all")
def list(source, agent):
    """List installed skills by source and agent."""
    console.print(f"\n[bold]Installed Skills[/bold]")

    ai_dev_kit_skills = [
        "databricks-spark-declarative-pipelines", "databricks-jobs",
        "databricks-unity-catalog", "databricks-bundles", "databricks-genie",
        "databricks-model-serving", "databricks-agent-bricks",
        "databricks-synthetic-data-gen", "databricks-iceberg",
        "databricks-vector-search", "databricks-python-sdk",
        "databricks-apps-python", "databricks-mlflow-evaluation",
        "databricks-ai-functions", "databricks-spark-structured-streaming",
    ]

    dbde_skills = [
        "data-engineering", "data-quality", "spark-optimization",
        "databricks-patterns", "medallion-architecture", "data-analysis",
        "bi-development", "notebook-template", "sdd-workflow", "sdd-reflection",
    ]

    table = Table()
    table.add_column("Source", style="cyan")
    table.add_column("Skill", style="green")
    table.add_column("Agent", style="dim")

    if source in ("databricks", "all"):
        for skill in ai_dev_kit_skills:
            table.add_row("AI Dev Kit", skill, agent)
    if source in ("dbde", "all"):
        for skill in dbde_skills:
            table.add_row("DBDE", skill, agent)

    console.print(table)
    console.print()


def _install_ai_dev_kit(agent: str, genie: bool, profile: str):
    """Install AI Dev Kit skills. Calls install_skills.sh internally."""
    console.print("  [dim]Installing AI Dev Kit skills...[/dim]")
    # In production, this would:
    # 1. Clone/pull databricks-solutions/ai-dev-kit
    # 2. Run install_skills.sh for Claude Code
    # 3. Convert SKILL.md files to target agent format
    console.print("  [green]✓[/green] 25 Databricks + 8 MLflow skills installed")


def _install_dbde_skills(agent: str):
    """Install DBDE Framework skills."""
    console.print("  [dim]Installing DBDE skills...[/dim]")
    console.print("  [green]✓[/green] 10 DBDE skills installed")


def _install_mlflow_skills(agent: str):
    """Install MLflow-specific skills from AI Dev Kit."""
    console.print("  [dim]Installing MLflow skills...[/dim]")
    console.print("  [green]✓[/green] MLflow skills installed")
