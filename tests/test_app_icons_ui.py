"""Exercise the assembled Settings page with isolated desktop entries and preferences."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

import private_screen

SOURCE = os.environ.get("QI_SETTINGS_SOURCE") or os.environ.get("QUICKINTOSH_TEST_SOURCE")
PROBE = """
  function locate(item:var,name:string):var {
   if(item.objectName===name)return item
   for(const child of item.children || []){
    const hit=locate(child,name)
    if(hit)return hit
   }
   return null
  }
 IpcHandler{
  function openIcons():void {
   ShellConfig.options.general.language="pt_BR"
   ShellConfig.options.appearance.scrollbarVisibility="always"
   locate(loader.item,"app-icons-navigation").activated()
  }
  function filterIcons(query:string):void{locate(loader.item,"app-icons-search").text=query}
  function inspectIcons():string {
   const list=locate(loader.item,"app-icons-list")
   const app=loader.item.entries.find(e=>e.key==="app:org.test.alpha")
   const qt=loader.item.entries.find(e=>e.key==="app:qt6ct")
   const calculators=loader.item.entries.filter(e=>e.key.endsWith(".calculator")).map(e=>e.name)
   return JSON.stringify({calculators,qt:IconResolver.forApp(qt.entry),count:list.count,icon:LayeredIcons.customIcon("org.test.Alpha.desktop"),
    other:LayeredIcons.customIcon("org.test.beta"),preview:IconResolver.forApp(app.entry),
    dock:DockIcons.overrideFor(app.id),notice:LayeredIcons.notificationIcon({desktopEntry:app.id}),
    saved:ShellConfig.options.appearance.applicationIcons,problem:loader.item.problem})
  }
  function changeIcon(path:string):void {
   if(path!=="restore")loader.item.importPicture("app:org.test.alpha",path)
   else loader.item.save("app:org.test.alpha","")
  }
"""

@unittest.skipUnless(SOURCE and private_screen.AVAILABLE, "requires an assembled shell, qs, sway and grim")
class AppIcons(unittest.TestCase):
    def test_search_import_restart_restore(self):
        source = Path(SOURCE)
        with tempfile.TemporaryDirectory(prefix="qi-icons-") as temp:
            home = Path(temp)
            qa = home / "qa"
            qa.mkdir()
            for item in source.iterdir():
                if item.name != "settings.qml":
                    (qa / item.name).symlink_to(item)
            qml = (source / "settings.qml").read_text()
            qml = qml.replace("import qs.services\n", "import qs.services\nimport qs.tahoedock\n", 1)
            (qa / "settings.qml").write_text(qml.replace(" IpcHandler{", PROBE, 1))
            apps = home / "data/applications"
            apps.mkdir(parents=True)
            for key in ["Alpha", "Beta", *range(15)]:
                (apps / f"org.test.{key}.desktop").write_text(
                    f"[Desktop Entry]\nType=Application\nName=Teste Ágil {key}\nExec=/bin/true\n"
                    f"Icon={source}/assets/icons/finder.png\n")
            for app_id, name, icon in [
                ("qt6ct", "Qt6 Settings", "preferences-desktop-theme"),
                ("org.gnome.Calculator", "Calculadora", "org.gnome.Calculator"),
                ("org.quickintosh.Calculator", "Calculator", "accessories-calculator"),
            ]:
                (apps / f"{app_id}.desktop").write_text(
                    f"[Desktop Entry]\nType=Application\nName={name}\nExec=/bin/true\nIcon={icon}\n")
            with private_screen.PrivateScreen(home, "1100x820", {
                "QT_QUICK_BACKEND":"software", "XDG_DATA_DIRS":str(apps.parent)
            }) as screen:
                def call(*args):
                    return screen.ipc("settingsWindow", *args)

                def wait(predicate):
                    for _ in range(80):
                        if predicate():
                            return
                        time.sleep(.1)
                    self.fail((home / "qs.log").read_text()[-3000:])

                def state():
                    return json.loads(call("inspectIcons") or "{}")

                def start():
                    process = screen.shell(qa / "settings.qml")
                    wait(lambda: json.loads(call("state") or "{}").get("loaded"))
                    call("navigate", "appearance")
                    wait(lambda: json.loads(call("state"))["page"] == "appearance")
                    call("openIcons")
                    wait(lambda: json.loads(call("state"))["page"] == "app-icons")
                    return process

                process = start()
                wait(lambda: state().get("count", 0) >= 22)
                self.assertCountEqual(state()["calculators"], ["Calculadora (GNOME)", "Calculadora (Quickintosh)"])
                self.assertTrue(state()["qt"].endswith("/settings-png/appearance.png"), state()["qt"])
                for query, count in [("agil", 17), ("org.test.alpha", 1), ("nonexistent-id", 0)]:
                    call("filterIcons", query)
                    self.assertEqual(state()["count"], count)
                call("filterIcons", "alpha")
                call("changeIcon", str(source / "assets/icons/settings-png/tahoe-appearance.png"))
                wait(lambda: "512" in state().get("problem", ""))
                self.assertFalse(state()["icon"])
                call("changeIcon", str(source / "assets/icons/settings-png/appearance.png"))
                wait(lambda: state().get("icon"))
                saved = state()
                self.assertEqual(saved["icon"], saved["preview"])
                self.assertEqual(saved["icon"], saved["dock"])
                self.assertEqual(saved["icon"], saved["notice"])
                self.assertFalse(saved["other"])
                config = home / ".config/quickintosh/shell-config.json"
                wait(lambda: json.loads(config.read_text())["appearance"].get("applicationIcons") == saved["saved"])
                call("changeIcon", str(source / "assets/icons/finder.png"))
                wait(lambda: state().get("icon") and state()["icon"] != saved["icon"])
                saved = state()
                wait(lambda: json.loads(config.read_text())["appearance"].get("applicationIcons") == saved["saved"])
                process.terminate()
                process.wait(timeout=5)
                start()
                wait(lambda: state().get("icon") == saved["icon"])
                if os.environ.get("QI_ICON_CAPTURE"):
                    time.sleep(.5)
                    screen.capture(os.environ["QI_ICON_CAPTURE"])
                call("changeIcon", "restore")
                wait(lambda: state().get("saved") == {} and not state()["icon"])
                self.assertNotEqual(state()["preview"], saved["icon"])
                self.assertFalse(state()["dock"])
                self.assertFalse(state()["notice"])


if __name__ == "__main__":
    unittest.main()
