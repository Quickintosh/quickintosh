"""Observe a launched child without tying the game's lifetime to Quickintosh."""
import json
import os
from pathlib import Path
import select
import re
import signal
import subprocess
import sys

import games


def output(**fields):
    print(json.dumps(fields), flush=True)


def send(process, fields):
    process.stdin.write(json.dumps(fields, separators=(",", ":")).encode()+b"\n")
    process.stdin.flush()


def read(stream):
    line = stream.readline(8193)
    if not line:
        return None
    if len(line) > 8192 or not line.endswith(b"\n"):
        raise ValueError()
    return json.loads(line)


def release(process):
    if process.stdin and not process.stdin.closed:
        process.stdin.close()
    try:
        return process.wait(6) == 0
    except subprocess.TimeoutExpired:
        # It may still be waiting for restoration. Leave it alive.
        return False


def run(uid, direct=False, handshake=False, stream=""):
    provider = uid.partition(":")[0]
    watch = bool(stream) or provider in ("manual", "emulator")
    config = games.read(games.settings_path(), strict=True)
    meta = games.metadata_for(config,uid)
    guard = None
    presentation = {}
    if stream:
        import game_cloud
        # A game key can select only an opaque route on that exact library
        # entry. Recheck after the user confirms a multi-game switch.
        item = next((row for row in games.run("list","") if row["uid"]==uid and not row["hidden"]),None)
        if not item or not any(choice["key"]==stream for choice in item.get("streams",())):
            output(cloudError="missing")
            return
    if not stream and not direct and meta.get("managed") is True:
        if not watch:
            raise ValueError()
        guard = subprocess.Popen([sys.executable, str(Path(__file__).with_name("plumber.py")), "--guard"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0, start_new_session=True)
        try:
            send(guard, meta.get("outputs", {}))
            ready = read(guard.stdout) if select.select([guard.stdout], [], [], 12)[0] else None
            if not ready or ready.get("managed") is not True:
                output(blocked=(ready or {}).get("error", "unavailable"))
                release(guard)
                return
        except BaseException:
            release(guard)
            raise
    try:
        if handshake:
            output(ready=True)
            if not select.select([sys.stdin], [], [], 10)[0]:
                return
            message = read(sys.stdin.buffer.raw)
            if not isinstance(message, dict) or message.get("launch") is not True:
                return
            if stream and isinstance(message.get("presentation"),dict):
                presentation = message["presentation"]
            token = message.get("token")
            if token:
                if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{32}", token):
                    raise ValueError()
                # Long-lived launchers may open other games and helpers later.
                # Only a directly supervised program inherits this marker.
                if watch:
                    os.environ["QUICKGAMING_LAUNCH"] = token
                else:
                    os.environ.pop("QUICKGAMING_LAUNCH",None)
        processes = []
        def started(child):
            processes.append(child)
            if not watch:
                # gio/flatpak can reject an invalid or missing application at once.
                try:
                    if child.wait(timeout=.35) != 0:
                        raise ValueError("Launcher failed")
                except subprocess.TimeoutExpired:
                    pass
        status = {}
        if stream:
            try:
                player, status["inputChannel"] = game_cloud.launch(stream,item,presentation)
                started(player)
            except game_cloud.CloudError as exc:
                output(cloudError=str(exc) if str(exc) in game_cloud.MESSAGES else "network")
                return
        else:
            games.run("launch", uid, started=started, expected=config, status=status)
        child = processes[0]
        output(launched=True, managed=guard is not None, tracking=watch, pid=child.pid, **status)
        if not watch:
            return
        fd = os.pidfd_open(child.pid)
        try:
            while True:
                inputs = [fd, sys.stdin]
                if guard:
                    inputs.append(guard.stdout)
                active = select.select(inputs, [], [])[0]
                # EOF/detach wins if both descriptors became readable while
                # the catalog was being persisted. Never notify a gone UI.
                if sys.stdin in active:
                    request = read(sys.stdin.buffer.raw)
                    if request is None or request == {"detach": True}:
                        return
                    if guard and request == {"release": True}:
                        restored = release(guard)
                        guard = None
                        output(released=restored)
                    elif guard and isinstance(request, dict) and type(request.get("overlay")) is bool:
                        send(guard, {"overlay":request["overlay"]})
                if fd in active:
                    break
                if guard and guard.stdout in active:
                    message = read(guard.stdout)
                    if message is None or "error" in message:
                        restored = release(guard)
                        guard = None
                        output(released=restored, lost=True)
                    elif set(message) in ({"button","down"}, {"overlay"}):
                        output(**message)
        finally:
            os.close(fd)
        child.wait()
    finally:
        if guard is not None:
            restored = release(guard)
            output(released=restored)
    if child.returncode:
        output(finished=True, failed=True)
    else:
        output(finished=True)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        streams = [s[9:] for s in sys.argv[2:] if re.fullmatch("--stream=[0-9a-f]{32}",s)]
        if len(streams)>1 or any(s not in ("--direct", "--ready") and not re.fullmatch("--stream=[0-9a-f]{32}",s) for s in sys.argv[2:]):
            raise ValueError()
        run(sys.argv[1], "--direct" in sys.argv[2:], "--ready" in sys.argv[2:], streams[0] if streams else "")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
        sys.exit(1)
