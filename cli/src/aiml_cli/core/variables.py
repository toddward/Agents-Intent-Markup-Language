"""Variable substitution engine for AIML files.

Resolves ${VAR:-default} patterns in YAML documents.
Resolution order: inline defaults -> .env file -> environment variables -> secrets.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

# Matches ${VAR} or ${VAR:-default_value}
_VAR_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def load_env_file(path: str | Path) -> dict[str, str]:
    """Load a .env file into a dict. Lines must be KEY=VALUE or KEY="VALUE"."""
    env: dict[str, str] = {}
    p = Path(path)
    if not p.exists():
        return env
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        env[key] = value
    return env


def resolve_string(text: str, env: dict[str, str]) -> str:
    """Resolve all ${VAR:-default} patterns in a single string."""

    def _replace(match: re.Match) -> str:
        var_name = match.group(1)
        default = match.group(2)
        # Check provided env dict first, then OS environment
        value = env.get(var_name) or os.environ.get(var_name)
        if value is not None:
            return value
        if default is not None:
            return default
        # Return the original pattern if unresolved
        return match.group(0)

    return _VAR_PATTERN.sub(_replace, text)


def resolve_variables(doc: Any, env: dict[str, str] | None = None) -> Any:
    """Recursively resolve all ${VAR:-default} patterns in a parsed YAML document."""
    if env is None:
        env = {}

    if isinstance(doc, str):
        return resolve_string(doc, env)
    elif isinstance(doc, dict):
        return {k: resolve_variables(v, env) for k, v in doc.items()}
    elif isinstance(doc, list):
        return [resolve_variables(item, env) for item in doc]
    else:
        return doc


def extract_variables(doc: Any) -> list[dict[str, str | None]]:
    """Extract all ${VAR:-default} references from a document.

    Returns a list of dicts with 'name' and 'default' keys.
    """
    variables: list[dict[str, str | None]] = []
    _extract_recursive(doc, variables)
    # Deduplicate by name
    seen: set[str] = set()
    unique: list[dict[str, str | None]] = []
    for var in variables:
        if var["name"] not in seen:
            seen.add(var["name"])
            unique.append(var)
    return unique


def _extract_recursive(doc: Any, acc: list[dict[str, str | None]]) -> None:
    if isinstance(doc, str):
        for match in _VAR_PATTERN.finditer(doc):
            acc.append({"name": match.group(1), "default": match.group(2)})
    elif isinstance(doc, dict):
        for v in doc.values():
            _extract_recursive(v, acc)
    elif isinstance(doc, list):
        for item in doc:
            _extract_recursive(item, acc)
