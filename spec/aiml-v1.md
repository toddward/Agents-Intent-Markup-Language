# AIML Specification v0.1.0

**Status:** DRAFT  
**Date:** 2026-03-25  
**Authors:** Todd Wardzinski, NAPS Architecture  
**Working Group:** NAPS Agentic Tooling Working Group  

---

## 1. Introduction

The AI Markup Language (AIML) is a YAML-based declarative specification for defining AI agent configurations, capabilities, tool integrations, orchestration patterns, and governance policies. AIML treats agent definitions as infrastructure-as-code artifacts — portable, version-controlled, and deployable through standard CI/CD pipelines.

### 1.1 Problem Statement

AI agent definitions today are fragmented across:

- Python code (LangChain, LangGraph, CrewAI)
- JSON API calls (OpenAI Assistants)
- Environment variables and dotfiles
- Scattered system prompts in various formats
- Ad-hoc tool configurations

This creates challenges for enterprise adoption:

- **Not portable** — agents are tied to specific frameworks or providers
- **Not auditable** — compliance teams cannot inspect agent behavior declaratively
- **Not composable** — multi-agent systems require custom glue code
- **Not deployable** — no standard path from definition to running infrastructure

### 1.2 Design Principles

1. **Declarative over imperative** — Describe what the agent is, not how to build it. The runtime reconciles.
2. **Portable across providers** — Same spec runs on vLLM, OpenAI, Anthropic, Ollama, or any OpenAI-compatible endpoint.
3. **Auditable by default** — Guardrails, content policies, and audit logging are first-class citizens.
4. **Composable like Kubernetes manifests** — Agents reference agents. Overlays work like Kustomize.
5. **GitOps-native** — AIML files live in version control. Changes deploy through CI/CD. Drift is detected.

---

## 2. Document Structure

Every AIML document begins with a version declaration and kind identifier.

```yaml
aiml: v1
kind: Agent | ToolChain | Policy | Pipeline | Memory
metadata:
  name: string              # unique identifier (DNS-compatible)
  namespace: string          # logical grouping
  version: semver            # spec version for this resource
  labels: map[string]string  # arbitrary key-value pairs
  annotations: map[string]string  # non-identifying metadata
```

### 2.1 File Extension

AIML files use the `.aiml` extension. Runtimes MUST also accept `.yaml` and `.yml` with a valid `aiml:` version header.

### 2.2 Variable Substitution

AIML supports environment-aware configuration through `${VAR}` syntax.

```yaml
# Resolution order:
# 1. Inline defaults:   ${VAR:-default_value}
# 2. .env files:        .aiml.env, .aiml.env.local
# 3. Environment vars:  export VAR=value
# 4. Secret refs:       Kubernetes Secrets / Vault
```

---

## 3. Kind: Agent

The Agent kind defines a single AI agent with its model, persona, tools, memory, and guardrails.

### 3.1 `model`

Defines inference provider, model selection, parameters, and fallback chains.

```yaml
model:
  provider: vllm | openai | anthropic | ollama | custom
  endpoint: string           # URL, supports ${VAR}
  model: string              # model identifier
  api_version: string        # provider API version
  parameters:
    temperature: float       # 0.0-2.0
    max_tokens: int
    top_p: float
    top_k: int
    stop_sequences: list[string]
  fallback:
    - provider: string
      model: string
      condition: primary_unavailable | latency_exceeded | error_rate_exceeded
      max_latency_ms: int
  rate_limit:
    requests_per_minute: int
    tokens_per_minute: int
    burst_allowance: int
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | enum | Yes | Inference provider type |
| `endpoint` | string | No | Provider endpoint URL |
| `model` | string | Yes | Model identifier |
| `parameters` | map | No | Inference parameters |
| `fallback` | list | No | Ordered fallback chain |
| `rate_limit` | map | No | Request throttling |

### 3.2 `persona`

Defines agent identity, behavior constraints, and response characteristics.

```yaml
persona:
  system: string             # inline system prompt (multi-line YAML)
  system_ref: string         # path to external prompt file
  constraints: list[string]  # behavioral guardrail statements
  response_format: markdown | json | structured
  tone: professional | casual | technical
  language: string           # BCP 47 language tag
  max_response_tokens: int
```

When both `system` and `system_ref` are provided, `system` takes precedence. The `system_ref` file is used as a fallback.

### 3.3 `tools`

Defines agent capabilities beyond text generation.

```yaml
tools:
  toolchain_ref:             # reference to ToolChain kind
    name: string
    version: string          # semver constraint (e.g., ">=2.0.0")

  mcp_servers:
    - name: string
      url: string
      auth:
        type: bearer | mtls | oauth2 | api_key
        secret_ref: string   # ${VAR} or secret name
      timeout_ms: int
      retry:
        max_attempts: int
        backoff: exponential | linear | constant
      allowed_tools: list[string]  # whitelist (empty = all)
      blocked_tools: list[string]  # blacklist

  functions:
    - name: string
      schema_ref: string     # path to JSON Schema
      description: string
      requires_approval: bool
      timeout_seconds: int

  code_execution:
    enabled: bool
    runtime: string          # e.g., python3.12
    sandbox: gvisor | firecracker | none
    allowed_packages: list[string]
    blocked_packages: list[string]
    resource_limits:
      cpu: string            # Kubernetes resource format
      memory: string
      timeout_seconds: int
    network_access: bool
