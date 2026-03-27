# AIML Design Principles

## Core Philosophy

AIML exists because the gap between "I have an AI agent that works on my laptop" and "I have an AI agent deployed in a governed, auditable, scalable enterprise environment" is enormous — and entirely unnecessary.

The same gap existed for applications before containers and Kubernetes. Dockerfiles and Kubernetes manifests didn't make applications simpler; they made the deployment, scaling, and governance of applications *declarative and repeatable*. AIML does the same for AI agents.

## Principles

### 1. Declarative Over Imperative

**What this means:** An AIML file describes *what* an agent is, not *how* to build it. The runtime is responsible for reconciliation.

**Why it matters:** Declarative specifications can be diffed, reviewed, version-controlled, and audited. Imperative code requires execution to understand. When a compliance officer asks "what can this agent do?", you hand them the AIML file — not a Python codebase.

**In practice:** There is no procedural logic in AIML. Routing uses CEL expressions. Tool definitions are schemas. The operator handles wiring.

### 2. Portable Across Providers

**What this means:** The same AIML file runs against vLLM on-premise, Anthropic's API, OpenAI, Ollama on a laptop, or any OpenAI-compatible endpoint. Provider-specific configuration is isolated to the `model` block.

**Why it matters:** Vendor lock-in is the enemy of enterprise adoption. Federal environments may require on-premise models today but want cloud fallback tomorrow. Development uses local Ollama; production uses vLLM on OpenShift.

**In practice:** The `model.provider` and `model.endpoint` fields are the only provider-specific config. The `fallback` chain enables graceful degradation across providers.

### 3. Auditable by Default

**What this means:** Guardrails, content policies, PII handling, classification enforcement, and audit logging are first-class citizens in the spec — not optional add-ons.

**Why it matters:** Federal and regulated environments require agents to be auditable. DFARS requires protection of Covered Defense Information. FedRAMP requires evidence of security controls. If audit is an afterthought, it never gets done right.

**In practice:** The `guardrails` block is as prominent as the `model` block. Policies are versioned, inheritable resources. Audit destinations and retention periods are explicit.

### 4. Composable Like Kubernetes Manifests

**What this means:** AIML resources reference each other. Agents reference ToolChains and Policies. Pipelines reference Agents. Everything is modular and versioned.

**Why it matters:** In an enterprise, the security team manages policies, the platform team manages toolchains, and the delivery team builds agents. Composability enables separation of concerns and independent lifecycle management.

**In practice:** `toolchain_ref`, `policyRef`, `agent_ref`, and `inherits` create a directed graph of dependencies. The operator resolves and validates these at deploy time.

### 5. GitOps-Native

**What this means:** AIML files are text files that live in Git repositories. Changes are proposed via pull requests, reviewed by humans, tested in CI, and deployed via CD pipelines.

**Why it matters:** Agent configuration changes are as consequential as code changes. They should go through the same governance process. GitOps provides an audit trail, rollback capability, and approval workflows for free.

**In practice:** `aiml diff --deployed` detects drift. The operator's `observedGeneration` tracks which version is running. Standard Argo CD or Flux workflows apply.

## Non-Goals

AIML deliberately does **not** attempt to:

- **Replace Python agent frameworks.** LangChain, LangGraph, and CrewAI handle runtime execution logic. AIML handles *definition and deployment*. They're complementary.
- **Define model training or fine-tuning.** AIML consumes models; it does not produce them.
- **Standardize prompt engineering.** System prompts are freeform strings. AIML provides structure around them but does not constrain their content.
- **Be a complete application framework.** AIML defines agents. Applications that use agents have their own concerns (UI, auth, state management) that are out of scope.

## Relationship to Devfiles

Devfiles define *developer workspaces* — the IDE, tools, runtimes, and services a developer needs. AIML defines *agent workspaces* — the model, tools, memory, and guardrails an agent needs.

The analogy is direct:

| Devfile | AIML |
|---------|------|
| Container image | Model provider + model |
| IDE extensions | MCP servers + tools |
| Environment variables | Variable substitution |
| Resource limits | Scaling + rate limits |
| Kubernetes components | CRDs + operator |

A natural integration point: devfiles for AI-assisted development could reference AIML files to configure the coding agent in the workspace.
