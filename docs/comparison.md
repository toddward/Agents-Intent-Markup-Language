# AIML vs Existing Approaches

## Landscape Overview

The AI agent ecosystem currently lacks a declarative, provider-agnostic specification standard. Existing approaches fall into three categories: framework-native (code-driven), API-native (vendor-locked), and configuration-native (limited scope).

## Detailed Comparison

### vs LangChain / LangGraph

**What it is:** Python framework for building LLM applications with chains, agents, and tools.

**Overlap:** Both define agents with models, tools, and memory. Both support multi-agent orchestration.

**Differences:**

| Aspect | LangChain | AIML |
|--------|-----------|------|
| Format | Python code | Declarative YAML |
| Portability | Framework-locked | Provider-agnostic |
| Auditability | Requires custom logging | First-class audit + policy |
| K8s integration | None native | CRD-native, GitOps-ready |
| Learning curve | Python + framework API | YAML (universally known) |
| Runtime | IS the runtime | Defines config FOR runtimes |

**Complementary, not competitive:** AIML could serve as the configuration layer that LangChain reads at startup. The AIML file defines *what* the agent is; LangChain handles *how* it executes.

### vs OpenAI Assistants API

**What it is:** OpenAI's hosted agent service with threads, tools, and file handling.

**Overlap:** Both define agents with tools, instructions, and memory.

**Differences:**

| Aspect | OpenAI Assistants | AIML |
|--------|-------------------|------|
| Provider | OpenAI only | Any provider |
| Format | JSON API calls | Declarative YAML files |
| Deployment | OpenAI-hosted | Self-hosted or cloud |
| Governance | Limited | Classification, PII, audit |
| Multi-agent | Threads + handoffs | Declarative Pipeline kind |
| Federal viability | No FedRAMP/DFARS support | Built for federal environments |
| Versioning | API versioning only | Git-native, semver per resource |

**Key gap AIML fills:** OpenAI Assistants cannot run on-premise, cannot enforce DFARS compliance for Covered Defense Information, and have no standardized audit trail. For federal contract work, they're a non-starter.

### vs CrewAI

**What it is:** Python framework focused on multi-agent collaboration with roles, goals, and tasks.

**Overlap:** Both define agents with roles and multi-agent orchestration.

**Differences:**

| Aspect | CrewAI | AIML |
|--------|--------|------|
| Focus | Multi-agent collaboration | Full agent lifecycle |
| Format | Python classes | Declarative YAML |
| Governance | None built-in | First-class |
| Deployment | Manual | CRD operator |
| Tool management | Per-agent code | Shared ToolChain resources |

### vs Kubernetes + Helm Charts

**What it is:** Using standard K8s manifests and Helm to deploy model-serving infrastructure.

**Overlap:** Both target Kubernetes deployment.

**Differences:**

| Aspect | K8s + Helm | AIML |
|--------|------------|------|
| Abstraction level | Infrastructure | Agent semantics |
| Domain knowledge | K8s-native concepts | AI-native concepts |
| Guardrails | Manual implementation | Declarative, policy-based |
| Tool management | Not addressed | MCP servers, functions, ToolChains |
| Operator behavior | Generic | AI-specific reconciliation |

**Key insight:** AIML CRDs are a higher-level abstraction on top of Kubernetes. An AIAgent CRD creates Deployments, Services, ConfigMaps, Secrets, HPAs, and NetworkPolicies — but the user thinks in terms of agents, tools, and policies.

### vs Devfiles

**What it is:** Declarative YAML format for defining developer workspaces in tools like OpenShift DevSpaces.

**Overlap:** Both are declarative YAML. Both target Kubernetes environments. Both define "workspaces."

**Differences:**

| Aspect | Devfile | AIML |
|--------|--------|------|
| Target | Developer environments | AI agents |
| Components | Containers, IDEs, plugins | Models, tools, memory |
| Governance | Not addressed | First-class |
| Orchestration | Single workspace | Multi-agent pipelines |

**Integration opportunity:** A devfile for AI-assisted development could reference an AIML file to configure the coding agent's model, tools, and guardrails within the developer's workspace.

## Summary Matrix

| Capability | LangChain | OpenAI Assistants | CrewAI | K8s+Helm | Devfiles | **AIML** |
|------------|-----------|-------------------|--------|----------|----------|----------|
| Declarative | No | Partial | No | Yes | Yes | **Yes** |
| Provider-agnostic | Partial | No | Partial | N/A | N/A | **Yes** |
| K8s-native | No | No | No | Yes | Yes | **Yes** |
| Guardrails | Manual | Limited | No | No | No | **First-class** |
| PII handling | Manual | No | No | No | No | **Built-in** |
| Classification | No | No | No | No | No | **Built-in** |
| Audit trail | Manual | Limited | No | Manual | No | **First-class** |
| Multi-agent | Via LangGraph | Threads | Yes | No | No | **Pipeline kind** |
| GitOps ready | No | No | No | Yes | Yes | **Yes** |
| Federal viable | Manual work | No | No | Partial | N/A | **Yes** |
