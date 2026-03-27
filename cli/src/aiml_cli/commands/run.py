"""aiml run — Execute an AIML agent locally."""

from __future__ import annotations

import json
import sys

import click
from rich.console import Console
from rich.markdown import Markdown

from aiml_cli.core.loader import LoadError, load

console = Console()


def _build_endpoint_url(model_spec: dict) -> str:
    """Build the chat completions URL from the model spec."""
    endpoint = model_spec.get("endpoint", "http://localhost:11434")
    endpoint = endpoint.rstrip("/")
    # Ollama uses /api/chat, most others use /v1/chat/completions
    provider = model_spec.get("provider", "ollama")
    if provider == "ollama":
        return f"{endpoint}/api/chat"
    return f"{endpoint}/v1/chat/completions"


def _build_request_body(
    model_spec: dict,
    system_prompt: str,
    messages: list[dict],
    provider: str,
) -> dict:
    """Build the request body for the model API."""
    model_name = model_spec.get("name", "llama3.1:8b")
    params = model_spec.get("parameters", {})

    if provider == "ollama":
        return {
            "model": model_name,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "stream": False,
            "options": {
                "temperature": params.get("temperature", 0.7),
                "num_predict": params.get("max_tokens", 2048),
            },
        }
    elif provider == "anthropic":
        return {
            "model": model_name,
            "max_tokens": params.get("max_tokens", 2048),
            "system": system_prompt,
            "messages": messages,
        }
    else:
        # OpenAI-compatible (vLLM, OpenAI, etc.)
        return {
            "model": model_name,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": params.get("temperature", 0.7),
            "max_tokens": params.get("max_tokens", 2048),
        }


def _extract_response(data: dict, provider: str) -> str:
    """Extract the assistant message from the API response."""
    if provider == "ollama":
        return data.get("message", {}).get("content", "")
    elif provider == "anthropic":
        content = data.get("content", [])
        return content[0].get("text", "") if content else ""
    else:
        choices = data.get("choices", [])
        if choices:
            return choices[0].get("message", {}).get("content", "")
        return ""


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--interactive", "-i", is_flag=True, help="Interactive chat mode.")
@click.option("--input", "input_text", help="Single input message (non-interactive).")
@click.option("--input-file", type=click.Path(exists=True), help="Read input from file.")
@click.option("--env-file", type=click.Path(exists=True), help="Environment file for variable resolution.")
@click.option("--dry-run", is_flag=True, help="Print resolved config without running.")
@click.option("--mock-tools", is_flag=True, help="Return mock responses for tool calls.")
@click.pass_context
def run(
    ctx: click.Context,
    path: str,
    interactive: bool,
    input_text: str | None,
    input_file: str | None,
    env_file: str | None,
    dry_run: bool,
    mock_tools: bool,
) -> None:
    """Execute an AIML agent locally.

    Example: aiml run examples/agents/general-assistant.aiml --interactive
    """
    import httpx
    import yaml

    try:
        doc = load(path, env_file=env_file)
    except LoadError as e:
        console.print(f"[red]Error loading {path}: {e}[/red]")
        sys.exit(1)

    if doc.get("kind") != "Agent":
        console.print(f"[red]Only Agent kind can be run. Got: {doc.get('kind')}[/red]")
        sys.exit(1)

    model_spec = doc.get("model", {})
    persona = doc.get("persona", {})
    system_prompt = persona.get("system", "You are a helpful assistant.")
    provider = model_spec.get("provider", "ollama")
    agent_name = doc.get("metadata", {}).get("name", "agent")

    if dry_run:
        console.print("[bold]Resolved agent configuration:[/bold]\n")
        console.print(yaml.dump(doc, default_flow_style=False))
        return

    endpoint_url = _build_endpoint_url(model_spec)
    verbose = ctx.obj.get("verbose", False)

    if verbose:
        console.print(f"[dim]Provider: {provider}[/dim]")
        console.print(f"[dim]Endpoint: {endpoint_url}[/dim]")
        console.print(f"[dim]Model: {model_spec.get('name', 'default')}[/dim]")
        console.print()

    # Build headers
    headers = {"Content-Type": "application/json"}
    if provider == "anthropic":
        import os
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
    elif provider in ("openai", "vllm"):
        import os
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

    # Memory config
    memory_spec = doc.get("memory", {})
    max_turns = memory_spec.get("conversation", {}).get("max_turns", 50)

    if input_text or input_file:
        # Single-shot mode
        text = input_text or open(input_file).read().strip()
        messages = [{"role": "user", "content": text}]
        body = _build_request_body(model_spec, system_prompt, messages, provider)

        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(endpoint_url, json=body, headers=headers)
                resp.raise_for_status()
                reply = _extract_response(resp.json(), provider)
                console.print(Markdown(reply))
        except httpx.HTTPError as e:
            console.print(f"[red]API error: {e}[/red]")
            sys.exit(1)
        return

    if not interactive:
        console.print("[yellow]Specify --interactive, --input, or --input-file.[/yellow]")
        sys.exit(1)

    # Interactive mode
    console.print(f"[bold green]AIML Agent: {agent_name}[/bold green]")
    console.print(f"[dim]Type 'exit' or 'quit' to end the session.[/dim]\n")

    messages: list[dict] = []
    turn = 0

    with httpx.Client(timeout=120) as client:
        while turn < max_turns:
            try:
                user_input = click.prompt("You", prompt_suffix="> ")
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]Session ended.[/dim]")
                break

            if user_input.strip().lower() in ("exit", "quit"):
                console.print("[dim]Session ended.[/dim]")
                break

            messages.append({"role": "user", "content": user_input})
            body = _build_request_body(model_spec, system_prompt, messages, provider)

            try:
                resp = client.post(endpoint_url, json=body, headers=headers)
                resp.raise_for_status()
                data = resp.json()

                if verbose:
                    console.print(f"[dim]Response: {json.dumps(data, indent=2)[:500]}[/dim]")

                reply = _extract_response(data, provider)

                if mock_tools:
                    # Check for tool calls in the response
                    tool_calls = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("tool_calls", [])
                    )
                    if tool_calls:
                        for tc in tool_calls:
                            fn = tc.get("function", {})
                            console.print(
                                f"[cyan]Tool call:[/cyan] {fn.get('name', '?')}("
                                f"{fn.get('arguments', '{}')})"
                            )
                            console.print("[cyan]Mock response:[/cyan] {\"status\": \"mock\"}")
                        messages.append({"role": "assistant", "content": "[tool calls mocked]"})
                        turn += 1
                        continue

                console.print()
                console.print(Markdown(reply))
                console.print()
                messages.append({"role": "assistant", "content": reply})

            except httpx.HTTPError as e:
                console.print(f"[red]API error: {e}[/red]")
                console.print("[dim]Try again or type 'exit'.[/dim]")

            turn += 1

    if turn >= max_turns:
        console.print(f"[yellow]Max turns ({max_turns}) reached.[/yellow]")
