"""Git-friendly prompt registry with Jinja2 rendering and variable schemas."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment

_VAR_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ALLOWED_TYPES = {str, int, float, bool}


@dataclass(frozen=True, slots=True)
class VariableSpec:
    type: str = "str"
    required: bool = True
    default: object = None


@dataclass(frozen=True, slots=True)
class PromptDefinition:
    name: str
    template: str
    description: str = ""
    version: str = "1"
    variables: dict[str, VariableSpec] = field(default_factory=dict)


class PromptRegistry:
    def __init__(self, prompts=None):
        self.prompts = dict(prompts or {})
        self._env = SandboxedEnvironment(undefined=StrictUndefined, autoescape=False)

    @classmethod
    def load(cls, path):
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        raw = data.get("prompts")
        if not isinstance(raw, dict):
            raise ValueError("registry file must contain a top-level 'prompts' mapping")
        prompts = {}
        for name, spec in raw.items():
            variables = {}
            for var_name, var_spec in (spec.get("variables") or {}).items():
                if not _VAR_NAME.match(str(var_name)):
                    raise ValueError(f"invalid variable name: {var_name}")
                var_spec = var_spec or {}
                vtype = str(var_spec.get("type", "str"))
                if vtype not in {"str", "int", "float", "bool"}:
                    raise ValueError(f"invalid type for {var_name}: {vtype}")
                variables[str(var_name)] = VariableSpec(
                    type=vtype,
                    required=bool(var_spec.get("required", True)),
                    default=var_spec.get("default"),
                )
            prompts[str(name)] = PromptDefinition(
                name=str(name),
                template=str(spec.get("template", "")),
                description=str(spec.get("description", "")),
                version=str(spec.get("version", "1")),
                variables=variables,
            )
        registry = cls(prompts)
        registry.validate()
        return registry

    def save(self, path):
        data = {"prompts": {}}
        for name, prompt in sorted(self.prompts.items()):
            data["prompts"][name] = {
                "version": prompt.version,
                "description": prompt.description,
                "template": prompt.template,
                "variables": {
                    k: {"type": v.type, "required": v.required, "default": v.default}
                    for k, v in sorted(prompt.variables.items())
                },
            }
        Path(path).write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    def validate(self):
        for name, prompt in self.prompts.items():
            if not _VAR_NAME.match(name):
                raise ValueError(f"invalid prompt name: {name}")
            if not prompt.template.strip():
                raise ValueError(f"prompt {name} has an empty template")
            self._env.from_string(prompt.template)
        return True

    def get(self, name):
        try:
            return self.prompts[name]
        except KeyError:
            raise KeyError(f"unknown prompt: {name}") from None

    def names(self):
        return sorted(self.prompts)

    def render(self, name, variables=None):
        prompt = self.get(name)
        values = {}
        provided = dict(variables or {})
        for key, spec in prompt.variables.items():
            if key in provided:
                values[key] = _coerce(key, provided[key], spec.type)
            elif spec.default is not None:
                values[key] = spec.default
            elif spec.required:
                raise ValueError(f"missing required variable: {key}")
        extra = set(provided) - set(prompt.variables)
        if extra:
            raise ValueError(f"unknown variables: {', '.join(sorted(extra))}")
        return self._env.from_string(prompt.template).render(**values)

    def diff(self, name, variables, previous_text):
        rendered = self.render(name, variables)
        return "\n".join(
            difflib.unified_diff(
                previous_text.splitlines(),
                rendered.splitlines(),
                fromfile="previous",
                tofile=f"{name}@{self.get(name).version}",
                lineterm="",
            )
        )


def _coerce(name, value, type_name):
    converters = {"str": str, "int": int, "float": float, "bool": _to_bool}
    try:
        return converters[type_name](value)
    except Exception as exc:
        raise ValueError(f"variable {name} must be {type_name}") from exc


def _to_bool(value):
    if isinstance(value, bool):
        return value
    if str(value).lower() in {"true", "1", "yes"}:
        return True
    if str(value).lower() in {"false", "0", "no"}:
        return False
    raise ValueError("not a boolean")
