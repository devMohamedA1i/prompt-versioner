"""Versioned prompt registry with Jinja2 templates."""

from .core import PromptDefinition, PromptRegistry, VariableSpec

__version__ = "0.1.0"
__all__ = ["PromptDefinition", "PromptRegistry", "VariableSpec"]
