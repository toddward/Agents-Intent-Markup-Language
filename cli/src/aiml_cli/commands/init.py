"""aiml init — Scaffold new AIML resources."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console

from aiml_cli.templates import get_template

console = Console()


@click.command()
@click.option(
    "--kind",
    type=click.Choice(["Agent", "ToolChain", "Policy", "Pipeline", "Memory"]),
    required=True,
    help="Kind of AIML resource to scaffold.",
)
@click.option("--name", required=True, help="Name for the resource (DNS-compatible).")
@click.option(
    "--template",
    "template_name",
    type=click.Choice(["minimal", "standard", "federal", "local-dev"]),
    default="minimal",
    help="Template variant.",
)
@click.option("--output", "-o", type=click.Path(), help="Output file path. Defaults to stdout.")
@click.pass_context
def init(ctx: click.Context, kind: str, name: str, template_name: str, output: str | None) -> None:
    """Scaffold a new AIML resource from a template.

    Example: aiml init --kind Agent --name my-agent --template standard
    """
    content = get_template(kind, template_name, name)
    if content is None:
        console.print(
            f"[yellow]No '{template_name}' template for kind '{kind}'. "
            f"Falling back to 'minimal'.[/yellow]"
        )
        content = get_template(kind, "minimal", name)

    if content is None:
        console.print(f"[red]No template available for kind '{kind}'.[/red]")
        sys.exit(1)

    if output:
        p = Path(output)
        p.write_text(content, encoding="utf-8")
        console.print(f"[green]Created {p}[/green]")
    else:
        click.echo(content)
