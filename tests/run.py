#!/usr/bin/env python3
"""Run the test suite away from the user's desktop and record the results.

    tests/run.py --bundle RESULT --output DIR [--source SHELL] [--compare results.json] [--no-desktop] [name ...]

RESULT is a built `nix build .#arch`; its shell is tested unless --source names another
assembled one. Every test gets its own sandbox: no network, home, devices or session
sockets, but a fresh HOME, runtime directory and D-Bus and, if it draws, a private Hyprland.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time

REPO = Path(__file__).resolve().parents[1]
PATTERNS = ("tests/**/test_*", "tests/check_*.py", "tests/*_test.lua", "tests/*.test.cjs", "tests/tst_*.qml")
RUNNERS = {".py": ["python3"], ".cjs": ["node"], ".mjs": ["node"], ".js": ["node"], ".lua": ["lua"], ".qml": ["qmltestrunner", "-input"]}
# Suites that already bring their own Nix sandbox. They test this checkout, not --bundle or --source.
NIX_CHECKS = {"checks/gaming": "gaming", "checks/gaming-shell": "gaming-shell"}
MINIMUM_MEMORY = 3 * 1024  # MiB that must stay available before another test starts
MEMORY_PATIENCE = 15 * 60  # Seconds to wait for it: something else may be using the machine
HOST_FILES = ("passwd", "group", "nsswitch.conf", "hosts", "localtime", "machine-id", "ld.so.cache", "ssl", "ca-certificates", "fonts", "mime.types",
              "alternatives")  # Where Debian keeps the target of /usr/bin/python3.
# Whole compositors are expensive: the laptop has run out of memory before.
COMPOSITORS, PLAIN = 2, 4
MEMORY_LIMIT = "systemd-run --user --scope --quiet -p MemoryMax=4G -p MemorySwapMax=0".split()
if not shutil.which("systemd-run") or subprocess.run([*MEMORY_LIMIT, "true"], capture_output=True).returncode:
    MEMORY_LIMIT = []  # A build machine has no user session to limit.
# Files and the compositors refuse to run as root, as whom a container often runs everything.
USER = os.getuid() or 1000
NIX = ["nix", "--extra-experimental-features", "nix-command flakes"]
SHORT_ON_MEMORY = threading.Event()


def available_memory():
    return int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) // 1024


def render_node():
    """A GPU that Mesa can use; the tests know it as renderD128."""
    for node in sorted(Path("/dev/dri").glob("renderD*")):
        if (Path("/sys/class/drm") / node.name / "device/driver").resolve().name != "nvidia":
            return node


def tools_environment():
    """Variables of tests/tools.nix."""
    dump = subprocess.run([*NIX, "print-dev-env", "--impure", "--json", "--file", str(REPO / "tests/tools.nix")], capture_output=True, text=True)
    if dump.returncode:
        sys.exit(dump.stderr)
    wanted = re.compile(r"PATH$|CC$|CXX$|NIX_(CC|BINTOOLS|CFLAGS|LDFLAGS|HARDENING|PKG_CONFIG)|PKG_CONFIG_PATH|"
                        r"QUICKINTOSH_|GDK_PIXBUF_MODULE_FILE$|GI_TYPELIB_PATH$|GSETTINGS_SCHEMAS_PATH$")
    return {name: value["value"] for name, value in json.loads(dump.stdout)["variables"].items()
            if value["type"] == "exported" and wanted.match(name)}


def bundle_environment(bundle):
    """What the bundle's launcher exports before it starts the shell."""
    launcher = (bundle / "runtime/bin/quickintosh").read_text()
    values = {}
    # The boot screen and the shell export the same values.
    for name, value in dict.fromkeys(re.findall(r'^\s*export (\w+)="?([^"\n]+)"?$', launcher, re.M)):
        if name in ("QML_IMPORT_PATH", "QT_PLUGIN_PATH", "GI_TYPELIB_PATH", "FONTCONFIG_FILE", "QUICKINTOSH_BOOT_QS", "QUICKINTOSH_INTELIGENCE_QML_IMPORTS"):
            value = re.sub(r"\$\{[^}]*\}", "", value).strip(":")
            values[name] = value + (":" + values[name] if name in values else "")
    return values


