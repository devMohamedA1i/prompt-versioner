"""CLI for ai-prompt-versioner."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import PromptRegistry


def _parse_vars(pairs):
    out = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise ValueError(f"variable must use key=value: {pair}")
        key, value = pair.split("=", 1)
        out[key] = value
    return out


def build_parser():
    p = argparse.ArgumentParser(
        prog="ai-prompt-versioner",
        description="Validate, render, and diff versioned Jinja2 prompts.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("list", "validate", "show"):
        s = sub.add_parser(name)
        s.add_argument("--file", type=Path, default=Path("prompts.yaml"))
        if name == "show":
            s.add_argument("name")
    r = sub.add_parser("render")
    r.add_argument("name")
    r.add_argument("--file", type=Path, default=Path("prompts.yaml"))
    r.add_argument("--var", action="append", default=[], help="variable assignment key=value")
    r.add_argument("--output", "-o", type=Path)
    d = sub.add_parser("diff")
    d.add_argument("name")
    d.add_argument("--file", type=Path, default=Path("prompts.yaml"))
    d.add_argument("--var", action="append", default=[])
    d.add_argument("--previous", type=Path, required=True)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        registry = PromptRegistry.load(args.file)
        if args.command == "list":
            for name in registry.names():
                prompt = registry.get(name)
                print(f"{name}@{prompt.version}  {prompt.description}")
        elif args.command == "validate":
            registry.validate()
            print(f"valid: {len(registry.prompts)} prompts")
        elif args.command == "show":
            prompt = registry.get(args.name)
            print(prompt.template)
        elif args.command == "render":
            rendered = registry.render(args.name, _parse_vars(args.var))
            if args.output:
                args.output.write_text(rendered, encoding="utf-8")
            else:
                sys.stdout.write(rendered)
                if not rendered.endswith("\n"):
                    sys.stdout.write("\n")
        elif args.command == "diff":
            previous = args.previous.read_text(encoding="utf-8")
            print(registry.diff(args.name, _parse_vars(args.var), previous))
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
