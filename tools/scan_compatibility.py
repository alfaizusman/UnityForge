#!/usr/bin/env python3
"""Heuristic C# compatibility scan for an existing Unity project; never modifies it."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

TOKEN = re.compile(r"\s*(\|\||&&|==|!=|!|\(|\)|[A-Za-z_]\w*)")
DIRECTIVE = re.compile(r"^\s*#\s*(if|elif|else|endif|define|undef)\b(.*)$")
MASK = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
TYPE = re.compile(r"\b(?:class|struct)\s+([A-Za-z_]\w*)")
FIELD = re.compile(r"^\s*(?P<attrs>(?:\[[^\]]+\]\s*)*)(?P<mods>(?:(?:public|private|protected|internal|static|readonly|const|volatile|new)\s+)*)(?P<type>[\w.<>\[\],?]+(?:\s*<[^;]+>)?)\s+(?P<name>[A-Za-z_]\w*)\s*(?P<end>=|;)")

RULES = (
    ("android-api", r"\bAndroid(?:JavaObject|JavaClass|JNI|JNIHelper)\b", "Android Java/JNI has no native iOS equivalent; use a guarded platform adapter."),
    ("windows-api", r"\bUnityEngine\.Windows\b|\bWindows\.UI\b", "Review Windows-only APIs and provide an iOS implementation."),
    ("desktop-resolution", r"\bScreen\.(?:resolutions|SetResolution)\b", "Desktop resolution lists may be empty or unsuitable on iOS; validate a mobile fallback."),
    ("legacy-input", r"\bInput\.(?:GetKey\w*|GetButton\w*|GetAxis\w*)\s*\(", "Audit touch and physical controller mappings on a real device."),
    ("desktop-integration", r"\b(?:Steamworks|DiscordRpc|DiscordRichPresence)\b", "Verify that a supported iOS plugin exists; keep optional integrations isolated."),
)


def evaluate(expression: str, defines: set[str]) -> bool:
    """Evaluate common C# preprocessor expressions; reject unsupported syntax."""
    tokens = []
    pos = 0
    expression = expression.strip()
    while pos < len(expression):
        match = TOKEN.match(expression, pos)
        if not match:
            raise ValueError("unsupported preprocessor expression")
        tokens.append(match.group(1))
        pos = match.end()
    index = 0

    def take(token):
        nonlocal index
        if index < len(tokens) and tokens[index] == token:
            index += 1
            return True
        return False

    def atom():
        nonlocal index
        if take("!"):
            return not atom()
        if take("("):
            value = either()
            if not take(")"):
                raise ValueError("missing closing parenthesis")
            return value
        if index >= len(tokens) or not re.fullmatch(r"[A-Za-z_]\w*", tokens[index]):
            raise ValueError("expected preprocessor symbol")
        symbol = tokens[index]
        index += 1
        return symbol == "true" or (symbol != "false" and symbol in defines)

    def equality():
        val = atom()
        while index < len(tokens) and tokens[index] in ("==", "!="):
            op = tokens[index]
            take(op)
            right = atom()
            val = (val == right) if op == "==" else (val != right)
        return val

    def both():
        val = equality()
        while take("&&"):
            right = equality()
            val = val and right
        return val

    def either():
        val = both()
        while take("||"):
            right = both()
            val = val or right
        return val

    result = either()
    if index != len(tokens):
        raise ValueError("trailing preprocessor syntax")
    return result


def mask(text: str) -> str:
    return MASK.sub(lambda m: "".join("\n" if c == "\n" else " " for c in m.group()), text)


def preprocess(text: str, initial: set[str]) -> list[str]:
    """Return masked active source lines; preserve original line numbers."""
    defines = set(initial)
    active = True
    stack: list[tuple[bool, bool, bool]] = []
    output = []
    for line in mask(text).splitlines():
        directive = DIRECTIVE.match(line)
        if not directive:
            output.append(line if active else "")
            continue
        op, arg = directive.group(1), directive.group(2).strip()
        output.append("")
        if op == "if":
            test = evaluate(arg, defines)
            stack.append((active, test, False))
            active = active and test
        elif op in ("elif", "else"):
            if not stack or stack[-1][2]:
                raise ValueError("unexpected #" + op)
            parent, taken, _ = stack[-1]
            test = evaluate(arg, defines) if op == "elif" else True
            active = parent and not taken and test
            stack[-1] = (parent, taken or test, op == "else")
        elif op == "endif":
            if not stack:
                raise ValueError("unexpected #endif")
            active, _, _ = stack.pop()
        elif active and re.fullmatch(r"[A-Za-z_]\w*", arg):
            if op == "define":
                defines.add(arg)
            else:
                defines.discard(arg)
    if stack:
        raise ValueError("unterminated #if")
    return output