def bundle_plugins(bundle):
    """The Hyprland plugins that the bundle's launcher loads, by name."""
    return dict(re.findall(r"load-plugin\.py (\S+) (\S+\.so)", (bundle / "runtime/bin/quickintosh").read_text()))


def compile_helpers(directory, tools):
    """Small native programs that the tests drive, preload or import."""
    (directory / "bin").mkdir(parents=True)
    if Path("/usr/bin/gsettings").exists():  # Nix's own cannot read what other programs stored.
        (directory / "bin/gsettings").symlink_to("/usr/bin/gsettings")
    if store := shutil.which("nix-store"):
        (directory / "bin/nix-store").symlink_to(Path(store).resolve())
    env = {**os.environ, **tools}
    fixtures = REPO / "tests/fixtures"

    def build(*command):
        subprocess.run(list(map(str, command)), check=True, env=env, cwd=directory)

    def package(option, *names):
        return subprocess.run(["pkg-config", *option.split(), *names], check=True, env=env, capture_output=True, text=True).stdout.split()

    build("cc", "-shared", "-fPIC", "-O2", fixtures / "weston_compositor_v6.c", "-o", "parent.so", "-ldl")
    build("cc", "-shared", "-fPIC", "-O2", fixtures / "finder-locale-probe.c", "-o", "finder-probe.so", *package("--cflags --libs", "libadwaita-1"))
    protocol = Path(package("--variable=pkgdatadir", "wlr-protocols")[0], "unstable/wlr-virtual-pointer-unstable-v1.xml")
    build("wayland-scanner", "client-header", protocol, "virtual-pointer.h")
    build("wayland-scanner", "private-code", protocol, "virtual-pointer.c")
    build("cc", "-I.", fixtures / "private_pointer.c", "virtual-pointer.c", "-o", "bin/qi-private-pointer", *package("--cflags --libs", "wayland-client"))
    qt_base, qt_quick = (Path(package("--variable=includedir", name)[0]).parent for name in ("Qt6Core", "Qt6Quick"))
    build("python3", REPO / "tests/build_wheel_input_helper.py", "--qt-base", qt_base, "--qt-quick", qt_quick, "--output", directory / "input")


def source_of(path, seen=()):
    """A test's text with that of the other tests it imports."""
    text = path.read_text(errors="replace")
    for name in set(re.findall(r"^\s*(?:from|import) ((?:test|private)_\w+)", text, re.M)) - set(seen):
        if (other := path.with_name(name + ".py")).exists():
            text += source_of(other, (*seen, name))
    return text


