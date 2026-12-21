"""A disposable game surface with explicit input acknowledgements for Sway.

No game, login, network, compositor plugin, or production environment needed.
The separate WebRTC test exercises the actual Xbox side of this socket.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

home = Path.home().resolve()
runtime = home/"run"
assert os.environ["QUICKINTOSH_ISOLATED"]=="1" and os.environ["WLR_BACKENDS"]=="headless"
assert os.environ["XDG_RUNTIME_DIR"]==str(runtime) and os.environ["WAYLAND_DISPLAY"]=="wayland-1"
assert home.name.startswith("qi-review-gaming-") and home.parent in (Path("/tmp"),Path("/dev/shm"))
endpoint = Path(os.environ["QUICKGAMING_INPUT_SOCKET"])
assert endpoint.parent == runtime/"quickgaming-streaming"
launch = json.load(sys.stdin)
assert launch["account"]=="1"*32 and launch["title"]=="game" and launch["product"]=="GAME"
assert launch["name"] and launch["scene"]["name"]==launch["name"]
status = home/"stream-state"
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
    server.bind(str(endpoint))
    server.listen(4)
    server.settimeout(.08)
    player = subprocess.Popen(["mpv","--no-config","--vo=wlshm","--wayland-app-id=org.example.TestStream",
        "--fullscreen","--no-audio","--no-osc","--no-input-default-bindings","--image-display-duration=inf",
        str(home/"live.webp")],stdin=subprocess.DEVNULL)
    peers = {}
    sample_time = 0
    deadline = time.monotonic()+120
    try:
        while player.poll() is None and time.monotonic()<deadline:
            state = status.read_text().strip() if status.is_file() else "pending"
            if state=="close":
                break
            if state=="drop":
                for peer in peers:
                    peer.close()
                peers.clear()
                time.sleep(.08)
                continue
            try:
                peer,_ = server.accept()
                peers[peer] = ""
            except TimeoutError:
                pass
            due = time.monotonic()>=sample_time
            if due:sample_time=time.monotonic()+1.5
            for peer,old in list(peers.items()):
                try:
                    if old!=state:peer.sendall((state+"\n").encode())
                    if state=="released" and (due or old!=state) and not (home/"stream-hold-metrics").exists():
                        # Optional samples must not change the protected input state.
                        peer.sendall(b'metrics {"fps":60,"ping":34,"loss":0,"width":1920,"height":1080,"bitrate":12.75,"jitter":4.17,"junk":"discard"}\n')
                    peers[peer] = state
                except OSError:
                    peer.close()
                    del peers[peer]
    finally:
        for peer in peers:
            peer.close()
        if player.poll() is None:
            player.terminate()
        player.wait(timeout=5)
        endpoint.unlink(missing_ok=True)
