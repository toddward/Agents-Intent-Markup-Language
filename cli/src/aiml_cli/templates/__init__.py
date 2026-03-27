"""Embedded templates for `aiml init`."""

from __future__ import annotations

_TEMPLATES: dict[str, dict[str, str]] = {
    "Agent": {
        "minimal": """\
aiml: v1
kind: Agent
metadata:
  name: {name}
  version: 0.1.0

model:
  provider: ollama
  endpoint: http://localhost:11434
  name: llama3.1:8b
  parameters:
    temperature: 0.7
    max_tokens: 2048

persona:
  system: |
    You are a helpful assistant named {name}.
    Respond clearly and concisely.
""",
        "standard": """\
aiml: v1
kind: Agent
metadata:
  name: {name}
  namespace: ${{NAMESPACE:-default}}
  version: 0.1.0
  labels:
    team: ${{TEAM:-engineering}}

model:
  provider: ${{MODEL_PROVIDER:-ollama}}
  endpoint: ${{MODEL_ENDPOINT:-http://localhost:11434}}
  name: ${{MODEL_NAME:-llama3.1:8b}}
  parameters:
    temperature: 0.7
    max_tokens: 4096
    top_p: 0.9
  fallback:
    provider: openai
    name: gpt-4o
    endpoint: https://api.openai.com/v1

persona:
  system: |
    You are {name}, a knowledgeable AI assistant.
    Always be accurate, helpful, and concise.
  constraints:
    - Do not fabricate information
    - Cite sources when possible
    - Decline requests outside your expertise
  response_format: markdown
  tone: professional

tools:
  toolchains: []
  mcp_servers: []

memory:
  strategy: conversation
  conversation:
    max_turns: 20

guardrails:
  pii:
    enabled: true
    engine: presidio
    action: mask
    entities:
      - PERSON
      - EMAIL_ADDRESS
      - PHONE_NUMBER
  audit:
    enabled: true
    destination: stdout
""",
        "federal": """\
aiml: v1
kind: Agent
metadata:
  name: {name}
  namespace: ${{NAMESPACE:-default}}
  version: 0.1.0
  labels:
    team: ${{TEAM:-engineering}}
    compliance: fedramp-moderate

model:
  provider: ${{MODEL_PROVIDER:-vllm}}
  endpoint: ${{MODEL_ENDPOINT}}
  name: ${{MODEL_NAME}}
  parameters:
    temperature: 0.3
    max_tokens: 4096
    top_p: 0.9
  rate_limits:
    requests_per_minute: 30
    tokens_per_minute: 50000
  fallback:
    provider: ${{FALLBACK_PROVIDER:-anthropic}}
    name: ${{FALLBACK_MODEL:-claude-sonnet-4-20250514}}
    endpoint: ${{FALLBACK_ENDPOINT}}

persona:
  system: |
    You are {name}, operating under federal compliance requirements.
    All responses must comply with applicable classification and handling rules.
  constraints:
    - Do not process or store data above your classification level
    - Follow all applicable DFARS and NIST 800-171 requirements
    - Report any suspected data spillage immediately
  response_format: markdown
  tone: professional

tools:
  toolchains: []
  mcp_servers: []

memory:
  strategy: rag
  vector_store:
    provider: pgvector
    connection: ${{VECTOR_DB_CONNECTION}}
    collection: "{name}-knowledge"
  retrieval:
    top_k: 5
    similarity_threshold: 0.75

guardrails:
  pii:
    enabled: true
    engine: presidio
    action: redact
    entities:
      - PERSON
      - EMAIL_ADDRESS
      - PHONE_NUMBER
      - US_SSN
      - CREDIT_CARD
      - US_PASSPORT
      - IP_ADDRESS
      - IBAN_CODE
      - US_DRIVER_LICENSE
  classification:
    level: CUI
    caveats:
      - DFARS
    spillage_action: block_and_alert
  content_filters:
    - weapons_manufacturing
    - classified_methods
    - export_controlled
  human_in_loop:
    - trigger: confidence_below
      threshold: 0.6
      approvers:
        - role: analyst
    - trigger: pii_detected
      approvers:
        - role: privacy-officer
  audit:
    enabled: true
    destination: ${{AUDIT_DESTINATION:-splunk}}
    connection: ${{AUDIT_CONNECTION}}
    retention: 7y
    compliance_reports:
      frequency: monthly
""",
        "local-dev": """\
aiml: v1
kind: Agent
metadata:
  name: {name}
  version: 0.1.0-dev
  labels:
    environment: development

model:
  provider: ollama
  endpoint: http://localhost:11434
  name: llama3.1:8b
  parameters:
    temperature: 0.9
    max_tokens: 2048

persona:
  system: |
    You are {name}, a development assistant.
    You are running in local development mode.
  response_format: markdown

memory:
  strategy: conversation
  conversation:
    max_turns: 10
""",
    },
    "ToolChain": {
        "minimal": """\
aiml: v1
kind: ToolChain
metadata:
  name: {name}
  version: 0.1.0

spec:
  version: "1.0.0"
  mcp_servers: []
  functions: []
""",
    },
    "Policy": {
        "minimal": """\
aiml: v1
kind: Policy
metadata:
  name: {name}
  version: 0.1.0

pii:
  enabled: true
  engine: presidio
  action: mask
  entities:
    - PERSON
    - EMAIL_ADDRESS
    - PHONE_NUMBER

classification:
  level: UNCLASSIFIED

audit:
  enabled: true
  destination: stdout
  retention: 1y
""",
    },
    "Pipeline": {
        "minimal": """\
aiml: v1
kind: Pipeline
metadata:
  name: {name}
  version: 0.1.0

type: chain

stages:
  - name: stage-1
    agent: agent-name-here
    inputs:
      query: "${{input.query}}"
    outputs:
      result: "${{response.content}}"

error_handling:
  on_failure: stop
  max_retries: 1

timeout:
  pipeline: 10m
  per_stage: 5m
""",
    },
    "Memory": {
        "minimal": """\
aiml: v1
kind: Memory
metadata:
  name: {name}
  version: 0.1.0

spec:
  vector_store:
    provider: pgvector
    connection: ${{VECTOR_DB_CONNECTION:-postgresql://localhost:5432/vectors}}
    collection: "{name}"
  access_control:
    read:
      - role: analyst
    write:
      - role: admin
""",
    },
}


def get_template(kind: str, template_name: str, name: str) -> str | None:
    """Get a rendered template for a given kind and template name."""
    kind_templates = _TEMPLATES.get(kind, {})
    template = kind_templates.get(template_name)
    if template is None:
        return None
    return template.format(name=name)
