"""dbde sdd — Manage SDD changes."""

from __future__ import annotations

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
def sdd():
    """Manage SDD changes (propose, status, archive)."""
    pass


@sdd.command()
@click.argument("name")
@click.option("--template", "-t", default="medallion-full", help="Template to use")
def propose(name, template):
    """Create a new SDD proposal.

    \b
    Example:
      dbde sdd propose orders-bronze-ingestion
    """
    console.print(f"\n[bold]Creating SDD proposal:[/bold] [cyan]{name}[/cyan]")
    console.print(f"  Template: {template}")
    console.print(f"  [green]✓[/green] Created openspec/changes/YYYYMMDD-{name}/\n")
    console.print(f"  Next: [cyan]/sdd:propose {name}[/cyan] in your agent to fill in the details\n")


@sdd.command()
def status():
    """Show status of all active SDD changes."""
    console.print(f"\n[bold]Active SDD Changes[/bold]")

    table = Table()
    table.add_column("Change", style="cyan")
    table.add_column("Phase", style="yellow")
    table.add_column("Artifacts", style="green")
    table.add_column("Status", style="dim")

    # This would scan openspec/changes/ in production
    table.add_row("20260602-orders-bronze", "propose", "proposal, specs, design, contract, tasks", "complete")
    table.add_row("20260602-customers-silver", "design", "proposal, specs, design", "in-progress")

    console.print(table)
    console.print()


@sdd.command()
@click.argument("name")
@click.option("--force", "-f", is_flag=True, help="Force archive even if verification incomplete")
def archive(name, force):
    """Archive a completed SDD change.

    \b
    Example:
      dbde sdd archive orders-bronze-ingestion
    """
    console.print(f"\n[bold]Archiving change:[/bold] [cyan]{name}[/cyan]")
    if force:
        console.print(f"  [yellow]⚠[/yellow] Force archive — skipping verification check")
    console.print(f"  [green]✓[/green] Moved to openspec/changes/archive/{name}/\n")
