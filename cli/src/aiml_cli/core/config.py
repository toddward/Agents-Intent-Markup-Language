"""Configuration management for the AIML CLI.

Loads global (~/.aiml/config.yaml) and project (.aiml/config.yaml) configs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_GLOBAL_CONFIG = Path.home() / ".aiml" / "config.yaml"

DEFAULTS: dict[str, Any] = {
    "namespace": "default",
    "profile": "default",
    "kubectl": "auto",  # auto-detect oc vs kubectl
    "output_format": "text",
    "verbose": False,
}


def _find_project_config(start: Path | None = None) -> Path | None:
    """Walk up from start (or cwd) looking for .aiml/config.yaml."""
    current = start or Path.cwd()
    for parent in [current, *current.parents]:
        candidate = parent / ".aiml" / "config.yaml"
        if candidate.exists():
            return candidate
    return None


def _load_yaml_config(path: Path) -> dict[str, Any]:
    """Load a YAML config file, returning empty dict on failure."""
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_config(overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Load merged configuration.

    Priority: CLI overrides > project config > global config > defaults.
    """
    config = dict(DEFAULTS)
    config.update(_load_yaml_config(_GLOBAL_CONFIG))

    project_config = _find_project_config()
    if project_config:
        config.update(_load_yaml_config(project_config))

    if overrides:
        config.update({k: v for k, v in overrides.items() if v is not None})

    return config


def get_kubectl_cmd(config: dict[str, Any] | None = None) -> str:
    """Determine whether to use oc or kubectl."""
    import shutil

    if config and config.get("kubectl") not in (None, "auto"):
        return config["kubectl"]
    if shutil.which("oc"):
        return "oc"
    if shutil.which("kubectl"):
        return "kubectl"
    return "kubectl"