class Suite:
    def __init__(self, options):
        self.timeout = options.timeout
        self.output = options.output.resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        bundle = options.bundle.resolve()
        self.shell = (options.source or bundle / "shell").resolve()
        self.bundle = self.fresh("bundle")
        self.bundle.mkdir()
        for item in bundle.iterdir():
            (self.bundle / item.name).symlink_to(self.shell if item.name == "shell" else item.resolve())
        tools = tools_environment()
        desktop = bundle_environment(bundle)
        self.helpers = self.fresh("helpers")
        compile_helpers(self.helpers, tools)
        programs = f"{tools.pop('PATH')}:/bundle/runtime/bin"

        def program(name):
            return shutil.which(name, path=programs.replace("/bundle", str(bundle)))

        qs = desktop.pop("QUICKINTOSH_BOOT_QS")
        shell = str(self.shell)
        guard = str((bundle / "geometry/lib/quickintosh-capture-guard.so").resolve())
        glass = str((bundle / "glass/lib/hyprglass.so").resolve())
        self.positional = {"tests/check_gaming_source.py": [shell],
                           "tests/test_gallery_duplicates.cjs": [shell],
                           # These read the option before their parser does.
                           "tests/test_tray_menu_ui.py": ["--source", shell],
                           "tests/test_notification_reorder_ui.py": ["--source", shell],
                           "tests/test_window_controls_ui.py": ["--hyprland"],  # Sway cannot maximize.
                           "tests/test_cursor_locate.lua": ["modules/hyprland-lua/cursor-locate.lua"]}
        arguments = {
            "--environment": "/tmp/qi/environment.json", "--source": shell, "--output": "/out/test",
            "--bundle": "/bundle", "--qs": qs, "--sway": program("sway"), "--weston": program("weston"),
            "--wtype": program("wtype"), "--keyboard": program("wtype"), "--pointer": "/helpers/bin/qi-private-pointer",
            "--probe": "/helpers/finder-probe.so", "--qt-input": "/helpers/input", "--config": "/tmp/qi/hyprland.lua",
            "--theme": "/bundle/runtime", "--theme-root": "/bundle/runtime/share",
            "--python": "python3", "--worker": f"{shell}/island-shelf/awake_inhibit.py",
            # Comparisons with an older build; without one the same build must pass on both sides.
            "--baseline": shell, "--before": glass, "--after": glass,
            "--plugin": guard,
        }
        typelibs = ":".join(filter(None, (desktop.pop("GI_TYPELIB_PATH", ""), tools.pop("GI_TYPELIB_PATH", ""))))
        rendering = next((path for path in desktop["QML_IMPORT_PATH"].split(":") if "quickintosh-rendering" in path), "")
        # Found by every Qt program from Nix, also when a test replaces QML_IMPORT_PATH.
        modules = f"{desktop['QML_IMPORT_PATH']}:{Path(program('qmltestrunner')).resolve().parents[1]}/lib/qt-6/qml"
        self.environment = {
            # Names used by older checks.
            **dict.fromkeys(("QI_MENU_SOURCE", "QI_MEMORY_BASE", "QI_MEMORY_CANDIDATE", "QI_QUICKLOOK_SOURCE", "QI_HEADLESS_SOURCE",
                             "QI_NOTIFICATION_SOURCE", "QUICKINTOSH_TEST_BEFORE"), shell),
            **dict.fromkeys(("QI_MEMORY_OUTPUT", "QI_QUICKLOOK_OUTPUT", "QI_HEADLESS_OUTPUT", "QI_NOTIFICATION_OUTPUT",
                             "QUICKINTOSH_TEST_CALCULATOR_OUTPUT"), "/out/test"),
            "NIXPKGS_QT6_QML_IMPORT_PATH": modules, "QI_TEST_QS": qs, "QS_TEST_BINARY": qs, "QI_GLASS_PLUGIN": glass, "QI_GLASS_PLUGIN_BEFORE": glass, "QI_SCALE": "1",
            "QI_PRIVATE_MEMORY_TEST": "1", "QI_PRIVATE_MENU_BUS": "1", "QI_PREVIOUS": "/bundle", "QI_CANDIDATE": "/bundle",
            **tools, **desktop, "GI_TYPELIB_PATH": typelibs,
            "PATH": f"/helpers/bin:{programs}:/usr/bin", "HOME": "/tmp/home", "USER": "test", "LANG": "C.UTF-8",
            "XDG_RUNTIME_DIR": f"/run/user/{USER}", "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=/nonexistent",
            "XDG_DATA_DIRS": "/bundle/runtime/share:/usr/local/share:/usr/share",
            "NIX_REMOTE": "local?read-only=true", "NIX_CONFIG": "extra-experimental-features = read-only-local-store",
            "PYTHONDONTWRITEBYTECODE": "1", "QT_QPA_PLATFORM": "offscreen", "NO_COLOR": "1",
            "QUICKINTOSH_TEST_SOURCE": shell, "QUICKINTOSH_TEST_SHELL_SOURCE": shell,
            "QUICKINTOSH_TEST_BUNDLE": str(bundle), "QUICKINTOSH_TEST_QS": qs,
            "QUICKINTOSH_TEST_GLASS_PLUGIN": glass, "QUICKINTOSH_TEST_FOCUS_PLUGIN": guard,
            "QUICKINTOSH_TEST_PRIVATE_POINTER": "/helpers/bin/qi-private-pointer", "QI_POINTER": "/helpers/bin/qi-private-pointer",
            "QI_PRIVATE_POINTER": "/helpers/bin/qi-private-pointer", "QUICKINTOSH_TEST_INPUT": "/helpers/input",
            "QI_PARENT_SHIM": "/helpers/parent.so",
            "QUICKINTOSH_TEST_ARCH_BUNDLE": "/bundle", "QUICKINTOSH_TEST_NAUTILUS_LOCALE_DIR": "/bundle/runtime/share/locale",
            "QUICKINTOSH_TEST_RENDER_MODULE": rendering, "QUICKINTOSH_TEST_CALCULATOR_COMPILED": "1",
            "QUICKINTOSH_TEST_IMAGE": f"{shell}/assets/wallpapers/1760340810.jpg",
            "QA_MEDIA_ART": f"{shell}/assets/wallpapers/1760340810.jpg",
            "QUICKINTOSH_TRAFFIC_ASSETS": "/bundle/runtime/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets",
            "QUICKINTOSH_TEST_SWAYMSG": program("swaymsg"), "QUICKINTOSH_TEST_RCLONE": program("rclone"),
            "QUICKINTOSH_TEST_ASAR": program("asar"), "QUICKINTOSH_TEST_QSB": program("qsb"),
            "QUICKINTOSH_TEST_QMLTESTRUNNER": program("qmltestrunner"),
            "QI_PLUGINS": json.dumps(bundle_plugins(bundle)),
            "QI_ARGUMENTS": json.dumps(arguments),
        }

    def fresh(self, name):
        path = self.output / name
        shutil.rmtree(path, ignore_errors=True)
        return path

    def sandbox(self, output, draws):
        command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--proc", "/proc", "--dev", "/dev",
                   "--ro-bind", "/usr", "/usr", "--ro-bind", str(REPO / "tests/fixtures/session-bus.conf"), "/etc/dbus-1/session.conf",
                   "--ro-bind", self.environment["QUICKINTOSH_TEST_DCONF"], "/etc/dbus-1/services",
                   *(part for name in HOST_FILES for part in ("--ro-bind-try", f"/etc/{name}", f"/etc/{name}")),
                   "--ro-bind", "/nix/store", "/nix/store", "--ro-bind", "/nix/var/nix/db", "/nix/var/nix/db",
                   # Where every program from Nix looks for its drivers.
                   "--ro-bind", self.environment["QUICKINTOSH_TEST_MESA"], "/run/opengl-driver",
                   "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                   "--tmpfs", "/tmp", "--dir", "/tmp/home", "--perms", "0700", "--dir", f"/run/user/{USER}",
                   "--ro-bind", str(self.bundle), "/bundle", "--ro-bind", str(self.helpers), "/helpers", "--bind", str(output), "/out",
                   # Where NixOS has the programs of the installed desktop.
                   "--symlink", "/bundle/runtime", "/run/current-system/sw",
                   "--overlay-src", str(REPO), "--tmp-overlay", "/repo", "--chdir", "/repo"]
        if USER != os.getuid():
            command += ["--unshare-user", "--uid", str(USER), "--gid", str(USER)]
        if not self.shell.is_relative_to("/nix/store"):
            command += ["--ro-bind", str(self.shell), str(self.shell)]
        if draws and (node := render_node()):
            # Drawing only: a render node reaches neither a screen nor an input device.
            device = str((Path("/sys/class/drm") / node.name / "device").resolve())
            command += ["--dev-bind", str(node), str(node), "--dev-bind", str(node), "/dev/dri/renderD128",
                        "--ro-bind", "/sys/dev/char", "/sys/dev/char", "--ro-bind", device, device]
        for name, value in self.environment.items():
            command += ["--setenv", name, value]
        return command

    def needs(self, test):
        """Whether a test draws, and whether it expects a private Hyprland to be running."""
        if test in NIX_CHECKS:
            return False, False
        text = source_of(REPO / test)
        desktop = "/check_" in test or bool(re.search(r"['\"-]environment['\"]|QUICKINTOSH_TEST_PRIVATE_", text))
        return desktop or bool(re.search(r"\bsway\b|\bweston\b|PrivateScreen", text)), desktop

    def run(self, test, draws, desktop):
        deadline = time.monotonic() + MEMORY_PATIENCE
        while available_memory() < MINIMUM_MEMORY and not SHORT_ON_MEMORY.is_set():
            if time.monotonic() > deadline:
                SHORT_ON_MEMORY.set()
            time.sleep(2)
        if SHORT_ON_MEMORY.is_set():
            return {"status": "not run", "seconds": 0, "last": "Less than 3 GB of memory available"}
        output = self.fresh(f"tests/{test}")
        (output / "test").mkdir(parents=True)
        if test in NIX_CHECKS:
            command = [*NIX, "build", "--no-link", "--print-build-logs", "--max-jobs", "1", "--cores", "4",
                       f"{REPO}#checks.x86_64-linux.{NIX_CHECKS[test]}"]
        else:
            command = [*MEMORY_LIMIT, *self.sandbox(output, draws), "python3", "/repo/tests/private_desktop.py",
                       *(["--desktop"] if desktop else []), *(["--inside"] if "/check_" in test else []), "--",
                       *RUNNERS[Path(test).suffix], test, *self.positional.get(test, [])]
        started = time.monotonic()
        with (output / "log").open("w") as log:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            try:
                status = "pass" if process.wait(self.timeout) == 0 else "fail"
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                status = "timeout"
        text = (output / "log").read_text(errors="replace")
        lines = [line for line in text.splitlines() if line.strip()] or [""]
        skipped = int((re.findall(r"skipped=(\d+)", text) or [0])[-1])
        if status == "pass" and skipped and re.search(rf"^Ran {skipped} tests?\b", text, re.M):
            status = "skip"
        return {"status": status, "seconds": round(time.monotonic() - started, 1), "skipped": skipped, "last": lines[-1][:200]}


