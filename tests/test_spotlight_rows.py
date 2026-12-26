"""What Spotlight answers to each query, what choosing an answer runs, and which processes it keeps.

The real window on a private compositor, with synthetic applications, files and programs. The
answers are in fixtures/spotlight_rows.json; every run leaves the ones it saw in the output directory.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import unittest

import test_spotlight_reopen as launcher

HERE = Path(__file__).parent
OUTPUT = Path(os.getenv("QUICKINTOSH_REVIEW_DIR", "/tmp"))
APPLICATIONS = {"terminal": ("Terminal", "System;"), "text-editor": ("Text Editor", "Utility;"), "mail": ("Mail", "Network;Email;"),
                "map": ("Map", "Graphics;"), "chat": ("Chat", "Network;Chat;"), "film": ("Film", "AudioVideo;Video;"),
                "unsorted": ("Unsorted", ""), "org.quickintosh.QuickGaming": ("QuickGaming", "Game;")}
PROGRAMS = ("launch", "xdg-open", "wl-copy", "hyprlock", "systemctl", "foot")
# Section first, then the text typed in it.
QUERIES = [("search", text) for text in (
               "m", "term", "TERM", "ma", "it's", "cafe", "zzz", "lock", "game", "quick gaming", "screenshot",
               "125 * 8", "2+", "sqrt(16)+pi", "12", "1/0", "backup", "  ")]
QUERIES += [("actions", text) for text in (
               ">", ">=2+3", ">calc 2^10", ">calc ", ">=(", ">?tea cups", ">search it's", ">~", ">wall blue", ">wall zzz", ">wallpaper",
               ">:grinning", ">emoji zzz", ">$echo 'a b'", ">sh", ">sh ", ">+buy milk", ">todo ", ">lock", ">CAPTURE", ">backup",
               ">zzz", ">s", ">Calc 1")]
NASTY = """it's "q" $(touch ~/pasted) `id` \\ é"""
TERMINAL_SCRIPT = f"""#!/usr/bin/env bash
sudo true {NASTY}
status=$?
echo
if [ $status -eq 0 ]; then echo '[terminé]'; else echo "[erreur, code $status]"; fi
read -p 'Appuyez sur Entrée pour fermer'
"""


@unittest.skipUnless(all([launcher.SOURCE, launcher.QS, launcher.RUNTIME, launcher.SOCKET, launcher.SIGNATURE]),
                     "requires private compositor")
