"""aiml diff — Compare AIML files or detect drift against deployed state."""

from __future__ import annotations

import json
import subprocess
import sys

import click
import yaml
from rich.console import Console

from aiml_cli.core.config import get_kubectl_cmd, load_config
from aiml_cli.core.loader import LoadError, load
from aiml_cli.exporters.kubernetes import aiml_to_crd

console = Console()


@click.command()
@click.argument("file1", type=click.Path(exists=True))
@click.argument("file2", type=click.Path(exists=True), required=False)
@click.option("--deployed", is_flag=True, help="Compare against the deployed version in the cluster.")
@click.option("--namespace", "-n", help="Kubernetes namespace (for --deployed).")
@click.option("--env-file", type=click.Path(exists=True), help="Environment file for variable resolution.")
@click.pass_context
def diff(
    ctx: click.Context,
    file1: str,
    file2: str | None,
    deployed: bool,
    namespace: str | None,
    env_file: str | None,
) -> None:
    """Compare two AIML files or detect drift against a deployed resource.

    Examples:
      aiml diff old-agent.aiml new-agent.aiml
      aiml diff my-agent.aiml --deployed -n production
    """
    from deepdiff import DeepDiff

    try:
        doc1 = load(file1, env_file=env_file)
    except LoadError as e:
        console.print(f"[red]Error loading {file1}: {e}[/red]")
        sys.exit(1)

    if deployed:
        # Compare against cluster state
        doc2 = _get_deployed(doc1, namespace)
        if doc2 is None:
            sys.exit(1)
        label1 = f"local ({file1})"
        label2 = "deployed"
    elif file2:
        try:
            doc2 = load(file2, env_file=env_file)
        except LoadError as e:
            console.print(f"[red]Error loading {file2}: {e}[/red]")
            sys.exit(1)
        label1 = file1
        label2 = file2
    else:
        console.print("[red]Provide a second file or use --deployed.[/red]")
        sys.exit(1)

    differences = DeepDiff(doc1, doc2, ignore_order=True, verbose_level=2)

    if not differences:
        console.print("[green]No differences found.[/green]")
        sys.exit(0)

    console.print(f"[bold]Differences: {label1} vs {label2}[/bold]\n")

    if "values_changed" in differences:
        console.print("[yellow]Changed values:[/yellow]")
        for path, change in differences["values_changed"].items():
            console.print(f"  {path}:")
            console.print(f"    [red]- {change['old_value']}[/red]")
            console.print(f"    [green]+ {change['new_value']}[/green]")

    if "dictionary_item_added" in differences:
        console.print("\n[green]Added:[/green]")
        for path in differences["dictionary_item_added"]:
            console.print(f"  + {path}")

    if "dictionary_item_removed" in differences:
        console.print("\n[red]Removed:[/red]")
        for path in differences["dictionary_item_removed"]:
            console.print(f"  - {path}")

    if "type_changes" in differences:
        console.print("\n[yellow]Type changes:[/yellow]")
        for path, change in differences["type_changes"].items():
            console.print(f"  {path}: {change['old_type'].__name__} -> {change['new_type'].__name__}")

    sys.exit(1)


def _get_deployed(doc: dict, namespace: str | None) -> dict | None:
    """Fetch the deployed version of a resource from the cluster."""
    config = load_config({"namespace": namespace})
    kubectl = get_kubectl_cmd(config)
    ns = config.get("namespace", "default")

    kind = doc.get("kind", "")
    name = doc.get("metadata", {}).get("name", "")

    kind_map = {
        "Agent": "aiagent",
        "ToolChain": "aitoolchain",
        "Policy": "aipolicy",
        "Pipeline": "aipipeline",
        "Memory": "aimemory",
    }
    crd_kind = kind_map.get(kind)
    if not crd_kind:
        console.print(f"[red]Unknown kind: {kind}[/red]")
        return None

    cmd = [kubectl, "get", f"{crd_kind}/{name}", "-o", "json"]
    if kind != "Policy":
        cmd.extend(["-n", ns])

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        console.print(f"[red]Cannot fetch deployed resource: {result.stderr.strip()}[/red]")
        return None

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        console.print(f"[red]Invalid JSON from cluster: {e}[/red]")
        return None
