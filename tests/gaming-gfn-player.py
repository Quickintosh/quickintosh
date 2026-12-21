"""Check the packaged Qt player's queue and focus handoff on a private display.

The pinned client's built-in console fixture runs without a core, account,
network, physical input devices, or a real session. No external games launch.
"""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time


def wait_for(check, seconds=12):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(.05)
    raise TimeoutError(f"Timed out waiting for {check.__name__}")


def spawn(stack, name, args, **options):
    log = stack.enter_context(open(name + ".log", "w"))
    child = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, **options)

    def close():
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=4)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    stack.callback(close)
    return child


def private(player, setup):
    home = Path("/tmp/qi-review-gaming-gfn")
    runtime = home / "run"
    if (Path.home() != home or os.environ.get("XDG_RUNTIME_DIR") != str(runtime)
            or os.environ.get("WLR_BACKENDS") != "headless"
            or os.environ.get("WAYLAND_DISPLAY") or os.environ.get("SWAYSOCK")
            or Path("/home").exists() or Path("/dev/input").exists()
            or os.readlink("/proc/self/ns/net") == os.environ["QI_NET_PARENT"]):
        sys.exit("A private compositor and network namespace are required")
    os.chdir("/results")
    if setup:
        runtime.mkdir(parents=True, mode=0o700)
        Path("/etc/passwd").write_text(f"test:x:{os.getuid()}:{os.getgid()}::{home}:/bin/sh\n")
        Path("/etc/group").write_text(f"test:x:{os.getgid()}:\n")
        Path("/etc/machine-id").write_text(subprocess.check_output(["dbus-uuidgen"], text=True))
        os.execlp("dbus-run-session", "dbus-run-session", "--", sys.executable, "-B",
                  "/test.py", "--private", player)
    (home / "sway.conf").write_text(
        "output * mode 1600x900\nseat seat0 fallback true\ndefault_border none\n"
        "focus_follows_mouse no\nseat seat0 hide_cursor 100\n")
    scene = dict(name="Exemplo", language="pt-BR", safe=1, textScale=1, motion=1, back="B")
    for key, pattern in (("logo", "logo-*.png"), ("scenery", "still0-*.webp")):
        image = next(Path("/art").glob(pattern), None)
        if image:
            scene[key] = image.as_uri()
            scene["name"] = "Firewatch"
    with ExitStack() as stack:
        sway = spawn(stack, "sway", ["sway", "-c", str(home/"sway.conf")])

        def compositor():
            if sway.poll() is not None:
                raise RuntimeError("Sway exited before creating a display")
            return next(runtime.glob("sway-ipc.*.sock"), None) if (runtime/"wayland-1").is_socket() else None

        os.environ.update(SWAYSOCK=str(wait_for(compositor)), WAYLAND_DISPLAY="wayland-1")
        spawn(stack, "seat", [sys.executable, "-B", "/seat.py", "--keyboard"])
        channel = runtime / "player"
        env = dict(os.environ, QUICKGAMING_INPUT_SOCKET=str(channel),
                   QUICKGAMING_SCENE=json.dumps(scene), OPENNOW_DATA_DIR=str(home/"vault"),
                   QUICKGAMING_GFN_RUNTIME=str(runtime/"gfn"))
        game = spawn(stack, "player", [
            player, "--smoke-test", "--smoke-console-design", "--smoke-interactive",
            "--allow-multiple-instances", "--console", "--route", "inserting",
            "--fullscreen", "--quit-after-session"], env=env, cwd=home)

        def ipc(*command):
            return json.loads(subprocess.check_output(
                ["swaymsg", "-r", *command], text=True, timeout=4))

        def focused():
            if game.poll() is not None:
                raise RuntimeError(f"Qt player exited with status {game.returncode}")
            if not channel.is_socket():
                return False
            pending = [ipc("-t", "get_tree")]
            while pending:
                node = pending.pop()
                if (node.get("focused") and node.get("pid") == game.pid and
                        node.get("app_id") == "org.quickintosh.QuickGaming.GeForce"):
                    return True
                pending.extend(node["nodes"] + node["floating_nodes"])
            return False

        wait_for(focused, 25)
        client = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        client.settimeout(5)
        client.connect(str(channel))
        stream = stack.enter_context(client.makefile("rb"))

        def expect(status):
            while True:
                line = stream.readline(256)
                if not line or line not in (b"pending\n", b"released-pending\n"):
                    raise RuntimeError(f"Unexpected status during queue: {line!r}")
                if line.strip() == status:
                    print("PASS", status.decode(), flush=True)
                    return

        expect(b"pending")
        time.sleep(1.6)
        subprocess.run(["grim", "queue.png"], check=True, timeout=6)
        for number, state in (("2", b"released-pending"), ("1", b"pending")):
            if not all(row["success"] for row in ipc("workspace", "number", number)):
                raise RuntimeError("Private compositor could not switch focus")
            expect(state)
        wait_for(focused)
        log = Path("player.log").read_text(errors="replace")
        problems = [line for line in log.splitlines()
                    if any(x in line for x in ("ReferenceError", "TypeError", "SyntaxError", "Binding loop",
                                              "Cannot open:", "Unable to assign", "is not a type"))]
        if problems:
            raise RuntimeError("\n".join(problems[:5]))
        print("PASS native Qt player, private queue and return", flush=True)


