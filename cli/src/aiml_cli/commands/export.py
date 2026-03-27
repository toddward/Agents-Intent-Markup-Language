"""aiml export — Convert AIML files to other formats."""

from __future__ import annotations

import json
import sys

import click
import yaml
from rich.console import Console

from aiml_cli.core.loader import LoadError, load, load_raw
from aiml_cli.core.variables import extract_variables
from aiml_cli.exporters.kubernetes import aiml_to_crd

console = Console()


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["kubernetes", "json", "env", "docker-compose"]),
    required=True,
    help="Output format.",
)
@click.option("--env-file", type=click.Path(exists=True), help="Environment file for variable resolution.")
@click.option("--output", "-o", type=click.Path(), help="Write to file instead of stdout.")
@click.pass_context
def export(ctx: click.Context, path: str, fmt: str, env_file: str | None, output: str | None) -> None:
    """Convert an AIML file to another format.

    Example: aiml export my-agent.aiml --format kubernetes
    """
    try:
        if fmt == "env":
            doc = load_raw(path)
        else:
            doc = load(path, env_file=env_file)
    except LoadError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)

    if fmt == "kubernetes":
        result = yaml.dump(aiml_to_crd(doc), default_flow_style=False)
    elif fmt == "json":
        result = json.dumps(doc, indent=2)
    elif fmt == "env":
        variables = extract_variables(doc)
        lines = [f"# Environment variables for {path}", "#"]
        for var in variables:
            default = var["default"] or ""
            lines.append(f"{var['name']}={default}")
        result = "\n".join(lines) + "\n"
    elif fmt == "docker-compose":
        result = _export_compose(doc)
    else:
        console.print(f"[red]Unknown format: {fmt}[/red]")
        sys.exit(1)

    if output:
        with open(output, "w") as f:
            f.write(result)
        console.print(f"[green]Written to {output}[/green]")
    else:
        click.echo(result)


def _export_compose(doc: dict) -> str:
    """Generate a basic docker-compose.yaml for an Agent."""
    name = doc.get("metadata", {}).get("name", "aiml-agent")
    model = doc.get("model", {})
    provider = model.get("provider", "ollama")
    endpoint = model.get("endpoint", "http://localhost:11434")
    model_name = model.get("name", "llama3.1:8b")

    compose = {
        "version": "3.8",
        "services": {
            name: {
                "image": f"aiml-runtime:{provider}",
                "environment": {
                    "AIML_MODEL_PROVIDER": provider,
                    "AIML_MODEL_NAME": model_name,
                    "AIML_MODEL_ENDPOINT": endpoint,
                },
                "ports": ["8080:8080"],
            }
        },
    }

    if provider == "ollama":
        compose["services"]["ollama"] = {
            "image": "ollama/ollama:latest",
            "ports": ["11434:11434"],
            "volumes": ["ollama_data:/root/.ollama"],
        }
        compose["volumes"] = {"ollama_data": {}}

    return yaml.dump(compose, default_flow_style=False)
