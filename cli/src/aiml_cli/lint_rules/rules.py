"""Lint rules for AIML documents."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

# Patterns that suggest inline secrets
SECRET_PATTERNS = [
    re.compile(r"(?i)(password|secret|token|api_key|apikey)\s*[:=]\s*['\"]?[a-zA-Z0-9+/=]{8,}"),
    re.compile(r"(?i)bearer\s+[a-zA-Z0-9._~+/=-]{20,}"),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),  # OpenAI-style API keys
    re.compile(r"(?i)-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----"),
]


@dataclass
class LintResult:
    """A single lint finding."""

    rule: str
    level: str  # "warning" or "error"
    message: str


def run_lint(doc: dict[str, Any], profile: dict[str, str]) -> list[LintResult]:
    """Run all lint rules against a document using the given profile.

    profile is a dict mapping rule_name -> level ("warning", "error", "disabled").
    """
    results: list[LintResult] = []
    kind = doc.get("kind", "")

    for rule_name, rule_fn in _ALL_RULES.items():
        level = profile.get(rule_name, "warning")
        if level == "disabled":
            continue
        findings = rule_fn(doc, kind)
        for msg in findings:
            results.append(LintResult(rule=rule_name, level=level, message=msg))

    return results


# --- Individual rules ---
# Each returns a list of message strings (empty if passing).


def _no_inline_secrets(doc: dict, kind: str) -> list[str]:
    """Check for potential inline secrets in string values."""
    findings: list[str] = []
    _scan_for_secrets(doc, "", findings)
    return findings


def _scan_for_secrets(obj: Any, path: str, findings: list[str]) -> None:
    if isinstance(obj, str):
        for pattern in SECRET_PATTERNS:
            if pattern.search(obj):
                findings.append(f"Possible inline secret at {path or 'root'}. Use ${{VAR}} or secret_ref instead.")
                break
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _scan_for_secrets(v, f"{path}.{k}" if path else k, findings)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _scan_for_secrets(item, f"{path}[{i}]", findings)


def _require_fallback(doc: dict, kind: str) -> list[str]:
    """Agents should have a model fallback configured."""
    if kind != "Agent":
        return []
    model = doc.get("model", {})
    if not model.get("fallback"):
        return ["Agent has no model.fallback configured. Consider adding a fallback provider."]
    return []


def _require_guardrails(doc: dict, kind: str) -> list[str]:
    """Agents should have guardrails configured."""
    if kind != "Agent":
        return []
    if not doc.get("guardrails"):
        return ["Agent has no guardrails configured."]
    return []


def _require_audit(doc: dict, kind: str) -> list[str]:
    """Agents and Policies should have audit logging configured."""
    if kind not in ("Agent", "Policy"):
        return []
    guardrails = doc.get("guardrails", doc.get("spec", {}).get("audit"))
    if kind == "Agent":
        audit = doc.get("guardrails", {}).get("audit")
    else:
        audit = doc.get("audit")
    if not audit:
        return [f"{kind} has no audit logging configured."]
    return []


def _require_pii_handling(doc: dict, kind: str) -> list[str]:
    """Agents with guardrails should have PII handling configured."""
    if kind != "Agent":
        return []
    guardrails = doc.get("guardrails", {})
    if guardrails and not (guardrails.get("pii") or guardrails.get("pii_handling")):
        return ["Guardrails defined but no PII handling configured."]
    return []


def _pipeline_has_error_handling(doc: dict, kind: str) -> list[str]:
    """Pipelines should have error handling configured."""
    if kind != "Pipeline":
        return []
    spec = doc.get("spec", {})
    if not (doc.get("error_handling") or spec.get("error_handling")):
        return ["Pipeline has no error_handling configured."]
    return []


def _pipeline_has_timeout(doc: dict, kind: str) -> list[str]:
    """Pipelines should have timeout configured."""
    if kind != "Pipeline":
        return []
    spec = doc.get("spec", {})
    if not (doc.get("timeout") or spec.get("timeout")):
        return ["Pipeline has no timeout configured."]
    return []


def _metadata_has_version(doc: dict, kind: str) -> list[str]:
    """All resources should have a version in metadata."""
    version = doc.get("metadata", {}).get("version")
    if not version:
        return ["metadata.version is missing. Use semantic versioning (e.g., 1.0.0)."]
    return []


def _agent_has_persona(doc: dict, kind: str) -> list[str]:
    """Agents must have a persona with a system prompt."""
    if kind != "Agent":
        return []
    persona = doc.get("persona", {})
    if not persona.get("system"):
        return ["Agent persona.system (system prompt) is empty or missing."]
    return []


# Registry of all rules
_ALL_RULES: dict[str, Callable[[dict, str], list[str]]] = {
    "no-inline-secrets": _no_inline_secrets,
    "require-fallback": _require_fallback,
    "require-guardrails": _require_guardrails,
    "require-audit": _require_audit,
    "require-pii-handling": _require_pii_handling,
    "pipeline-error-handling": _pipeline_has_error_handling,
    "pipeline-timeout": _pipeline_has_timeout,
    "metadata-version": _metadata_has_version,
    "agent-persona": _agent_has_persona,
}
