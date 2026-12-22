"""Offline catalogue tests and an opt-in aria2 integration on private loopback."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from threading import Thread
import time
import unittest
import zipfile
import tarfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"modules/quickintosh/gaming/library"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"modules/quickintosh/dock"))
import game_shop as shop
import game_sources as source
import game_transfers as transfers

ITEM = {"title":"Far Away", "uris":["https://example.org/a.zip","https://example.org/b.zip"],
        "fileSize":"1 GB", "uploadDate":"2026-09-14", "steamId":501}
TEST_DOC = {"name":"Local Archive","downloads":[ITEM]}


class Downloads(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir="/dev/shm" if Path("/dev/shm").is_dir() else None)
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        ctx = patch.dict(os.environ,dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/".config"),
           XDG_STATE_HOME=str(self.home/"state"), XDG_DATA_HOME=str(self.home/"data"),
           XDG_CACHE_HOME=str(self.home/"cache"), NO_PROXY="127.0.0.1",no_proxy="127.0.0.1"),clear=False)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.db = source.database()
        self.addCleanup(self.db.close)
        self.path = self.home/"source.json"
        self.path.write_text(json.dumps(TEST_DOC))
        self.events = []

    def preview(self):
        return source.import_catalog(self.db,str(self.path))["preview"]

    def add(self):
        return source.import_catalog(self.db,str(self.path),self.preview()["revision"])["imported"]

    def request(self, **params):
        info = transfers.describe(self.db, params)[0]
        params["signature"] = info["signature"]
        return params

    def test_library_logo_is_localized_bounded_and_cached(self):
        import game_media as media
        import io
        from PIL import Image
        logo = {"image":{"english":"logo.png","brazilian":"a"*40+"/logo.png"}}
        common = {"library_assets_full":{"library_logo":logo}}
        data = {"data":{"620":{"common":common}}}
        with patch.object(media.urllib.request,"build_opener") as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.read.side_effect=lambda limit: json.dumps(data).encode()
            self.assertEqual(media.library_logo("620","pt_BR"),media.IMAGES+"620/"+logo["image"]["brazilian"])
            logo["image"]["brazilian"]="../bad.png"
            self.assertEqual(media.library_logo("620","pt_BR"),media.IMAGES+"620/logo.png")
            logo["image"]["english"]="https://example.org/other.png"
            with self.assertRaises(ValueError):
                media.library_logo("620","en")
            logo["image"]["english"]="logo.png"
            buffer=io.BytesIO()
            picture=Image.new("RGBA",(120,80))
            picture.paste("white",(10,10,110,70))
            picture.save(buffer,"PNG")
            with patch.object(media.Client,"fetch",return_value=buffer.getvalue()) as fetch:
                request={"action":"logo","id":"620","language":"en"}
                self.assertEqual(media.main(request),media.main(request))
                fetch.assert_called_once()
                target=media.store.base()/"titles/620-en.png"
                with Image.open(target) as cached:
                    self.assertEqual(cached.size,(100,60))
                media.main({"action":"clear"})
                self.assertFalse(target.exists())

    def test_public_search_does_not_grant_ownership(self):
        with patch.object(source.urllib.request,"urlopen") as get, patch.object(source,"public_art"):
            answer = get.return_value.__enter__.return_value
            answer.geturl.return_value = "https://store.steampowered.com/api/storesearch/"
            answer.read.return_value = json.dumps({"items":[{"type":"app","id":620,"name":"Portal 2"},
                {"type":"app","id":"../invalid","name":"Other"}]}).encode()
            titles, offline = source.discover(self.db,"portal","pt_BR")
            self.assertFalse(offline)
            self.assertEqual(titles,{"620":"Portal 2"})
            self.assertEqual(source.discover(self.db,"portal","pt_BR")[0],titles)
            get.assert_called_once()
            self.assertEqual(source.assemble(self.db,[],"portal",0,availability="owned",public=titles)["count"],0)
            row = source.assemble(self.db,[],"portal",0,public=titles)["products"][0]
            self.assertEqual(row["origins"][0]["id"],"public:620")
            with patch.object(source.shutil,"which",return_value="steam"):
                self.assertEqual(source.store_command(self.db,"public:620"),["steam","steam://store/620"])
                with self.assertRaises(source.StoreError):
                    source.store_command(self.db,"public:621")
                self.db.execute("INSERT INTO listing_art VALUES (?,?,?)",("620",int(time.time()),'{"freeSteam":true}'))
                self.assertEqual(source.store_command(self.db,"public:620"),["steam","steam://install/620"])
            self.db.execute("UPDATE discovery SET checked=0")
            get.side_effect=TimeoutError()
            self.assertEqual(source.discover(self.db,"portal","pt_BR"),(titles,True))

    def test_store_merge_preserves_download_and_account(self):
        self.add()
        source.import_steam(self.db,json.dumps({"games":[{"appid":501,"name":"Far Away"}]}))
        with patch.object(source,"public_art"):
            result=source.assemble(self.db,[],"",0,public={"501":"Far Away"})
        self.assertEqual(result["count"],1)
        options=result["products"][0]["origins"]
        self.assertEqual(options[0]["provider"],"steam")
        self.assertEqual(len(options),3)
        self.assertTrue(all(o.get("provider")!="public" for o in options))

    def test_preview_cannot_silently_change_or_replace(self):
        preview = self.preview()
        self.assertEqual(1,preview["count"])
        self.assertEqual([],source.sources(self.db))
        self.path.write_text(json.dumps(dict(TEST_DOC, name="Modified")))
        with self.assertRaisesRegex(source.StoreError,"changed"):
            source.import_catalog(self.db,str(self.path),preview["revision"])
        uid = self.add()
        self.path.write_text("[]")
        with self.assertRaisesRegex(source.StoreError,"source"):
            source.import_catalog(self.db,"",refresh=uid)
        self.assertEqual(1,source.sources(self.db)[0]["count"])
        self.assertEqual(0o600, (source.state_dir()/"catalog.sqlite").stat().st_mode & 0o777)

    def test_prefers_store_and_combines_only_matching_games(self):
        self.add()
        source.import_steam(self.db,json.dumps({"response":{"games":[{"appid":501,"name":"Far Away"}]}}))
        catalog=source.assemble(self.db,[],"far",0)
        self.assertEqual(1,catalog["count"])
        options=catalog["products"][0]["origins"]
        self.assertEqual(["Steam","Local Archive","Local Archive"],[r["label"] for r in options])
        self.assertEqual("example.org",options[1]["domain"])
        self.assertNotIn("https://",json.dumps(options))
        self.assertEqual([],source.assemble(self.db,[],"Farther",0)["products"])
        self.assertEqual(["https","https"],[v["kind"] for v in options[1:]])
        with patch.object(shutil,"which",return_value="/trusted"):
            self.assertEqual(["steam","steam://install/501"],source.store_command(self.db,options[0]["id"]))
        with self.assertRaisesRegex(source.StoreError,"missing"):
            source.store_command(self.db,"steam:501")

    def test_catalogue_filters_and_precedence_do_not_grant_install_rights(self):
        self.add()
        source.import_steam(self.db,json.dumps({"games":[{"appid":501,"name":"Far Away"},{"appid":503,"name":"New Day"}]}))
        games=[dict(uid="manual:1",name="Another game",installed=True,steamId="504")]
        def read(mode="all",sort="default"):
            return source.assemble(self.db,games,"",0,availability=mode,sort=sort)["products"]
        self.assertEqual(["Another game"],[p["name"] for p in read("installed")])
        self.assertEqual(["New Day","Far Away"],[p["name"] for p in read("available","reverse")])
        self.assertEqual(2,len(read("owned")))
        self.assertEqual(["Far Away"],[p["name"] for p in read("sources")])
        self.assertEqual([],read("installed")[0]["origins"])
        self.assertTrue(source.settings(self.db)["preferLibrary"])
        source.configure(self.db,"originOrder",["sources","gog","steam","legendary","nile"])
        self.assertEqual("steam",read("sources")[0]["origins"][0]["store"])
        source.configure(self.db,"preferLibrary",False)
        self.assertEqual("https",read("sources")[0]["origins"][0]["kind"])
        for invalid in (None, ["sources"]*5, ["gog","steam","legendary",[],"sources"]):
            with self.assertRaisesRegex(source.StoreError,"option"):
                source.configure(self.db,"originOrder",invalid)
        with self.assertRaisesRegex(source.StoreError,"source"):read("bad")

    def test_source_filter_preserves_release_order_at_limit(self):
        releases=[dict(ITEM,uris=[f"https://mirror{i}.example.org/game.zip"]) for i in range(34)]
        self.path.write_text(json.dumps(dict(TEST_DOC,downloads=releases)))
        channel=self.add()
        source.import_steam(self.db,json.dumps({"games":[{"appid":501,"name":"Far Away"}]}))
        entry=source.assemble(self.db,[],"",0,channel=channel)["products"][0]
        self.assertNotIn("_selectedOffers",entry)
        self.assertEqual(entry["origins"][0]["store"],"steam")
        self.assertEqual([o["domain"] for o in entry["origins"][1:]],
                         [f"mirror{i}.example.org" for i in range(29)])

    def test_filter_is_paginated_and_keeps_other_valid_origins(self):
        channel=self.add()
        rows=[dict(appid=i,name="Steam "+str(i)) for i in range(1,31)]
        rows.append(dict(appid=501,name="Far Away"))
        source.import_steam(self.db,json.dumps({"games":rows}))
        data=source.assemble(self.db,[],"",1,channel="Steam")
        self.assertEqual((31,1,7),(data["count"],data["page"],len(data["products"])))
        result=source.assemble(self.db,[],"",0,channel=channel)
        self.assertEqual(1,result["count"])
        entry=result["products"][0]
        self.assertEqual(["store","https","https"],[e["kind"] for e in entry["origins"]])
        self.assertEqual(channel,entry["origins"][1]["sourceId"])
        self.assertNotIn("_channel",entry)
        self.assertEqual(0,source.assemble(self.db,[],"other",0,channel=channel)["count"])
        source.change_source(self.db,channel,False)
        self.assertEqual(0,source.assemble(self.db,[],"",0,channel=channel)["count"])
        with self.assertRaisesRegex(source.StoreError,"source"):source.assemble(self.db,[],"",0,channel="invalid")

    def test_only_imported_account_entries_may_offer_steam_installation(self):
        self.add()
        library=[dict(uid="steam:501",name="Far Away",installed=False,steamId="501"),
                 dict(uid="manual:31",name="Far Away",installed=True,steamId="501")]
        result=source.assemble(self.db,library,"",0)["products"]
        self.assertEqual(1,len(result))
        self.assertEqual("manual:31",result[0]["installed"])
        self.assertEqual(["https","https"],[o["kind"] for o in result[0]["origins"]])
        source.import_steam(self.db,json.dumps({"games":[{"appid":501,"name":"Far Away"}]}))
        option=source.assemble(self.db,library,"",0)["products"][0]["origins"][0]
        self.assertEqual("steam",option["provider"])
        with self.db:self.db.execute("DELETE FROM accounts WHERE imported=1")
        with self.assertRaisesRegex(source.StoreError,"account"):source.store_command(self.db,option["id"])
        self.assertEqual([],source.assemble(self.db,library[:1],"Missing",0)["products"])

    def test_only_visible_offers_are_expanded(self):
        entries=[dict(ITEM,title=f"Travel {i}",steamId=str(1000+i),uris=[f"https://example.org/{i}"])
                 for i in range(80)]
        self.path.write_text(json.dumps(dict(TEST_DOC,downloads=entries)))
        self.add()
        with patch.object(source,"classify",wraps=source.classify) as parse:
            result=source.assemble(self.db,[],"",2)
            self.assertEqual((80,2,24),(result["count"],result["page"],len(result["products"])))
            self.assertEqual(24,parse.call_count)
            row=result["products"][0]
            self.assertEqual(("Travel 48","1048"),(row["name"],row["steamId"]))
            self.assertFalse(any(key.startswith("_") for key in row))
            self.assertEqual("https://example.org/48",source.get_offer(self.db,row["origins"][0]["id"])[1])
            parse.reset_mock()
            self.assertEqual(1,source.assemble(self.db,[],"Travel 79",5)["count"])
            parse.assert_called_once()
            parse.reset_mock()
            self.assertEqual(0,source.assemble(self.db,[],"",0,True)["count"])
            parse.assert_not_called()

    def test_title_aliases_and_conflicting_releases(self):
        self.add()
        source.import_steam(self.db,json.dumps({"games":[{"appid":501,"name":"Far Away Complete"}]}))
        games=[dict(uid="manual:3",name="Far Away",installed=True)]
        result=source.assemble(self.db,games,"complete",0)["products"]
        self.assertEqual(1,len(result))
        row=result[0]
        self.assertEqual(("manual:3","501"),(row["installed"],row["steamId"]))
        self.assertEqual("Steam",row["origins"][0]["label"])
        source.import_steam(self.db,json.dumps({"games":[{"appid":502,"name":"Far Away"}]}))
        result=source.assemble(self.db,games,"far away",0)["products"]
        self.assertEqual(3,len(result))
        off={r["steamId"]:r for r in result}
        self.assertEqual([],off[""]["origins"])
        self.assertEqual(["https","https"],[o["kind"] for o in off["501"]["origins"]])
        self.assertEqual(["Steam"],[o["label"] for o in off["502"]["origins"]])

    def test_heroic_offline_cache(self):
        root=self.home/".config/heroic/store_cache"
        root.mkdir(parents=True)
        for engine in ("legendary","gog","nile"):
            (root/(engine+"_library.json")).write_text(json.dumps({"games" if engine=="gog" else "library":
                [{"app_name":"example","title":"Far Away"},{"title":"Far Away","app_name":"x","is_dlc":True}]}))
        source.refresh_accounts(self.db)
        options=source.assemble(self.db,[],"",0)["products"][0]["origins"]
        self.assertEqual(3,len(options))
        with patch.object(shutil,"which",return_value="/trusted"):
            self.assertIn("heroic://launch?appName=example&runner=",source.store_command(self.db,options[1]["id"])[1])

        for file in root.glob("*.json"):
            file.write_text('{"library":[],"games":[]}')
        with self.assertRaisesRegex(source.StoreError,"changed"):
            source.store_command(self.db,options[1]["id"])

    def test_malformed_or_unsafe_catalogues(self):
        for uri in ("file:///etc/passwd","https://user@example.org/a","magnet:?test",
                    "javascript:void(0)","https://example.org/a\n  dir=/","http://example.org/","data:,7"):
            with self.subTest(uri=uri), self.assertRaises(source.StoreError):
                source.decode(json.dumps(dict(TEST_DOC,downloads=[dict(ITEM,uris=[uri])])))
        with self.assertRaises(source.StoreError):
            source.decode(json.dumps(dict(TEST_DOC,downloads=[dict(ITEM,sha256="bad")])))
        self.assertEqual("a_b",transfers.file_name("/a/b"))
        self.assertFalse(transfers.file_name("a.desktop").endswith(".desktop"))

    def test_peer_permission_and_duplicate(self):
        request = self.request(link="magnet:?xt=urn:btih:"+"1"*40)
        with self.assertRaisesRegex(source.StoreError,"consent"):
            transfers.enqueue(self.db,request)
        request["peers"] = True
        key = transfers.enqueue(self.db,request)
        self.assertRegex(key,transfers.JOB)
        with self.assertRaisesRegex(source.StoreError,"duplicate"):
            transfers.enqueue(self.db,request)
        self.assertEqual("waiting",transfers.status(self.db,{})[0]["stage"])

    def test_disabling_and_removing_does_not_delete_files(self):
        ident=self.add()
        product=source.assemble(self.db,[],"",0)["products"][0]
        request=self.request(offer=product["origins"][0]["id"])
        key=transfers.enqueue(self.db,request)
        source.change_source(self.db,ident,False)
        self.assertFalse(source.assemble(self.db,[],"",0)["products"])
        with self.assertRaisesRegex(source.StoreError,"missing"):
            transfers.describe(self.db, request)
        queue=transfers.Queue(self.db,lambda **message:self.events.append(message))
        queue.control("pause",key)
        job=transfers.status(self.db,{})[0]
        self.assertEqual("paused",job["stage"])
        file=Path(job["folder"])/"game"
        file.write_bytes(b"example")
        source.change_source(self.db,ident,True)
        queue.control("forget",key)
        self.assertTrue(file.exists())

    def test_priority_is_stable_and_survives_reopening(self):
        queue=transfers.Queue(self.db,lambda **_:None)
        keys=[transfers.enqueue(self.db,self.request(link=f"https://example.org/{i}.zip")) for i in range(4)]
        queue.control("pause",keys[2])
        queue.control("cancel",keys[1])
        queue.dispatch(dict(op="move",id=keys[2],delta=-1))
        queue.dispatch(dict(op="move",id=keys[2],delta=-1))
        other=source.database()
        self.addCleanup(other.close)
        self.assertEqual([keys[2],keys[0],keys[3],keys[1]],[i["id"] for i in transfers.status(other,{})])
        self.assertEqual("paused",transfers.status(other,{})[0]["stage"])
        for delta in (0,2,True,1.0,None):
            with self.assertRaisesRegex(source.StoreError,"command"):
                queue.dispatch(dict(op="move",id=keys[0],delta=delta))
        with self.assertRaisesRegex(source.StoreError,"missing"):
            queue.dispatch(dict(op="move",id=keys[1],delta=1))
        queue.control("first",keys[3])
        self.assertEqual(keys[3],transfers.status(other,{})[0]["id"])

    def test_daily_window_including_midnight_and_resume(self):
        current=lambda hour,minute=0:time.struct_time((2026,10,15,hour,minute,0,0,0,-1))
        self.assertTrue(transfers.allowed_now(source.settings(self.db),current(18)))
        queue=transfers.Queue(self.db,lambda **event:self.events.append(event))
        queue.dispatch(dict(op="playing",value=False))
        queue.dispatch(dict(op="set",key="start",value=22*60+15))
        queue.dispatch(dict(op="set",key="end",value=6*60))
        queue.dispatch(dict(op="set",key="scheduled",value=True))
        for h,m,expected in [(22,14,False),(22,15,True),(23,59,True),(0,0,True),(5,59,True),(6,0,False)]:
            self.assertEqual(expected,transfers.allowed_now(queue.prefs,current(h,m)))
        with patch.object(transfers.time,"localtime",return_value=current(6)):
            queue.poll(1)
            self.assertFalse(queue.window)
        with patch.object(transfers.time,"localtime",return_value=current(23)):
            queue.poll(2)
            self.assertTrue(self.events[-1]["prefs"]["window"])
        for v in (-15,False,4,1440,6*60):
            with self.assertRaisesRegex(source.StoreError,"option"):source.configure(self.db,"start",v)
        source.configure(self.db,"start",4*60)
        self.assertTrue(transfers.allowed_now(source.settings(self.db),current(4)))
        self.assertFalse(transfers.allowed_now(source.settings(self.db),current(6)))

    def test_sources_return_examples_without_private_links(self):
        self.add()
        data=source.sources(self.db)[0]
        self.assertEqual([{"name":"Far Away","steamId":"501"}],data["sample"])
        self.assertFalse(data["remote"])
        self.assertNotIn("example.org",json.dumps(data))
        self.assertNotIn(str(self.home),json.dumps(data))

    def test_transfer_summary_never_exposes_signed_links_or_checksums(self):
        self.path.write_text(json.dumps({"name":"Archive","downloads":[dict(ITEM,
            uris=["https://example.org/game.zip?key=private-value"],sha256="b"*64)]}))
        preview = self.preview()
        self.assertEqual((1,0,0),(preview["direct"],preview["peers"],preview["skipped"]))
        self.add()
        offer = source.assemble(self.db,[],"",0)["products"][0]["origins"][0]
        request = {"offer":offer["id"]}
        request["signature"] = transfers.describe(self.db,request)[0]["signature"]
        transfers.enqueue(self.db,request)
        job, = transfers.status(self.db,{})
        self.assertTrue(job["checksum"])
        for key in ("urls","digest","fingerprint","signature"):
            self.assertNotIn(key,job)
        for value in ("private-value", "b"*64):
            self.assertNotIn(value,json.dumps([preview,offer,job]))

    def test_block_symlink_and_control_rate(self):
        request = self.request(link="https://example.org/archive")
        key = transfers.enqueue(self.db,request)
        row = self.db.execute("SELECT * FROM jobs WHERE id=?",(key,)).fetchone()
        (Path(row["folder"])/"a").symlink_to(self.path)
        with self.assertRaises(source.StoreError):
            transfers.local_files(row)
        source.configure(self.db,"gameRate",2)
        opts=transfers.network_args(source.settings(self.db),True)
        self.assertIn("--max-download-limit=1048576",opts)
        with self.assertRaisesRegex(source.StoreError,"option"):
            source.configure(self.db,"parallel",999)

    def test_metalink_safe_mirrors(self):
        raw=b'<metalink><file name="../a"><url>https://example.org/a</url><url>https://other.example.org/a</url></file></metalink>'
        name,urls,_=transfers.metalink(raw)
        self.assertNotIn("/",name)
        self.assertEqual(2,len(urls))
        with self.assertRaisesRegex(source.StoreError,"file"):
            transfers.metalink(b'<!DOCTYPE example>'+raw)

    def test_safe_installer_and_library_link(self):
        key = transfers.enqueue(self.db,self.request(link="https://example.org/game.zip"))
        folder = Path(transfers.status(self.db,{})[0]["folder"])
        self.db.execute("UPDATE jobs SET stage='complete' WHERE id=?", (key,))
        self.db.commit()
        with zipfile.ZipFile(folder/"game.zip","w") as z:
            z.writestr("Space/game.exe", b"MZfake")
            z.writestr("Space/readme.txt", b"notes")
        archive, = shop.job_files(self.db,key)[2]
        with self.assertRaisesRegex(source.StoreError,"command"):
            shop.install(self.db,key,archive["id"],"link")
        file, _ = shop.install(self.db,key,archive["id"],"extract")["files"]
        self.assertEqual("wine",file["kind"])
        with self.assertRaisesRegex(source.StoreError,"exists"):
            shop.install(self.db,key,archive["id"],"extract")
        with patch.object(shop.subprocess,"Popen",side_effect=AssertionError("automatic execution")):
            uid = shop.install(self.db,key,file["id"],"link")["added"]
        self.assertTrue(uid.startswith("manual:"))
        self.assertTrue((folder/"unpacked/Space/game.exe").exists())

    def test_extraction_is_atomic_and_never_writes_through_links(self):
        for filename in ("../unsafe", "/unsafe", "a/../../unsafe", "..\\\\unsafe"):
            with zipfile.ZipFile(self.home/"data.zip","w") as z:
                z.writestr("first.txt", b"test")
                z.writestr(filename, b"test")
            with self.assertRaisesRegex(source.StoreError,"archive"):
                shop.expand(self.home/"data.zip",self.home)
            self.assertFalse((self.home/"unpacked").exists())
            self.assertFalse((self.home/"unsafe").exists())
        with tarfile.open(self.home/"link.tar","w") as archive:
            entry = tarfile.TarInfo("link")
            entry.type = tarfile.SYMTYPE
            entry.linkname = "../unsafe"
            archive.addfile(entry)
        with self.assertRaisesRegex(source.StoreError,"archive"):
            shop.expand(self.home/"link.tar",self.home)

    @unittest.skipUnless(os.getenv("QI_TRANSFER_LOCAL")=="1" and shutil.which("aria2c"),"Needs private local HTTP fixture")
    def test_real_resume(self):
        blob=bytes(range(256))*16384
        ranges=[]
        class Fixture(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                header=self.headers.get("Range","")
                match=re.fullmatch("bytes=([0-9]+)-([0-9]*)",header)
                start=int(match[1]) if match else 0
                end=int(match[2]) if match and match[2] else len(blob)-1
                ranges.append(start)
                self.send_response(206 if match else 200)
                if match:self.send_header("Content-Range",f"bytes {start}-{end}/{len(blob)}")
                self.send_header("Accept-Ranges","bytes")
                self.send_header("Content-Length",end+1-start)
                self.end_headers()
                for i in range(start,end+1,32768):
                    try:self.wfile.write(blob[i:min(i+32768,end+1)])
                    except (ConnectionResetError,BrokenPipeError):break
                    time.sleep(.027)
            def log_message(self,*_):
                pass
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Fixture)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        Thread(target=server.serve_forever,daemon=True).start()
        uri="http://127.0.0.1:"+str(server.server_port)+"/client.bin?private=test"
        queue=transfers.Queue(self.db,lambda **event:self.events.append(event))
        self.addCleanup(queue.close)
        queue.dispatch({"op":"set","key":"during","value":False})
        queue.dispatch({"op":"playing","value":True})
        queue.dispatch(dict(self.request(link=uri),op="add"))
        queue.poll(time.monotonic())
        self.assertFalse(queue.players)
        queue.dispatch({"op":"playing","value":False})
        def wait(predicate):
            start=time.monotonic()
            while time.monotonic()-start<14:
                for player in queue.players.values():player.read()
                queue.poll(time.monotonic())
                row=transfers.status(self.db,queue.players)[0]
                if predicate(row):return row
                self.assertNotEqual("failed",row["stage"],row["error"])
                time.sleep(.06)
            self.fail(str(row))
        job=wait(lambda row:row["done"]>0)
        self.assertGreater(job["speed"],0)
        self.assertNotIn("private",json.dumps(self.events))
        self.assertNotIn("private",str(queue.players[job["id"]].child.args))
        queue.control("pause",job["id"])
        wait(lambda row:row["stage"]=="paused")
        queue.control("resume",job["id"])
        job=wait(lambda row:row["stage"]=="complete")
        self.assertTrue(any(offset>0 for offset in ranges))
        self.assertEqual(len(blob),job["done"])
        local=Path(job["folder"])/"client.bin"
        self.assertEqual(hashlib.sha256(blob).digest(),hashlib.sha256(local.read_bytes()).digest())
