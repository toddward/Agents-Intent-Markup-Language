# AIML — Agents Intent Markup Language Specification

> A declarative, YAML-based standard for defining AI agent configurations, orchestration, tool integrations, and governance policies.

[![Status](https://img.shields.io/badge/status-draft-orange)]()
[![Version](https://img.shields.io/badge/spec-v0.1.0-blue)]()
[![License](https://img.shields.io/badge/license-Apache%202.0-green)]()

## Why AIML?

Today, AI agent definitions are scattered across Python scripts, environment variables, JSON configs, and ad-hoc system prompts. There is no standardized, declarative way to define:

- **What** an agent is (model, persona, constraints)
- **What it can do** (tools, MCP servers, code execution)
- **How it remembers** (memory strategy, vector stores, RAG)
- **How agents collaborate** (pipelines, routing, handoffs)
- **What rules govern it** (guardrails, PII handling, audit, classification)

AIML solves this with a single manifest format that is:

- **Human-readable** — YAML, not Python
- **Provider-agnostic** — same spec runs on vLLM, OpenAI, Anthropic, Ollama
- **Environment-aware** — variable substitution for dev/staging/prod/classified
- **Composable** — agents reference agents, tools reference tools
- **Kubernetes-native** — CRDs enable `oc apply -f agent.aiml`
- **Auditable by default** — guardrails, PII detection, and audit logging are first-class

## Quick Start

```bash
# Validate an AIML file
aiml validate examples/agents/supply-chain-analyst.aiml

# Run locally in interactive mode
aiml run examples/agents/supply-chain-analyst.aiml --interactive

# Deploy to OpenShift
aiml apply examples/agents/supply-chain-analyst.aiml --namespace meridian-federal

# Or use native kubectl/oc
oc apply -f crds/
oc apply -f examples/agents/supply-chain-analyst.aiml
```

## Repository Structure

```
aiml-spec/
├── README.md                          # This file
├── spec/
│   └── aiml-v1.md                     # Full specification document
├── schemas/
│   └── aiml-v1.schema.json            # JSON Schema for validation
├── crds/
│   ├── aiagent-crd.yaml               # AIAgent CRD
│   ├── aitoolchain-crd.yaml           # AIToolChain CRD
│   ├── aipolicy-crd.yaml              # AIPolicy CRD
│   └── aipipeline-crd.yaml            # AIPipeline CRD
├── examples/
│   ├── agents/
│   │   ├── supply-chain-analyst.aiml  # Defense supply chain analytics agent
│   │   └── general-assistant.aiml     # Simple assistant example
│   ├── policies/
│   │   ├── fedramp-moderate.aiml      # FedRAMP Moderate policy
│   │   └── base-enterprise.aiml       # Base enterprise policy
│   ├── toolchains/
│   │   └── defense-logistics-toolkit.aiml  # Defense logistics tool bundle
│   └── pipelines/
│       └── supply-chain-analytics.aiml     # Multi-agent pipeline
├── cli/
│   └── aiml-cli-spec.md              # CLI tool specification
└── docs/
    ├── design-principles.md           # Core design philosophy
    └── comparison.md                  # vs LangChain, OpenAI, etc.
```

## Specification Kinds

| Kind | Purpose | CRD | Scope |
|------|---------|-----|-------|
| `Agent` | Single AI agent definition | `AIAgent` | Namespaced |
| `ToolChain` | Reusable tool bundle | `AIToolChain` | Namespaced |
| `Policy` | Governance and compliance rules | `AIPolicy` | Cluster |
| `Pipeline` | Multi-agent orchestration | `AIPipeline` | Namespaced |
| `Memory` | Shared memory/knowledge base | `AIMemory` | Namespaced |

## Design Principles

1. **Declarative over imperative** — Describe *what*, not *how*
2. **Portable across providers** — No vendor lock-in
3. **Auditable by default** — Compliance is first-class
4. **Composable like K8s manifests** — Modular, versioned, referenceable
5. **GitOps-native** — Version control, CI/CD, drift detection

## Documentation

| Document | Description |
|----------|-------------|
| [Full Specification](spec/aiml-v1.md) | Complete AIML v1 specification |
| [Design Principles](docs/design-principles.md) | Core design philosophy and rationale behind AIML |
| [Comparison](docs/comparison.md) | How AIML compares to LangChain, OpenAI Assistants, and other approaches |
| [CLI Specification](cli/aiml-cli-spec.md) | Command-line tool specification for `aiml` |
| [JSON Schema](schemas/aiml-v1.schema.json) | JSON Schema for AIML validation |

## Contributing

This spec is in early draft. Open an issue or submit a PR. See `docs/design-principles.md` for the philosophy guiding decisions.

## Working Group

- **NAPS Agentic Tooling Working Group**
- Co-leads: Todd Wardzinski, Mark S.
- Status: DRAFT — For Engineering Review