class Rows(unittest.TestCase):
    maxDiff = None

    def populate(self, home):
        """A home whose applications, files and programs are known."""
        (programs := home / "bin").mkdir()
        self.log = home / "calls"
        self.log.touch()
        for name in PROGRAMS:
            (programs / name).write_text(f"""#!/usr/bin/env python3
import json, os, sys
call = [{name!r}, *sys.argv[1:]]
if call[0] == "wl-copy" and len(call) == 1: call.append("< " + sys.stdin.read())
if call[0] == "foot": call.append(open(sys.argv[2]).read())
os.write(os.open({str(self.log)!r}, os.O_WRONLY | os.O_APPEND), (json.dumps(call) + "\\n").encode())
""")
        real = shutil.which("find")
        (programs / "find").write_text(f"""#!/bin/sh
case "$*" in *-mmin*) echo '["find", "recent"]' ;; *'%T@'*) echo '["find", "all"]' ;; *) echo '["find", "actions"]' ;; esac >> {self.log}
exec {real} "$@"
""")
        entries = home / "data/applications"
        entries.mkdir(parents=True)
        for key, (name, categories) in APPLICATIONS.items():
            (entries / f"{key}.desktop").write_text(
                f"[Desktop Entry]\nType=Application\nName={name}\nExec={programs}/launch {key}\nIcon={key}\nCategories={categories}\n")
        documents = home / "Documents"
        documents.mkdir()
        self.files = [documents / name for name in ("Café menu.txt", "it's.pdf", "map.png", "clip.mp4", "archive.tar.gz", "noextension")]
        for file in self.files:
            file.write_text("x")
        actions = home / ".config/quickintosh/spotlight/actions"
        actions.mkdir(parents=True)
        (actions / "Backup Now.sh").write_text(f"#!/bin/sh\necho '[\"backup\"]' >> {self.log}\n")
        (actions / "notes.txt").write_text("not executable")
        wallpapers = home / "Pictures/Wallpapers"
        wallpapers.mkdir(parents=True)
        for name in ("Blue.jpg", "Green.jpg"):
            shutil.copyfile(Path(launcher.SOURCE) / "assets/wallpapers/daniel-leone.jpg", wallpapers / name)
        self.index = home / ".cache/quickintosh/spotlight_file_index.txt"
        self.index.parent.mkdir(parents=True)
        self.index.write_text("".join(f"{file}\n" for file in self.files))
        self.usage = home / ".cache/quickshell/spotlight_app_usage.json"
        self.usage.parent.mkdir(parents=True)
        self.usage.write_text('{"Text Editor":2}')
        self.tasks = self.usage.with_name("spotlight_todos.json")
        self.tasks.write_text('[{"id":2,"text":"Water plants","done":false},{"id":1,"text":"Old","done":true}]')
        for file in [*programs.iterdir(), actions / "Backup Now.sh"]:
            file.chmod(0o700)

    @contextmanager
    def spotlight(self, prepare=lambda: None):
        with launcher.SpotlightReopen().launcher() as (app, env):
            self.home = app.parent
            self.populate(self.home)
            prepare()
            (app / "shell.qml").write_text((HERE / "fixtures/spotlight_rows.qml").read_text())
            env.update(PATH=f"{self.home}/bin:{env['PATH']}", XDG_DATA_DIRS=f"{self.home}/data")
            self.command, self.environment = [launcher.QS, "-p", str(app)], env
            with (OUTPUT / f"{self.id().split('.')[-1]}.log").open("w") as stream:
                self.shell = subprocess.Popen(self.command, env=env, stdout=stream, stderr=stream)
            try:
                self.state(visible=False)
                yield
                self.assertNotRegex(Path(stream.name).read_text(), r"(?:ReferenceError|TypeError|Binding loop|Unable to assign)")
            finally:
                self.shell.terminate()
                self.shell.wait(timeout=6)

    def call(self, *arguments):
        return subprocess.check_output([*self.command, "ipc", "call", "rows", *arguments], env=self.environment,
                                       text=True, timeout=15, stderr=subprocess.DEVNULL)

    def until(self, check, message=""):
        value = None
        for _ in range(100):
            self.assertIsNone(self.shell.poll(), "Spotlight ended")
            try:
                if value := check():
                    return value
            except (ValueError, OSError, subprocess.CalledProcessError):
                pass
            time.sleep(.06)
        self.fail(f"{message}: {value}")

    def state(self, **expected):
        seen = {}

        def matches():
            seen.update(json.loads(self.call("state")))
            return seen and all(seen.get(key) == value for key, value in expected.items())
        try:
            self.until(matches)
        except AssertionError:
            self.fail(f"{expected} vs {seen}")
        return seen

    def calls(self, *ignored):
        lines = [json.loads(line) for line in self.log.read_text().splitlines()]
        return [line for line in lines if line[0] not in ignored]

    def expect_call(self, *call):
        self.until(lambda: list(call) in self.calls(), f"{call} is not among {self.calls()}")
        self.log.write_text("")

    def open(self, action="spotlight"):
        if not json.loads(self.call("state")).get("visible"):
            time.sleep(.2)  # The hidden window prepares Applications after closing.
        self.call("request", action)
        self.state(visible=True, opaque=True)

    def ask(self, text):
        self.call("query", text)
        # Files are searched after a pause, in another process.
        time.sleep(.3)
        rows = json.loads(self.call("rows"))
        for row in rows:
            if "thumb" in row:
                row["thumb"] = bool(row["thumb"])
        return json.loads(json.dumps(rows, ensure_ascii=False).replace(str(self.home), "~"))

    def choose(self, text, position=0):
        self.open()
        self.ask(text)
        self.log.write_text("")
        for index in range(position):
            self.call("key", "Down", "false")
        self.state(index=position)
        self.call("key", "Return", "false")

    def picture(self, name):
        time.sleep(.5)
        subprocess.run(["grim", str(OUTPUT / f"{name}.png")], env=self.environment, check=True)

    def test_first_emoji_query(self):
        with self.spotlight():
            self.open()
            expected = json.loads((HERE / "fixtures/spotlight_rows.json").read_text())
            self.assertEqual(self.ask(">:grinning"), expected[">:grinning"]["rows"])
            self.assertEqual(len(self.ask(">:cat")), 7)

    def test_answers(self):
        with self.spotlight():
            self.open()
            self.until(lambda: json.loads(self.call("state"))["wallpapers"] == 2, "wallpapers")
            seen = {}
            for section, text in QUERIES:
                rows = self.ask(text)
                state = self.state(section=section, text=text)
                seen[text] = {"hint": state["hint"], "label": state["label"], "rows": rows}
            self.call("option", "sources.files", "false")
            self.call("option", "sources.webSearch", "false")
            self.call("option", "disabledActions", ' ["Lock"]')  # The space keeps the IPC client from splitting the list.
            self.call("option", "aliases.calc", '"#"')
            for text in ("map", "lock", ">lock", ">#1+1", ">=1+1"):
                seen["limited " + text] = self.ask(text)
            self.call("language", "es")
            for text in ("map", ">CAPTURE", ">reboot"):
                seen["Spanish " + text] = self.ask(text)
            for name in ("applications", "actions"):
                self.call("option", f"sources.{name}", "false")
            seen["nothing"] = self.ask("map")
            (OUTPUT / "spotlight_rows.json").write_text(json.dumps(seen, indent=1, ensure_ascii=False) + "\n")
            expected = json.loads((HERE / "fixtures/spotlight_rows.json").read_text())
            self.assertEqual(list(seen), list(expected))
            for query, answer in expected.items():
                with self.subTest(query=query):
                    self.assertEqual(seen[query], answer)

    def test_sections(self):
        with self.spotlight():
            self.open("applications")
            names = [row["name"] for row in self.ask("")]
            self.assertEqual(names, ["Text Editor", "Chat", "Film", "Mail", "Map", "QuickGaming", "Terminal", "Unsorted"])
            categories = {row["name"]: row["_category"] for row in self.ask("")}
            self.assertEqual(categories, {"Text Editor": "Utilitaires", "Chat": "Social media", "Film": "Video", "Mail": "Internet",
                                          "Map": "Graphisme", "QuickGaming": "Jeux", "Terminal": "System", "Unsorted": "Other"})
            self.assertEqual([row["name"] for row in self.ask("ma")], ["Mail", "Map"])
            self.call("query", "")
            self.call("key", "2", "true")
            self.state(section="files", count=len(self.files))
            self.assertEqual([(row["name"], row["_section"], row["icon"], row["isImage"], row["isVideo"]) for row in self.ask("")], [
                ("Café menu.txt", "Suggestions", "text-x-generic", False, False), ("it's.pdf", "Suggestions", "application-pdf", False, False),
                ("map.png", "Suggestions", "image-x-generic", True, False), ("clip.mp4", "Suggestions", "video-x-generic", False, True),
                ("archive.tar.gz", "Suggestions", "text-x-generic", False, False), ("noextension", "Suggestions", "text-x-generic", False, False)])
            self.assertEqual([row["name"] for row in self.ask("cafe")], ["Café menu.txt"])

    def test_keyboard(self):
        with self.spotlight():
            self.open()
            self.ask("m")
            count = self.state(index=0)["count"]
            self.assertGreater(count, 4)
            self.call("key", "Up", "false")
            self.state(index=0)
            for position in range(1, count + 1):
                self.call("key", "Down", "false")
                self.state(index=min(position, count - 1))
            self.ask("te")
            self.state(index=0, label="Open")
            self.call("key", "Tab", "false")
            self.state(text="Text Editor")
            self.ask(">ca")
            self.state(hint="lc ")
            self.call("key", "Tab", "false")
            self.state(text=">calc ", hint="", section="actions")
            self.call("key", "Escape", "false")
            self.state(section="", text="")
            self.choose(">", 1)
            self.state(text=">search ", visible=True)
            self.call("key", "Escape", "false")
            self.call("key", "Escape", "false")
            self.state(visible=False)

    def test_buttons(self):
        """The four buttons that part from the bar."""
        with self.spotlight():
            for number, (section, title) in enumerate({"applications": "Applications", "files": "Files", "actions": "Actions",
                                                       "clipboard": "Clipboard"}.items()):
                self.open()
                self.call("split", "true")
                self.state(split=1, section="", placeholder="Spotlight Search")
                x = 1168 + 68 * number
                self.call("point", str(x), "232")
                self.state(placeholder=title)
                self.call("click", str(x), "232")
                self.state(section=section, split=0)
                self.call("point", "5", "5")  # The window stays, and with it what the pointer is over.
                self.call("close")
                self.state(visible=False)

    def test_choosing(self):
        with self.spotlight():
            self.open()
            self.state(wallpapers=2)
            self.choose("terminal")
            self.expect_call("launch", "terminal")
            self.state(visible=False, recent=["terminal"])
            self.choose("it's")
            self.expect_call("xdg-open", str(self.files[1]))
            self.state(visible=False)
            self.choose(">?" + NASTY)
            self.expect_call("xdg-open", "https://search.brave.com/search?q="
                             "it's%20%22q%22%20%24(touch%20~%2Fpasted)%20%60id%60%20%5C%20%C3%A9")
            self.choose(">=1200/7")
            self.expect_call("wl-copy", "171.428571429")
            self.choose(">:grinning")
            self.expect_call("wl-copy", "< 😀")
            self.choose(">lock")
            self.expect_call("hyprlock")
            self.choose(">sleep")
            self.expect_call("systemctl", "suspend")
            self.choose(">backup")
            self.until(lambda: not json.loads(self.call("state"))["visible"], "closed")
            self.choose(">reboot")
            self.state(visible=False, power="reboot")

            self.choose(">$printf '%s|' " + "'a  b' \"$HOME\"; echo oops >&2")
            self.state(visible=True, shell=True)
            self.picture("shell-output")
            self.call("click", "1183", "282")
            self.expect_call("wl-copy", f"< a  b|{self.home}|\n\n--- erreurs ---\noops\n")
            self.call("click", "1249", "282")
            self.state(visible=True, shell=False)
            self.call("query", ">$echo again")
            self.call("key", "Return", "false")
            self.state(shell=True)
            self.call("query", ">$true")
            self.state(shell=False)
            self.call("close")
            self.choose(">$sudo true " + NASTY)
            script = self.until(lambda: [call for call in self.calls() if call[0] == "foot"], "terminal")[0]
            self.assertEqual(script[1:3], ["-e", str(self.home / ".cache/quickshell/spotlight_shell_run.sh")])
            self.assertEqual(script[3], TERMINAL_SCRIPT)
            self.state(visible=False)
            self.assertFalse((self.home / "pasted").exists())

            self.choose(">+" + NASTY)
            self.state(visible=False)
            self.until(lambda: json.loads(self.tasks.read_text())[0]["text"] == NASTY, "task")
            self.choose(">todo ", 1)
            self.until(lambda: json.loads(self.tasks.read_text())[1] == {"id": 2, "text": "Water plants", "done": True}, "done")
            self.state(visible=True)
            self.choose(">todo ", 2)
            self.until(lambda: len(json.loads(self.tasks.read_text())) == 2, "removed")

            self.choose(">empty")
            self.state(visible=True)
            self.call("close")
            self.state(visible=False)
            self.choose(">clipboard")
            self.state(visible=True, section="clipboard")

    def test_wallpapers(self):
        with self.spotlight():
            self.open()
            blue, green = (str(self.home / f"Pictures/Wallpapers/{name}.jpg") for name in ("Blue", "Green"))
            before = self.state(wallpapers=2, preview="")["wallpaper"]
            self.ask(">~")
            self.state(preview=blue, wallpaper=before)
            self.call("key", "Down", "false")
            self.state(preview=green, wallpaper=before)
            self.call("query", "m")
            self.state(preview="")
            self.choose(">wall green")
            self.state(visible=False, preview="", wallpaper=green, video="")
            # The current one is never the next random one.
            for expected in (blue, green, blue):
                self.choose(">random")
                self.state(visible=False, wallpaper=expected)

    def test_usage(self):
        with self.spotlight():
            for _ in range(3):
                self.choose("terminal")
                self.expect_call("launch", "terminal")
                self.state(visible=False)
            self.choose("mail")
            self.expect_call("launch", "mail")
            self.state(visible=False, recent=["mail", "terminal"])
            time.sleep(.3)
            self.assertEqual(self.usage.read_text(), '{"Text Editor":2,"Terminal":3,"Mail":1}')
            self.open("applications")
            self.assertEqual([row["name"] for row in self.ask("")][:4], ["Terminal", "Text Editor", "Mail", "Chat"])
            self.call("option", "usageReset", "1")
            self.until(lambda: not self.usage.exists(), "usage removed")
            self.assertEqual([row["name"] for row in self.ask("")][:3], ["Chat", "Film", "Mail"])

    def workers(self, name):
        found = []
        for process in Path("/proc").glob("[0-9]*"):
            try:
                if name in (process / "cmdline").read_text() and self.shell.pid == int((process / "stat").read_text().rsplit(")", 1)[1].split()[1]):
                    found.append(process.name)
            except OSError:
                pass
        return found

    def test_processes(self):
        with self.spotlight():
            self.until(lambda: ["find", "actions"] in self.calls(), "actions")
            time.sleep(1)
            self.assertEqual(self.calls(), [["find", "actions"]], "A stored index needs no scan")
            self.open()
            time.sleep(.3)
            self.assertEqual(self.workers("spotlight_search.py"), [])
            self.ask("cafe")
            search = self.workers("spotlight_search.py")
            self.assertEqual(len(search), 1)
            self.ask("map")
            self.call("close")
            self.state(visible=False)
            self.open()
            self.ask("it's")
            self.assertEqual(self.workers("spotlight_search.py"), search)
            self.log.write_text("")
            new = self.home / "Documents/Brand new.txt"
            new.write_text("x")
            self.choose(">reindex")
            self.until(lambda: str(new) in self.index.read_text(), "index")
            self.assertEqual(self.calls("find"), [])
            self.assertEqual(self.calls().count(["find", "all"]), 1)
            self.open()
            self.assertEqual([row["title"] for row in self.ask("brand new")], ["Brand new.txt", "Search 'brand new'"])
        self.assertEqual([p for p in search if Path("/proc", p).exists()], [])

    def test_first_scan(self):
        with self.spotlight(prepare=lambda: self.index.unlink()):
            self.until(self.index.exists, "index")
            self.until(lambda: str(self.files[0]) in self.index.read_text(), "files")
            self.assertEqual(self.calls().count(["find", "all"]), 1)
            self.open("files")
            self.until(lambda: any(row["name"] == "map.png" for row in self.ask("")), "listed")

    def test_pictures(self):
        """Only taken, for comparing two builds by eye or by pixel."""
        with self.spotlight():
            time.sleep(1)
            self.picture("closed")
            self.open()
            self.state(wallpapers=2)
            self.picture("open")
            self.call("split", "true")
            self.state(split=1)
            self.picture("split")
            self.call("split", "false")
            self.call("request", "ask")
            self.picture("compact")
            for name, text in {"results": "ma", "calculator": "125 * 8", "prefixes": ">s", "emoji": ">:cat", "wallpapers": ">~", "tasks": ">todo "}.items():
                self.ask(text)
                self.picture(name)
            self.call("query", "")
            for number, name in enumerate(("applications", "files", "actions", "clipboard"), 1):
                self.call("key", str(number), "true")
                self.state(section=name)
                self.picture(f"browse-{name}")


if __name__ == "__main__":
    unittest.main()
