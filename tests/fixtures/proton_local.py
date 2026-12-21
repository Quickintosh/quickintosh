"""Exercise the real Proton worker with a tiny archive and no network."""
import hashlib
import io
import json
from pathlib import Path
import signal
import sys
import tarfile
import time

home = Path.home()
assert home.name.startswith("qi-review-gaming-") and (home / "run").is_dir()
sys.path.insert(0, str(home/"ui/tahoedock"))
import proton_worker as worker

tag = "GE-Proton11-19"
name = tag+"-"+worker.ARCH
content = io.BytesIO()
with tarfile.open(fileobj=content, mode="w:gz") as archive:
    for path in ("proton", "compatibilitytool.vdf"):
        file = tarfile.TarInfo(name+"/"+path)
        file.size = 2
        file.mode = 0o755 if path=="proton" else 0o644
        archive.addfile(file, io.BytesIO(b"{}"))
payload = content.getvalue()
data, assets = {}, []
sums = (hashlib.sha512(payload).hexdigest()+"  "+name+".tar.gz\n").encode()
for suffix, value in ((".tar.gz", payload), (".sha512sum", sums)):
    url = worker.RELEASES+tag+"/"+name+suffix
    assets.append(dict(name=name+suffix, browser_download_url=url, size=len(value),
                       state="uploaded", digest="sha256:"+hashlib.sha256(value).hexdigest()))
    data[url] = value
release = dict(tag_name=tag, assets=assets)
data[worker.API+"/tags/"+tag] = json.dumps(release).encode()
data[worker.API+"?per_page=10"] = json.dumps([release]).encode()


def fetch(url):
    if url.endswith(".tar.gz"):
        attempt = home/"ge-count"
        count = (int(attempt.read_text()) if attempt.exists() else 0)+1
        attempt.write_text(str(count))
        if count==1:
            # The first request is canceled by the controller.
            signal.alarm(20)
            signal.pause()
        if count==2:
            return io.BytesIO(b"x"*len(payload))
        worker.emit(stage="download", progress=0)
        time.sleep(1.8)
    return io.BytesIO(data[url])


worker.fetch = fetch
try:
    worker.main()
except worker.Problem as problem:
    worker.emit(error=str(problem))
    sys.exit(1)
