"""Profile data, playtime, saves and optional TWO private local Tox peers."""
import json
import os
from pathlib import Path
import sys
import subprocess
import select
import tempfile
import time
import unittest
from unittest.mock import patch

lib=Path(__file__).resolve().parents[1]/"modules"/"quickintosh"/"gaming"/"library"
sys.path.insert(0,str(lib))
import game_records as records
import game_social as social
import game_contacts as contacts

GAME={"uid":"steam:301","steamId":"301","name":"River"}
OTHER={"uid":"manual:92","name":"Hill"}


class Session(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir="/dev/shm" if Path("/dev/shm").exists() else None)
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.saved=self.home/"saves"
        self.saved.mkdir()
        self.file=self.saved/"world.bin"
        self.file.write_bytes(b"level 1")
        env=patch.dict(os.environ,dict(HOME=str(self.home),XDG_STATE_HOME=str(self.home/"state"),
                      XDG_CONFIG_HOME=str(self.home/"config"),QUICKINTOSH_ISOLATED="1",WLR_BACKENDS="headless"))
        env.start()
        self.addCleanup(env.stop)
        self.events=[]
        self.store=records.database()
        self.addCleanup(self.store.close)
        self.s=social.Social(self.store,lambda **payload:self.events.append(payload),os.getenv("QI_TOX_LIB",contacts.LIBRARY))
        self.addCleanup(self.s.close)
        self.owner=self.s.selected
        self.s.update("name","Blue")

    def request(self,op,**kwargs):
        return records.request(self.store,dict(op=op,game=GAME,**kwargs))

    def test_ready_handshake_and_quit_boundary(self):
        with subprocess.Popen([sys.executable,"-B",lib/"game_social.py"],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,text=True) as worker:
            try:
                def reply():
                    self.assertTrue(select.select([worker.stdout],[],[],8)[0])
                    return json.loads(worker.stdout.readline())
                self.assertEqual(reply(),{"ready":True})
                worker.stdin.write('{"op":"state"}\n')
                worker.stdin.flush()
                self.assertEqual(reply()["state"]["profile"]["name"],"Blue")
                # A second command in the same read must not run after quit.
                rest,_=worker.communicate('{"op":"quit"}\n{"op":"update","key":"name","value":"Ignored"}\n',timeout=8)
                self.assertEqual(rest,"")
                self.assertEqual(worker.returncode,0)
            finally:
                if worker.poll() is None:worker.terminate()
        self.assertEqual(records.profile(self.store,self.owner)["name"],"Blue")

    def test_count_only_foreground_before_menu_and_switch(self):
        now=[2]
        self.s.activity.clock=lambda:now[0]
        def tick(n,items,key):
            now[0]+=n
            self.s.action(dict(op="games",games=items,id=key))
        tick(0,[GAME],GAME["uid"])
        tick(8,[GAME],"")
        tick(12,[GAME,OTHER],OTHER["uid"])
        tick(11,[GAME],GAME["uid"])
        with self.assertRaisesRegex(contacts.PeerError,"running"):self.s.create("Orange")
        tick(12,[],"")
        data=self.request("game")
        self.assertEqual(31,data["seconds"])
        self.assertEqual(20,data["focus"]["seconds"])
        self.assertNotIn("history",data)
        self.assertNotIn("session",data)
        self.assertNotIn("count",data["focus"])
        self.s.create("Orange")
        self.assertIsNone(self.request("game")["seconds"])
        self.s.switch(self.owner)
        self.assertEqual(31,self.request("game")["seconds"])

    def test_save_and_restore_generates_recovery_copy(self):
        self.request("folder",path=str(self.saved))
        snap=self.request("backup")["backups"][0]["id"]
        self.file.write_bytes(b"level 9")
        data=self.request("restore",id=snap)
        self.assertEqual(b"level 1",self.file.read_bytes())
        self.assertEqual(2,len(data["backups"]))
        row=data["backups"][0]
        self.assertEqual("restore",row["reason"])
        self.request("restore",id=row["id"])
        self.assertEqual(b"level 9",self.file.read_bytes())
        self.assertFalse(self.request("game")["save"]["auto"])

    def test_auto_backup_only_after_confirmed_end(self):
        self.request("folder",path=str(self.saved))
        self.request("auto")
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.s.action(dict(op="games",games=[],exited=False))
        self.assertFalse(self.events)
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.s.action(dict(op="games",games=[],closed=[OTHER["uid"]]))
        self.assertFalse(self.events)
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.s.action(dict(op="games",games=[],closed=[GAME["uid"]]))
        event,=self.events
        records.request(self.store,dict(op="ended",**event["ended"]))
        self.assertEqual("automatic",self.request("game")["backups"][0]["reason"])
        self.request("ended")
        self.assertEqual(1,len(self.request("game")["backups"]))

    def test_stream_never_imports_or_backs_up_local_data(self):
        self.request("folder",path=str(self.saved))
        self.request("auto")
        linked=self.home/"achievements.json"
        linked.write_text('[{"name":"Sample","achieved":0}]')
        self.request("watch",path=str(linked))
        with patch.object(records,"import_awards",side_effect=AssertionError("local edition")):
            self.s.action(dict(op="games",games=[dict(GAME,streaming=True)],id=GAME["uid"]))
            self.s.poll_achievements()
            self.s.action(dict(op="games",games=[],closed=[GAME["uid"]]))
        self.assertFalse(self.events)
        self.assertFalse(self.request("game")["backups"])

    def test_backup_rejects_outside_link_and_corruption(self):
        for folder in (records.root(),self.home,Path("/")):
            with self.assertRaisesRegex(records.RecordError,"folder"):self.request("folder",path=str(folder))
        self.request("folder",path=str(self.saved))
        (self.saved/"bad").symlink_to(self.home)
        with self.assertRaisesRegex(records.RecordError,"file"):self.request("backup")
        (self.saved/"bad").unlink()
        snap=self.request("backup")["backups"][0]["id"]
        (records.root()/"backups"/self.owner/snap/"world.bin").write_bytes(b"unrelated")
        with self.assertRaisesRegex(records.RecordError,"integrity"):self.request("restore",id=snap)
        self.assertEqual(b"level 1",self.file.read_bytes())

    def test_changed_directory_during_copy_does_not_publish_partial_backup(self):
        self.request("folder",path=str(self.saved))
        original=records.sync_dir
        def change(directory):
            (self.saved/"new").write_bytes(b"new data")
            original(directory)
        with patch.object(records,"sync_dir",side_effect=change):
            with self.assertRaisesRegex(records.RecordError,"changed"):self.request("backup")
        self.assertFalse(self.request("game")["backups"])

    def test_restore_refuses_changes_after_recovery_copy(self):
        self.request("folder",path=str(self.saved))
        target=self.request("backup")["backups"][0]
        original=records.backup
        def change(*args):
            original(*args)
            self.file.write_bytes(b"level 10")
        with patch.object(records,"backup",side_effect=change):
            with self.assertRaisesRegex(records.RecordError,"changed"):self.request("restore",id=target["id"])
        self.assertEqual(b"level 10",self.file.read_bytes())

    def test_backup_avoids_broad_folders_and_external_links(self):
        for path in ("Downloads","config","state/quickintosh","config/quickintosh/game",".ssh/id",".local/share/Steam"):
            dest=self.home/path
            dest.mkdir(parents=True,exist_ok=True)
            with self.assertRaisesRegex(records.RecordError,"folder"):self.request("folder",path=str(dest))
        self.request("folder",path=str(self.saved))
        (self.home/"outside").hardlink_to(self.file)
        with self.assertRaisesRegex(records.RecordError,"file"):self.request("backup")

    def test_recursive_copy_and_exact_path_deduplication(self):
        (self.saved/"empty").mkdir()
        sub=self.saved/"campaign"/"area"
        sub.mkdir(parents=True)
        (sub/"slot 2").write_bytes(b"new")
        self.request("folder",path=str(self.saved))
        self.request("auto")
        first=self.request("ended")["backups"][0]
        self.assertEqual(2,first["count"])
        self.assertEqual([first],self.request("ended")["backups"])
        (sub/"slot 2").unlink()
        self.request("restore",id=first["id"])
        self.assertTrue((self.saved/"empty").is_dir())
        self.assertEqual(b"new",(sub/"slot 2").read_bytes())
        sibling=self.home/"local"
        self.saved.rename(sibling)
        self.request("folder",path=str(sibling))
        self.request("auto")
        self.assertEqual(1,len(self.request("ended")["backups"]))

    def test_read_only_details_leave_no_activity_and_ids_are_exact(self):
        self.request("game")
        self.s.action(dict(op="games",games=[GAME],id=""))
        self.s.action(dict(op="games",games=[],id=""))
        self.assertEqual(0,self.store.execute("SELECT count(*) FROM playtime").fetchone()[0])
        prefix="desktop:"+"x"*350
        games=[dict(OTHER,uid=prefix+suffix) for suffix in (" one","  one"," two")]
        now=[0]
        self.s.activity.clock=lambda:now[0]
        for n,entry in enumerate(games):
            self.s.action(dict(op="games",games=games,id=entry["uid"]))
            now[0]+=n+1
        self.s.action(dict(op="games",games=[],id=""))
        self.assertEqual([1,2,3],[records.game_stats(self.store,self.owner,g["uid"])["focus"]["seconds"] for g in games])
        for bad in ("x"*401,"   ","title\nother",17):
            with self.assertRaisesRegex(records.RecordError,"game"):records.game_info(dict(GAME,uid=bad))

    def test_panel_only_counts_observed_focus_and_linked_awards(self):
        now=[1000.]
        self.s.activity.clock=lambda:now[0]
        def publish(games,focus=""):
            self.s.action(dict(op="games",games=games,id=focus))
            return {r["uid"]:r for r in self.s.snapshot()["openGames"]}
        self.assertFalse(publish([]))
        uid=GAME["uid"]
        self.assertEqual({"uid":uid,"seconds":0},publish([GAME],uid)[uid])
        now[0]+=8.4
        self.assertEqual(8,publish([GAME,OTHER])[uid]["seconds"])
        now[0]+=3600
        self.assertEqual(8,publish([GAME,OTHER],OTHER["uid"])[uid]["seconds"])
        now[0]+=25
        linked=self.home/"export.json"
        linked.write_text(json.dumps([dict(name="One",achieved=0),dict(name="Two",achieved=1)]))
        self.request("watch",path=str(linked))
        rows=publish([GAME,OTHER])
        self.assertEqual(dict(uid=uid,seconds=8,source="local",done=1,total=2),rows[uid])
        self.assertEqual(dict(uid=OTHER["uid"],seconds=25),rows[OTHER["uid"]])
        self.assertEqual([],self.s.activity.overlay("another-user"))
        self.assertNotIn("openGames",self.s.document())
        self.assertFalse(publish([]))
        self.assertEqual(0,publish([GAME])[uid]["seconds"])
        self.assertEqual(8,self.request("game")["focus"]["seconds"])

    def test_stale_import_keeps_previous_snapshot_and_pin(self):
        file=self.home/"export.json"
        def change(entries):
            new=self.home/"new"
            new.write_text(json.dumps(entries))
            os.utime(new,ns=(10**9,10**9))
            new.replace(file)
        change([{"id":"one","achieved":0},{"id":"two","achieved":0}])
        data=self.request("watch",path=str(file))
        self.assertFalse(data["watchChanged"])
        self.request("pin",code="two",provider="local")
        change([{"id":"one","achieved":1},{"id":"two"}])
        self.assertTrue(self.request("game")["watchChanged"])
        with self.assertRaisesRegex(records.RecordError,"awards"):self.request("refreshAwards")
        data=self.request("game")
        self.assertEqual(0,data["earned"])
        self.assertTrue(data["watchChanged"])
        self.assertEqual("two",data["achievements"][0]["code"])
        change([{"id":"one","achieved":1},{"id":"two","achieved":0}])
        fresh=self.request("refreshAwards")
        self.assertFalse(fresh["watchChanged"])
        self.assertEqual(1,fresh["earned"])
        self.assertTrue(fresh["achievements"][0]["pinned"])
        self.assertFalse(self.events)
        file.unlink()
        with self.assertRaisesRegex(records.RecordError,"awards"):self.request("refreshAwards")
        self.assertFalse(self.request("game")["watchReadable"])

    def test_late_poll_cannot_restore_unlinked_source(self):
        path=self.home/"current.json"
        path.write_text('[{"id":"A","achieved":0}]')
        self.request("watch",path=str(path))
        link=self.store.execute("SELECT link FROM watched").fetchone()[0]
        self.request("unwatch")
        with self.assertRaisesRegex(records.RecordError,"changed"):
            records.import_awards(self.store,self.owner,GAME,path,link)
        self.assertFalse(self.request("game")["watch"])
        self.request("watch",path=str(path))
        path.write_text('[{"id":"A","achieved":1}]')
        with self.assertRaisesRegex(records.RecordError,"changed"):
            records.import_awards(self.store,self.owner,GAME,path,link)
        self.assertEqual(0,self.request("game")["earned"])

    def test_migration_does_not_guess_previous_file_version(self):
        file=self.home/"legacy.json"
        file.write_text('[{"id":"A","achieved":1}]')
        with self.store:
            self.store.execute("ALTER TABLE watched DROP COLUMN fingerprint")
            self.store.execute("ALTER TABLE watched DROP COLUMN link")
            self.store.execute("INSERT INTO watched VALUES(?,?,?,?)",(self.owner,GAME["uid"],str(file),file.stat().st_mtime_ns))
        upgraded=records.database()
        self.addCleanup(upgraded.close)
        self.assertTrue(self.request("game")["watchChanged"])
        self.assertTrue(upgraded.execute("SELECT link FROM watched").fetchone()[0])
        self.assertFalse(self.request("refreshAwards")["watchChanged"])

    def test_unknown_and_conflicting_award_states(self):
        xml=b"<playerstats><achievements><achievement><name>Mystery</name></achievement></achievements></playerstats>"
        with self.assertRaisesRegex(records.RecordError,"awards"):records.parse_awards(xml)
        duplicate=[{"name":"One","achieved":0},{"name":"One","achieved":1}]
        with self.assertRaisesRegex(records.RecordError,"awards"):records.parse_awards(json.dumps(duplicate).encode())
        locked=[{"name":"One","achieved":0,"unlocktime":1000}]
        self.assertEqual(0,records.parse_awards(json.dumps(locked).encode())[0][-1])

    def test_achievement_file_change_and_pin(self):
        path=self.home/"awards.json"
        def award(number):
            path.write_text(json.dumps({"playerstats":{"appid":301,"achievements":[
                {"apiname":"abc","name":"One","achieved":number,"description":"Reach level 2"}]}}))
            os.utime(path,ns=(time.time_ns(),time.time_ns()+number*1000000000))
        award(0)
        self.assertFalse(self.request("watch",path=str(path))["achievements"][0]["unlocked"])
        self.request("pin",code="abc",provider="local")
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.s.poll_achievements()
        self.assertEqual([],self.events)
        award(1)
        self.s.poll_achievements()
        self.s.poll_achievements()
        notice,=self.events
        self.assertEqual("One",notice["notification"]["title"])
        self.assertEqual(1,self.request("game")["achievements"][0]["pinned"])
        self.assertNotIn("earned",self.s.document())
        self.s.update("show_awards",True)
        self.assertEqual(1,self.s.document()["earned"])
        self.assertNotIn("game",self.s.document())
        self.s.update("show_game",True)
        self.assertEqual("River",self.s.document()["game"])
        self.s.update("show_time",True)
        self.assertNotIn("recent",self.s.document())
        self.s.activity.running[GAME["uid"]]["last"]-=30
        self.s.activity.flush()
        self.assertEqual(["River"],self.s.document()["recent"])
        self.assertNotIn("steam",self.s.document())
        profile=social.shared(self.s.document())
        self.assertEqual(profile["gameCount"],1)
        self.assertEqual(profile["recentSeconds"],[profile["seconds"]])
        self.assertEqual(social.shared({"recent":["Old"]})["recentSeconds"],[None])
        self.assertEqual(social.shared({"recent":[0,"New"],"recentSeconds":[42,17]})["recentSeconds"],[17])
        self.s.update("show_time",False)
        self.assertTrue({"recent","seconds","gameCount","recentSeconds"}.isdisjoint(self.s.document()))

    def test_alerts_only_between_observed_open_and_close(self):
        path=self.home/"progress.json"
        def update(value):
            new=self.home/"snapshot"
            new.write_text(json.dumps([{"id":"trail","name":"Trail","achieved":value}]))
            # An atomic replacement can keep the previous modification date.
            os.utime(new,ns=(1_000_000_000,1_000_000_000))
            new.replace(path)

        update(0)
        self.request("watch",path=str(path))
        update(1)
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.assertTrue(self.request("game")["achievements"][0]["unlocked"])
        self.assertFalse(self.events)
        update(0)
        self.s.poll_achievements()
        update(1)
        self.s.action(dict(op="games",games=[],id=""))
        self.assertFalse(self.s.award_snapshots or self.events)
        # The update during the previous session cannot pop up on re-entry.
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        self.assertFalse(self.events)
        update(0)
        self.s.poll_achievements()
        path.write_text("[")
        self.s.poll_achievements()
        self.assertFalse(self.events)
        update(1)
        self.s.action(dict(op="games",games=[],id="",closed=[GAME["uid"]]))
        notice,=self.events
        self.assertEqual("Trail",notice["notification"]["title"])
        self.assertFalse(self.s.award_snapshots)
        self.s.poll_achievements()
        self.assertEqual(1,len(self.events))

    def test_missing_file_on_entry_sets_a_silent_baseline_when_it_appears(self):
        path=self.home/"progress.json"
        path.write_text('[{"id":"one","achieved":0}]')
        self.request("watch",path=str(path))
        path.unlink()
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        path.write_text('[{"id":"one","achieved":1}]')
        self.s.poll_achievements()
        self.assertTrue(self.request("game")["achievements"][0]["unlocked"])
        self.assertFalse(self.events)
        self.request("unwatch")
        self.s.poll_achievements()
        self.assertFalse(self.s.award_snapshots)

    def test_unfocused_launch_does_not_fabricate_activity_or_progress(self):
        self.s.action(dict(op="games",games=[GAME],id=""))
        self.s.activity.running[GAME["uid"]]["last"]-=20
        self.s.action(dict(op="games",games=[],id=""))
        data=self.request("game")
        self.assertIsNone(data["focus"])
        self.assertIsNone(data["seconds"])
        self.assertIsNone(data["earned"])
        self.assertFalse(data["games"] or data["save"] or data["backups"] or data["achievements"])
        for doc in ({"achievements":[{"name":"Not a result"}]},[{"name":"Game","unlocked":2}]):
            with self.assertRaises(records.RecordError):records.parse_awards(json.dumps(doc).encode())
        with self.assertRaises(records.RecordError):self.request("steam")

    def test_selected_steam_cache_only_exposes_matching_counters(self):
        path=self.home/"achievement_progress.json"
        value=[301,{"appid":301,"unlocked":2,"total":3,"cache_time":1250}]
        path.write_text(json.dumps({"nVersion":2,"mapCache":[[9,{"appid":9}],value]}))
        data=self.request("watch",path=str(path))
        self.assertEqual({"unlocked":2,"total":3,"stamp":1250},data["steamCounts"])
        self.assertEqual([],data["achievements"])
        self.assertIsNone(data["earned"])
        self.assertTrue(data["watchReadable"])
        self.s.action(dict(op="games",games=[GAME,dict(OTHER,steamId="301")],id=""))
        projected=self.s.snapshot()["openGames"]
        self.assertEqual(dict(uid=GAME["uid"],seconds=0,source="steam",done=2,total=3),projected[0])
        self.assertEqual(dict(uid=OTHER["uid"],seconds=0),projected[1])
        for game in (dict(OTHER,steamId="301"),dict(GAME,uid="steam:302")):
            with self.assertRaises(records.RecordError):
                records.request(self.store,dict(op="watch",game=game,path=str(path)))
        for rows in ([value,value],[[301,dict(value[1],total=1)]],[[301,dict(value[1],unlocked=True)]],[]):
            with self.assertRaises(records.RecordError):
                records.parse_counts(json.dumps({"mapCache":rows}).encode(),"steam:301")
        path.unlink()
        self.assertFalse(self.request("game")["watchReadable"])
        data=self.request("unwatch")
        self.assertIsNone(data["steamCounts"])
        self.assertEqual("",data["watch"])

    def test_different_folder_cannot_restore_an_unrelated_copy(self):
        self.request("folder",path=str(self.saved))
        copy=self.request("backup")["backups"][0]
        old=self.request("unlink")
        self.assertEqual([],old["backups"])
        sibling=self.home/"other"
        sibling.mkdir()
        self.assertFalse(self.request("folder",path=str(sibling))["backups"])
        with self.assertRaises(records.RecordError):self.request("restore",id=copy["id"])
        self.assertEqual([copy],self.request("folder",path=str(self.saved))["backups"])
        self.saved.rename(self.home/"renamed")
        info=self.request("game")["save"]
        self.assertFalse(info["readable"] or info["writable"])
        self.assertFalse(self.request("unlink")["save"])

    def test_inbox_targets_only_rows_the_player_saw(self):
        self.s.action(dict(op="notice",kind="download",title="First"))
        old=self.s.snapshot()["updates"][0]["token"]
        self.s.action(dict(op="notice",kind="clip",title="Second",silent=True))
        self.s.action(dict(op="read",tokens=[old]))
        self.assertEqual([1,0],[it["unread"] for it in self.s.snapshot()["updates"]])
        self.s.action(dict(op="clear",tokens=[old]))
        self.assertEqual(["Second"],[it["title"] for it in self.s.snapshot()["updates"]])
        self.s.action(dict(op="clear",tokens=[self.s.snapshot()["updates"][0]["token"]]))
        self.s.action(dict(op="notice",kind="download",title="Third"))
        # SQLite may reuse a row number once the last item disappears.
        self.s.action(dict(op="clear",tokens=[old]))
        self.assertEqual("Third",self.s.snapshot()["updates"][0]["title"])
        last=self.s.snapshot()["updates"][0]["token"]
        self.s.create("Green")
        self.s.action(dict(op="clear",tokens=[last]))
        self.s.switch(self.owner)
        self.assertEqual(last,self.s.snapshot()["updates"][0]["token"])
        with self.assertRaises(contacts.PeerError):self.s.action(dict(op="clear"))

    def test_profile_preferences_are_private_and_removal_is_scoped(self):
        from PIL import Image
        from urllib.parse import unquote,urlparse
        photo=self.home/"fundo #1.png"
        Image.new("RGB",(512,384),"black").save(photo)
        self.s.action(dict(op="background",owner=self.owner,value=photo.as_uri()))
        self.s.action(dict(op="reply",owner=self.owner,slot=2,value="Mais uma?"))
        data=self.s.snapshot()["profile"]
        self.assertEqual({"2":"Mais uma?"},data["replies"])
        copied=Path(unquote(urlparse(data["background"]).path))
        with Image.open(copied) as image:self.assertEqual((1920,1080),image.size)
        self.assertTrue(photo.exists())
        self.assertFalse({"background","replies","hasBackups"}.intersection(self.s.document()))
        for invalid in [-1,6,None,True,"1"]:
            with self.assertRaisesRegex(contacts.PeerError,"profile"):
                self.s.action(dict(op="reply",owner=self.owner,slot=invalid,value="test"))
        with self.assertRaisesRegex(contacts.PeerError,"portrait"):
            self.s.action(dict(op="background",owner=self.owner,value="file://example.org"+str(photo)))
        self.s.create("Orange")
        second=self.s.selected
        self.assertFalse(self.s.snapshot()["profile"]["background"])
        self.assertFalse(self.s.snapshot()["profile"]["replies"])
        with self.assertRaisesRegex(contacts.PeerError,"profile"):
            self.s.action(dict(op="removeProfile",owner=self.owner,confirmed=True))
        self.s.switch(self.owner)
        with self.assertRaisesRegex(contacts.PeerError,"profile"):
            self.s.action(dict(op="removeProfile",owner=self.owner,confirmed="yes"))
        self.s.action(dict(op="games",games=[GAME],id=GAME["uid"]))
        with self.assertRaisesRegex(contacts.PeerError,"running"):
            self.s.action(dict(op="removeProfile",owner=self.owner,confirmed=True))
        self.s.action(dict(op="games",games=[],id=""))
        self.assertEqual("Mais uma?",self.s.snapshot()["profile"]["replies"]["2"])
        self.s.action(dict(op="removeProfile",owner=self.owner,confirmed=True))
        self.assertEqual(second,self.s.selected)
        self.assertFalse(copied.exists())
        self.assertTrue(photo.exists())
        self.assertEqual(0,self.store.execute("SELECT count(*) FROM replies").fetchone()[0])
        self.s.action(dict(op="removeProfile",owner=second,confirmed=True))
        self.assertNotIn(self.s.selected,(second,self.owner))
        self.assertEqual(1,len(self.s.snapshot()["profiles"]))

    def test_remove_profile_protects_local_backups(self):
        self.request("folder",path=str(self.saved))
        self.request("backup")
        self.assertTrue(self.s.snapshot()["profile"]["hasBackups"])
        with self.assertRaisesRegex(contacts.PeerError,"backups"):
            self.s.action(dict(op="removeProfile",owner=self.owner,confirmed=True))
        self.assertEqual(self.owner,records.active(self.store))
        self.assertEqual(1,len(self.request("game")["backups"]))
        self.assertEqual(b"level 1",self.file.read_bytes())

    def test_portraits_private_cropped_and_revocable(self):
        from PIL import Image
        from urllib.parse import unquote,urlparse
        path=self.home/"local.png"
        image=Image.new("RGB",(288,400),"#3d9f90")
        metadata=image.getexif()
        metadata[315]="only local"
        image.save(path,exif=metadata)
        def apply(value,subject=""):
            self.s.action(dict(op="portrait",owner=self.owner,id=subject,value=str(value)))
        apply(path)
        uri=self.s.snapshot()["profile"]["picture"]
        copy=Path(unquote(urlparse(uri).path))
        self.assertNotEqual(path,copy)
        self.assertEqual(0o600,copy.stat().st_mode & 0o777)
        with Image.open(copy) as saved:
            self.assertEqual((384,384),saved.size)
            self.assertFalse(saved.getexif())
        self.assertNotIn("picture",self.s.document())
        self.assertNotIn("picture",social.shared({"picture":uri}))
        self.assertNotIn(str(path),json.dumps(self.s.snapshot()))
        link=self.home/"link.png"
        link.symlink_to(path)
        with self.assertRaisesRegex(contacts.PeerError,"portrait"):apply(link)
        self.assertEqual(uri,self.s.snapshot()["profile"]["picture"])
        key="B"*64
        with self.assertRaisesRegex(contacts.PeerError,"address"):apply(path,key)
        with self.store:
            self.store.execute("INSERT INTO friends(owner,public,alias,relation) VALUES (?,?,?,?)",
                    (self.owner,key,"Rio","friend"))
        self.s.action(dict(op="background",owner=self.owner,id=key,value=str(path)))
        banner=self.s.snapshot()["friends"][0]["background"]
        self.assertFalse(self.s.snapshot()["profile"]["background"])
        self.assertNotIn(banner,json.dumps(self.s.document()))
        with Image.open(Path(unquote(urlparse(banner).path))) as saved:
            self.assertEqual((1920,1080),saved.size)
            self.assertFalse(saved.getexif())
        self.s.action(dict(op="background",owner=self.owner,id=key,value=""))
        self.assertFalse(self.s.snapshot()["friends"][0]["background"])
        apply(path,key)
        selected=self.s.snapshot()["friends"][0]["picture"]
        self.assertTrue(selected.startswith("file:"))
        self.assertNotEqual(uri,selected)
        apply("",key)
        self.assertFalse(self.s.snapshot()["friends"][0]["picture"])
        self.s.create("Guest")
        self.assertFalse(self.s.snapshot()["profile"]["picture"])
        with self.assertRaisesRegex(contacts.PeerError,"profile"):apply(path)
        self.s.switch(self.owner)
        self.s.update("avatar","moon")
        self.assertFalse(copy.exists())
        self.assertTrue(path.is_file())

    def test_message_content_stays_in_chat(self):
        key="B"*64
        with self.store:
            self.store.execute("INSERT INTO friends(owner,public,alias,relation) VALUES (?,?,?,?)",
                    (self.owner,key,"Rio","friend"))
        self.s.store_chat(key,"private content",False)
        item,=self.s.snapshot()["updates"]
        self.assertEqual(key,item["target"])
        self.assertNotIn("private content",json.dumps(item))
        self.assertNotIn("private content",json.dumps(self.s.snapshot()))
        self.s.action(dict(op="previews",owner="unselected",enabled=True))
        self.assertFalse(self.s.snapshot()["friends"][0]["excerpt"])
        self.s.action(dict(op="previews",owner=self.owner,enabled=True))
        self.assertEqual(self.s.snapshot()["friends"][0]["excerpt"],"private content")
        self.assertNotIn("private content",json.dumps(self.s.document()))
        self.s.action(dict(op="previews",owner=self.owner,enabled=False))
        self.assertFalse(self.s.snapshot()["friends"][0]["excerpt"])
        self.s.action(dict(op="chat",id=key))
        self.assertFalse(self.s.snapshot()["updates"][0]["unread"])
        self.assertEqual("private content",self.s.snapshot()["messages"][0]["message"])

    def test_public_achievement_file(self):
        doc=b"<playerstats><game><appID>301</appID></game><achievements><achievement closed='1'><apiname>First</apiname><name>One</name><unlockTimestamp>5</unlockTimestamp></achievement></achievements></playerstats>"
        self.assertEqual(("First","One","",1,5),records.parse_awards(doc,"301")[0])
        with self.assertRaises(records.RecordError):records.parse_awards(doc,"302")
        with self.assertRaises(records.RecordError):records.parse_awards(b"<!DOCTYPE xml>"+doc,"301")

    def test_packaged_desktop_allows_explicit_connect(self):
        with patch.dict(os.environ,WLR_BACKENDS=""), patch.object(self.s,"ensure_address"), \
                patch.object(contacts,"Peer",side_effect=contacts.PeerError("mock")) as start:
            start.assert_not_called()
            with self.assertRaisesRegex(contacts.PeerError,"mock"):self.s.connect()
            self.assertTrue(start.call_args.kwargs["online"])
        self.assertIsNone(self.s.peer)

    def test_privacy_boundaries(self):
        self.assertEqual("off",self.s.network)
        with self.assertRaisesRegex(contacts.PeerError,"offline"):self.s.connect()
        self.assertIsNone(self.s.peer)
        self.assertNotIn("identity",self.s.snapshot()["profile"])
        other=contacts.ADDRESS.pattern
        with self.assertRaises(contacts.PeerError):self.s.action(dict(op="add",value=other))
        self.assertEqual([],self.s.snapshot()["friends"])
        self.assertEqual("game",social.shared({"avatar":"file:///home/x"})["avatar"])
        self.assertIsNone(social.shared({"seconds":True})["seconds"])
        self.assertEqual([],contacts.parse_nodes(json.dumps({"nodes":[{"ipv4":"127.0.0.1","public_key":"F"*64,"status_udp":True,"port":8888}]})))

    @unittest.skipUnless(os.getenv("QI_TOX_LIB"),"Requires c-toxcore, private loopback only")
    def test_two_peers_and_shelf_delivery(self):
        self.s.ensure_address()
        before=self.s.snapshot()["profile"]["address"]
        self.s.create("Green")
        self.s.ensure_address()
        other=self.s.selected
        self.s.switch(self.owner)
        right=social.Social(self.store,lambda **event:None,os.environ["QI_TOX_LIB"])
        self.addCleanup(right.close)
        right.switch(other)
        self.s.connect(local=True)
        right.connect(local=True)
        self.assertEqual(before,self.s.peer.address)
        self.s.peer.bootstrap([right.peer.loopback()])
        right.peer.bootstrap([self.s.peer.loopback()])
        start=time.monotonic()
        def wait(until):
            while not until():
                self.s.poll()
                right.poll()
                if time.monotonic()-start>50:self.fail("local peers did not exchange events")
                time.sleep(.02)
        a=self.s.peer.address[:64]
        b=right.peer.address[:64]
        self.s.action(dict(op="add",value=right.peer.address))
        wait(lambda:right.friend(a,"request"))
        self.assertEqual("pending",self.s.friend(b)["relation"])
        right.action(dict(op="accept",id=a))
        wait(lambda:self.s.peer.active(b) and self.s.friend(b,"friend") and right.peer.active(a))
        self.s.update("bio","Evenings")
        wait(lambda:"Evenings" in right.friend(a)["activity"])
        self.s.action(dict(op="message",id=b,value="Primeira partida"))
        wait(lambda:right.friend(a)["unread"]==1)
        right.action(dict(op="chat",id=a))
        self.assertEqual("Primeira partida",right.snapshot()["messages"][0]["message"])
        self.s.action(dict(op="chat",id=b))
        wait(lambda:self.s.snapshot()["messages"][0]["delivered"])
        right.action(dict(op="block",id=a))
        self.assertFalse(right.peer.active(a))
        self.assertEqual("blocked",right.friend(a)["relation"])
        self.s.disconnect()
        self.s.action(dict(op="message",id=b,value="Later"))
        self.assertEqual(1,self.s.snapshot()["messages"][-1]["queued"])
        self.s.action(dict(op="remove",id=b))
        self.assertEqual([],self.s.snapshot()["friends"])


if __name__=="__main__":unittest.main()
