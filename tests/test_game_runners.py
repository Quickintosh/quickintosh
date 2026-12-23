"""Offline tests for game-specific runtime and provider settings. Never touch a real library."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlsplit

modules = Path(__file__).resolve().parents[1]/"modules/quickintosh"
sys.path[:0] = [str(modules.parents[1]/"shell/src/tahoedock"), str(modules/"gaming/library")]
import editor
import games
import gaming_session
import game_identity
import proton
import runner
import stores


class TemporaryLibrary(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        env = patch.dict(os.environ, dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/".config"),
             XDG_DATA_HOME=str(self.home/"data"), XDG_DATA_DIRS=str(self.home/"empty"),
             XDG_CACHE_HOME=str(self.home/"cache"), XDG_STATE_HOME=str(self.home/"state"),
             XDG_RUNTIME_DIR=str(self.home/"runtime"), PATH=str(self.home/"bin")))
        env.start()
        self.addCleanup(env.stop)
        self.game = self.file("games/Space Game.exe", b"MZ")
        self.settings = games.settings_path()

    def file(self, name, body=b"", executable=False):
        path = self.home/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(body)
        if executable:
            path.chmod(0o700)
        return path

    def json(self, name, value):
        return self.file(name,json.dumps(value).encode())

    def tool(self,name):
        return self.file("bin/"+name,b"test",True)


class Collections(TemporaryLibrary):
    def setUp(self):
        super().setUp()
        self.path = self.home/"state/quickintosh/games.json"
        self.uid = editor.save(self.settings, "", dict(name="River", executable=str(self.file("games/river", b"test", True))))
        self.status = {}

    def change(self, action, name="Viagem", uid="", **args):
        return games.run("collection", uid, dict(name=name, action=action, **args), status=self.status)

    def test_round_trip(self):
        self.change("new", uid=self.uid)
        self.change("add", uid=self.uid)
        self.change("rename", target="Noite")
        games.run("favorite", self.uid)
        status = {}
        games.run("list", "", status=status)
        self.assertEqual(status["collections"], [{"name":"Noite", "members":[self.uid]}])
        self.change("remove", "Noite", uid=self.uid)
        self.assertEqual(self.status["collections"][0]["members"], [])
        self.change("delete", "Noite")
        self.assertEqual(self.status["collections"], [])
        self.assertIn(self.uid, games.read_state(self.path)["favorites"])
        self.assertIn(self.uid, [row["uid"] for row in games.run("list", "")])
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_preserve_offline_and_reject_invalid_changes(self):
        self.json("state/quickintosh/games.json", {"version":1, "collections":{"Offline":["steam:57"]}})
        self.change("new")
        baseline = self.path.read_bytes()
        for change in (dict(action="rename", target="OFFLINE"), dict(action="new", name="viaGEM"),
                       dict(action="new", name=" "), dict(action="new", name="a\nb"),
                       dict(action="add", uid="steam:900"), dict(action="new", name="a"*61),
                       dict(action="delete", name="Missing"), dict(action="bogus")):
            with self.assertRaises(ValueError):
                self.change(**change)
            self.assertEqual(baseline, self.path.read_bytes())
        self.change("add", uid=self.uid)
        self.assertEqual(games.read_state(self.path)["collections"]["Offline"], ["steam:57"])

    def test_broken_file_is_never_overwritten(self):
        for groups in ([], {"Bad":[None]}, {"bad":["a","a"]}, {"Case":[], "case":[]}):
            self.json("state/quickintosh/games.json", {"version":1, "collections":groups})
            before = self.path.read_bytes()
            with self.assertRaises(ValueError):
                self.change("new")
            games.run("list", "", status=self.status)
            self.assertFalse(self.status["history"])
            self.assertEqual(before, self.path.read_bytes())


class Launch(TemporaryLibrary):
    def test_environment_picker(self):
        options=runner.capabilities()
        self.assertEqual(runner.ENV_NAMES.pattern,options["environmentPattern"])
        for name in options["environmentNames"]:
            self.assertEqual({name:"a=b c"},runner.environment(name+"=a=b c"))
        for text in ("LD_PRELOAD=bad","PATH=bad","LANG=C\nLANG=en","LANG=C\u0000","DXVK_HUD="+"x"*2049):
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                runner.environment(text)

    def test_wine(self):
        params = dict(name="Windows Game",executable=str(self.game),arguments="a b\n$HOME\n;echo test",
                      launch=dict(runtime="wine",environment="DXVK_HUD=fps\nLANG=pt_BR.UTF-8"))
        uid = editor.save(self.settings, "", params)
        config = json.loads(self.settings.read_text())
        argv = config["manual"][uid[7:]]["argv"]
        options = games.launch_options(config,uid)
        self.assertEqual(argv, [str(self.game), "a b", "$HOME", ";echo test"])
        cmd,cwd,env,missing = runner.execution(options,uid,argv,None)
        self.assertEqual(missing,["wine"])
        self.assertEqual(cmd,["wine",*argv])
        self.assertEqual(cwd,str(self.game.parent))
        self.assertEqual(env["LANG"],"pt_BR.UTF-8")
        self.assertEqual(env["DXVK_HUD"],"fps")
        prefix = runner.prefix(uid,options)
        self.assertEqual(env["WINEPREFIX"],str(prefix))
        self.assertNotEqual(prefix,runner.prefix("manual:other",options))
        self.assertFalse(prefix.exists())
        binary = self.tool("wine64")
        override = dict(options,wineBinary=str(binary),prefix=str(self.home/"my prefix"))
        self.assertEqual(runner.execution(override,uid,argv,None)[0],[str(binary),*argv])
        self.assertEqual(runner.execution(override,uid,argv,None)[3],[])
        with self.assertRaises(ValueError):
            editor.save(self.settings,uid,{**params,"launch":{}})
        self.assertEqual(config,json.loads(self.settings.read_text()))

    def test_proton_and_gamescope(self):
        self.tool("umu-run")
        tool = self.file("data/umu/compatibilitytools/GE-Proton-Test/proton",b"test",True)
        version = proton.inventory()[0]
        options = dict(runtime="proton",gameId="umu-1234",store="gog",versionId=version["id"],
                       wineD3D=True,noFsync=True,protonLog=True,gameMode=True,gamescope=True,
                       hud=True,resolution="1280x720",fps=60,scale="fsr",fullscreen=True)
        command,cwd,env,missing=runner.execution(options,"manual:1",[str(self.game)],None)
        self.assertEqual(command,["gamemoderun","gamescope","-w","1280","-h","720","-r","60","-f","-F",
                                 "fsr","--mangoapp","--","umu-run",str(self.game)])
        self.assertEqual(missing,["gamescope","mangoapp","gamemoderun"])
        self.assertEqual(env["GAMEID"],"umu-1234")
        self.assertEqual(env["STORE"],"gog")
        self.assertEqual(env["PROTONPATH"],str(tool.parent))
        for key in runner.FLAGS.values():
            self.assertEqual(env[key],"1")
        self.assertNotIn("MANGOHUD",env)
        self.assertEqual(cwd,str(self.game.parent))
        self.assertFalse(Path(env["WINEPREFIX"]).exists())
        tool.unlink()
        with self.assertRaises(ValueError):
            runner.execution(options,"manual:1",[str(self.game)],None)

    def test_native_and_emulation(self):
        for name in ("gamescope","mangohud","gamemoderun"):
            self.tool(name)
        native,cwd,env,missing = runner.execution(dict(hud=True),"manual:0",["/test"],"/work")
        self.assertEqual((native,cwd,env,missing),(["mangohud","/test"],"/work",{},[]))
        command,_,_,missing=runner.execution(dict(gamescope=True,scale="integer",gameMode=True),
                                            "emulator:0:1",["/emulator","game.rom"],None)
        self.assertEqual(command,["gamemoderun","gamescope","-S","integer","--","/emulator","game.rom"])
        self.assertFalse(missing)
        self.assertFalse(runner.capabilities()["tools"]["wine"])
        self.assertTrue(runner.capabilities()["tools"]["gamescope"])

    def test_constraints(self):
        bad = [dict(runtime="shell"),dict(prefix="/"),dict(runtime="proton",prefix=str(self.home)),
               dict(runtime="wine",wineBinary=str(self.game)),dict(runtime="proton",versionId="../version"),
               dict(protonLog=True),dict(fps=True),dict(fps=60),dict(fullscreen=True),dict(gamescope=1),
               dict(gamescope=True,scale="invalid"),dict(runtime="wine",store="egs"),
               dict(runtime="proton",gameId="-h"),dict(environment="PATH=/test"),
               dict(environment="LANG=C\nLANG=C"),dict(environment="DXVK_HUD=\0"),dict(unknown=True)]
        for fields in bad:
            with self.subTest(fields=fields),self.assertRaises(ValueError):
                runner.normalize(fields,"manual")
        for source in ("heroic","lutris","epic","steam","emulator","faugus"):
            with self.subTest(source=source),self.assertRaises(ValueError):
                runner.normalize({"runtime":"wine"},source)
        with self.assertRaises(ValueError):
            runner.normalize({"hud":True},"steam")

    def test_custom_arguments(self):
        self.assertEqual(runner.launcher_command("steam:42","native",["steam","steam://rungameid/42"],"a b\n--test"),
                         ["steam","-applaunch","42","a b","--test"])
        self.assertEqual(runner.launcher_command("legendary:0:name","default",["legendary","launch","name"],"-v"),
                         ["legendary","launch","name","--","-v"])
        args = ["--language=pt BR","100%","a/b?c&d=e","$HOME"]
        cmd=runner.launcher_command("heroic:0:gog:42","default",["heroic","heroic://launch?appName=42&runner=gog"],"\n".join(args))
        self.assertEqual([unquote(a) for a in parse_qs(urlsplit(cmd[-1]).query)["arg"]], args)
        for uid,method in (("steam:42","desktop"),("steam:99999999999999999","native"),("epic:0:42","default")):
            with self.subTest(uid=uid),self.assertRaises(ValueError):
                runner.launcher_command(uid,method,["test"],"-v")

    def test_proton_window_class(self):
        token="a"*32
        root=".local/share/Steam/steamapps/"
        self.file(root+"appmanifest_291550.acf",
                  b'"appid" "291550" "name" "Brawlhalla" "installdir" "Brawlhalla" "StateFlags" "4"')
        game=self.file(root+"common/Brawlhalla/Brawlhalla.exe", b"MZ")
        request=dict(uid="steam:291550",applications=["steam","unrelated.exe"])
        prefix="launch "+token+" 291550 steam_app_291550"
        self.assertEqual(gaming_session.launch_command(request,token),prefix+" brawlhalla.exe")
        game.unlink()
        game.symlink_to(self.game)
        self.assertEqual(gaming_session.launch_command(request,token),prefix)
        self.assertNotIn("brawlhalla",gaming_session.launch_command(dict(uid="steam:42"),token))

    def test_window_identity(self):
        token="a"*32
        command=gaming_session.launch_command(dict(uid="steam:42",applications=["Steam","firefox","Other","Steam_App_42"]),token)
        self.assertEqual(command,"launch "+token+" 42 steam_app_42")
        command=gaming_session.launch_command(dict(uid="heroic:0:gog:1",applications=["heroic","foo.exe","Foo.exe","game.desktop","kitty","a b"]),token)
        self.assertEqual(command,"launch "+token+" - foo.exe game")
        self.assertEqual(gaming_session.launch_command(dict(uid="steam:42",custom=True,applications=["MyGame"]),token),
                         "launch "+token+" 42 mygame")
        for uid in ("manual:0","emulator:example"):
            self.assertEqual(gaming_session.launch_command(dict(uid=uid,applications=["Client","com.brave.Browser","steam.exe"]),token),
                             "launch "+token+" - --tracked client")
            config=dict(uid=uid,applications=["Configured.desktop"],custom=True)
            self.assertEqual(gaming_session.launch_command(config,token),
                             "launch "+token+" - --tracked --expect configured")
            self.assertEqual(gaming_session.launch_command(dict(config,nested=True),token),
                             "launch "+token+" - --tracked configured")
        self.assertEqual(gaming_session.launch_command(dict(uid="desktop:video",media=True),token),
                         "launch "+token+" - --media")
        with self.assertRaises(ValueError):
            gaming_session.launch_command(dict(applications="test"),token)


class ForegroundGame(TemporaryLibrary):
    def identify(self, *ids):
        return games.run("identify", "", {"ids":list(ids), "pid":0})

    def test_custom_id_and_execution_are_separate(self):
        target=self.file("games/game", b"#!/bin/sh\nexit 92\n", True)
        self.json(".config/quickintosh/games.json",{"version":1,"manual":{
            "1":{"name":"Test game","argv":[str(target)],"profile":"custom","application":"My.Game"},
            "2":{"name":"Album","argv":[str(target)],"application":"My.Media","media":True}
        }})
        with patch("games.subprocess.Popen",side_effect=AssertionError("must not launch")), \
             patch("games.write_state",side_effect=AssertionError("must not change history")):
            match=self.identify("my.game.desktop")
            self.assertEqual((match["uid"],match["profile"]),("manual:1","custom"))
            self.assertIsNone(self.identify("Test game"))
            self.assertIsNone(self.identify("my.media"))
            self.assertIsNone(self.identify("org.other.app"))
            with patch.object(game_identity,"process_info",return_value=(str(target),"")):
                self.assertEqual(self.identify("SDL")["uid"],"manual:1")

    def test_ambiguous_and_launcher(self):
        self.json(".config/quickintosh/games.json",{"version":1,"manual":{
            key:{"name":key, "application":"Game.exe","argv":[str(self.game)],"launch":{"runtime":"wine"}}
            for key in ("first","second")}})
        self.assertIsNone(self.identify("game.exe"))
        self.assertIsNone(self.identify("steam", "steam_app_42"))
        self.assertIsNone(self.identify("steam_app_41", "steam_app_42"))
        for name in ("Steam","org.quickshell","EpicGamesLauncher.exe","net.lutris.Lutris","com.heroicgameslauncher.hgl","firefox"):
            self.assertIsNone(self.identify(name))
        row=self.identify("steam_app_420")
        self.assertEqual(row["uid"],"steam:420")
        self.assertFalse(row["available"])

    def test_provider_and_correlated_process(self):
        self.file(".local/share/Steam/steamapps/appmanifest_42.acf",b'"appid" "42"\n"name" "Private game"')
        with patch.object(game_identity,"process_info",return_value=("/games/steam/wine64","42")):
            game=self.identify("PrivateGame.exe")
            self.assertEqual(game["uid"], "steam:42")
            self.assertEqual(game["name"], "Private game")
            self.assertIsNone(self.identify("SteamWebHelper.exe"))
            self.assertIsNone(self.identify("steam_app_43"))
            self.assertEqual(self.identify("steam_app_42")["uid"], "steam:42")
        self.assertEqual(self.identify("steam_app_42")["name"], "Private game")
        self.assertIsNone(self.identify("steam_app_00"))

    def test_background_windows_require_visible_identifiers(self):
        target=self.file("games/native",b"test",True)
        self.json(".config/quickintosh/games.json",{"version":1,"manual":{
            "first":{"name":"Test game","argv":[str(target)],"application":"game.app"},
            "media":{"name":"Music","argv":[str(target)],"application":"music.app","media":True}
        }})
        windows=[{"pid":23,"ids":["editor"]},{"pid":31,"ids":["game.app"]},
                 {"pid":32,"ids":["music.app"]},{"pid":33,"ids":["Steam","steam_app_420"]},
                 {"pid":34,"ids":["steam_app_420"]},{"pid":35,"ids":["generic"]}]
        with patch.object(game_identity,"process_info",return_value=("","")) as process, \
             patch.object(games,"write_state",side_effect=AssertionError("must not touch recents")), \
             patch.object(games.subprocess,"Popen",side_effect=AssertionError("must not launch")):
            result=games.run("windows","",windows)
            self.assertEqual([None,"manual:first",None,None,"steam:420",None],
                             [game["uid"] if game else None for game in result])
            self.assertEqual("Test game",result[1]["name"])
            process.assert_called_once_with(23)
            self.assertEqual([None],games.run("windows","",[{"ids":[]}]))
        for data in [[],windows*10,{},[None]]:
            with self.assertRaises(ValueError):games.run("windows","",data)

    def test_only_game_ids_leave_process_inspection(self):
        pid=300
        with patch.object(Path,"stat",return_value=type("Stat",(),{"st_uid":os.getuid()})), \
             patch("os.readlink",return_value="/games/demo/bin/window"), \
             patch.object(Path,"open",return_value=io.BytesIO(b"VAR=private\0SteamGameId=42\0SteamAppId=135\0")):
            self.assertEqual(game_identity.process_info(pid),("/games/demo/bin/window","135"))
        self.assertEqual(game_identity.process_info(False), ("",""))

    def test_attachment_protocol(self):
        owner=os.getppid()
        self.assertEqual(gaming_session.entry_command("-"),f"enter {owner} -")
        self.assertEqual(gaming_session.entry_command("DP-1","0xab23",304),f"attach {owner} DP-1 0xab23 304")
        for args in (("DP-1","0x0",304), ("DP-1",None,34), ("DP-1","0x123","123 reset"),
                     ("DP-1\n","0xa","33"), ("DP-1", "0x123",1), ("DP-2", "0xbe",2**31)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                gaming_session.entry_command(*args)
        with patch.object(gaming_session,"compositor",return_value="test"), \
             patch.object(gaming_session,"send",return_value=False) as send, \
             patch.object(gaming_session,"output") as output, \
             patch.object(gaming_session,"boost") as boost:
            with self.assertRaises(RuntimeError):
                gaming_session.run("DP-1","0xab23",304)
            send.assert_called_once_with("test",f"attach {owner} DP-1 0xab23 304")
            boost.assert_not_called()
            output.assert_not_called()

    def test_remembered_window_requires_a_live_client_identity(self):
        for address,pid,valid in [("0xa",820,True),("0x0",2,False),("0x123",True,False),
                                   ("0x4",0,False),("0x5","30",False),("0xb restore",44,False)]:
            data=json.dumps(dict(action="remember",address=address,pid=pid)).encode()+b"\n"
            with self.subTest(address=address,pid=pid), \
                 patch.object(gaming_session,"compositor",return_value="test"), \
                 patch.object(gaming_session,"send",return_value=True) as send, \
                 patch.object(gaming_session,"output") as output, \
                 patch.object(gaming_session,"boost",return_value=None), \
                 patch.object(sys,"stdin",buffer=io.BytesIO(data)):
                if valid:
                    gaming_session.run("DP-1")
                    send.assert_any_call("test",f"remember {address} {pid}")
                    output.assert_called_with(remembered=address,ok=True)
                else:
                    with self.assertRaises(ValueError):
                        gaming_session.run("DP-1")
                    self.assertEqual(send.call_count,2)
                send.assert_called_with("test","leave")

    def test_restore_once_on_eof(self):
        from unittest.mock import Mock, call
        bus=Mock()
        with patch.object(gaming_session,"compositor",return_value="session"), \
             patch.object(gaming_session,"send",return_value=True) as send, \
             patch.object(gaming_session,"output") as output, \
             patch.object(gaming_session,"boost",return_value=bus), \
             patch.object(sys,"stdin",buffer=io.BytesIO()):
            gaming_session.run("DP-1","0xab23",304)
            self.assertEqual(send.call_args_list, [call("session",f"attach {os.getppid()} DP-1 0xab23 304"),call("session","leave")])
            self.assertEqual(output.call_args_list, [call(ready=True,attached="0xab23"),call(boost=True)])
            bus.close.assert_called_once()


class Providers(TemporaryLibrary):
    def test_epic_native_and_flatpak(self):
        self.tool("epic-games-launcher")
        self.tool("flatpak")
        for index,base in enumerate(("data",".var/app/com.epicgames.launcher/data")):
            root=base+"/com.epicgames.eglv2/"
            item=dict(installationId="install",namespace="Space",itemId="Product",artifactId="Artifact",
                      dir=str(self.game.parent),complete=True,version="1.0",platform="Windows",launchExecutable="bin\\Test.exe")
            rows = [dict(item,installationId="pending"),dict(item,installationId="pending",complete=False),item,
                    dict(item,installationId="broken",dir=str(self.home/"missing")),dict(item,installationId="bad",itemId="bad?test")]
            self.file(root+"installations.jsonl",("\n".join(map(json.dumps,rows))+"\n{").encode())
            self.json(root+"cache/prod/catalog-cache.json",{"items":{"Product":{"item":{"title":"Catalog name"}}}})
            self.json(root+"compat/runtime/pin-cache.json",{"version":"GE-Proton-Test"})
            self.file(root+"compat/runtime/GE-Proton-Test/proton")
            facts={}
            found=dict(stores.epic(self.home,facts,{},"gio"))
            uid=f"epic:{index}:install"
            self.assertEqual(len(found),index+1)
            name,_,argv,_=found[uid]
            self.assertEqual(name,"Catalog name")
            self.assertEqual(argv[-1],"com.epicgames.launcher://apps/Space%3AProduct%3AArtifact?action=launch&silent=true")
            self.assertEqual(argv[:-1],["epic-games-launcher"] if not index else ["flatpak","run",stores.EPIC_APP])
            self.assertEqual(facts[uid]["applications"],["Test.exe"])
            self.assertEqual(facts[uid]["runtime"],"GE-Proton-Test")
            self.assertEqual(stores.summary(uid,facts[uid])["store"],"Epic Games Store")
            self.assertEqual(stores.properties(uid),argv[:-1])
        self.assertEqual(stores.epic_address(argv[-1]),"Space:Product:Artifact")

    def test_legendary_faugus(self):
        self.tool("legendary")
        self.tool("faugus-launcher")
        self.json(".config/legendary/installed.json",{"ok":{"install_path":str(self.game.parent),"title":"Space Game"},
                "bad":{"is_dlc":True,"install_path":str(self.game.parent)}})
        self.json("data/faugus-launcher/games.json",[dict(gameid="abc",title="Game",path=str(self.game),runner="umu",epic_app=True),
                                                       dict(gameid="--bad",title="Bad")])
        facts={}
        rows=dict(stores.legendary(self.home,facts))
        self.assertEqual(list(rows),["legendary:0:ok"])
        self.assertEqual(rows["legendary:0:ok"][2],["legendary","launch","ok"])
        rows=dict(stores.faugus(self.home,facts))
        self.assertEqual(list(rows),["faugus:0:abc"])
        self.assertEqual(rows["faugus:0:abc"][2],["faugus-launcher","--game","abc"])
        self.assertEqual(facts["faugus:0:abc"]["store"],"Epic Games Store")

    def test_handoff(self):
        self.tool("steam")
        self.tool("flatpak")
        self.assertEqual(stores.properties("steam:42"),["steam","steam://gameproperties/42"])
        (self.home/".var/app/com.valvesoftware.Steam/data/Steam").mkdir(parents=True)
        self.assertEqual(stores.properties("steam:42","flatpak"),["flatpak","run","com.valvesoftware.Steam","steam://gameproperties/42"])
        self.assertEqual(stores.properties("heroic:1:legendary:42"),["flatpak","run","com.heroicgameslauncher.hgl"])
        for uid in ("manual:0","steam:0","steam:1/extra","desktop:steam","heroic:0:legendary:42","unknown:1:name"):
            self.assertFalse(stores.properties(uid))
        with patch.object(games.subprocess,"Popen") as launch:
            with self.assertRaises(ValueError):
                games.run("properties","steam:42")
            launch.assert_not_called()


class ProtonInstall(TemporaryLibrary):
    tag = "GE-Proton11-19"
    name = tag + "-x86_64"

    def setUp(self):
        super().setUp()
        arch = patch.object(proton, "ARCH", "x86_64")
        arch.start()
        self.addCleanup(arch.stop)
        free = patch.object(proton.shutil, "disk_usage", return_value=proton.shutil._ntuple_diskusage(
            10 * 1024**3, 1024**3, 9 * 1024**3))
        free.start()
        self.addCleanup(free.stop)
        self.log = []
        self.data = {}
        self.create_release()
        fetch = patch.object(proton, "fetch", side_effect=lambda url: io.BytesIO(self.data[url]))
        self.fetch = fetch.start()
        self.addCleanup(fetch.stop)

    def create_release(self, extra=()):
        content = io.BytesIO()
        with tarfile.open(fileobj=content, mode="w:gz") as archive:
            for file, value in [("proton", b"fixture only"), ("compatibilitytool.vdf", b"{}"), *extra]:
                entry = tarfile.TarInfo(self.name+"/"+file)
                if isinstance(value, bytes):
                    entry.size = len(value)
                    entry.mode = 0o6755 if file == "proton" else 0o644
                    archive.addfile(entry, io.BytesIO(value))
                else:
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = value
                    archive.addfile(entry)
        blob = content.getvalue()
        manifest = (hashlib.sha512(blob).hexdigest()+"  "+self.name+".tar.gz\n").encode()
        assets = []
        for suffix, raw in [(".tar.gz", blob), (".sha512sum", manifest)]:
            name = self.name+suffix
            url = proton.RELEASES+self.tag+"/"+name
            assets.append(dict(name=name, browser_download_url=url, size=len(raw), state="uploaded",
                               digest="sha256:"+hashlib.sha256(raw).hexdigest()))
            self.data[url] = raw
        self.release = dict(tag_name=self.tag, assets=assets)
        self.data[proton.API+"/tags/"+self.tag] = json.dumps(self.release).encode()
        self.data[proton.API+"?per_page=10"] = json.dumps([self.release]).encode()

    def progress(self, step, value):
        self.log.append((step, value))

    def test_verified_install_and_no_replace(self):
        self.create_release([("files/bin/tool", b"tool"), ("files/bin/linked", "tool")])
        self.assertEqual(proton.list_releases()[0]["tag"], self.tag)
        path = Path(proton.install(self.tag, "umu", self.progress))
        self.assertEqual(path, self.home/"data/umu/compatibilitytools"/self.name)
        self.assertEqual((path/"proton").stat().st_mode & 0o7777, 0o755)
        self.assertEqual((path/"files/bin/linked").read_bytes(), b"tool")
        self.assertEqual(proton.inventory()[0]["path"], str(path))
        self.assertIn(("download", 100), self.log)
        self.assertIn(("unpack", 100), self.log)
        (path/"proton").write_bytes(b"existing")
        with self.assertRaisesRegex(proton.Problem, "exists"):
            proton.install(self.tag, "umu", self.progress)
        self.assertEqual((path/"proton").read_bytes(), b"existing")
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_architecture_and_install_locations(self):
        self.assertNotIn("flatpak", proton.destinations())
        sandbox = self.home/".var/app/com.valvesoftware.Steam/data/Steam"
        sandbox.mkdir(parents=True)
        native = self.home/".local/share/Steam"
        native.mkdir(parents=True)
        for target, folder in [("flatpak", sandbox), ("steam", native)]:
            installed = proton.install(self.tag, target, self.progress)
            self.assertEqual(Path(installed), folder/"compatibilitytools.d"/self.name)
        (self.home/".steam").mkdir()
        (self.home/".steam/steam").symlink_to(native)
        self.assertEqual(len(proton.inventory()), 2)
        with patch.object(proton, "ARCH", "aarch64"):
            self.assertIsNone(proton.release(self.release))
        for tag, target in [(self.tag, "invalid"), ("../evil", "umu"), (None, "steam")]:
            with self.assertRaisesRegex(proton.Problem, "release"):
                proton.install(tag, target, self.progress)

    def test_checksums_and_partial_download(self):
        for obj in self.release["assets"]:
            url = obj["browser_download_url"]
            raw = self.data[url]
            for bad in [raw[:-1], raw+b"x", b"x"*len(raw)]:
                self.data[url] = bad
                with self.assertRaisesRegex(proton.Problem, "checksum|size"):
                    proton.install(self.tag, "umu", self.progress)
                self.assertEqual(list(proton.destinations()["umu"].iterdir()), [])
            self.data[url] = raw
        manifest = self.release["assets"][1]
        url = manifest["browser_download_url"]
        self.data[url] = b"0"*128+self.data[url][128:]
        manifest["digest"] = "sha256:"+hashlib.sha256(self.data[url]).hexdigest()
        self.data[proton.API+"/tags/"+self.tag] = json.dumps(self.release).encode()
        with self.assertRaisesRegex(proton.Problem, "checksum"):
            proton.install(self.tag, "umu", self.progress)

    def test_cancellation_and_race(self):
        def cancel(*_):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            proton.install(self.tag, "steam", cancel)
        parent = proton.destinations()["steam"]
        self.assertFalse(list(parent.iterdir()))
        dest = parent/self.name

        def race(step, value):
            if step == "download" and value == 100:
                dest.mkdir()

        with self.assertRaisesRegex(proton.Problem, "exists"):
            proton.install(self.tag, "steam", race)
        self.assertTrue(dest.is_dir())
        self.assertFalse(list(dest.iterdir()))

    def test_release_filter(self):
        for url in ["http://github.com/a", "https://github.com.invalid/a", "https://github.com@other.invalid/a"]:
            with self.assertRaises(proton.Problem):
                proton.check_origin(url)
        self.assertIsNone(proton.release(dict(self.release, prerelease=True)))
        self.assertIsNone(proton.release(dict(self.release, draft=True)))
        for changes in [dict(size=proton.MAX_FILE+1), dict(size=True), dict(state="pending"), dict(digest=""),
                        dict(browser_download_url="https://github.com/other")]:
            assets = [dict(self.release["assets"][0], **changes), self.release["assets"][1]]
            self.assertIsNone(proton.release(dict(self.release, assets=assets)))

    def test_archive_layout_and_budget(self):
        for entry in [("proton", b"duplicate"), ("../escape", b"x"), ("link", "../escape"), ("link", "/tmp")]:
            self.create_release([entry])
            with self.assertRaisesRegex(proton.Problem, "archive"):
                proton.install(self.tag, "steam", self.progress)
            self.assertFalse(list(proton.destinations()["steam"].iterdir()))
        self.create_release()
        with patch.object(proton, "MAX_TREE", 8):
            with self.assertRaisesRegex(proton.Problem, "space"):
                proton.install(self.tag, "steam", self.progress)
        self.assertFalse(list(proton.destinations()["steam"].iterdir()))


if __name__ == "__main__":
    unittest.main()
