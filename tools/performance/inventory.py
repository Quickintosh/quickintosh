"""Emit JSON Lines from the assembled QML model, scripts and native source tree."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FILTER = ",".join("-:" + name for name in (
    "astRelocatableDump", "scriptElement", "code", "body", "parameters",
    "annotations", "prototypes", "nameIdentifiers"))
PATTERNS = {
    "js": r"\bfunction\s*\*?\s*([\w$]+)\s*\(|\b(?:const|let|var)\s+([\w$]+)\s*=\s*(?:async\s+)?(?:function\b|(?:\([^)]*\)|\w+)\s*=>)",
    "lua": r"\bfunction\s+([\w.:]+)\s*\(",
    "sh": r"^\s*(?:function\s+)?([\w-]+)\s*\(\)\s*\{",
    "cpp": r"^[ \t]*(?!(?:if|switch|for|while|catch)\b)(?:[\w:<>,*&~]+[ \t]+)*([\w:~]+)\s*\([^;{}]*?\)\s*(?:const\s*)?(?:override\s*)?\{",
}
ALIASES = dict(c="cpp", h="cpp", hpp="cpp", vert="cpp", frag="cpp", mjs="js", cjs="js", ts="js")
SUFFIXES = set(PATTERNS) | set(ALIASES) | {"py", "qml", "inc", "service", "nix", "patch", "qsb", "timer"}


def elements(value, path=""):
    if isinstance(value, list):
        for index, child in enumerate(value):
            yield from elements(child, f"{path}/{index}")
    elif isinstance(value, dict):
        kind = value.get("~type~")
        if kind == "QmlObject":
            yield ("object", path, value["name"], value.get("idStr", ""))
        elif kind == "MethodInfo":
            yield ("method", path, value["name"], value["methodType"])
        elif kind == "Binding":
            yield ("handler" if value.get("isSignalHandler") else "binding", path, value["name"])
        for key, child in value.items():
            if isinstance(child, (list, dict)):
                yield from elements(child, f"{path}/{key}")


def inspect_file(path, label, dom):
    data = path.read_bytes()
    entry = dict(path=label, sha256=hashlib.sha256(data).hexdigest(), status="unmeasured", symbols=[])
    ext = path.suffix.lstrip(".")
    lang = ALIASES.get(ext, ext)
    try:
        if lang == "qml":
            # Some inputs are fragments or templates. Reproduce only the
            # syntax substitutions required to parse them, keeping provenance.
            source = data.decode()
            if label.endswith(("/intelligence/IntelligenceState.qml", "/intelligence/IntelligencePopupState.qml")):
                source = source.replace("@PYTHON@", '"python3"')
            elif label.endswith("/island-shelf/ActivityIconPolicy.qml"):
                source = source.replace("@ICON_SPEC@", "({})")
            elif label.endswith(("/display-wallpaper/MonitorsPage.qml", "/notification-polish/NotifPopup.qml")):
                source = source.replace("};", "}\n")
            elif label == "source/modules/quickintosh/ipc.qml":
                source = "import QtQuick\nItem {\n" + source + "\n}"
            with tempfile.TemporaryDirectory() as directory:
                target = path
                if source.encode() != data:
                    target = Path(directory) / path.name
                    target.write_text(source)
                    entry["template"] = True
                output = subprocess.run([dom, "-D", "none", "-d", "-f", FILTER, str(target)],
                                        capture_output=True, timeout=30, check=True)
                document = json.loads(output.stdout)["currentItem"]
                if not document["isValid"]:
                    # Qt can return a complete DOM with no diagnostics and
                    # isValid=false. Require a second successful parse.
                    if document["errors"] or not document["components"]:
                        raise ValueError("invalid QML")
                    compiler = Path(shutil.which(dom) or dom).parent.parent / "libexec/qmlcachegen"
                    subprocess.run([str(compiler), "-o", str(Path(directory) / "check.qmlc"),
                                    str(target)], capture_output=True,
                                   timeout=30, check=True)
                    entry["verified_by"] = "qmlcachegen"
                entry.update(parser="qmldom", symbols=list(elements(document["components"])))
        elif lang == "py":
            tree = ast.parse(data)
            entry.update(parser="ast", symbols=[("function", n.lineno, n.name)
                         for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))])
        elif lang in PATTERNS:
            source = data.decode()
            entry.update(parser="lexical", symbols=[("candidate", source.count("\n", 0, m.start())+1,
                        next(v for v in m.groups() if v)) for m in re.finditer(PATTERNS[lang], source, re.M)])
        else:
            entry["parser"] = "file"
    except (ValueError, KeyError, SyntaxError, subprocess.SubprocessError) as error:
        entry.update(parser="error", error=str(error))
    return entry


def files(bundle):
    for folder in ("shell", "hypr", "scripts", "arch"):
        for file in sorted((bundle / folder).rglob("*")):
            if file.suffix[1:] in SUFFIXES and file.is_file():
                yield file, "installed/" + str(file.relative_to(bundle))
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "arch", "installer",
        "modules", "nix", "packages", "scripts", "profiles", "flake.nix"], cwd=ROOT)
    for name in tracked.decode().split("\0"):
        path = ROOT / name
        if path.suffix[1:] in SUFFIXES:
            yield path, "source/" + name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--qmldom", default="qmldom")
    args = parser.parse_args()
    catalog = args.bundle / "shell/settingsapp/catalog.json"
    counts = Counter()
    for page in json.loads(catalog.read_text()):
        print(json.dumps(dict(page=page["id"], status="unmeasured")))
        counts["pages"] += 1
    for path, label in files(args.bundle):
        entry = inspect_file(path, label, args.qmldom)
        counts[entry["parser"]] += 1
        counts.update(item[0] for item in entry["symbols"])
        print(json.dumps(entry, separators=(",", ":")))
    print(json.dumps(counts), file=sys.stderr)
    return int(bool(counts["error"]))


if __name__ == "__main__":
    sys.exit(main())
