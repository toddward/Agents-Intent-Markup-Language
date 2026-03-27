"""aiml lint — Check AIML files for best practices."""

from __future__ import annotations

import sys

import click
from rich.console import Console

from aiml_cli.core.loader import LoadError, discover_files, load_raw
from aiml_cli.lint_rules.rules import run_lint
from aiml_cli.lint_rules.profiles import PROFILES

console = Console()


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--profile",
    type=click.Choice(["default", "production", "federal"]),
    default="default",
    help="Lint profile to use.",
)
@click.pass_context
def lint(ctx: click.Context, path: str, profile: str) -> None:
    """Check AIML files for best practices.

    PATH can be a single .aiml file or a directory.
    """
    files = discover_files(path)
    if not files:
        console.print(f"[yellow]No .aiml files found at {path}[/yellow]")
        sys.exit(2)

    profile_config = PROFILES.get(profile, PROFILES["default"])
    total_warnings = 0
    total_errors = 0

    for f in files:
        try:
            doc = load_raw(f)
        except LoadError as e:
            console.print(f"[red]ERROR[/red] {f}: {e}")
            total_errors += 1
            continue

        results = run_lint(doc, profile_config)
        if not results:
            console.print(f"[green]PASS[/green] {f}")
            continue

        console.print(f"[yellow]WARN[/yellow] {f}")
        for r in results:
            level_color = "red" if r.level == "error" else "yellow"
            console.print(f"  [{level_color}]{r.level.upper()}[/{level_color}] {r.rule}: {r.message}")
            if r.level == "error":
                total_errors += 1
            else:
                total_warnings += 1

    console.print()
    if total_errors == 0 and total_warnings == 0:
        console.print(f"[green]All files pass lint checks.[/green]")
        sys.exit(0)
    else:
        console.print(f"[yellow]{total_warnings} warning(s), {total_errors} error(s)[/yellow]")
        sys.exit(1 if total_errors > 0 else 0)
