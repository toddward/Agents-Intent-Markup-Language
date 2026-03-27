"""AIML CLI — main entry point."""

import click

from aiml_cli import __version__
from aiml_cli.commands.apply import apply
from aiml_cli.commands.diff import diff
from aiml_cli.commands.export import export
from aiml_cli.commands.init import init
from aiml_cli.commands.lint import lint
from aiml_cli.commands.run import run
from aiml_cli.commands.status import status
from aiml_cli.commands.test import test
from aiml_cli.commands.validate import validate


@click.group()
@click.version_option(version=__version__, prog_name="aiml")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output.")
@click.pass_context
def cli(ctx: click.Context, verbose: bool) -> None:
    """AIML — Agents Intent Markup Language CLI.

    Validate, lint, run, deploy, and manage AIML agent definitions.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose


cli.add_command(init)
cli.add_command(validate)
cli.add_command(lint)
cli.add_command(run)
cli.add_command(apply)
cli.add_command(export)
cli.add_command(status)
cli.add_command(diff)
cli.add_command(test)
