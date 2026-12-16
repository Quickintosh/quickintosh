"""Switch only the isolated user's selected bundle. Default operation is a read-only check."""
import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time


def output(*command, timeout=8):
    return subprocess.check_output(command, text=True, timeout=timeout).strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def publish(path, contents):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def switch(record, original, update, restart, verify):
    """Restore the exact original manifest before attempting recovery."""
    require(record.read_bytes() == original, "Installation changed during staging")
    try:
        publish(record, update)
        restart()
        verify()
    except BaseException:
        current = record.read_bytes()
        if current != original:
            require(current == update, "Concurrent installation change, refusing overwrite")
            publish(record, original)
            restart()
            verify()
        raise


class Session:
    def __init__(self, home, qs):
        self.private = home / ".local/share/quickintosh/bin"
        self.state = home / ".local/state/quickintosh-arch"
        self.record = self.state / "installation.json"
        self.config = home / ".config/quickintosh/shell-config.json"
        self.qs = qs

    def selected(self):
        return Path(json.loads(self.record.read_bytes())["bundle"]).resolve(strict=True)

    def health(self):
        shell = (self.selected() / "shell").resolve(strict=True)
        processes = json.loads(output(self.qs, "list", "--all", "-j"))
        mains = [p for p in processes if p["config_path"].endswith("/shell.qml")
                 and "-quickintosh-source-" in p["config_path"]]
        require(len(mains) == 1 and Path(mains[0]["config_path"]).parent == shell,
                "Expected a single shell on the selected generation")
        ipc = [self.qs, "-p", shell, "ipc", "call"]
        require(output(*ipc, "rice", "status") == "ready", "Shell not ready")
        # The video service loads on demand, and frame sizes exist only while measuring.
        reply = output(*ipc, "wallpaperVideo", "state")
        video = {"busy": False, "streams": []} if reply == "Target not found." else json.loads(reply)
        require(not video["busy"], "Wallpaper engine busy")
        streams = sorted(s["path"] for s in video["streams"])
        displays = json.loads(output(self.private / "hyprctl", "-j", "monitors"))
        geometry = sorted((s["name"], s["width"], s["height"], s["scale"], s["refreshRate"]) for s in displays)
        require(geometry, "No active display")
        wallpaper = json.loads(self.config.read_bytes())["wallpaper"]
        prefs = [wallpaper.get(k) for k in ("path", "pathLight", "pathDark", "lockscreenPath",
                                            "videoPath", "perDisplay", "engine", "videoHeight", "videoFps")]
        output("systemctl", "--user", "is-active", "quickintosh-graphical-session.target")
        for unit in ("xdg-desktop-portal.service", "quickintosh-portal-hyprland.service"):
            output("systemctl", "--user", "is-active", unit)
        return mains[0]["pid"], (geometry, prefs, streams)

    def restart(self):
        subprocess.run([self.private / "rice-shell", "restart"], timeout=90, check=True)

    def verify(self, expected):
        deadline = time.monotonic() + 45
        while True:
            try:
                pid, observed = self.health()
                require(observed == expected, "Display or wallpaper mismatch")
                break
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(1)
        for _ in range(5):
            time.sleep(3)
            require(self.health() == (pid, expected), "Shell or display changed after readiness")

    def activate(self, candidate, apply=False):
        previous = self.selected()
        original = self.record.read_bytes()
        data = json.loads(original)
        require(data.get("platform") == "nixos" and os.environ.get("QUICKINTOSH_SESSION") == "1",
                "Requires the isolated NixOS session")
        require((self.state / "rice/active-shell").read_text().strip() == "quickintosh",
                "Quickintosh is not selected")
        candidate = candidate.resolve(strict=True)
        require(candidate.parent == Path("/nix/store"), "Expected an immutable Nix bundle")
        for component in ("runtime/bin/Hyprland", "geometry", "glass"):
            require((candidate/component).resolve(strict=True) == (previous/component).resolve(strict=True),
                    f"Compositor restart required for {component}")
        for executable in ("quickintosh", "rice-shell"):
            require(os.access(candidate / "runtime/bin" / executable, os.X_OK), "Incomplete runtime")
        require((candidate / "shell/shell.qml").is_file(), "Missing shell entry point")
        _, expected = self.health()
        if not apply or candidate == previous:
            print("Session and bundle compatible", candidate, flush=True)
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = self.state / "backups" / stamp
        backup.mkdir(parents=True, mode=0o700)
        shutil.copy2(self.record, backup / self.record.name)
        shutil.copy2(self.config, backup / self.config.name)
        generation = self.private.parent / "generations" / stamp
        generation.mkdir(mode=0o700, parents=True)
        link = generation / "bundle"
        output("nix-store", "--add-root", link, "--realise", candidate, timeout=45)
        require(link.resolve(strict=True) == candidate, "Invalid generation link")
        require(self.health()[1] == expected, "Desktop changed during staging")
        print("Backup", backup, flush=True)
        data.update(bundle=str(link), build=str(link))
        switch(self.record, original, (json.dumps(data)+"\n").encode(), self.restart,
               lambda: self.verify(expected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--qs", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    require(os.getuid() != 0, "Run as the desktop user")
    session = Session(Path.home(), args.qs)
    if not args.apply:
        session.activate(args.candidate)
        return
    def terminate(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, terminate)
    with (session.private.parent / "builds/install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        session.activate(args.candidate, True)


if __name__ == "__main__":
    main()
