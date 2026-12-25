"""Files that appear in the home folder must not make the shell reload its applications.

Claude Code, for one, replaces ~/.claude.json all the time; each time froze the whole shell for 12 seconds.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
COMPONENT = "ui/topbar/statusarea/spotlight/InstalledApplications.qml"
SHELL = """import QtQuick
import Quickshell
ShellRoot {
    InstalledApplications { onEntriesChanged: console.log("SPOTLIGHT", entries.map(entry => entry.id).join(",")) }
    Connections { target: DesktopEntries.applications; function onValuesChanged() { console.log("STEP") } }
    Timer { interval: 300; running: true; onTriggered: console.log("READY", DesktopEntries.applications.values.length) }
}
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class DesktopEntryRescan(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name) / "home"
        self.applications = self.home / ".local/share/applications"
        self.applications.mkdir(parents=True)
        # Enough for the order of a hash table to differ from one scan to the next.
        self.names = [f"app{i:03}" for i in range(160)]
        for name in self.names:
            self.install(self.applications, name)
        # A profile that is replaced as a whole, as Nix and Flatpak do.
        self.first, self.second = self.home.parent / "first", self.home.parent / "second"
        for profile, name in ((self.first, "old"), (self.second, "new")):
            (profile / "share/applications").mkdir(parents=True)
            self.install(profile / "share/applications", name)
            # An application installed twice: its entry is replaced during every scan.
            self.install(profile / "share/applications", "app050")
        self.profile = self.home.parent / "profile"
        self.profile.symlink_to(self.first)
        self.later = self.home.parent / "later/share"  # Does not exist yet.

        app = Path(directory.name) / "app"
        app.mkdir()
        (app / "InstalledApplications.qml").write_bytes((Path(SOURCE) / COMPONENT).read_bytes())
        (app / "shell.qml").write_text(SHELL)
        runtime = Path(directory.name) / "runtime"
        runtime.mkdir(mode=0o700)
        self.log = Path(directory.name) / "log"
        environment = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.home / ".local/share"),
                           XDG_DATA_DIRS=f"{self.profile}/share:{self.later}", XDG_RUNTIME_DIR=str(runtime),
                           QT_QPA_PLATFORM="offscreen", QT_LOGGING_RULES="quickshell.desktopentry.debug=true")
        for name in ("DISPLAY", "WAYLAND_DISPLAY"):
            environment.pop(name, None)
        with self.log.open("w") as log:
            shell = subprocess.Popen([QS, "-p", str(app)], env=environment, stdout=log, stderr=log)
        self.addCleanup(shell.wait, 20)
        self.addCleanup(shell.terminate)
        self.wait_for("READY 161", self.log.read_text)

    def install(self, folder, name):
        (folder / f"{name}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={name}\nExec=true\n")

    def wait_for(self, text, read):
        deadline = time.monotonic() + 15
        while text not in read():
            self.assertLess(time.monotonic(), deadline, f"{text} is missing from:\n{read()[-3000:]}")
            time.sleep(.05)

    def after(self, change):
        """What the shell logs because of a change."""
        start = len(self.log.read_text())
        change()
        time.sleep(1.5)
        return self.log.read_text()[start:]

    def spotlight(self, log):
        return [line.split("SPOTLIGHT ")[1].strip().split(",") for line in log.splitlines() if "SPOTLIGHT " in line]

    def test_other_files_next_to_the_folders_change_nothing(self):
        def save():
            for _ in range(3):
                temporary = self.home / ".settings.json.tmp"
                temporary.write_text("{}")
                temporary.rename(self.home / ".settings.json")
                time.sleep(.2)
        log = self.after(save)
        self.assertNotIn("full rescan", log)
        self.assertNotIn("STEP", log)

    def test_a_rescan_leaves_unchanged_applications_in_place(self):
        log = self.after(lambda: (self.applications / "mimeinfo.cache").write_text("[MIME Cache]\n"))
        self.assertIn("full rescan", log)
        self.assertLessEqual(log.count("STEP"), 2)  # Only the application that is installed twice.
        self.assertLessEqual(len(self.spotlight(log)), 1)

    def test_a_new_and_a_removed_application_arrive_once(self):
        log = self.after(lambda: self.install(self.applications, "app0005"))
        self.assertLessEqual(log.count("STEP"), 3)
        self.assertEqual(self.spotlight(log), [sorted([*self.names, "app0005", "old"])])
        log = self.after((self.applications / "app0005.desktop").unlink)
        self.assertEqual(self.spotlight(log), [sorted([*self.names, "old"])])

    def test_a_replaced_profile_is_noticed_and_watched(self):
        def replace():
            link = self.home.parent / "next"
            link.symlink_to(self.second)
            link.rename(self.profile)
        self.assertEqual(self.spotlight(self.after(replace)), [sorted([*self.names, "new"])])
        log = self.after(lambda: self.install(self.second / "share/applications", "newer"))
        self.assertEqual(self.spotlight(log), [sorted([*self.names, "new", "newer"])])

    def test_a_folder_that_is_deleted_and_made_again_is_watched(self):
        def remove():
            for file in self.applications.iterdir():
                file.unlink()
            self.applications.rmdir()
        self.assertEqual(self.spotlight(self.after(remove))[-1], ["app050", "old"])
        self.after(self.applications.mkdir)
        log = self.after(lambda: self.install(self.applications, "back"))
        self.assertEqual(self.spotlight(log), [["app050", "back", "old"]])

    def test_a_folder_that_appears_level_by_level_is_noticed(self):
        for folder in (self.later.parent, self.later, self.later / "applications"):
            self.after(folder.mkdir)
        log = self.after(lambda: self.install(self.later / "applications", "late"))
        self.assertEqual(self.spotlight(log), [sorted([*self.names, "late", "old"])])


if __name__ == "__main__":
    unittest.main()
