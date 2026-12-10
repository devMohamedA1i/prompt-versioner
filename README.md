# ai-prompt-versioner

Git-friendly prompt registry with Jinja2 templating, variable schema checks, and output diffing.

Built in Python for local AI, LLM, and RAG engineering workflows—designed to run offline with deterministic tests and zero paid API dependencies.

## Problem

Prompts embedded in code are hard to review, version, and test. This package stores prompts in YAML, validates variables before rendering, and diffs rendered output against a previous version.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Create `prompts.yaml`:

```yaml
prompts:
  greet:
    version: "1"
    description: Greeting
    template: "Hello {{ name }}"
    variables:
      name: {type: str, required: true}
```

3. Validate and render:

```bash
ai-prompt-versioner validate --file prompts.yaml
ai-prompt-versioner render greet --file prompts.yaml --var name=Ada
```

## Architecture

`PromptRegistry.load` parses YAML into typed definitions, checks names and variable types, and compiles templates in a sandboxed Jinja2 environment. Rendering applies defaults, coerces declared types, rejects unknown variables, and fails on missing required values.

## Usage

```python
from ai_prompt_versioner import PromptRegistry

registry = PromptRegistry.load("prompts.yaml")
print(registry.render("greet", {"name": "Ada"}))
```

CLI commands: `list`, `validate`, `show NAME`, `render NAME --var key=value`, and `diff NAME --previous FILE`. All commands accept `--file PATH` (default `prompts.yaml`); `render` also accepts `--output/-o`.

## License

Apache-2.0. See [LICENSE](LICENSE).
