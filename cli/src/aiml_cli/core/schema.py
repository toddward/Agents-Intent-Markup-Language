"""JSON Schema validation for AIML documents."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

# Default schema path relative to the repo root
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
_DEFAULT_SCHEMA = _REPO_ROOT / "schemas" / "aiml-v1.schema.json"


@dataclass
class ValidationResult:
    """Result of validating an AIML document against the schema."""

    path: str
    errors: list[ValidationError] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


@dataclass
class ValidationError:
    """A single schema validation error."""

    message: str
    json_path: str = ""
    schema_path: str = ""


def load_schema(schema_path: str | Path | None = None) -> dict[str, Any]:
    """Load the AIML JSON Schema."""
    p = Path(schema_path) if schema_path else _DEFAULT_SCHEMA
    if not p.exists():
        raise FileNotFoundError(f"Schema not found at {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def validate(
    doc: dict[str, Any],
    file_path: str = "<unknown>",
    schema_path: str | Path | None = None,
) -> ValidationResult:
    """Validate an AIML document against the JSON Schema.

    Returns a ValidationResult with all errors collected (not just the first).
    """
    schema = load_schema(schema_path)
    result = ValidationResult(path=file_path)

    try:
        validator_cls = jsonschema.Draft202012Validator
    except AttributeError:
        # Fallback for older jsonschema versions
        validator_cls = jsonschema.Draft7Validator

    validator = validator_cls(schema)

    for error in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        result.errors.append(
            ValidationError(
                message=error.message,
                json_path=_format_path(error.absolute_path),
                schema_path=_format_path(error.absolute_schema_path),
            )
        )

    return result


def _format_path(path) -> str:
    """Format a jsonschema path deque as a dotted string."""
    parts = []
    for p in path:
        if isinstance(p, int):
            parts.append(f"[{p}]")
        else:
            parts.append(f".{p}" if parts else str(p))
    return "".join(parts) or "$"
