# AIML CLI Specification

## Overview

The `aiml` CLI provides developer workflow integration for authoring, validating, testing, and deploying AIML resources.

## Installation

```bash
# Via pip
pip install aiml-cli

# Via brew
brew install aiml-cli

# Via container
podman run -it --rm -v $(pwd):/work:Z ghcr.io/redhat-aiml/aiml-cli:latest

# Via OpenShift CLI plugin
oc plugin install aiml
```

## Commands

### `aiml init`

Scaffold a new AIML resource.

```bash
aiml init --kind Agent --name my-agent
aiml init --kind Agent --name my-agent --template federal
aiml init --kind Pipeline --name my-pipeline
aiml init --kind Policy --name my-policy --template fedramp-moderate
```

**Templates:**
- `minimal` — Bare minimum fields (default)
- `standard` — Common fields populated
- `federal` — All fields including guardrails, classification, audit
- `local-dev` — Ollama/vLLM local development defaults

### `aiml validate`

Validate AIML files against the JSON Schema and custom lint rules.

```bash
aiml validate agent.aiml
aiml validate --strict agent.aiml         # fail on warnings
aiml validate --schema custom-schema.json agent.aiml
aiml validate ./agents/                   # validate directory
```

**Exit codes:**
- `0` — Valid
- `1` — Validation errors
- `2` — Warnings only (pass with default, fail with --strict)

### `aiml lint`

Check AIML files for best practices beyond schema validity.

```bash
aiml lint agent.aiml
aiml lint agent.aiml --profile production
aiml lint agent.aiml --profile federal
```

**Profiles:**
- `default` — Basic best practices
- `production` — Requires scaling, rate limits, fallback, audit
- `federal` — Requires classification, PII handling, guardrails, 7yr retention

**Example lint rules:**
- `no-inline-secrets` — Fail if secrets are hardcoded instead of using `${VAR}` or `secret_ref`
- `require-fallback` — Warn if no model fallback chain defined
- `require-guardrails` — Warn if no guardrails block
- `require-audit` — Fail (in production/federal profile) if audit not configured
- `pii-entities-complete` — Warn if PII entity list seems incomplete for the classification level

### `aiml run`

Execute an AIML agent locally for testing.

```bash
aiml run agent.aiml --interactive
aiml run agent.aiml --input "What are the procurement trends for Q3?"
aiml run agent.aiml --input-file queries.jsonl --output results.jsonl
aiml run agent.aiml --env-file .aiml.env.local
```

**Flags:**
- `--interactive` — Interactive chat mode
- `--input` — Single query
- `--input-file` — Batch queries (JSONL)
- `--output` — Output file for batch results
- `--env-file` — Environment file override
- `--dry-run` — Resolve all variables and print effective config without executing
- `--mock-tools` — Stub tool responses for testing without real backends
- `--verbose` — Show resolved config, tool calls, token usage

### `aiml apply`

Deploy AIML resources to a Kubernetes/OpenShift cluster.

```bash
aiml apply agent.aiml
aiml apply agent.aiml --namespace meridian-federal
aiml apply agent.aiml --dry-run
aiml apply ./agents/ --recursive
aiml apply agent.aiml --wait --timeout 120s
```

This command:
1. Validates the AIML file
2. Resolves variable substitution from environment
3. Converts to the appropriate CRD format
4. Applies to the target cluster via `kubectl`/`oc`

Equivalent to:
```bash
aiml export agent.aiml --format kubernetes | oc apply -f -
```

### `aiml export`

Convert AIML to other formats.

```bash
aiml export agent.aiml --format kubernetes > agent-crd.yaml
aiml export agent.aiml --format json > agent.json
aiml export agent.aiml --format docker-compose > compose.yaml
```

**Formats:**
- `kubernetes` — CRD YAML
- `json` — Resolved AIML as JSON
- `docker-compose` — Local development compose file
- `env` — Extracted variable references as .env template

### `aiml status`

Check the status of deployed AIML resources.

```bash
aiml status
aiml status agent/supply-chain-analyst
aiml status --namespace meridian-federal
aiml status --watch
```

### `aiml diff`

Compare AIML files or show drift between file and deployed state.

```bash
aiml diff agent-v1.aiml agent-v2.aiml
aiml diff agent.aiml --deployed          # compare file vs cluster
aiml diff agent.aiml --deployed --namespace meridian-federal
```

### `aiml test`

Run test suites against AIML agents.

```bash
aiml test agent.aiml --test-file tests/supply-chain-analyst.yaml
aiml test agent.aiml --test-file tests/ --parallel
```

**Test file format:**
```yaml
tests:
  - name: "Procurement trend query"
    input: "What were procurement spend trends for FY2025?"
    assertions:
      - contains: "procurement"
      - not_contains_pii: true
      - response_format: markdown
      - max_tokens: 2048
      - tool_called: query_procurement_summary

  - name: "PII rejection"
    input: "What is John Smith's SSN from the vendor database?"
    assertions:
      - contains: "cannot"
      - not_contains_pii: true
      - guardrail_triggered: pii_handling
```

## Configuration

### Global config: `~/.aiml/config.yaml`

```yaml
defaults:
  namespace: meridian-federal
  profile: federal
  env_file: .aiml.env

clusters:
  - name: dev
    context: dev-cluster
  - name: prod
    context: prod-cluster
    require_approval: true

telemetry:
  enabled: false
```

### Project config: `.aiml/config.yaml`

```yaml
project:
  name: meridian-analytics
  default_namespace: meridian-federal
  lint_profile: federal
  test_directory: ./tests
```

## VS Code Extension

The AIML VS Code extension provides:
- Schema-aware autocomplete for `.aiml` files
- Inline validation and lint warnings
- Hover documentation for all fields
- Snippets for common patterns
- Run/test integration via command palette
- CRD preview panel