```

### 3.4 `memory`

Defines context persistence and retrieval strategies.

```yaml
memory:
  strategy: none | conversation | rag | hybrid
  conversation:
    max_turns: int
    summarization: bool
    summarize_after: int     # summarize after N turns
  vector_store:
    provider: pgvector | milvus | qdrant | chroma | weaviate
    connection: string       # connection string, supports ${VAR}
    collection: string
    embedding_model: string
    dimensions: int
  retrieval:
    top_k: int
    rerank: bool
    rerank_model: string
    min_score: float
    max_context_tokens: int
```

### 3.5 `guardrails`

First-class governance block.

```yaml
guardrails:
  content_policy:
    ref: string              # path to Policy kind
    inline:
      blocked_topics: list[string]
      required_disclaimers: list[string]

  pii_handling:
    detection: presidio | comprehend | custom
    action: redact | mask | block
    entity_types: list[string]
    custom_patterns: list[regex]

  classification:
    level: UNCLASSIFIED | CUI | SECRET | TOP_SECRET
    handling_caveats: list[string]
    spillage_action: block_and_alert | block | log

  human_in_loop:
    - trigger: string        # CEL expression
      action: escalate | block_and_notify | require_approval
      notification: string   # notification channel URI
      timeout_minutes: int
      approvers: list[string]

  audit:
    log_all_interactions: bool
    log_tool_calls: bool
    destination:
      type: splunk | elasticsearch | s3 | cloudwatch
      endpoint: string
      index: string
    retention_days: int
    include_tokens: bool
```

### 3.6 `scaling`

Optional block for Kubernetes-deployed agents.

```yaml
scaling:
  replicas: int
  autoscaling:
    enabled: bool
    minReplicas: int
    maxReplicas: int
    targetConcurrency: int
    metrics:
      - type: cpu | memory | requests_per_second | queue_depth
        target: int
  disruption_budget:
    minAvailable: int | string
```

---

## 4. Kind: ToolChain

A reusable, versioned bundle of tools referenced by multiple agents.

```yaml
aiml: v1
kind: ToolChain
metadata:
  name: string
  version: semver
spec:
  mcp_servers: [...]    # same schema as Agent.tools.mcp_servers
  functions: [...]       # same schema as Agent.tools.functions
  code_execution: {...}  # same schema as Agent.tools.code_execution
```

---

## 5. Kind: Policy

Standalone guardrail configuration applied across agents.

```yaml
aiml: v1
kind: Policy
metadata:
  name: string
  version: semver
spec:
  inherits: string           # path to parent policy
  pii_handling: {...}
  classification: {...}
  content_filters:
    blocked_topics: list[string]
    required_disclaimers: list[string]
  audit: {...}
```

Policies compose through inheritance. Child policies override parent fields.

---

## 6. Kind: Pipeline

Multi-agent orchestration workflows.

```yaml
aiml: v1
kind: Pipeline
metadata:
  name: string
spec:
  type: router | chain | parallel | map_reduce
  input_schema:              # JSON Schema for pipeline input
    type: object
    properties: {...}

  stages:
    - name: string
      agent_ref: string      # path to Agent AIML file
      type: agent | router | checkpoint | transform
      inputs: list[string]   # fields from previous stage
      outputs: list[string]  # fields this stage produces

      # For type: router
      rules:
        - when: string       # CEL expression
          goto: string       # stage name or agent ref
        - default: string

      # For type: checkpoint
      checkpoint:
        require_approval: bool
        approvers: list[string]
        timeout_minutes: int

      # Context passing
      handoff:
        strategy: context-pass | summary | selective
        include_history: bool
        max_context_tokens: int

  error_handling:
    on_failure: retry | fallback | escalate
    max_retries: int
    fallback_agent: string
```

---

## 7. Kind: Memory

Shared knowledge base accessible by multiple agents.

```yaml
aiml: v1
kind: Memory
metadata:
  name: string
spec:
  vector_store:
    provider: string
    connection: string
    collection: string
    embedding_model: string
    dimensions: int
  ingestion:
    sources:
      - type: directory | url | s3 | git
        path: string
        schedule: string     # cron expression
        chunking:
          strategy: fixed | semantic | recursive
          chunk_size: int
          overlap: int
  access:
    read: list[string]       # agent names
    write: list[string]
```

---

## 8. Expression Language

AIML uses [CEL (Common Expression Language)](https://github.com/google/cel-spec) for conditional expressions in routing rules and guardrail triggers.

```yaml
# Examples
- when: "intent == 'analyze_data'"
- trigger: "confidence < 0.7"
- trigger: "contains_pii == true"
- trigger: "tool_call.type == 'destructive'"
- when: "input.data_source in ['procurement', 'logistics']"
```

---

## 9. Conformance Levels

| Level | Requirements |
|-------|-------------|
| **Minimal** | Parse AIML, resolve `model` + `persona`, execute single agent |
| **Standard** | Above + `tools`, `memory`, `guardrails`, variable substitution |
| **Full** | Above + `Pipeline` orchestration, CRD operator, audit integration |
| **Federal** | Above + `classification`, `pii_handling`, `human_in_loop`, retention |

---

## Appendix A: MIME Type

AIML files SHOULD be served with `application/vnd.aiml+yaml`.

## Appendix B: Relationship to Existing Standards

| Standard | Relationship |
|----------|-------------|
| Kubernetes CRDs | AIML maps 1:1 to CRDs via the AIML Operator |
| Devfiles | AIML is the agent analogue; devfiles define dev workspaces, AIML defines agent workspaces |
| OpenAPI | Function tool schemas reference OpenAPI/JSON Schema |
| CEL | Expression language for conditionals |
| OCI | Future: AIML bundles as OCI artifacts for distribution |
