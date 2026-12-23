"""No personal media, network, session bus or audio output."""
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import wave

base=Path(__file__).resolve().parents[1]/"modules/quickintosh"
sys.path[:0]=[str(base/"gaming/library"),str(base.parents[1]/"shell/src/island-shelf")]
from PIL import Image
import music_library as library
import music_player as player
import music_mpris as mpris
from media_queue import MediaQueue
from gi.repository import GLib


class Music(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home=Path(root.name)
        env=patch.dict(os.environ,dict(HOME=str(self.home), XDG_STATE_HOME=str(self.home/"state"),
            XDG_CACHE_HOME=str(self.home/"cache"), XDG_CONFIG_HOME=str(self.home/"config"),QUICKINTOSH_ISOLATED="1",WLR_BACKENDS="headless"))
        env.start()
        self.addCleanup(env.stop)
        self.db=library.database()
        self.addCleanup(self.db.close)
        self.album=self.home/"album"
        self.album.mkdir()
        Image.new("RGB",(14,14),"blue").save(self.album/"cover.jpg")
        self.songs=[]
        for title in ("Céu","Sea","Ground"):
            path=self.album/("Wave - "+title+".wav")
            with wave.open(str(path),"wb") as stream:
                stream.setparams((1,2,16000,0,"NONE","not compressed"))
                stream.writeframes(bytes(16000*2*12))
            self.songs.append(library.uid(path))
        (self.album/"Wave - Céu.lrc").write_text("[00:00.52]First\n[00:02.00]Second")
        library.import_music(self.db,self.album)

    def run_job(self,op,**data):
        return library.request(self.db,dict(op=op,**data))

    def test_packaged_desktop_uses_system_audio(self):
        engine=player.Playback(self.db,lambda event:None)
        for backend in ("headless","wayland",""):
            with self.subTest(backend=backend), patch.dict(os.environ,WLR_BACKENDS=backend), \
                    patch.object(subprocess,"Popen",side_effect=OSError) as start:
                with self.assertRaises(library.MusicError):engine.process()
                self.assertEqual("--ao=null" in start.call_args.args[0],backend=="headless")

    def test_album_cover_reuse_and_changes(self):
        cover=self.album/"cover.jpg"
        before=self.db.execute("SELECT DISTINCT art FROM songs").fetchone()[0]
        Image.new("RGB",(48,48),"orange").save(cover)
        with patch.object(library,"art_file",wraps=library.art_file) as render:
            library.import_music(self.db,self.album)
            library.import_music(self.db,self.album)
            self.assertEqual(render.call_count,1)
        changed=[row[0] for row in self.db.execute("SELECT art FROM songs")]
        self.assertEqual(3,len(changed))
        self.assertEqual(1,len(set(changed)))
        self.assertTrue(changed[0] and changed[0]!=before)
        cover.unlink()
        with patch.object(library,"embedded",wraps=library.embedded) as read:
            library.import_music(self.db,self.album)
            self.assertEqual(read.call_count,3)
        self.assertFalse(any(row[0] for row in self.db.execute("SELECT art FROM songs")))

    def test_local_and_lyrics(self):
        result=self.run_job("browse",view="search",query="CEU")
        self.assertEqual("Wave",result["items"][0]["artist"])
        self.assertEqual(12,result["items"][0]["seconds"])
        self.assertEqual(1,len(result["items"]))
        self.assertTrue(result["items"][0]["art"].startswith("file:///"))
        self.assertIn("Second",self.run_job("lyrics",id=self.songs[0])["lyrics"]["syncedLyrics"])
        self.assertFalse(self.run_job("lyrics",id=self.songs[1])["lyrics"])
        self.assertEqual(3,self.run_job("browse",view="artists")["items"][0]["size"])

    def test_listening_shelf(self):
        with self.db:
            self.db.execute("UPDATE songs SET album='Dawn'")
            self.db.execute("UPDATE songs SET played=812 WHERE id=?",(self.songs[1],))
        state=self.run_job("state")
        shelf=state["picks"]
        self.assertEqual([self.songs[1]],[t["id"] for t in state["history"]])
        self.assertEqual(["Dawn"],[t["album"] for t in state["releases"]])
        self.assertNotEqual(self.songs[1],state["suggestions"][0]["id"])
        self.assertFalse(any("location" in t for t in state["suggestions"]))
        self.assertEqual([self.songs[1]],[item["id"] for item in shelf])
        self.assertTrue(shelf[0]["heard"] and shelf[0]["isAlbum"])
        self.assertNotIn("location",shelf[0])
        with self.db:
            self.db.execute("UPDATE songs SET artist='Rain' WHERE id=?",(self.songs[2],))
        self.assertEqual(2,len(self.run_job("state")["picks"]))

    def test_shelf_and_persistent_reorder(self):
        key=self.run_job("make",name="Listen later",song=self.songs[0])["list"]
        for song in self.songs[1:]:self.run_job("add",list=key,id=song)
        self.run_job("drop",list=key,id=self.songs[1])
        saved=self.run_job("reorder",list=key,id=self.songs[2],delta=-1)
        self.assertEqual(24,saved["lists"][0]["seconds"])
        self.assertTrue(saved["lists"][0]["art"].startswith("file:"))
        self.assertEqual(self.songs[2],self.run_job("browse",view="playlist",label=key)["items"][0]["id"])
        with self.assertRaises(library.MusicError):self.run_job("reorder",list=key,id=self.songs[1],delta=1)
        with self.assertRaises(library.MusicError):self.run_job("reorder",list=key,id=self.songs[0],delta=5)
        self.run_job("like",id=self.songs[1])
        samples=self.run_job("shelf")["samples"]
        self.assertEqual(3,len(samples["all"]))
        self.assertEqual([self.songs[1]],[item["id"] for item in samples["liked"]])
        self.assertFalse(samples["recent"])
        self.assertTrue(all("location" not in item for rows in samples.values() for item in rows))

    def test_playlists_and_files_stay_on_disk(self):
        doc=self.album/"Chill.m3u8"
        doc.write_text("#EXTM3U\nWave - Sea.wav\nhttps://example.invalid/test.mp3\nWave - Céu.wav")
        key=self.run_job("import",path=doc)["playlist"]
        result=self.run_job("browse",view="playlist",label=key)
        self.assertEqual(["Sea","Céu"],[s["title"] for s in result["items"]])
        self.run_job("like",id=self.songs[0])
        made=self.run_job("make",name="Road",song=self.songs[1])["list"]
        self.run_job("add",list=made,id=self.songs[0])
        self.run_job("drop",list=made,id=self.songs[1])
        self.assertEqual(1,len(self.run_job("browse",view="playlist",label=made)["items"]))
        self.run_job("rename",id=made,name="Run")
        self.run_job("delete",id=key)
        self.run_job("forget",id=library.uid(self.album))
        self.assertEqual(1,self.run_job("state")["songs"])
        self.assertEqual(3,len(list(self.album.glob("*.wav"))))
        self.assertEqual(1,len(self.run_job("browse",view="liked")["items"]))

    def test_inert_web_result(self):
        for url in ("https://youtube.com.example.org/test","file:///tmp/file","http://youtube.com",
                    "https://www.youtube.com@evil.example","https://music.youtube.com:43/test"):
            with self.assertRaises(library.MusicError):library.provider(url)
        mock=json.dumps({"title":"Ocean","id":"abcdefghijk","artist":"Waves","duration":32})
        with patch.object(library,"extractor",return_value=mock.encode()):
            result=self.run_job("web",query="Ocean",provider="youtube")
        song=result["items"][0]
        self.assertEqual(song["artist"],"Waves")
        self.assertNotIn("location",song)
        self.assertEqual(3,self.run_job("state")["songs"])
        self.assertNotIn(song["id"],[item["id"] for item in self.run_job("state")["picks"]])
        self.run_job("save",id=song["id"])
        self.assertIn(song["id"],[item["id"] for item in self.run_job("state")["picks"]])
        self.assertEqual(4,self.run_job("state")["songs"])
        with patch.object(library,"extractor",return_value=b"file:///tmp/xx"):
            with self.assertRaises(library.MusicError):library.playable(library.by_id(self.db,song["id"]))

    def test_relative_gain_controls(self):
        engine=player.Playback(self.db,lambda event:None)
        engine.set("eq",False)
        for i in range(14):engine.set("gain",{"index":2,"delta":1})
        self.assertEqual(12,engine.preferences["gains"][2])
        self.assertTrue(engine.preferences["eq"])
        engine.set("gain",{"index":2,"db":-4})
        engine.set("gain",{"index":2,"delta":-1})
        self.assertEqual(-5,engine.preferences["gains"][2])
        for bad in ({"index":-1,"db":0},{"index":10,"delta":1},{"index":1,"db":13},{"index":0,"delta":True},{}):
            with self.assertRaises(library.MusicError):engine.set("gain",bad)
        engine.save()
        self.assertEqual(-5,player.Playback(self.db,lambda event:None).preferences["gains"][2])

    def test_queue_order_and_settings(self):
        events=[]
        engine=player.Playback(self.db,events.append)
        engine.insert(self.songs)
        engine.insert([self.songs[0]],"next")
        self.assertNotEqual(engine.queue[0]["handle"],engine.queue[1]["handle"])
        rev=engine.revision
        first,last=engine.queue[1]["handle"],engine.queue[-1]["handle"]
        engine.move(first,last,"after",rev)
        with self.assertRaises(library.MusicError):engine.move(last,first,"before",rev)
        self.assertEqual(first,engine.queue[-1]["handle"])
        engine.remove(first)
        engine.set("preset","voice")
        self.assertIn("equalizer=f=",player.audio_filter(engine.preferences))
        engine.set("custom","My room")
        engine.set("preset","flat")
        engine.set("preset","My room")
        engine.set("speed",1.25)
        engine.set("pitch",-1)
        engine.set("volume",24)
        engine.seek(4.5)
        with self.assertRaises(library.MusicError):engine.set("volume",400)
        with self.assertRaises(library.MusicError):engine.set("gains",[9]*11)
        engine.save()
        again=player.Playback(self.db,events.append)
        self.assertEqual("Stopped",again.status)
        self.assertEqual(4.5,again.seconds())
        self.assertEqual(24,again.preferences["volume"])
        self.assertEqual(3,len(again.queue))
        self.assertIsNone(again.child)

    @unittest.skipUnless(os.getenv("QI_MUSIC_TEST")=="private" and shutil.which("mpv"),"Needs disposable dbus-run-session")
    def test_private_mpv_and_island(self):
        self.assertNotIn("/run/user/",os.environ["DBUS_SESSION_BUS_ADDRESS"])
        bus=mpris.BUS
        process=subprocess.Popen([sys.executable,"-B",player.__file__],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
             bufsize=0)
        def close():
            process.stdin.close()
            try:process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdout.close()
        self.addCleanup(close)
        pending=b""
        def write(op,**data):
            process.stdin.write((json.dumps(dict(op=op,**data))+"\n").encode())
        def wait(predicate):
            nonlocal pending
            start=time.monotonic()
            last={}
            while time.monotonic()-start<7:
                if b"\n" not in pending:
                    ready,_,_=select.select([process.stdout],[],[],.25)
                    if not ready:continue
                    chunk=os.read(process.stdout.fileno(),65536)
                    self.assertTrue(chunk,"Player exited")
                    pending+=chunk
                while b"\n" in pending:
                    raw,pending=pending.split(b"\n",1)
                    state=json.loads(raw)
                    self.assertEqual("",state.get("error",""))
                    last=state
                    if predicate(state):return state
            self.fail("Timed out: "+str(last)[:320])
        write("play",ids=self.songs)
        wait(lambda v:v["status"]=="Playing")
        client=MediaQueue()
        queue=client.queue_fetch(bus)
        self.assertEqual(3,len(queue["items"]))
        self.assertEqual("quickgaming",queue["provider"])
        a,b,c=[item["id"] for item in queue["items"]]
        moved=client.queue_action(dict(player=bus,id=c,operation="move",position="before",anchor=b,revision=queue["revision"]))
        self.assertEqual([a,c,b],[r["id"] for r in moved["items"]])
        self.assertRaises(ValueError,client.queue_action,dict(player=bus,id=c,operation="move",position="after",anchor=b,revision=queue["revision"]))
        client.queue_action(dict(player=bus,id=b,operation="remove"))
        client.queue_action(dict(player=bus,id=c,operation="jump"))
        wait(lambda v:v["current"]==c and v["status"]=="Playing")
        write("set",key="preset",value="acoustic")
        write("set",key="pitch",value=1)
        write("set",key="normalize",value=True)
        write("set",key="speed",value=1.25)
        write("set",key="volume",value=50)
        wait(lambda v:v["preferences"]["volume"]==50)
        time.sleep(.3)
        client.queue_call(bus,mpris.PLAYER,"Pause")
        wait(lambda v:v["status"]=="Paused")
        client.queue_call(bus,mpris.PLAYER,"SetPosition",GLib.Variant("(ox)",(c,3_000_000)))
        self.assertEqual(3_000_000,client.queue_property(bus,mpris.PLAYER,"Position"))
        self.assertEqual(.5,client.queue_property(bus,mpris.PLAYER,"Volume"))
        self.assertEqual(2,len(client.queue_fetch(bus)["items"]))
        client.queue_call(bus,mpris.PLAYER,"Play")
        wait(lambda v:v["status"]=="Playing")
        write("stop")
        wait(lambda v:v["status"]=="Stopped")
        write("quit")
        self.assertEqual(0,process.wait(timeout=5))


if __name__=="__main__":unittest.main()