def regressions(before, after):
    return [test for test, old in before.items() if old["status"] == "pass" and after.get(test, {}).get("status") != "pass"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help="only tests whose path contains one of these")
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare", type=Path, help="fail only for tests that passed there and do not pass now")
    parser.add_argument("--no-desktop", action="store_true", help="leave out the tests that draw, which need a GPU to be meaningful")
    parser.add_argument("--timeout", type=int, default=600)
    options = parser.parse_args()
    if options.output.resolve().is_relative_to(REPO):
        parser.error("--output must be outside the repository")
    baseline = json.loads(options.compare.read_text()) if options.compare else {}

    def selected(tests):
        return {test: tests[test] for test in tests if not options.names or any(name in test for name in options.names)}

    files = subprocess.run(["git", "-C", str(REPO), "ls-files", "--", *(f":(glob){pattern}" for pattern in PATTERNS)],
                           capture_output=True, text=True, check=True).stdout.split()
    tests = selected(dict.fromkeys(file for file in files if Path(file).suffix in RUNNERS) | NIX_CHECKS)
    suite = Suite(options)
    results = {}
    with ThreadPoolExecutor(PLAIN) as plain, ThreadPoolExecutor(COMPOSITORS) as compositors:
        running = {}
        for test in tests:
            draws, desktop = suite.needs(test)
            if draws and options.no_desktop:
                continue
            running[(compositors if draws else plain).submit(suite.run, test, draws, desktop)] = test
        for done in as_completed(running):
            result = results[running[done]] = done.result()
            print(f"{result['status']:8}{result['seconds']:7}s  {running[done]}", flush=True)
            (suite.output / "results.json").write_text(json.dumps(dict(sorted(results.items())), indent=1) + "\n")
    print(dict(Counter(result["status"] for result in results.values())))
    broken = regressions(selected(baseline), results)
    for test in broken:
        print(f"REGRESSION {test}: {results.get(test, {}).get('last', 'missing')}")
    if SHORT_ON_MEMORY.is_set():
        sys.exit("Stopped: less than 3 GB of memory available")
    failed = [test for test, result in results.items() if result["status"] not in ("pass", "skip")]
    sys.exit(bool(broken if options.compare else failed))


if __name__ == "__main__":
    main()
