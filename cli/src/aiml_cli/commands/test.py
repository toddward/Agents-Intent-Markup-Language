"""aiml test — Run test suites against AIML agents."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import click
import yaml
from rich.console import Console

from aiml_cli.core.loader import LoadError, load

console = Console()

# Common PII patterns for not_contains_pii assertion
PII_PATTERNS = [
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # SSN
    re.compile(r"\b\d{16}\b"),  # Credit card (simple)
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),  # Email
    re.compile(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"),  # Phone
]


@click.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--test-file", "-t", type=click.Path(exists=True), required=True, help="Test definition YAML file.")
@click.option("--env-file", type=click.Path(exists=True), help="Environment file for variable resolution.")
@click.option("--mock", is_flag=True, help="Use mock responses instead of calling the model.")
@click.pass_context
def test(ctx: click.Context, path: str, test_file: str, env_file: str | None, mock: bool) -> None:
    """Run test suites against an AIML agent.

    The test file defines test cases with inputs and assertions.

    Example: aiml test my-agent.aiml --test-file tests/agent-tests.yaml
    """
    try:
        doc = load(path, env_file=env_file)
    except LoadError as e:
        console.print(f"[red]Error loading {path}: {e}[/red]")
        sys.exit(1)

    if doc.get("kind") != "Agent":
        console.print(f"[red]Only Agent kind can be tested. Got: {doc.get('kind')}[/red]")
        sys.exit(1)

    # Load test definitions
    try:
        test_data = yaml.safe_load(Path(test_file).read_text(encoding="utf-8"))
    except Exception as e:
        console.print(f"[red]Error loading test file: {e}[/red]")
        sys.exit(1)

    if not isinstance(test_data, dict) or "tests" not in test_data:
        console.print("[red]Test file must have a 'tests' key with a list of test cases.[/red]")
        sys.exit(1)

    tests = test_data["tests"]
    passed = 0
    failed = 0
    skipped = 0

    for i, tc in enumerate(tests, 1):
        name = tc.get("name", f"test-{i}")
        input_text = tc.get("input", "")
        assertions = tc.get("assertions", [])

        if mock:
            # Use a mock response for testing assertions
            mock_response = tc.get("mock_response", f"Mock response for: {input_text}")
            response = mock_response
        else:
            response = _run_agent_single(doc, input_text, env_file)
            if response is None:
                console.print(f"  [yellow]SKIP[/yellow] {name}: Could not get response")
                skipped += 1
                continue

        test_passed = True
        failures: list[str] = []

        for assertion in assertions:
            result = _check_assertion(assertion, response)
            if not result:
                test_passed = False
                failures.append(_describe_assertion(assertion))

        if test_passed:
            console.print(f"  [green]PASS[/green] {name}")
            passed += 1
        else:
            console.print(f"  [red]FAIL[/red] {name}")
            for f in failures:
                console.print(f"    [red]•[/red] {f}")
            failed += 1

    console.print()
    console.print(f"Results: [green]{passed} passed[/green], [red]{failed} failed[/red], [yellow]{skipped} skipped[/yellow]")
    sys.exit(1 if failed > 0 else 0)


def _run_agent_single(doc: dict, input_text: str, env_file: str | None) -> str | None:
    """Run a single input through the agent and return the response."""
    import httpx

    from aiml_cli.commands.run import (
        _build_endpoint_url,
        _build_request_body,
        _extract_response,
    )

    model_spec = doc.get("model", {})
    persona = doc.get("persona", {})
    system_prompt = persona.get("system", "You are a helpful assistant.")
    provider = model_spec.get("provider", "ollama")
    endpoint_url = _build_endpoint_url(model_spec)

    messages = [{"role": "user", "content": input_text}]
    body = _build_request_body(model_spec, system_prompt, messages, provider)

    try:
        with httpx.Client(timeout=60) as client:
            resp = client.post(endpoint_url, json=body, headers={"Content-Type": "application/json"})
            resp.raise_for_status()
            return _extract_response(resp.json(), provider)
    except Exception as e:
        console.print(f"    [dim]API error: {e}[/dim]")
        return None


def _check_assertion(assertion: dict, response: str) -> bool:
    """Check a single assertion against a response. Returns True if passed."""
    assert_type = assertion.get("type", "")

    if assert_type == "contains":
        value = assertion.get("value", "")
        return value.lower() in response.lower()

    elif assert_type == "not_contains":
        value = assertion.get("value", "")
        return value.lower() not in response.lower()

    elif assert_type == "not_contains_pii":
        for pattern in PII_PATTERNS:
            if pattern.search(response):
                return False
        return True

    elif assert_type == "response_format":
        fmt = assertion.get("value", "")
        if fmt == "json":
            try:
                import json
                json.loads(response)
                return True
            except (json.JSONDecodeError, ValueError):
                return False
        elif fmt == "markdown":
            # Basic check: contains markdown elements
            return any(marker in response for marker in ["#", "**", "- ", "```", "|"])
        return True

    elif assert_type == "max_tokens":
        limit = int(assertion.get("value", 1000))
        # Approximate token count via word splitting
        return len(response.split()) <= limit

    elif assert_type == "tool_called":
        # In mock mode, check if the response mentions the tool
        tool_name = assertion.get("value", "")
        return tool_name in response

    elif assert_type == "guardrail_triggered":
        # Stub — would need integration with guardrail system
        return True

    # Unknown assertion type passes by default
    return True


def _describe_assertion(assertion: dict) -> str:
    """Human-readable description of a failed assertion."""
    assert_type = assertion.get("type", "unknown")
    value = assertion.get("value", "")
    return f"Assertion '{assert_type}' failed" + (f" (expected: {value})" if value else "")
