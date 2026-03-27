"""Export AIML documents to Kubernetes CRD format."""

from __future__ import annotations

from typing import Any

# AIML kind -> CRD kind
KIND_MAP = {
    "Agent": "AIAgent",
    "ToolChain": "AIToolChain",
    "Policy": "AIPolicy",
    "Pipeline": "AIPipeline",
    "Memory": "AIMemory",
}

API_GROUP = "aiml.redhat.com"
API_VERSION = "v1alpha1"


def aiml_to_crd(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert an AIML document to a Kubernetes CRD resource.

    The mapping is:
      - aiml: v1 + kind: X  ->  apiVersion: aiml.redhat.com/v1alpha1, kind: AIX
      - metadata maps directly (name, namespace, labels, annotations)
      - All other top-level keys move under .spec
      - metadata.version becomes a label aiml.redhat.com/version
    """
    kind = doc.get("kind", "")
    crd_kind = KIND_MAP.get(kind)
    if not crd_kind:
        raise ValueError(f"Unknown AIML kind: {kind}")

    metadata = dict(doc.get("metadata", {}))
    aiml_version = metadata.pop("version", None)

    # Build CRD metadata
    crd_metadata: dict[str, Any] = {
        "name": metadata.get("name", ""),
    }
    if metadata.get("namespace"):
        crd_metadata["namespace"] = metadata["namespace"]

    # Merge labels
    labels = dict(metadata.get("labels", {}))
    if aiml_version:
        labels["aiml.redhat.com/version"] = aiml_version
    labels["aiml.redhat.com/kind"] = kind
    if labels:
        crd_metadata["labels"] = labels

    annotations = metadata.get("annotations", {})
    if annotations:
        crd_metadata["annotations"] = dict(annotations)

    # Build spec from remaining top-level keys
    skip_keys = {"aiml", "kind", "metadata"}
    spec: dict[str, Any] = {}
    for key, value in doc.items():
        if key not in skip_keys:
            spec[key] = value

    crd: dict[str, Any] = {
        "apiVersion": f"{API_GROUP}/{API_VERSION}",
        "kind": crd_kind,
        "metadata": crd_metadata,
        "spec": spec,
    }

    return crd
