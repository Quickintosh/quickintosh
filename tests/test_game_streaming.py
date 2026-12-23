"""Private provider contracts. No account, display, keyring, API or paid stream."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

modules = Path(__file__).resolve().parents[1]/"modules/quickintosh"
sys.path[:0] = [str(modules.parents[1]/"shell/src/tahoedock"), str(modules/"gaming/library")]
import games
import cloud_catalog as index
import game_cloud as cloud
import cloud_gfn as gfn


class Streaming(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.dict(os.environ, {
            "HOME":tmp.name, "XDG_RUNTIME_DIR":tmp.name, "XDG_CONFIG_HOME":tmp.name,
            "XDG_DATA_DIRS":tmp.name, "XDG_STATE_HOME":str(self.home/"state"),
            "XDG_DATA_HOME":tmp.name, "XDG_CACHE_HOME":str(self.home/"cache"),
        }))
        self.enterContext(patch.object(index,"binary",return_value="/not/a/real/player"))
        self.scope = {"providerIdpId":"region","userId":"tester"}
        self.auth = {"session":{"provider":{"idpId":"region"},"user":{"userId":"tester"}}}
        self.account = gfn.identify(self.auth)[0]
        self.xbox = "1"*32
        self.local = "manual:one"
        self.title = "Hill 42"
        self.a = index.route("gfn",self.account,"game","42","STEAM",self.title+"™",steam="42")
        self.b = index.route("xbox",self.xbox,"hill","9999","Xbox",self.title)
        self.config = games.settings_path()
        self.config.parent.mkdir()
        self.config.write_text(json.dumps({"version":1,"manual":{"one":{"name":self.title,"argv":[sys.executable]}}}))

    def test_library_preserves_all_routes_on_local_changes(self):
        index.save("gfn",self.account,"Account",[self.a,self.a])
        index.save("xbox",self.xbox,"Xbox",[self.b])
        with patch.object(cloud.subprocess,"Popen",side_effect=AssertionError("offline browsing")):
            for action in ("list","favorite","hide","hide"):
                rows=games.run(action,self.local)
                row=next(item for item in rows if item["uid"]==self.local)
                self.assertEqual([r["key"] for r in row["streams"]],[self.a["key"],self.b["key"]])
                self.assertTrue(row["available"] and row["localAvailable"])
                self.assertFalse(any(item["uid"].startswith("cloud:") for item in rows))
            index.configure("showCloud",False)
            row=next(item for item in games.run("list","") if item["uid"]==self.local)
            self.assertTrue(row["available"])
            self.assertNotIn("streams",row)
            with self.assertRaisesRegex(index.CloudError,"service"):
                cloud.launch(self.b["key"])
        with self.assertRaisesRegex(index.CloudError,"option"):
            index.configure("showCloud",1)

    def test_store_routes_streams_without_install_rights_or_ambiguous_matching(self):
        import game_sources as source
        index.save("gfn",self.account,"GFN",[self.a])
        index.save("xbox",self.xbox,"Xbox",[self.b])
        self.config.unlink()
        db=source.database()
        self.addCleanup(db.close)
        local=games.run("list","")
        remote=next(g for g in local if g["source"]=="cloud")
        self.assertEqual(len(remote["streams"]),2)
        self.assertEqual(remote["steamId"],"42")
        self.assertFalse(source.assemble(db,local,self.title,0)["products"])
        source.import_steam(db,json.dumps({"games":[{"name":self.title,"appid":42},
                           {"name":self.title,"appid":99},{"name":self.title+" Plus","appid":70}]}))
        def products(rows):
            return {g["steamId"]:g for g in source.assemble(db,rows,"",0)["products"]}
        store=products(local)
        self.assertEqual(store["42"]["streamEntry"],remote["uid"])
        self.assertNotIn("installed",store["42"])
        self.assertNotIn("streams",store["42"])
        self.assertTrue(all("streamEntry" not in store[k] for k in ("99","70")))
        self.assertNotIn("streamEntry",products([dict(remote,hidden=True)])["42"])
        self.assertNotIn("streamEntry",products([remote,dict(remote,uid="cloud:other")])["42"])
        self.assertNotIn("streamEntry",products([dict(remote,steamId="",name="Hill-42")])["42"])
        unknown=products([dict(remote,steamId="")])
        self.assertTrue(all("streamEntry" not in unknown[k] for k in ("42","99")))
        source.import_steam(db,json.dumps({"games":[{"name":self.title,"appid":42}]}))
        self.assertEqual(products([dict(remote,steamId="")])["42"]["streamEntry"],remote["uid"])
        path=self.home/"releases.json"
        path.write_text(json.dumps({"name":"Library","downloads":[
            {"title":"Different edition","uris":["https://example.org/game.zip"],"steamId":88}]}))
        revision=source.import_catalog(db,str(path))["preview"]["revision"]
        source.import_catalog(db,str(path),revision)
        self.assertNotIn("streamEntry",products([dict(remote,steamId="88")])["88"])
        index.configure("showCloud",False)
        self.assertNotIn("streamEntry",products(games.run("list",""))["42"])

    def test_game_with_media_categories_stays_playable_when_media_disabled(self):
        index.save("xbox",self.xbox,"Xbox",[self.b])
        directory=self.home/"applications"
        directory.mkdir()
        (directory/"Hybrid.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName={self.title}\nExec={sys.executable}\nCategories=AudioVideo;Game;\n")
        self.config.write_text(json.dumps({"version":1,"media":["Hybrid"]}))
        def local():
            return next(g for g in games.run("list","") if g["uid"]=="desktop:Hybrid")
        self.assertNotIn("streams",local())
        games.run("media","desktop:Hybrid",{"media":False})
        row=local()
        self.assertFalse(row["media"])
        self.assertEqual([s["key"] for s in row["streams"]],[self.b["key"]])
        games.run("media","desktop:Hybrid",{"media":True})
        self.assertNotIn("streams",local())

    def test_remote_only_same_name_and_unrelated_editions(self):
        other=index.route("xbox",self.xbox,"pass","1001","Xbox",self.title+" Deluxe")
        index.save("gfn",self.account,"Account",[self.a])
        index.save("xbox",self.xbox,"Xbox",[self.b,other])
        self.config.unlink()
        rows=[g for g in games.run("list","") if g["source"]=="cloud"]
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["available"] and not r["localAvailable"] and not r["installed"] for r in rows))
        self.assertEqual(sorted(len(r["streams"]) for r in rows),[1,2])
        with self.assertRaisesRegex(ValueError,"No local launcher"):
            games.run("launch",rows[0]["uid"])
        with patch.object(cloud,"launch") as player, patch("play.output") as output:
            import play
            play.run(next(g["uid"] for g in rows if len(g["streams"])==1),stream=self.a["key"])
            output.assert_called_once_with(cloudError="missing")
            player.assert_not_called()

    def test_ambiguous_names_and_conflicting_app_ids_do_not_merge(self):
        index.save("gfn",self.account,"GFN",[self.a])
        base=(self.title,None,[],None)
        for library,metadata in [({self.local:base,"manual:two":base},{}),
                                 ({self.local:base},{self.local:{"steamId":"9"}}),
                                 ({"steam:99":base},{})]:
            facts={}
            locals_before=set(library)
            index.merge(library,facts,{"metadata":metadata})
            self.assertEqual(len(set(library)-locals_before),1)
            for uid in locals_before:
                self.assertNotIn("streams",facts.get(uid,{}))
        library={"steam:42":("Alternate name",None,[],None),self.local:base}
        facts={}
        index.merge(library,facts,{})
        self.assertEqual(set(facts),{"steam:42"})

    def test_renamed_library_keeps_both_services_and_recovery(self):
        index.save("gfn",self.account,"GFN",[self.a])
        index.save("xbox",self.xbox,"Xbox",[self.b])
        for active in (None,{self.b["key"]}):
            library={"steam:42":("Renamed",None,[],None)}
            facts={}
            index.merge(library,facts,{},active=active)
            self.assertEqual(set(library),{"steam:42"})
            self.assertEqual({r["key"] for r in facts["steam:42"]["streams"]},
                             active or {self.a["key"],self.b["key"]})
        library={"steam:99":(self.title,None,[],None)}
        facts={}
        index.merge(library,facts,{})
        self.assertNotIn("streams",facts.get("steam:99",{}))
        self.assertEqual(len(library),2)
        self.assertEqual(len(next(iter(facts.values()))["streams"]),2)

    def test_snapshot_rejects_foreign_and_corrupt_rows(self):
        foreign=index.route("gfn","0"*32,"game","42","STEAM",self.title)
        index.write(index.path()/"gfn.json",{"account":self.account,"routes":[self.a,None,
            dict(self.a,key="a"*32),dict(self.a,variant="--command"),dict(self.a,steam=[]),
            dict(self.b,provider="gfn"),foreign,{"key":"b"*32},self.a]})
        self.assertEqual(index.snapshot("gfn")["routes"],[self.a])
        self.assertEqual(index.find(self.a["key"])[1],self.a)
        with self.assertRaisesRegex(index.CloudError,"missing"):
            index.find(foreign["key"])
        self.assertEqual((index.path()/"gfn.json").stat().st_mode & 0o077,0)
        with self.assertRaisesRegex(index.CloudError,"busy"),index.lock("gfn"):
            cloud.handle({"op":"logout","provider":"gfn"})
        self.assertEqual(index.verified_image("https://cdn.nvidia.com.example.org/photo.jpg","gfn"),"")
        self.assertEqual(index.verified_image("//store-images.s-microsoft.com/p.jpg","xbox"),"https://store-images.s-microsoft.com/p.jpg")
        self.assertEqual(index.verified_image("//user.s-microsoft.com/p.jpg","xbox"),"")
        self.assertEqual(index.verified_image("//store-images.s-microsoft.com:8000/p.jpg","xbox"),"")
        self.assertEqual(index.verified_image("https://user@xbox.com/image","xbox"),"")
        self.assertEqual(index.verified_image("//compass-ssl.xbox.com/a","xbox"),"https://compass-ssl.xbox.com/a")

    def test_running_player_after_shell_restart(self):
        import game_identity
        pid = os.getpid()
        record = dict(pid=pid,stamp=index.stamp(pid),key=self.b["key"],channel="e"*32)
        self.assertTrue(record["stamp"])
        marker = index.runtime()/"xbox.running"
        index.write(marker,record)
        index.save("xbox",self.xbox,"Xbox",[self.b])
        index.configure("showCloud",False)
        window = {"ids":["org.quickintosh.QuickGaming.Xbox"],"pid":pid}
        with patch.object(game_identity,"process_info",side_effect=AssertionError("private process")):
            first = games.run("identify","",window)
            self.assertEqual(first["uid"],self.local)
            self.assertEqual(first["inputChannel"],record["channel"])
            self.assertEqual(first["streamProvider"],"xbox")
            self.assertEqual(first["streamKey"],self.b["key"])
            self.assertFalse(first["localAvailable"] or first["managed"] or first["applications"])
            self.assertEqual(games.run("windows","",[{"ids":["firefox"]},window]),[None,first])
            index.write(marker,{**record,"stamp":record["stamp"]+1})
            self.assertIsNone(games.run("identify","",window))
            index.write(marker,record)
            index.save("xbox","2"*32,"Other",[])
            self.assertIsNone(games.run("identify","",window))
            index.save("xbox",self.xbox,"Xbox",[self.b])
            self.config.unlink()
            self.assertTrue(games.run("identify","",window)["uid"].startswith("cloud:"))

    def test_temporary_account_ends_with_login_and_cannot_cross_sync(self):
        index.save("xbox",self.xbox,"Xbox",[self.b],True)
        account=index.snapshot("xbox")
        with patch.object(cloud,"xbox_messages",return_value=iter([
            dict(type="authorized",account="8"*32,temporary=False)])):
            with self.assertRaisesRegex(index.CloudError,"account"):
                cloud.xbox("sync",account)
        self.assertEqual(index.snapshot("xbox"),account)
        (index.runtime()/"xbox.temporary").unlink()
        self.assertFalse(index.snapshot("xbox"))
        with self.assertRaisesRegex(index.CloudError,"account"):
            cloud.handle({"op":"sync","provider":"xbox"})

    def test_login_qr_domains_and_cancellation(self):
        with patch.object(cloud,"emit") as output:
            cloud.display("https://www.microsoft.com/link","TEST ONLY")
            device=output.call_args.kwargs["device"]
            self.assertTrue(device["qr"].startswith("data:image/png;base64,"))
            for target in ("http://microsoft.com","https://nvidia.com.evil.invalid",
                           "https://other.example@nvidia.com/","file:///home"):
                with self.assertRaisesRegex(index.CloudError,"protocol"):
                    cloud.display("https://www.nvidia.com/activate","ABCD",target)
            output.assert_called_once()
        for error,reason in [("access_denied","denied"),("expired","expired"),("error","network")]:
            core=Mock()
            core.call.side_effect=[{"attemptId":"session","intervalSeconds":4,"verificationUri":"https://nvidia.com",
                "verificationUriComplete":"https://nvidia.com/test","userCode":"TEST"},
                {"status":"slow_down","retryAfterMs":7500},{"status":error},{}]
            delay=[]
            with self.assertRaisesRegex(index.CloudError,reason):
                gfn.sign_in(core,"",Mock(),delay.append)
            self.assertEqual(delay,[4,7.5])
            core.call.assert_called_with("auth.device.cancel",attemptId="session")

    def test_gfn_consistent_pages_and_exact_edition(self):
        provider=Mock()
        first={"scope":self.scope,"catalogContext":"catalog","catalogRevision":18,"freshness":"fresh",
               "traversalId":"cursor","games":[{"id":"game","title":self.title,"variants":[
                   {"librarySelected":sel,"libraryStatus":kind,"id":str(i),"store":"STEAM",
                    "storeUrl":"https://store.steampowered.com/app/42/"}
                   for i,(sel,kind) in enumerate([(True,"MANUAL"),(False,"PLATFORM_SYNC"),(True,"NOT_OWNED"),
                                                  (None,"MANUAL"),(True,"PLATFORM_SYNC")],start=1)]}],
               "hasNextPage":True,"nextCursor":"two"}
        last=dict(first,hasNextPage=False,games=[])
        with patch.object(gfn.secrets,"token_hex",return_value="cursor"):
            provider.call.side_effect=[first,last]
            rows=list(gfn.library(provider,self.account,Mock()))
            self.assertEqual([(r["variant"],r["steam"]) for r in rows],[("1","42"),("5","42")])
            for end in (dict(last,catalogRevision=19),dict(last,scope={}),first,dict(last,freshness="stale")):
                provider.call.side_effect=[first,end]
                with self.assertRaisesRegex(index.CloudError,"library"):
                    list(gfn.library(provider,self.account,Mock()))
        ok=dict(scope=self.scope,appId="game",variantId="42",freshness="fresh",decision={"status":"ready"})
        provider.call.side_effect=[self.auth,ok]
        gfn.inspect(provider,self.account,self.a)
        for reply,reason in [(dict(ok,variantId="40"),"library"),(dict(ok,scope={}),"library"),
                             (dict(ok,decision={"status":"subscription_required"}),"subscription"),
                             (dict(ok,decision={"status":"ownership_required"}),"ownership")]:
            provider.call.side_effect=[self.auth,reply]
            with self.assertRaisesRegex(index.CloudError,reason):
                gfn.inspect(provider,self.account,self.a)

    def test_preference_limits_and_cloud_color(self):
        index.configure("rightDeadzone",0)
        index.configure("deadzone",35)
        index.configure("color","10bit_444")
        index.configure("hdr",True)
        index.configure("codec","AV1")
        self.assertEqual(index.preferences()["color"],"8bit_420")
        self.assertTrue(index.preferences()["hdr"])
        self.assertEqual(index.preferences()["rightDeadzone"],0)
        self.assertEqual(index.status()["choices"]["color"],("8bit_420","10bit_420"))
        index.configure("decoder","software")
        self.assertFalse(index.preferences()["hdr"])
        for key,value in [("hdr",True),("color","8bit_444"),("statsScale",155),("swapAB",1),("rightDeadzone",-5)]:
            with self.assertRaisesRegex(index.CloudError,"option"):index.configure(key,value)

    def test_region_choices_are_scoped_and_cannot_supply_destinations(self):
        servers=[{"name":"Local "+str(i),"url":f"https://s{i}.example.invalid/"} for i in range(33)]
        prefs={"providerRegions":{"region":servers[0]["url"]}}
        batches=[]
        def call(method,**args):
            if method=="auth.session.get":return self.auth
            if method=="settings.get":return {"settings":prefs}
            if method=="settings.set":
                self.assertEqual(args["key"],"region")
                self.assertEqual(args["providerIdpId"],"region")
                prefs["providerRegions"]["region"]=args["value"]
                return {}
            if method=="network.regions.list":return {"regions":servers,"providerIdpId":"region"}
            if method=="network.regions.ping":
                batches.append(len(args["regions"]))
                return {"results":[{"url":servers[0]["url"],"pingMs":31},{"url":servers[1]["url"],"pingMs":None}]}
            raise AssertionError(method)
        core=Mock()
        core.call.side_effect=call
        listing=gfn.regions(core,self.account)
        self.assertEqual(batches,[])
        self.assertNotIn("example.invalid",json.dumps(listing))
        self.assertEqual(listing["region"],listing["regions"][0]["key"])
        measured=gfn.regions(core,self.account,measure=True)
        self.assertEqual(batches,[32,1])
        self.assertEqual(measured["regions"][0]["ping"],31)
        self.assertNotIn("ping",measured["regions"][1])
        zone=listing["regions"][1]["key"]
        gfn.regions(core,self.account,zone)
        self.assertEqual(prefs["providerRegions"]["region"],servers[1]["url"])
        servers.pop(1)
        for invalid in (zone,"https://elsewhere.invalid/",False):
            with self.assertRaisesRegex(index.CloudError,"option"):gfn.regions(core,self.account,invalid)
        with self.assertRaisesRegex(index.CloudError,"account"):gfn.regions(core,self.xbox,"auto")
        gfn.regions(core,self.account,"auto")
        self.assertEqual(prefs["providerRegions"]["region"],"")

    def test_gfn_protocol_if_packaged(self):
        executable=os.environ.get("QI_GFN_CORE")
        if not executable:
            self.skipTest("Requires the packaged protocol 6 core")
        with patch.object(index,"binary",return_value=executable),gfn.Core() as core:
            gfn.settings(core,dict(index.DEFAULTS,deadzone=15,vibration=50,bitrate=20,language="pt-BR",
                decoder="hardware",resolution="1920x1200",saveBandwidth=True,fsr=True,sharpness=12,
                denoise=15,statsPosition="top-left",rightDeadzone=20,color="10bit_444",swapAB=True,
                l4s=True,networkTest=True,statsScale=125,statsOpacity=70,keyboardLayout="pt-BR",codec="H265"))
            self.assertFalse(core.call("auth.session.get").get("session"))
            settings=core.call("settings.get")["settings"]
            self.assertEqual((settings["controllerLeftStickDeadzone"],settings["controllerVibrationIntensity"],
                              settings["maxBitrateMbps"]),(15,50,20))
            self.assertFalse(settings["autoCheckForUpdates"])
            for name,value in {"decoderPreference":"hardware","resolution":"1920x1200","aspectRatio":"16:10",
                               "saveBandwidth":True,"upscaling":"fsr1","upscalingSharpness":12,"upscalingDenoise":15,
                               "statsOverlayPosition":"top-left","gameLanguage":"pt_BR","statsOverlayScale":1.25,
                               "colorQuality":"10bit_444","codec":"h265","controllerRightStickDeadzone":20,
                               "swapControllerAB":True,"networkTest":True,"enableL4S":True,"keyboardLayout":"pt-BR",
                               "steamBigPictureMode":True,"statsOverlayOpacity":70}.items():
                self.assertEqual(settings[name],value,name)
            gfn.settings(core,index.DEFAULTS)
            settings=core.call("settings.get")["settings"]
            self.assertEqual(settings["upscaling"],"off")
            self.assertEqual(settings["aspectRatio"],"16:9")


if __name__=="__main__":
    unittest.main()
