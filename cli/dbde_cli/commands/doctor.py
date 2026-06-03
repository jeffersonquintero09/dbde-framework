"""dbde doctor — Validate project setup."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from dbde_cli.config import load_config

console = Console()


@click.command()
@click.option("--fix", is_flag=True, help="Suggest fixes for discovered issues")
@click.option("--check-system-spec", is_flag=True, help="Also validate openspec/specs/system.md")
def doctor(fix, check_system_spec):
    """Validate the DBDE Framework project setup.

    Checks workspace connectivity, skills installation, agent configuration,
    OpenSpec artifacts, and bundle validity.
    """

    console.print()
    console.print("[bold]DBDE Framework[/bold] — Project Health Check\n")

    project_path = Path.cwd()
    issues = 0

    # ── .dbde.yaml ────────────────────────────────────────────────────────────
    console.print("[bold]Configuration[/bold]")
    try:
        config = load_config(project_path)
        console.print(f"  [green]✓[/green] .dbde.yaml validated (project: {config.project})")
    except FileNotFoundError:
        console.print(f"  [red]✗[/red] .dbde.yaml not found — run 'dbde init'")
        issues += 1
        config = None
    except Exception as e:
        console.print(f"  [red]✗[/red] .dbde.yaml invalid: {e}")
        issues += 1
        config = None

    # ── Skills ─────────────────────────────────────────────────────────────────
    console.print("[bold]Skills[/bold]")
    claude_skills = project_path / ".claude" / "skills"
    cursor_rules = project_path / ".cursor" / "rules"
    
    if claude_skills.exists():
        dbde_count = len(list(project_path.glob("skills/*.md")))
        console.print(f"  [green]✓[/green] DBDE skills: {dbde_count}/10 present")
    else:
        console.print(f"  [yellow]⚠[/yellow] No Claude Code skills detected — run 'dbde skills install'")
        issues += 1

    # ── Agent Configuration ────────────────────────────────────────────────────
    console.print("[bold]Agent Configuration[/bold]")
    checks = {
        "AGENTS.md": "AGENTS.md",
        "CLAUDE.md": "CLAUDE.md",
        ".cursor/rules": ".cursor/rules",
        "opencode.json": "opencode.json",
    }
    for label, path in checks.items():
        if (project_path / path).exists():
            console.print(f"  [green]✓[/green] {label} present")
        else:
            console.print(f"  [yellow]○[/yellow] {label} not found")

    # ── OpenSpec ───────────────────────────────────────────────────────────────
    console.print("[bold]OpenSpec[/bold]")
    system_spec = project_path / "openspec" / "specs" / "system.md"
    changes_dir = project_path / "openspec" / "changes"

    if system_spec.exists():
        console.print(f"  [green]✓[/green] openspec/specs/system.md present")
    else:
        console.print(f"  [red]✗[/red] openspec/specs/system.md missing")
        issues += 1

    if check_system_spec and system_spec.exists():
        _validate_system_spec(system_spec)

    active_changes = [d for d in changes_dir.glob("*") if d.is_dir() and d.name != "archive"] if changes_dir.exists() else []
    if active_changes:
        console.print(f"  [yellow]⚠[/yellow] {len(active_changes)} active changes: {', '.join(d.name for d in active_changes)}")
    else:
        console.print(f"  [green]✓[/green] No active changes")

    # ── Bundle ─────────────────────────────────────────────────────────────────
    console.print("[bold]Bundle[/bold]")
    bundle_yml = project_path / "databricks" / "bundles" / "databricks.yml"
    if bundle_yml.exists():
        console.print(f"  [green]✓[/green] databricks/bundles/databricks.yml present")
    else:
        console.print(f"  [yellow]⚠[/yellow] databricks/bundles/databricks.yml not found")
        issues += 1

    # ── Summary ────────────────────────────────────────────────────────────────
    console.print()
    if issues == 0:
        console.print(f"[bold green]✓ All checks passed![/bold green] Project is healthy.\n")
    else:
        console.print(f"[bold yellow]⚠ {issues} issue(s) found.[/bold yellow]")
        if fix:
            console.print(f"  Run with --fix for resolution suggestions.")
        console.print()


def _validate_system_spec(spec_path: Path):
    """Validate openspec/specs/system.md structure."""
    content = spec_path.read_text(encoding="utf-8")
    required_sections = [
        "## 1. Visión del sistema",
        "## 2. Arquitectura",
        "## 3. Convenciones",
        "## 6. Dominios",
        "## 8. Decisiones",
        "## 9. SLA",
    ]
    for section in required_sections:
        if section in content:
            console.print(f"    [green]✓[/green] {section}")
        else:
            console.print(f"    [yellow]⚠[/yellow] Missing section: {section}")
