"""AIML file loader — parses .aiml (YAML) files with optional variable resolution."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

from aiml_cli.core.variables import load_env_file, resolve_variables

REQUIRED_TOP_LEVEL_KEYS = {"aiml", "kind", "metadata"}
VALID_KINDS = {"Agent", "ToolChain", "Policy", "Pipeline", "Memory"}


class LoadError(Exception):
    """Raised when an AIML file cannot be loaded or is structurally invalid."""


def load_raw(path: str | Path) -> dict[str, Any]:
    """Load an AIML file as raw YAML without variable resolution.

    Validates that required top-level keys are present.
    """
    p = Path(path)
    if not p.exists():
        raise LoadError(f"File not found: {p}")
    if not p.is_file():
        raise LoadError(f"Not a file: {p}")

    try:
        text = p.read_text(encoding="utf-8")
    except Exception as e:
        raise LoadError(f"Cannot read {p}: {e}") from e

    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise LoadError(f"Invalid YAML in {p}: {e}") from e

    if not isinstance(doc, dict):
        raise LoadError(f"Expected a YAML mapping at top level in {p}")

    missing = REQUIRED_TOP_LEVEL_KEYS - doc.keys()
    if missing:
        raise LoadError(f"Missing required keys in {p}: {', '.join(sorted(missing))}")

    kind = doc.get("kind")
    if kind not in VALID_KINDS:
        raise LoadError(f"Invalid kind '{kind}' in {p}. Must be one of: {', '.join(sorted(VALID_KINDS))}")

    return doc


def load(
    path: str | Path,
    env: dict[str, str] | None = None,
    env_file: str | Path | None = None,
) -> dict[str, Any]:
    """Load an AIML file with variable resolution.

    Args:
        path: Path to the .aiml file.
        env: Extra environment variables to use for resolution.
        env_file: Path to a .env file with additional variables.
    """
    doc = load_raw(path)
    merged_env: dict[str, str] = {}
    if env_file:
        merged_env.update(load_env_file(env_file))
    if env:
        merged_env.update(env)
    return resolve_variables(doc, merged_env)


def discover_files(path: str | Path, recursive: bool = True) -> list[Path]:
    """Find all .aiml files at the given path.

    If path is a file, returns [path].
    If path is a directory, globs for *.aiml files.
    """
    p = Path(path)
    if p.is_file():
        return [p]
    if p.is_dir():
        pattern = "**/*.aiml" if recursive else "*.aiml"
        return sorted(p.glob(pattern))
    print(f"Warning: {p} is neither a file nor directory", file=sys.stderr)
    return []
