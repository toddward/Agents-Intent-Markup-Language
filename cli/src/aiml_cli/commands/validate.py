"""aiml validate — Validate AIML files against the JSON Schema."""

from __future__ import annotations

import sys

import click
from rich.console import Console

from aiml_cli.core.loader import LoadError, discover_files, load_raw
from aiml_cli.core.schema import validate as schema_validate

console = Console()


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--strict", is_flag=True, help="Treat warnings as errors.")
@click.option("--schema", "schema_path", type=click.Path(exists=True), help="Custom schema path.")
@click.pass_context
def validate(ctx: click.Context, path: str, strict: bool, schema_path: str | None) -> None:
    """Validate AIML files against the JSON Schema.

    PATH can be a single .aiml file or a directory (searched recursively).
    """
    files = discover_files(path)
    if not files:
        console.print(f"[yellow]No .aiml files found at {path}[/yellow]")
        sys.exit(2)

    total_errors = 0
    total_files = 0

    for f in files:
        total_files += 1
        try:
            doc = load_raw(f)
        except LoadError as e:
            console.print(f"[red]FAIL[/red] {f}")
            console.print(f"  Load error: {e}")
            total_errors += 1
            continue

        result = schema_validate(doc, file_path=str(f), schema_path=schema_path)

        if result.is_valid:
            console.print(f"[green]PASS[/green] {f}")
        else:
            console.print(f"[red]FAIL[/red] {f}")
            for err in result.errors:
                console.print(f"  [red]•[/red] {err.json_path}: {err.message}")
            total_errors += len(result.errors)

    console.print()
    if total_errors == 0:
        console.print(f"[green]All {total_files} file(s) valid.[/green]")
        sys.exit(0)
    else:
        console.print(f"[red]{total_errors} error(s) in {total_files} file(s).[/red]")
        sys.exit(1)
