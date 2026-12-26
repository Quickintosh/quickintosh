"""List byte-identical source files using a saved GitHub recursive tree response.

An inventory is a starting point for manual review. Modified files and assets
can still require attribution even when there are no exact source matches.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
EXTENSIONS = {".qml", ".js", ".frag", ".vert", ".lua", ".sh", ".py", ".c", ".cpp", ".h"}


def inventory(snapshot, revision):
    if snapshot.get("truncated") is not False:
        raise ValueError("A complete recursive tree is required")
    source = defaultdict(list)
    for item in snapshot["tree"]:
        if item["type"] == "blob":
            source[item["sha"]].append(item["path"])
    matches = {}
    listing = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--full-tree", revision, "--", "shell/src"], cwd=ROOT
    )
    for record in listing.split(b"\0"):
        if not record:
            continue
        info, name = record.split(b"\t", 1)
        mode, kind, oid = info.decode().split()
        path = name.decode()
        if kind == "blob" and mode != "120000" and Path(path).suffix in EXTENSIONS and oid in source:
            matches[path] = source[oid]
    return {"reference": snapshot["sha"], "revision": revision, "count": len(matches), "matches": matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="GitHub tree JSON saved with recursive=1")
    parser.add_argument("--revision", default="HEAD", help="local commit to review")
    args = parser.parse_args()
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}"],
        cwd=ROOT, text=True
    ).strip()
    print(json.dumps(inventory(json.loads(args.snapshot.read_text()), revision), indent=2))


if __name__ == "__main__":
    main()
