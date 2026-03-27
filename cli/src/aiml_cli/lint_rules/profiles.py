"""Lint profiles define severity levels for each rule."""

from __future__ import annotations

# Each profile maps rule_name -> level ("warning", "error", "disabled")

PROFILES: dict[str, dict[str, str]] = {
    "default": {
        "no-inline-secrets": "error",
        "require-fallback": "warning",
        "require-guardrails": "warning",
        "require-audit": "disabled",
        "require-pii-handling": "disabled",
        "pipeline-error-handling": "warning",
        "pipeline-timeout": "warning",
        "metadata-version": "warning",
        "agent-persona": "warning",
    },
    "production": {
        "no-inline-secrets": "error",
        "require-fallback": "error",
        "require-guardrails": "error",
        "require-audit": "error",
        "require-pii-handling": "warning",
        "pipeline-error-handling": "error",
        "pipeline-timeout": "error",
        "metadata-version": "error",
        "agent-persona": "error",
    },
    "federal": {
        "no-inline-secrets": "error",
        "require-fallback": "error",
        "require-guardrails": "error",
        "require-audit": "error",
        "require-pii-handling": "error",
        "pipeline-error-handling": "error",
        "pipeline-timeout": "error",
        "metadata-version": "error",
        "agent-persona": "error",
    },
}
