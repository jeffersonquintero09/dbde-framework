"""DBDE Framework CLI — main entry point."""

from __future__ import annotations

import click

from dbde_cli.commands import init, skills, doctor, sdd, deploy


@click.group()
@click.version_option(version="1.0.0", prog_name="dbde")
def cli():
    """DBDE Framework CLI — Data Engineering Framework for Databricks.

    Manage projects, skills, SDD workflows, and deployments.
    """
    pass


# ── Register command groups ───────────────────────────────────────────────────
cli.add_command(init.init)
cli.add_command(skills.skills)
cli.add_command(doctor.doctor)
cli.add_command(sdd.sdd)
cli.add_command(deploy.deploy)


if __name__ == "__main__":
    cli()
