"""Explicit controller profile transfer and privacy-preserving diagnostics."""
import json
import os
from pathlib import Path
import sys
import tempfile

from controller_report import sanitize
from controller_profiles import compact, validate, upgrade


def transfer(operation, path, request, *, replace=True):
    if not path.is_absolute() or path.suffix.lower()!=".json" or path.is_symlink():
        raise ValueError("Select a JSON file")
    if operation=="import":
        if not path.is_file() or path.stat().st_size>8192:
            raise ValueError("Invalid file")
        with path.open("rb") as source:
            return upgrade(json.loads(source.read(8193)),path.stem[:60])
    if operation=="report":
        data=sanitize(dict(request,type="snapshot"))
    elif operation=="export":
        data=validate(request)
    else:
        raise ValueError("Invalid operation")
    tmp=tempfile.NamedTemporaryFile(dir=path.parent,delete=False)
    try:
        with tmp:
            tmp.write(compact(data)+b"\n")
            tmp.flush()
            os.fsync(tmp.fileno())
        if replace:
            os.replace(tmp.name,path)
        else:
            # Never overwrite a file that appeared after the picker was shown.
            os.link(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return {"ok":True}


if __name__=="__main__":
    try:
        payload=sys.stdin.buffer.readline(262145)
        if len(payload)>262144:
            raise ValueError()
        print(json.dumps(transfer(sys.argv[1],Path(sys.argv[2]),json.loads(payload),replace=sys.argv[3:]==['replace'])))
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError):
        sys.exit(1)
