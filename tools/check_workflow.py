#!/usr/bin/env python3
"""Parse workflow YAML and syntax-check embedded Bash/Python without executing it."""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
import re
import shutil
import subprocess

# Expressions are dynamic; syntax-check a neutral placeholder, not their evaluation.
EXPR = re.compile(r"\$\{\{[\s\S]*?\}\}")
PY_HERE = re.compile(r"^\s*(?:[\w./-]+/)?python(?:3(?:\.\d+)?)?\b[^\n]*?<<(-)?\s*(['\"]?)([A-Za-z_][A-Za-z_0-9]*)\2\s*(?:#.*)?$")

def load(text):
    try:
        import yaml
    except ImportError as e:
        raise ValueError("Install PyYAML: python3 -m pip install -r requirements-workflow.txt") from e
    class UniqueLoader(yaml.SafeLoader):
        pass
    def unique(loader, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in result:
                raise ValueError(f"Duplicate YAML key near line {key_node.start_mark.line+1}")
            result[key] = loader.construct_object(value_node, deep=deep)
        return result
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique)
    try:
        return yaml.load(text, Loader=UniqueLoader)
    except (yaml.YAMLError, TypeError) as e:
        raise ValueError("Invalid YAML structure: " + str(getattr(e, "problem_mark", "") or type(e).__name__)) from e

def embedded_python(body):
    lines = body.splitlines()
    i = 0
    while i < len(lines):
        m = PY_HERE.match(lines[i])
        if not m:
            i += 1
            continue
        start = i + 1
        delim = m.group(3)
        strip_tabs = bool(m.group(1))
        i = start
        while i < len(lines) and (lines[i].lstrip("\t") if strip_tabs else lines[i]) != delim:
            i += 1
        if i == len(lines):
            yield start, None
            return
        yield start, "\n".join(x.lstrip("\t") if strip_tabs else x for x in lines[start:i])
        i += 1

def audit(path: Path, assume_posix=False):
    doc = load(path.read_text(encoding="utf-8-sig"))
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        raise ValueError("Workflow must contain jobs mapping")
    result = {"bash_checked": 0, "python_checked": 0, "dynamic_expressions": 0,
              "skipped": [], "errors": []}
    bash = shutil.which("bash")
    def failure(job, step, kind, detail):
        result["errors"].append(dict(job=job, step=step, rule=kind, detail=detail))
    def check_python(job, step, code, offset=0):
        result["python_checked"] += 1
        try:
            ast.parse(code)
        except SyntaxError as e:
            failure(job, step, "python-syntax", f"run line {offset+(e.lineno or 1)}: {e.msg}")
    root_shell = (doc.get("defaults") or {}).get("run", {}).get("shell")
    for job, config in jobs.items():
        if not isinstance(config, dict):
            raise ValueError("Invalid job mapping")
        job_shell = (config.get("defaults") or {}).get("run", {}).get("shell", root_shell)
        for idx, step in enumerate(config.get("steps", []), 1):
            if not isinstance(step, dict) or "run" not in step:
                continue
            label = str(step.get("name", idx))
            body = step["run"]
            if not isinstance(body, str):
                failure(job, label, "invalid-run", "run must be a string")
                continue
            result["dynamic_expressions"] += len(EXPR.findall(body))
            body = EXPR.sub("FORGE_EXPRESSION", body)
            runner = config.get("runs-on", "")
            shell = step.get("shell", job_shell)
            if shell is None:
                labels = [runner] if isinstance(runner, str) else runner if isinstance(runner, list) else []
                if assume_posix or any(str(x).startswith(("ubuntu-", "macos-")) for x in labels):
                    shell = "bash"
                else:
                    result["skipped"].append(dict(job=job, step=label, reason="Unknown or non-POSIX default shell; specify shell explicitly"))
                    continue
            command = str(shell).split()[0] if str(shell).split() else ""
            if command in ("python", "python3"):
                check_python(job, label, body)
            elif command in ("bash", "sh"):
                if command == "bash" and bash:
                    result["bash_checked"] += 1
                    # -n parses syntax only; no workflow commands or startup files are run.
                    p = subprocess.run([bash, "--noprofile", "--norc", "-n"], input=body,
                                       text=True, capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=10)
                    if p.returncode or "here-document" in p.stderr:
                        line = re.search(r"line (\d+)", p.stderr)
                        failure(job, label, "bash-syntax", f"Bash parser failed at run line {line.group(1) if line else '?'}")
                elif command == "sh" and shutil.which("sh"):
                    result["bash_checked"] += 1
                    p = subprocess.run([shutil.which("sh"), "-n"], input=body, text=True,
                                       capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=10)
                    if p.returncode:
                        failure(job, label, "sh-syntax", "POSIX shell parser failed")
                else:
                    result["skipped"].append(dict(job=job, step=label, reason="Shell executable unavailable"))
                for offset, python in embedded_python(body):
                    if python is None:
                        failure(job, label, "unterminated-heredoc", f"run line {offset}: missing delimiter")
                    else:
                        check_python(job, label, python, offset)
            else:
                result["skipped"].append(dict(job=job, step=label, reason="Unsupported or custom shell"))
    result["note"] = "No commands executed. Dynamic expressions, runner services, downloads and actual Unity/C# compilation are not validated."
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workflow", type=Path)
    p.add_argument("--strict", action="store_true", help="Exit nonzero on syntax errors")
    p.add_argument("--assume-posix", action="store_true", help="Treat unspecified shells as Bash, e.g. a dynamic Mac runner input")
    a = p.parse_args()
    try:
        result = audit(a.workflow, a.assume_posix)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        p.exit(2, f"error: {e}\n")
    print(json.dumps(result, indent=2))
    return int(a.strict and bool(result["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