def fields(lines: list[str]) -> dict[tuple[str, str, str], int]:
    """Simple class-level field inventory, not a complete C# parser."""
    result = {}
    depth = 0
    scopes: list[tuple[str, int]] = []
    pending = None
    attrs = ""
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        declared = TYPE.search(line)
        if declared:
            pending = declared.group(1)
        if scopes and depth == scopes[-1][1] and not declared:
            m = FIELD.match(line)
            if m:
                modifiers = set(m.group("mods").split())
                combined = attrs + m.group("attrs")
                if (("public" in modifiers or re.search(r"\bSerialize(?:Field|Reference)\b", combined))
                    and not re.search(r"\bNonSerialized\b", combined)
                    and not modifiers.intersection({"static", "readonly", "const"})):
                    key = (".".join(s[0] for s in scopes), re.sub(r"\s+", "", m.group("type")), m.group("name"))
                    result[key] = number
                attrs = ""
            elif line.strip().startswith("[") and line.strip().endswith("]"):
                attrs += line.strip()
            else:
                attrs = ""
        for token in re.findall(r"[{}]", line):
            if token == "{":
                depth += 1
                if pending:
                    scopes.append((pending, depth))
                    pending = None
            else:
                if scopes and depth == scopes[-1][1]:
                    scopes.pop()
                depth -= 1
    return result


def scan(root: Path, defines: set[str] | None = None) -> dict:
    root = Path(root)
    assets = root / "Assets"
    if not assets.is_dir() or not (root / "ProjectSettings" / "ProjectVersion.txt").is_file():
        raise ValueError("Expected a Unity project with Assets/ and ProjectSettings/ProjectVersion.txt")
    custom = set(defines or ())
    editor = custom | {"UNITY_IOS", "UNITY_EDITOR", "UNITY_EDITOR_OSX"}
    player = (custom | {"UNITY_IOS", "ENABLE_IL2CPP"}) - {"UNITY_EDITOR", "UNITY_EDITOR_OSX"}
    findings = []
    skipped = 0
    scanned = 0
    for path in sorted(assets.rglob("*.cs")):
        if path.is_symlink() or not path.is_file() or "Editor" in path.relative_to(assets).parts[:-1]:
            continue
        rel = path.relative_to(root).as_posix()
        if path.stat().st_size > 4 * 1024 * 1024:
            skipped += 1
            continue
        source = path.read_text(encoding="utf-8-sig", errors="replace")
        try:
            ed = preprocess(source, editor)
            ios = preprocess(source, player)
        except ValueError as error:
            findings.append({"severity": "warning", "rule": "preprocessor-unsupported", "file": rel, "line": 1, "detail": str(error)})
            skipped += 1
            continue
        scanned += 1
        ef, pf = fields(ed), fields(ios)
        shared_classes = {k[0] for k in ef} & {k[0] for k in pf}
        # Also compare a class with a field in just one target when the class itself exists in both.
        ed_classes = set(re.findall(r"\b(?:class|struct)\s+(\w+)", "\n".join(ed)))
        ios_classes = set(re.findall(r"\b(?:class|struct)\s+(\w+)", "\n".join(ios)))
        for key in sorted(ef.keys() ^ pf.keys()):
            owner, kind, name = key
            if owner not in shared_classes and owner.split(".")[-1] not in ed_classes & ios_classes:
                continue
            side = "iOS player" if key in pf else "Editor"
            findings.append({"severity": "error", "rule": "serialization-layout", "file": rel,
                "line": (pf if key in pf else ef)[key], "detail": f"{owner}.{name} ({kind}) only in {side}; review serialized layout in both targets."})
        for line_num, line in enumerate(ios, 1):
            for rule, pattern, detail in RULES:
                if re.search(pattern, line):
                    findings.append({"severity": "warning", "rule": rule, "file": rel, "line": line_num, "detail": detail})
    return {"files_scanned": scanned, "files_skipped": skipped, "defines": sorted(custom), "findings": findings,
            "note": "Heuristic candidate scan, not a C# compiler. It does not resolve asmdef constraints, inherited fields, custom serialization or all C# syntax."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--define", action="append", default=[], help="Additional scripting define symbol (repeatable)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable findings")
    parser.add_argument("--strict", action="store_true", help="Return 1 for suspected serialization layout differences")
    args = parser.parse_args()
    try:
        result = scan(args.project, set(args.define))
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Scanned {result['files_scanned']} scripts; skipped {result['files_skipped']}.")
        for item in result["findings"]:
            print(f"{item['severity'].upper():7} {item['file']}:{item['line']} [{item['rule']}] {item['detail']}")
        print(result["note"])
    return int(args.strict and any(f["severity"] == "error" for f in result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
