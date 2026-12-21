"""Manage only the QuickGaming entry in an existing Sunshine application list."""
import argparse
import json
import os
from pathlib import Path
import tempfile

APP = {"name": "QuickGaming", "detached": ["quickintosh ipc call rice gaming"]}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Chaves duplicadas no JSON")
    return obj


def update(path, remove=False):
    if path.is_symlink() or not path.is_file() or path.stat().st_uid != os.getuid():
        raise ValueError("Escolha um apps.json regular do seu usuário")
    original = path.read_bytes()
    data = json.loads(original, object_pairs_hook=unique_object)
    apps = data.get("apps") if isinstance(data, dict) else None
    if not isinstance(apps, list) or not all(isinstance(a, dict) for a in apps):
        raise ValueError("Lista de aplicativos inválida")
    existing = [a for a in apps if str(a.get("name")).casefold() == "quickgaming"]
    if existing and existing != [APP]:
        raise ValueError("Já existe uma entrada personalizada ou duplicada. Revise no Sunshine.")
    if bool(existing) != remove:
        return None
    if remove:
        apps.remove(APP)
    else:
        apps.append(APP)
    encoded = (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".quickgaming-", delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        staged.write_bytes(encoded)
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".backup-", delete=False) as backup:
            backup.write(original)
        if path.read_bytes() != original:
            raise ValueError("O arquivo mudou durante a operação. Tente novamente.")
        staged.replace(path)
        return backup.name
    finally:
        staged.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Atalho do QuickGaming para Sunshine e Moonlight")
    parser.add_argument("action", choices=["preview", "add", "remove"], nargs="?", default="preview")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    parser.add_argument("--apps", type=Path, default=config / "sunshine/apps.json")
    args = parser.parse_args()
    if args.action == "preview":
        print(json.dumps(APP, indent=2))
    else:
        try:
            backup = update(args.apps, args.action == "remove")
        except (ValueError, OSError) as error:
            parser.error(str(error))
        print(f"Backup em {backup}" if backup else "Nenhuma alteração necessária.")
