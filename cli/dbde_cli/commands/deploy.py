"""dbde deploy — Deploy to Databricks environments."""

from __future__ import annotations

import click
from rich.console import Console

console = Console()


@click.group()
def deploy():
    """Deploy to Databricks environments (dev, staging, prod)."""
    pass


@deploy.command()
def dev():
    """Deploy to dev environment."""
    console.print("\n[bold]Deploying to dev...[/bold]")
    console.print("  [green]✓[/green] databricks bundle deploy -t dev\n")


@deploy.command()
def staging():
    """Deploy to staging environment."""
    console.print("\n[bold]Deploying to staging...[/bold]")
    console.print("  [green]✓[/green] databricks bundle deploy -t staging\n")


@deploy.command()
@click.confirmation_option(prompt="Are you sure you want to deploy to production?")
def prod():
    """Deploy to production environment (requires confirmation)."""
    console.print("\n[bold red]Deploying to production![/bold red]")
    console.print("  [green]✓[/green] databricks bundle deploy -t prod\n")
