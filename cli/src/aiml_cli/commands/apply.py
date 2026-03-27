"""aiml apply — Deploy AIML resources to Kubernetes/OpenShift."""

from __future__ import annotations

import subprocess
import sys
import tempfile

import click
import yaml
from rich.console import Console

from aiml_cli.core.config import get_kubectl_cmd, load_config
from aiml_cli.core.loader import LoadError, discover_files, load
from aiml_cli.exporters.kubernetes import aiml_to_crd

console = Console()


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--namespace", "-n", help="Kubernetes namespace.")
@click.option("--dry-run", is_flag=True, help="Run kubectl apply --dry-run=client.")
@click.option("--wait", is_flag=True, help="Wait for resources to be ready.")
@click.option("--timeout", default="120s", help="Timeout for --wait (default: 120s).")
@click.option("--env-file", type=click.Path(exists=True), help="Environment file for variable resolution.")
@click.option("--recursive", "-r", is_flag=True, help="Recursively find .aiml files in directories.")
@click.pass_context
def apply(
    ctx: click.Context,
    path: str,
    namespace: str | None,
    dry_run: bool,
    wait: bool,
    timeout: str,
    env_file: str | None,
    recursive: bool,
) -> None:
    """Deploy AIML resources to Kubernetes/OpenShift.

    Validates, resolves variables, converts to CRDs, and applies via kubectl/oc.

    Example: aiml apply examples/agents/supply-chain-analyst.aiml -n meridian-federal
    """
    config = load_config({"namespace": namespace})
    kubectl = get_kubectl_cmd(config)
    ns = config.get("namespace", "default")

    files = discover_files(path, recursive=recursive)
    if not files:
        console.print(f"[yellow]No .aiml files found at {path}[/yellow]")
        sys.exit(2)

    success = 0
    failed = 0

    for f in files:
        try:
            doc = load(f, env_file=env_file)
        except LoadError as e:
            console.print(f"[red]FAIL[/red] {f}: {e}")
            failed += 1
            continue

        try:
            crd = aiml_to_crd(doc)
        except Exception as e:
            console.print(f"[red]FAIL[/red] {f}: Export error: {e}")
            failed += 1
            continue

        # Override namespace if specified (skip for cluster-scoped resources)
        kind = doc.get("kind", "")
        if kind != "Policy" and namespace:
            crd.setdefault("metadata", {})["namespace"] = ns

        crd_yaml = yaml.dump(crd, default_flow_style=False)
        verbose = ctx.obj.get("verbose", False)
        if verbose:
            console.print(f"[dim]--- CRD for {f} ---[/dim]")
            console.print(crd_yaml)

        # Write to temp file and apply
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=True) as tmp:
            tmp.write(crd_yaml)
            tmp.flush()

            cmd = [kubectl, "apply", "-f", tmp.name]
            if dry_run:
                cmd.extend(["--dry-run=client"])
            if namespace and kind != "Policy":
                cmd.extend(["-n", ns])

            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                console.print(f"[green]OK[/green] {f}")
                if result.stdout.strip():
                    console.print(f"  {result.stdout.strip()}")
                success += 1
            else:
                console.print(f"[red]FAIL[/red] {f}")
                if result.stderr.strip():
                    console.print(f"  {result.stderr.strip()}")
                failed += 1

    if wait and success > 0 and not dry_run:
        console.print(f"\n[dim]Waiting for resources (timeout: {timeout})...[/dim]")
        # Wait is best-effort for a draft
        for f in files:
            try:
                doc = load(f, env_file=env_file)
                name = doc.get("metadata", {}).get("name", "")
                crd_kind = _kind_to_crd_kind(doc.get("kind", ""))
                if name and crd_kind:
                    cmd = [
                        kubectl, "wait", f"--for=condition=Ready",
                        f"{crd_kind}/{name}",
                        f"--timeout={timeout}",
                    ]
                    if namespace:
                        cmd.extend(["-n", ns])
                    subprocess.run(cmd, capture_output=True, text=True)
            except Exception:
                pass

    console.print()
    console.print(f"[green]{success} applied[/green], [red]{failed} failed[/red]")
    sys.exit(1 if failed > 0 else 0)


def _kind_to_crd_kind(kind: str) -> str:
    mapping = {
        "Agent": "aiagent",
        "ToolChain": "aitoolchain",
        "Policy": "aipolicy",
        "Pipeline": "aipipeline",
        "Memory": "aimemory",
    }
    return mapping.get(kind, "")
