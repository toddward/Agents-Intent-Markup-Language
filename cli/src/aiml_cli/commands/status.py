"""aiml status — Check deployed AIML resource status."""

from __future__ import annotations

import subprocess
import sys

import click
from rich.console import Console
from rich.table import Table

from aiml_cli.core.config import get_kubectl_cmd, load_config

console = Console()

# CRD resource type names
RESOURCE_TYPES = ["aiagents", "aitoolchains", "aipolicies", "aipipelines"]

KIND_TO_RESOURCE = {
    "agent": "aiagents",
    "agents": "aiagents",
    "toolchain": "aitoolchains",
    "toolchains": "aitoolchains",
    "policy": "aipolicies",
    "policies": "aipolicies",
    "pipeline": "aipipelines",
    "pipelines": "aipipelines",
}


@click.command()
@click.argument("resource", required=False)
@click.option("--namespace", "-n", help="Kubernetes namespace.")
@click.option("--watch", "-w", is_flag=True, help="Watch for changes.")
@click.option("--all-namespaces", "-A", is_flag=True, help="Show resources in all namespaces.")
@click.pass_context
def status(
    ctx: click.Context,
    resource: str | None,
    namespace: str | None,
    watch: bool,
    all_namespaces: bool,
) -> None:
    """Check the status of deployed AIML resources.

    RESOURCE is optional. Can be a kind (e.g., 'agents') or kind/name (e.g., 'agent/my-agent').

    Example: aiml status agents -n meridian-federal
    """
    config = load_config({"namespace": namespace})
    kubectl = get_kubectl_cmd(config)
    ns = config.get("namespace", "default")

    if resource:
        # Parse resource specifier
        if "/" in resource:
            kind_str, name = resource.split("/", 1)
            res_type = KIND_TO_RESOURCE.get(kind_str.lower(), kind_str)
            cmd = [kubectl, "get", f"{res_type}/{name}", "-o", "wide"]
        else:
            res_type = KIND_TO_RESOURCE.get(resource.lower(), resource)
            cmd = [kubectl, "get", res_type, "-o", "wide"]
    else:
        # Show all AIML resources
        cmd = [kubectl, "get", ",".join(RESOURCE_TYPES), "-o", "wide"]

    if all_namespaces:
        cmd.append("-A")
    elif namespace:
        cmd.extend(["-n", ns])

    if watch:
        cmd.append("-w")

    result = subprocess.run(cmd, capture_output=not watch, text=True)

    if not watch:
        if result.returncode == 0:
            output = result.stdout.strip()
            if output:
                console.print(output)
            else:
                console.print("[yellow]No AIML resources found.[/yellow]")
        else:
            err = result.stderr.strip()
            if "the server doesn't have a resource type" in err:
                console.print("[yellow]AIML CRDs not installed. Run: oc apply -f crds/[/yellow]")
            else:
                console.print(f"[red]{err}[/red]")
            sys.exit(1)
