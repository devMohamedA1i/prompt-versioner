import pytest

from ai_prompt_versioner import PromptRegistry
from ai_prompt_versioner.cli import main

YAML = """
prompts:
  greet:
    version: "2"
    description: Greeting
    template: "Hello {{ name }}, count={{ count }}"
    variables:
      name: {type: str, required: true}
      count: {type: int, required: false, default: 3}
"""


def write_registry(tmp_path):
    path = tmp_path / "prompts.yaml"
    path.write_text(YAML)
    return path


def test_load_and_render(tmp_path):
    reg = PromptRegistry.load(write_registry(tmp_path))
    assert reg.names() == ["greet"]
    assert reg.render("greet", {"name": "Ada"}) == "Hello Ada, count=3"


def test_render_coercion_and_missing(tmp_path):
    reg = PromptRegistry.load(write_registry(tmp_path))
    assert "count=7" in reg.render("greet", {"name": "Ada", "count": "7"})
    with pytest.raises(ValueError):
        reg.render("greet", {})


def test_render_unknown_variable(tmp_path):
    reg = PromptRegistry.load(write_registry(tmp_path))
    with pytest.raises(ValueError):
        reg.render("greet", {"name": "Ada", "extra": "x"})


def test_bad_type_rejected(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("prompts:\n  x:\n    template: hi\n    variables:\n      a: {type: date}\n")
    with pytest.raises(ValueError):
        PromptRegistry.load(path)


def test_diff(tmp_path):
    reg = PromptRegistry.load(write_registry(tmp_path))
    diff = reg.diff("greet", {"name": "Ada"}, "Hello Bob, count=3")
    assert "-Hello Bob" in diff
    assert "+Hello Ada" in diff


def test_cli_list_validate_render(tmp_path, capsys):
    path = write_registry(tmp_path)
    assert main(["list", "--file", str(path)]) == 0
    assert "greet@2" in capsys.readouterr().out
    assert main(["validate", "--file", str(path)]) == 0
    assert main(["render", "greet", "--file", str(path), "--var", "name=Ada"]) == 0
    assert "Hello Ada" in capsys.readouterr().out


def test_save_roundtrip(tmp_path):
    reg = PromptRegistry.load(write_registry(tmp_path))
    out = tmp_path / "out.yaml"
    reg.save(out)
    assert PromptRegistry.load(out).render("greet", {"name": "Lin"}) == "Hello Lin, count=3"