def run(player, result, art=None):
    binary = Path(player).resolve(strict=True)
    if not binary.is_relative_to("/nix/store") or not os.access(binary, os.X_OK):
        sys.exit("Pass the Nix player from gaming-stream/bin/quickgaming-opennow")
    out = Path(result).resolve()
    out.mkdir(mode=0o700)
    runner = shutil.which("bwrap")
    paths = list(dict.fromkeys(str(Path(shutil.which(cmd)).parent) for cmd in
                 ("python3", "sway", "swaymsg", "grim", "bash", "dbus-run-session", "dbus-uuidgen")))
    command = [runner, "--die-with-parent", "--unshare-all", "--new-session",
               "--ro-bind", "/nix/store", "/nix/store", "--proc", "/proc", "--dev", "/dev",
               "--tmpfs", "/tmp", "--tmpfs", "/run", "--tmpfs", "/etc",
               "--ro-bind", "/bin/sh", "/bin/sh",
               "--ro-bind", str(Path(__file__).resolve()), "/test.py",
               "--ro-bind", str(Path(__file__).resolve().parent/"fixtures/gaming_seat.py"), "/seat.py",
               "--chdir", "/tmp", "--bind", str(out), "/results"]
    for folder in ("/run/current-system/sw", "/run/opengl-driver", "/etc/fonts", "/etc/dbus-1",
                   "/etc/localtime", "/usr/share/fonts", "/sys"):
        command.extend(["--ro-bind-try", folder, folder])
    if art:
        command.extend(["--ro-bind", str(Path(art).resolve(strict=True)), "/art"])
    env = dict(PATH=":".join(paths + ["/run/current-system/sw/bin"]), USER="test", LANG="C.UTF-8",
               QT_FORCE_STDERR_LOGGING="1", MESA_VK_WSI_PRESENT_MODE="mailbox",
               WLR_BACKENDS="headless", WLR_RENDERER="pixman", QT_QPA_PLATFORM="wayland",
               LIBGL_ALWAYS_SOFTWARE="1", HOME="/tmp/qi-review-gaming-gfn",
               XDG_RUNTIME_DIR="/tmp/qi-review-gaming-gfn/run", TMPDIR="/tmp",
               DBUS_SYSTEM_BUS_ADDRESS="unix:path=/tmp/no-system",
               QI_NET_PARENT=os.readlink("/proc/self/ns/net"))
    subprocess.run(command + ["--", "python3", "-B", "/test.py", "--setup", str(binary)],
                   check=True, env=env, timeout=55)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("--private", "--setup"):
        private(sys.argv[2], sys.argv[1] == "--setup")
    elif len(sys.argv) in (3, 4):
        run(*sys.argv[1:])
    else:
        sys.exit("gaming-gfn-player.py PLAYER NEW_OUTPUT_DIRECTORY [EXAMPLE_ART_DIRECTORY]")
