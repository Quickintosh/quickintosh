"""Offline disposable video clips. No game or recording device is opened."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

home = Path.home().resolve()
ui = Path(sys.argv[1]).resolve()
if (os.getenv("QUICKINTOSH_ISOLATED") != "1" or ui.parent != home
        or not home.name.startswith("qi-review-gaming-") or home.parent not in (Path("/tmp"), Path("/dev/shm"))):
    raise SystemExit("Expected a private gaming-headless home")

sys.path.insert(0, str(ui / "tahoedock"))
import video_store as store

dest = home / "Videos/QuickGaming"
dest.mkdir(parents=True, mode=0o700)
(home / "export").mkdir()
moment = int(time.time()) - 300
for i, (key, seconds) in enumerate((("1551360",42),("683320",24),("1977170",108),("383870",36))):
    folder = home / ".cache/quickintosh/game-art/1" / key
    image = next(folder.glob(f"still{(1,0,2,1)[i]}-*.webp"), None)
    label = json.loads((folder / "index.json").read_text())["name"] if image else ["Alpine Echo","Onda","Climb","Dusk"][i]
    if not image:
        image = ui / "assets/wallpapers" / ("daniel-leone.jpg" if i%2 else "jonatan.jpg")
    path = dest / f"QG-20260701-12345{5-i}-abcdef0123-{store.name(label)}.mp4"
    # A local still is enough to test exact duration, navigation and trim.
    # No clips or game art are shipped in the installed application.
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(image),
                    "-vf", f"scale=1280:720,tpad=stop_mode=clone:stop_duration={seconds},fps=10",
                    "-t", str(seconds), "-an", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-threads", "1", "-g", "10", str(path)], check=True)
    stamp = moment-i*72000
    os.utime(path, (stamp,stamp))
    row = store.register(path, store.inspect_video(path))
    if i == 0:
        store.edit_clip(dest, dict(row,action="rename",label="Salto no deserto"))
    elif i == 2:
        store.edit_clip(dest, dict(row,action="favorite",favorite=True))
