"""Run with QUICKINTOSH_CONTROLLERS set to the built manager for private IPC tests."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

modules = Path(__file__).resolve().parents[1]/"modules/quickintosh"
sys.path[:0] = [str(modules/"dock"), str(modules/"gaming/library")]
import games
import providers
import editor
sys.path.insert(0,str(modules.parents[1]/"tools"))
import controller_report
import controller_profiles
sys.path.insert(0,str(modules/'controllers'))
import controller_files
sys.path.insert(0,str(modules/"controllers/backends"))
sys.path.insert(0,str(modules/"controllers/native"))
import mappings


class Library(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        env = patch.dict(os.environ, {"HOME":directory.name, "XDG_CONFIG_HOME":directory.name,
            "XDG_STATE_HOME":str(self.home/"state"), "XDG_DATA_HOME":directory.name,
            "XDG_DATA_DIRS":directory.name})
        env.start()
        self.addCleanup(env.stop)
        self.config = self.home/"quickintosh/games.json"
        self.config.parent.mkdir()

    def test_navigation_profile(self):
        profile = dict(version=1,threshold=58,swap=True,invert=False)
        self.assertEqual(controller_profiles.extract(dict(profile,model="private")),profile)
        for invalid in [dict(threshold=0),dict(swap="true"),dict(invert=1),
                        dict(version=True),dict(version=2),dict(argv=["command"])]:
            with self.assertRaises(ValueError):
                controller_profiles.validate({**profile, **invalid})

    def test_console_profile_roundtrip(self):
        profile = controller_profiles.upgrade(controller_profiles.DEFAULT, "Console")
        values = profile["values"]
        self.assertEqual(controller_profiles.extract(values, True, "Console"), profile)
        values.update(doubleTapMs=440, holdMs=900, sequential=True, doubleForHold=False)
        self.assertEqual(controller_profiles.extract(values, True, "Console"), profile)
        for fields in ({"holdMs": 299}, {"holdMs": 1601}, {"doubleTapMs": 149}, {"doubleTapMs": 651},
                       {"sequential": 0}, {"doubleForHold": "no"}, {"holdMs": False}, {"doubleTapMs": "260"}):
            with self.assertRaises(ValueError):
                controller_profiles.validate(dict(profile, values={**values, **fields}))
        profile["values"]["bindings"] = {str(i): {"tap": 114+i} for i in range(7)}
        profile["values"]["motionSettings"] = {
            **profile["values"]["motionSettings"], "touchGain": 180, "invertX": True,
            "scroll": False, "gestures": {"tap": 0, "two": 1, "right": 118, "left": 120}}
        profile["values"]["lighting"] = {
            **profile["values"]["lighting"], "mode": "color", "color": "#2300AF", "indicators": False, "lowBattery": True}
        path = self.home / "Console.json"
        controller_files.transfer("export", path, profile)
        self.assertEqual(controller_files.transfer("import", path, {}), profile)
        for key in ("indicators", "lowBattery", "unknown"):
            values = profile["values"]
            with self.assertRaises(ValueError):
                controller_profiles.validate(dict(profile, values=dict(values, lighting={**values["lighting"], key: 1})))
        for extra in ({"tap": 121}, {"double": True}, {"hold": 103}):
            with self.assertRaises(ValueError):
                controller_profiles.validate(dict(profile, values=dict(profile["values"], bindings={"2": extra})))
        for extra in ({"scroll": 1}, {"touchGain": 301}, {"invertX": 1}, {"gestures": {"unknown":0}},
                      {"gestures": {"two":121}}, {"gestures": {"tap":103}}, {"gestures": {"up":False}}):
            values = profile["values"]
            with self.assertRaises(ValueError):
                controller_profiles.validate(dict(profile, values=dict(values, motionSettings={**values["motionSettings"], **extra})))

    def test_profile_files(self):
        path=self.home/"Response.json"
        path.write_text(json.dumps(dict(version=1,threshold=65,swap=True,invert=False)))
        current=controller_files.transfer("import",path,{})
        self.assertEqual(current["version"],3)
        self.assertEqual(current["name"],"Response")
        self.assertEqual(current["values"]["threshold"],65)
        self.assertNotIn("device",current)
        current["values"]["bindings"]={str(i):{"hold":2,"double":3,"tap":i%15,"with":(i+1)%26,
                                            "chord":1,"layer":11} for i in range(26)}
        current["values"]["calibration"]={**current["values"]["calibration"],
            "tuning":[dict(inner=5,outer=10,gain=115,noise=3,radial=True,invertX=True,invertY=False,
                          exponential=False,custom=True,points=[20,45,80]) for _ in range(4)]}
        controller_files.transfer("export",path,current)
        self.assertLess(path.stat().st_size,8192)
        self.assertEqual(path.stat().st_mode&0o077,0)
        self.assertEqual(controller_files.transfer("import",path,{}),current)
        other=self.home/"link.json"
        other.symlink_to(path)
        for operation in ("import","export"):
            with self.assertRaises(ValueError):
                controller_files.transfer(operation,other,current)
        initial=path.read_bytes()
        for fields in [dict(bindings={"0":{"tap":999}}),dict(bindings={"1":{"with":1,"chord":2}}),
                       dict(bindings={"2":{"hold":103}}),dict(argv=["ls"]),dict(repeatDelay=True),
                       dict(motionSettings={**controller_profiles.EXTRA["motionSettings"],"bias":[0,0,float("nan")]}),
                       dict(lighting={**controller_profiles.EXTRA["lighting"],"color":"bad data"})]:
            with self.assertRaises(ValueError):
                controller_files.transfer("export",path,{**current,"values":{**current["values"],**fields}})
        self.assertEqual(initial,path.read_bytes())
        current["values"]["calibration"]["tuning"][1]["points"]=[70,30,80]
        with self.assertRaises(ValueError):
            controller_profiles.validate(current)

    def test_redaction(self):
        secret = "/home/user/private"
        device = {key:secret for key in ("name","model","connection","family","serial","battery","id",
                   "manufacturer","protocol","link","driver","sessionDevice","hats","rawAxes","rawButtons","profile","origin")}
        data = controller_report.sanitize({"version":1,"type":"snapshot","route":secret,"devices":[device]})
        self.assertNotIn(secret,json.dumps(data))
        self.assertEqual(data["devices"][0]["family"],"Generic")
        device.update(protocol="evdev",rawAxes=6,hats=129,rawButtons=False)
        data = controller_report.sanitize({"version":1,"type":"snapshot","route":"shortcuts","devices":[device]})
        self.assertEqual(data["route"],"shortcuts")
        self.assertEqual(data["devices"][0]["protocol"],"evdev")
        self.assertEqual(data["devices"][0]["rawAxes"],6)
        self.assertFalse({"rawButtons","hats"} & data["devices"][0].keys())
        # The same export entry point is used by both settings surfaces.
        path = self.home/"Quickintosh.json"
        snapshot = {"version":1, "type":"deviceChanged", "devices":[device], "permissions":2,
                    "profiles":[{"name":secret}], "history":[{"event":"pressed", "button":0}],
                    "game":secret, "app":secret, "sessionVerified":True, "profileStorage":True}
        controller_files.transfer("report",path,snapshot)
        report = json.loads(path.read_text())
        self.assertNotIn(secret,path.read_text())
        self.assertTrue(report["sessionVerified"] and report["profileStorage"])
        self.assertEqual(report["permissions"],2)
        self.assertFalse({"history","profiles","game","app"} & report.keys())
        self.assertFalse({"name","id","profile","serial","model","link","driver","sessionDevice"} & report["devices"][0].keys())
        self.assertEqual(path.stat().st_mode & 0o077,0)

    def test_manual(self):
        args = [sys.executable, "literal;touch x"]
        self.config.write_text(json.dumps({"version":1, "manual":{"one":{"argv":args},
            "bad":{"argv":"sh -c foo"}, "relative":{"argv":["game"]}}}))
        uid = "manual:one"
        self.assertEqual([g["uid"] for g in games.run("list","") if g["uid"].startswith("manual:")], [uid])
        with patch.object(subprocess, "Popen") as launch:
            row = games.run("launch",uid)[0]
            self.assertEqual(row["recent"],0)
            self.assertTrue(games.run("opened",uid))
            self.assertGreater(games.run("list","")[0]["recent"],0)
            self.assertEqual(launch.call_args.args[0],args)
            self.assertFalse(launch.call_args.kwargs.get("shell"))
            with self.assertRaises(KeyError):
                games.run("launch","manual:bad")
            launch.assert_called_once()
        self.assertTrue(games.run("favorite",uid)[0]["favorite"])
        self.assertFalse(games.run("favorite",uid)[0]["favorite"])

    def test_damaged_game_history_is_preserved(self):
        uid = "manual:one"
        self.config.write_text(json.dumps({"version":1,"manual":{"one":{"argv":[sys.executable]}}}))
        history = self.home/"state/quickintosh/games.json"
        history.parent.mkdir(parents=True, exist_ok=True)
        for text in ["{",'{"version":2}', '{"version":1,"favorites":false}',
                     '{"version":1,"recent":{"a":NaN}}','{"version":1,"hidden":[null]}']:
            history.write_text(text)
            status = {}
            rows = games.run("list", "", status=status)
            self.assertFalse(status["history"])
            self.assertIn(uid,[row["uid"] for row in rows])
            for action in ("favorite", "hide"):
                with self.assertRaises(ValueError):
                    games.run(action, uid)
            with patch.object(subprocess,"Popen") as launch:
                started = []
                status = {}
                games.run("launch",uid,started=started.append,status=status)
                self.assertEqual(started,[launch.return_value])
                self.assertFalse(status["history"])
            self.assertEqual(history.read_text(),text)
        history.write_text('{"version":1,"other":"keep"}')
        games.run("favorite",uid)
        self.assertEqual(json.loads(history.read_text())["other"],"keep")
        previous = history.read_bytes()
        with patch.object(games.os,"replace",side_effect=OSError("no space")), patch.object(subprocess,"Popen"):
            status = {}
            games.run("launch",uid,started=lambda _:None,status=status)
            self.assertTrue(status.get("history",True))
            self.assertFalse(games.run("opened",uid,status=status))
            self.assertFalse(status["history"])
            self.assertEqual(history.read_bytes(),previous)
        self.assertEqual(sorted(path.name for path in history.parent.iterdir() if path.name.startswith("tmp")),[])

    def test_library_symlink_is_not_replaced(self):
        target=self.home/"original"
        target.write_text('{"version":1}')
        self.config.symlink_to(target)
        with self.assertRaises(ValueError):
            editor.save(self.config,"",dict(name="Linked",executable=sys.executable))
        self.assertTrue(self.config.is_symlink())
        self.assertEqual(target.read_text(),'{"version":1}')

    def test_calibration(self):
        base = controller_profiles.DEFAULT
        for change in [{"inner":41},{"gain":True},{"center":[0]*5},{"reach":[0]*6},
                       {"radial":1},{"right":"false"},{"gain":float("nan")}]:
            with self.assertRaises(ValueError):
                controller_profiles.validate(dict(base,calibration={**base["calibration"], **change}))
        with self.assertRaises(ValueError):
            controller_profiles.validate(dict(base,west=0))

    def test_hide_and_restore(self):
        uid = "manual:sample"
        self.config.write_text(json.dumps({"version":1,"manual":{"sample":{"argv":[sys.executable]}},
                                           "categories":{uid:"Local"}}))
        def item():
            return next(row for row in games.run("hide",uid) if row["uid"]==uid)
        self.assertTrue(item()["hidden"])
        restored = item()
        self.assertFalse(restored["hidden"])
        self.assertEqual(restored["category"],"Local")

    def test_lutris(self):
        path = self.home/"lutris/pga.db"
        path.parent.mkdir()
        db = games.sqlite3.connect(path)
        db.execute("CREATE TABLE games(id INTEGER, name TEXT, installed INTEGER)")
        db.executemany("INSERT INTO games VALUES (?,?,?)",[(1,"One",1),(2,"Removed",0)])
        db.commit()
        db.close()
        with patch.object(games.shutil,"which",return_value="/usr/bin/lutris"):
            entries = dict(games.lutris_entries(self.home))
            self.assertEqual(list(entries),["lutris:0:1"])
            self.assertEqual(entries["lutris:0:1"][2],["lutris","lutris:rungameid/1"])

    def test_desktop(self):
        directory = self.home/"applications"
        directory.mkdir()
        for name, extra in [("visible",""),("hidden","Hidden=true"),("other","Categories=Utility;"),
                            ("org.quickintosh.QuickGaming","")]:
            (directory/(name+".desktop")).write_text("[Desktop Entry]\nType=Application\nName="+name+
                "\nExec="+sys.executable+"\nCategories=Game;\n"+extra)
        items = games.games(games.AppCatalog([self.home]), {})
        self.assertEqual(list(items),["desktop:visible"])
        self.assertEqual(items["desktop:visible"][2][-1],str(directory/"visible.desktop"))

    def test_steam(self):
        for base in [".local/share/Steam",".var/app/com.valvesoftware.Steam/data/Steam"]:
            folder = self.home/base/"steamapps"
            folder.mkdir(parents=True)
            (folder/"appmanifest_42.acf").write_text('"appid" "42"\n"name" "Sample"')
        with patch.object(games.shutil,"which",return_value="/bin/steam"):
            items = games.games(games.AppCatalog(), {})
        self.assertEqual([key for key in items if key.startswith("steam:")],["steam:42"])
        self.assertEqual(items["steam:42"][2][-1],"steam://rungameid/42")

    def test_local_steam_status_artwork_and_method(self):
        root = self.home/".var/app/com.valvesoftware.Steam/data/Steam"
        (root/"steamapps").mkdir(parents=True)
        library = self.home/"External Steam Library"
        common = library/"steamapps/common"
        (common/"Title").mkdir(parents=True)
        (root/"steamapps/libraryfolders.vdf").write_text(f'"path" "{library}"')
        (library/"steamapps/appmanifest_42.acf").write_text(
            '"appid" "42"\n"name" "Sample"\n"StateFlags" "1028"\n"installdir" "Title"\n"LastPlayed" "1010"')
        for appid, folder, flags in [(43,"Gone",4),(44,"Title",2),(45,"..",4)]:
            (library/f"steamapps/appmanifest_{appid}.acf").write_text(
                f'"appid" "{appid}"\n"name" "Missing"\n"StateFlags" "{flags}"\n"installdir" "{folder}"')
        (library/"steamapps/appmanifest_99.acf").write_text('"appid" "87"\n"name" "Mismatch"')
        cache = root/"appcache/librarycache/42"
        cache.mkdir(parents=True)
        (cache/"library_600x900.jpg").touch()
        (cache/"library_hero.jpg").touch()
        grid = root/"userdata/347/config/grid"
        grid.mkdir(parents=True)
        custom = grid/"42p.png"
        custom.touch()
        with patch.object(games.shutil, "which", return_value="/bin/fake"):
            entries = {item["uid"]:item for item in games.run("list","") if item["source"]=="steam"}
            self.assertEqual([key for key in entries if entries[key]["installed"]], ["steam:42"])
            self.assertNotIn("steam:87",entries)
            row = entries["steam:42"]
            self.assertEqual(row["recent"],1010)
            self.assertEqual(row["image"],custom.as_uri())
            self.assertTrue(row["cover"])
            self.assertEqual(row["banner"],(cache/"library_hero.jpg").as_uri())
            self.assertEqual(row["methods"],["default","native","flatpak"])
            with patch.object(subprocess,"Popen") as launch:
                games.run("launch","steam:42")
                self.assertEqual(launch.call_args.args[0][:3],["flatpak","run","com.valvesoftware.Steam"])
            self.assertNotIn("Title",(self.home/"state/quickintosh/app-identities.json").read_text())
            catalog = games.AppCatalog()
            catalog.refresh()
            self.assertTrue(catalog.steam_local["42"]["installed"])
            (library/"steamapps/appmanifest_42.acf").unlink()
            catalog.updated = -1000
            catalog.refresh()
            self.assertNotIn("42",catalog.steam_local)
        with patch.object(games.shutil, "which", return_value=None), patch.object(subprocess,"Popen") as launch:
            row = next(g for g in games.run("list","") if g["uid"]=="steam:43")
            self.assertFalse(row["available"])
            with self.assertRaises(ValueError):
                games.run("launch","steam:43")
            launch.assert_not_called()

    def test_media_selection(self):
        directory=self.home/"applications"
        directory.mkdir()
        for key, categories in [("SamplePlayer","AudioVideo;Player;"),("NotMedia","Development;")]:
            (directory/(key+".desktop")).write_text(
                f"[Desktop Entry]\nType=Application\nName={key}\nExec={sys.executable}\n"
                f"Categories={categories}\nStartupWMClass=Original{key}\nX-Flatpak=local.{key}")
        def subset(action):
            return [g for g in games.run(action,"") if g["uid"] in ("desktop:SamplePlayer","desktop:NotMedia")]
        self.assertEqual(subset("list"),[])
        row, = subset("browse")
        self.assertEqual(row["uid"],"desktop:SamplePlayer")
        fields={"name":"Movie Player","media":True,"application":"UpdatedPlayer"}
        games.run("save",row["uid"],fields)
        included, = subset("list")
        self.assertTrue(included["media"])
        self.assertEqual(included["applications"],["SamplePlayer","OriginalSamplePlayer","local.SamplePlayer","UpdatedPlayer"])
        self.assertTrue(included["installed"])
        games.run("media",row["uid"],{"media":False})
        self.assertEqual(subset("list"),[])
        before=self.config.read_bytes()
        for uid,data in [("desktop:NotMedia",{"media":True}),("desktop:SamplePlayer",{"media":1}),
                         ("desktop:SamplePlayer",{"name":"Other","media":True}),("manual:0",{"media":True})]:
            with self.assertRaises(ValueError):
                games.run("media",uid,data)
            self.assertEqual(self.config.read_bytes(),before)
        games.run("media",row["uid"],{"media":True})
        restored,=subset("list")
        self.assertEqual(restored,included)
        games.run("save",row["uid"],dict(fields,media=False))
        self.assertEqual(subset("list"),[])
        with self.assertRaises(ValueError):
            editor.save(self.config,row["uid"],dict(fields,application="bad\nid"))

    def test_desktop_requires_explicit_selection(self):
        path=self.home/"applications/LocalExample.desktop"
        path.parent.mkdir(exist_ok=True)
        path.write_text("[Desktop Entry]\nType=Application\nName=LocalExample\nExec="+sys.executable+"\nCategories=Development;\n")
        uid = "desktop:LocalExample"
        def contains(action):
            return any(g["uid"]==uid for g in games.run(action,""))
        self.assertFalse(contains("list"))
        self.assertFalse(contains("browse"))
        self.assertTrue(contains("apps"))
        fields = {"name":"Example", "includeApp":True}
        with self.assertRaises(ValueError):
            editor.save(self.config, "steam:28", fields)
        games.run("save", uid, fields)
        self.assertTrue(contains("list"))
        self.assertFalse(contains("apps"))
        path.unlink()
        self.assertFalse(contains("list"))

    def test_launch_handshake_and_child_lifetime(self):
        self.config.write_text(json.dumps({"version":1,"manual":{"one":{
            "name":"Example","argv":[sys.executable,"-c","import time;time.sleep(.1)"]}}}))
        for approve in (False,True):
            with subprocess.Popen([sys.executable, str(modules/"gaming/library/play.py"), "manual:one", "--ready"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   env=dict(os.environ, PYTHONPATH=str(modules/"dock"))) as proc:
                self.assertEqual(json.loads(proc.stdout.readline()), {"ready": True})
                result,_=proc.communicate(json.dumps({"launch":approve}).encode()+b"\n",timeout=5)
                self.assertEqual(proc.returncode,0)
                rows = [json.loads(line) for line in result.splitlines()]
                self.assertEqual(len(rows),int(approve))
                if approve:
                    self.assertTrue(rows[0]["tracking"] and rows[0]["launched"])
                else:
                    self.assertFalse((self.home/"state/quickintosh/games.json").exists())
        with subprocess.Popen([sys.executable, str(modules/"gaming/library/play.py"), "manual:one"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               env=dict(os.environ, PYTHONPATH=str(modules/"dock"))) as proc:
            self.assertTrue(json.loads(proc.stdout.readline())["launched"])
            self.assertEqual(json.loads(proc.stdout.readline()),{"finished": True})
            self.assertEqual(proc.wait(5),0)

    def test_nonzero_exit_is_not_a_successful_handoff(self):
        self.config.write_text(json.dumps({"version":1,"manual":{"one":{
            "name":"Example","argv":[sys.executable,"-c","raise SystemExit(7)"]}}}))
        with subprocess.Popen([sys.executable, str(modules/"gaming/library/play.py"), "manual:one"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               env=dict(os.environ, PYTHONPATH=str(modules/"dock"))) as proc:
            self.assertTrue(json.loads(proc.stdout.readline())["launched"])
            self.assertEqual(json.loads(proc.stdout.readline()), {"finished": True,"failed":True})
            self.assertEqual(proc.wait(5), 0)
        self.assertFalse((self.home/"state/quickintosh/games.json").exists())

    def test_editor(self):
        data = {"name":"Acentos ã","category":"Local","executable":sys.executable,
                "arguments":"--first argument\n; touch missing","cwd":str(self.home),"media":True}
        with patch.object(subprocess,"Popen") as launch:
            saved = games.run("save","",data)
            uid = saved["uid"]
            item = next(row for row in saved["games"] if row["uid"]==uid)
            self.assertTrue(item["media"])
            self.assertEqual(item["category"],"Local")
            self.assertEqual(self.config.stat().st_mode & 0o077,0)
            self.assertNotIn("arguments",item)
            self.assertEqual(games.run("save",uid,dict(data,name="New"))["uid"],uid)
            launch.assert_not_called()
            games.run("launch",uid)
            self.assertEqual(launch.call_args.args[0],[sys.executable,"--first argument","; touch missing"])

    def test_editor_rejects_invalid(self):
        fields = dict(name="Game",executable=sys.executable)
        for changes in (dict(name=" "),dict(executable="relative"),dict(cwd="relative"),
                        dict(cover=sys.executable),dict(media=1),dict(gamescope="yes"),
                        dict(unknown=True),dict(arguments="a"*33000),dict(name="a\x00b")):
            with self.assertRaises(ValueError):
                editor.save(self.config,"",{**fields, **changes})
        self.assertFalse(self.config.exists())
        with self.assertRaises(ValueError):
            editor.save(self.config,"steam:4",fields)
        self.config.write_text('{"version":1,"metadata":false}')
        with self.assertRaises(ValueError):
            editor.save(self.config,"",fields)
        self.assertFalse(json.loads(self.config.read_text())["metadata"])

    def test_malformed_fields(self):
        self.config.write_text(json.dumps({"version":1,"metadata":4,"media":35,
            "manual":{"test":{"argv":[sys.executable],"cover":True},"bad":{"argv":[sys.executable],"cwd":".."}}}))
        with patch.object(subprocess,"Popen") as launch:
            rows = games.run("list","")
            self.assertEqual([r["uid"] for r in rows if r["source"]=="manual"],["manual:test"])
            launch.assert_not_called()

    def test_heroic(self):
        manifests=self.home/"heroic/legendaryConfig/legendary"
        manifests.mkdir(parents=True)
        (manifests/"installed.json").write_text(json.dumps({
            "part1":{"title":"A Game"},"../x":{"name":"Invalid"},"extra":{"title":"DLC","is_dlc":True}}))
        with patch.object(providers.shutil,"which",return_value="/bin/heroic"):
            results=dict(providers.heroic(self.home))
        self.assertEqual(list(results),["heroic:0:legendary:part1"])
        self.assertEqual(next(iter(results.values()))[2],["heroic","heroic://launch?appName=part1&runner=legendary"])

    @unittest.skipUnless(__import__("importlib.util").util.find_spec("yaml"),"requires gamingPython from Nix")
    def test_bottles_yaml(self):
        config=self.home/"bottle.yml"
        config.write_text("Name: Test\nExternal_Programs:\n  a:\n    name: Game One\n  b:\n    name: Gone\n    removed: true")
        self.assertEqual(list(providers.bottle_manifest(config)),[("Test","Game One")])
        config.write_text("Name: &anchor name\nExternal_Programs: *anchor")
        with self.assertRaises(ValueError):
            list(providers.bottle_manifest(config))

    def test_mapping_validation(self):
        row="a"*32+",Model,a:b0,platform:Linux,"
        self.assertEqual(list(mappings.linux_database(row)),[row])
        self.assertFalse(list(mappings.linux_database(row.replace("Linux","Windows"))))
        for bad in [row+"\n"+row,row[1:],row.replace("a:b0","a:abc"),row.replace("a:b0","a:b1,a:b0")]:
            with self.assertRaises(ValueError):
                list(mappings.linux_database(bad))

    def test_bottle_command(self):
        folder=self.home/"bottles/bottles/Example"
        folder.mkdir(parents=True)
        (folder/"bottle.yml").write_text("Name: Test")
        with patch.object(providers.shutil,"which",return_value="/bin/bottles-cli"), \
                patch.object(providers,"bottle_manifest",return_value=[("Test","First Game")]):
            entries=dict(providers.bottles(self.home))
        self.assertEqual(next(iter(entries.values()))[2],["bottles-cli","run","-b","Test","-p","First Game"])

    def test_steam_shortcuts(self):
        appid=0x80012345
        data=(b"\x00shortcuts\x00\x000\x00\x02appid\x00"+appid.to_bytes(4,"little")+
              b"\x01AppName\x00Local Game\x00\x01Exe\x00secret\x00\x08\x08\x08")
        self.assertEqual(list(providers.shortcuts(data)),[(appid,"Local Game")])
        for invalid in (b"\x00x",data[:-1],b"\x00x\x00"*15):
            with self.assertRaises(ValueError):
                list(providers.shortcuts(invalid))

    def test_emulators(self):
        (self.home/"one.rom").write_text("sample")
        (self.home/"two.rom").symlink_to(self.home/"one.rom")
        (self.home/"unrelated.txt").write_text("ignored")
        config={"emulators":{"test":{"extensions":[".rom"],"directory":str(self.home),"argv":[sys.executable,"--"]}}}
        entries=dict(providers.emulators(config))
        self.assertEqual(len(entries),1)
        self.assertEqual(next(iter(entries.values()))[2],[sys.executable,"--",str(self.home/"one.rom")])

    def test_emulator_library_editor(self):
        folder=self.home/"Games"
        folder.mkdir()
        for filename in ["First.ROM","Second.iso","Skip.dat"]:
            (folder/filename).touch()
        fields={"name":"Arcade","arguments":"--user argument","executable":sys.executable,
                "emulator":True,"extensions":"ROM, .iso","cwd":str(folder),"category":"Local","profile":"p2"}
        for invalid in ["",".bad/path","*","nomatch"]:
            with self.assertRaises(ValueError):
                games.run("save","",{**fields,"extensions":invalid})
        saved=games.run("save","",fields)
        result=[r for r in saved["games"] if r["source"]=="emulator"]
        self.assertEqual([r["name"] for r in result],["First","Second"])
        self.assertEqual([r["profile"] for r in result],["p2","p2"])
        self.assertEqual(saved["uid"],result[0]["uid"])
        with self.assertRaises(ValueError):
            games.run("save","",fields)
        uid=result[1]["uid"]
        update=games.run("save",uid,dict(fields,name="New Name",arguments="--run"))
        self.assertEqual(next(row for row in update["games"] if row["uid"]==uid)["name"],"New Name")
        with patch.object(subprocess,"Popen") as launch:
            games.run("launch",uid)
            self.assertEqual(launch.call_args.args[0],[sys.executable,"--run",str(folder/"Second.iso")])
        with self.assertRaises(ValueError):
            games.run("save",uid,dict(fields,extensions=".rom"))

    def test_malformed(self):
        for raw in ["{","[]",'{"version":99}']:
            self.config.write_text(raw)
            self.assertEqual(games.read(self.config),{"version":1})
            status={}
            games.run("list","",status=status)
            self.assertEqual(status,{"configuration":False})
            with patch.object(subprocess,"Popen") as launch:
                with self.assertRaises(ValueError):
                    games.run("launch","desktop:example")
                launch.assert_not_called()


@unittest.skipUnless(os.getenv("QUICKINTOSH_CONTROLLERS"),"manager not specified")
class Manager(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.clients = {}
        self.path = directory.name+"/qi-pads-headless"
        self.env = {"HOME":directory.name, "XDG_RUNTIME_DIR":directory.name, "LANG":"C.UTF-8"}
        self.binary = os.environ["QUICKINTOSH_CONTROLLERS"]
        self.process = subprocess.Popen([self.binary],env=self.env,stdout=subprocess.PIPE)
        self.addCleanup(self.process.stdout.close)
        self.addCleanup(self.stop_manager)
        self.assertEqual(self.process.stdout.readline(),b"ready\n")

    def stop_manager(self):
        self.process.terminate()
        try:
            self.process.wait(5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
            self.fail("Controller manager ignored termination")

    def connect(self):
        client = socket.socket(socket.AF_UNIX)
        client.settimeout(3)
        client.connect(self.path)
        stream = client.makefile("rwb",buffering=0)
        self.addCleanup(client.close)
        self.addCleanup(stream.close)
        self.clients[stream] = client
        first = json.loads(stream.readline())
        self.assertEqual((first["version"],first["type"]),(1,"snapshot"))
        return stream

    def test_report(self):
        with patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(controller_report.report()["route"],"observe")

    def test_profile_storage(self):
        folder=Path(self.env["HOME"])/".config/quickintosh"
        folder.mkdir(parents=True,exist_ok=True)
        path=folder/"controllers-v3.json"
        base={"version":3,"muted":True,"devices":{},"profiles":{},"rules":{}}
        key="0"*32+"-1"
        def check(ready):
            env=dict(self.env,WAYLAND_DISPLAY="check")
            with subprocess.Popen([self.binary],env=env,stdout=subprocess.DEVNULL) as process:
                try:
                    with socket.socket(socket.AF_UNIX) as client:
                        client.settimeout(3)
                        import time
                        for _ in range(300):
                            try:
                                client.connect(self.path.replace("-headless","-check"))
                                break
                            except (FileNotFoundError, ConnectionRefusedError):
                                time.sleep(.01)
                        with client.makefile("rwb",buffering=0) as stream:
                            snapshot=json.loads(stream.readline())
                            self.assertEqual(snapshot["profileStorage"],ready)
                            self.assertEqual(snapshot["muted"],ready)
                            self.assertEqual(snapshot["masterVibration"],100)
                            if not ready:
                                stream.write(b'{"version":1,"type":"route","route":"test"}\n')
                                self.assertEqual(json.loads(stream.readline())["type"],"routingChanged")
                                stream.write(b'{"version":1,"type":"mute","enabled":false}\n')
                                self.assertEqual(json.loads(stream.readline())["reason"],"storage")
                finally:
                    process.terminate()
                    process.wait(3)
        for record in ({"player":17},{"alias":"unsafe\nname"},{"layout":"bad"},
                       {"family":"Xbox","layout":"steam"},{"mapping":{"a":"b1","b":"b1"}},
                       {"mapping":{"a":"b1","b":"b128"}},{"rawCalibration":{"0":{}}},
                       {"travel":{"center":[],"reach":[]}},{"values":{}},{"unknown":1}):
            with self.subTest(record=record):
                text=json.dumps(dict(base,devices={key:record}))
                path.write_text(text)
                check(False)
                self.assertEqual(path.read_text(),text)
        for text in ("", "{", " "*1048577, json.dumps(dict(base,rules={"global":"missing"})),
                     json.dumps(dict(base,devices={"invalid":{"player":1}}))):
            path.write_text(text)
            check(False)
            self.assertEqual(path.read_text(),text)
        path.unlink()
        os.mkfifo(path)
        check(False)
        path.unlink()
        backup=path.with_suffix(".backup")
        backup.write_text(json.dumps(base))
        path.symlink_to(backup)
        check(False)
        self.assertTrue(path.is_symlink())
        path.unlink()
        path.write_text(json.dumps(dict(base,devices={key:{"mapping":{"a":"b0","b":"b1"}}})))
        check(True)

    def test_other_display_saved_first(self):
        client=self.connect()
        client.write(b'{"version":1,"type":"route","route":"test"}\n')
        self.assertEqual(json.loads(client.readline())["type"],"routingChanged")
        client.write(b'{"version":1,"type":"mute","enabled":true}\n')
        self.assertTrue(json.loads(client.readline())["muted"])
        path=Path(self.env["HOME"])/".config/quickintosh/controllers-v3.json"
        external=json.dumps(dict(json.loads(path.read_text()),masterVibration=45))
        path.write_text(external)
        client.write(b'{"version":1,"type":"mute","enabled":false}\n')
        self.assertEqual(json.loads(client.readline())["reason"],"storage")
        self.assertEqual(path.read_text(),external)

    def test_owner(self):
        self.assertEqual(Path(self.path).stat().st_mode & 0o077,0)
        self.assertEqual(subprocess.run([self.binary],env=self.env).returncode,3)
        a,b = self.connect(),self.connect()
        msg = b'{"version":1,"type":"route","route":"navigate"}\n'
        a.write(msg)
        for stream in [a,b]:
            self.assertEqual(json.loads(stream.readline())["route"],"navigate")
        b.write(msg)
        self.assertEqual(json.loads(b.readline())["type"],"busy")
        self.clients[a].shutdown(socket.SHUT_RDWR)
        self.assertEqual(json.loads(b.readline())["route"],"observe")

    def test_reconnect(self):
        for _ in range(100):
            client = self.connect()
            self.clients[client].shutdown(socket.SHUT_RDWR)
            client.close()
            self.clients[client].close()
        self.connect()

    def test_malformed(self):
        for data in [b"{}\n",b"not-json\n",b"a"*8192]:
            client = self.connect()
            client.write(data)
            self.assertFalse(client.readline())
        self.connect()


if __name__ == "__main__":
    unittest.main()
