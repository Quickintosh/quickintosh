"""Fail when a shader used by the shell cannot load in an OpenGL ES context.

Qt gets an OpenGL ES context from some drivers (NVIDIA's among them) and then
silently draws nothing for a ShaderEffect whose .qsb has desktop GLSL only.
Usage: check_variants.py SHELL_SOURCE QSB
"""
from pathlib import Path
import re
import subprocess
import sys


def missing(root, qsb):
    qml = "\n".join(path.read_text() for path in root.rglob("*.qml"))
    result = []
    for shader in sorted(root.rglob("*.qsb")):
        if not re.search(r"(?<![\w.-])" + re.escape(shader.name), qml):
            continue
        dump = subprocess.run([qsb, "-d", str(shader)], check=True, capture_output=True, text=True).stdout
        if not re.search(r"^\s*Shader \d+: GLSL \d+ es\b", dump, re.M):
            result.append(str(shader.relative_to(root)))
    return result


if __name__ == "__main__":
    failures = missing(Path(sys.argv[1]), sys.argv[2])
    if failures:
        sys.exit("No OpenGL ES variant in: " + ", ".join(failures))
