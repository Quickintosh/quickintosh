"""Private account and launch-decision fixture. Never contacts a provider."""
import json
import os
from pathlib import Path
import sys

assert os.environ.get("QUICKINTOSH_ISOLATED")=="1"
home=Path.home()
sys.path.insert(0,str(home/"ui/tahoedock"))
import cloud_catalog as catalog

title=json.loads((home/".config/quickintosh/games.json").read_text())["manual"]["0"]["name"]
for provider in catalog.PROVIDERS:
    account=catalog.key("gfn","fixture","virtual") if provider=="gfn" else "1"*32
    data=catalog.route(provider,account,"game","3133" if provider=="gfn" else "GAME","STEAM" if provider=="gfn" else "Xbox",title)
    catalog.save(provider,account,catalog.SERVICES[provider],[data])
tools=home/"stream-tools"
tools.mkdir()
for name in ["opennow","xbox","xbox-account","opennow-core"]:
    program=tools/("quickgaming-"+name)
    program.write_text("#!"+sys.executable+"\n"+r"""
import sys,json,os,time
assert os.environ["QUICKINTOSH_ISOLATED"]=="1"
if sys.argv[0].endswith("opennow-core"):
    for line in sys.stdin:
        message=json.loads(line)
        scope={"providerIdpId":"fixture","userId":"virtual"}
        from pathlib import Path
        selected=Path.home()/"selected-region"
        current=selected.read_text() if selected.exists() else ""
        if message["method"]=="settings.set":
            params=message["params"]
            assert params["key"]=="region" and params["providerIdpId"]=="fixture"
            assert params["value"] in ("https://sp.example.invalid/","")
            selected.write_text(params["value"])
        replies={"core.hello":{"protocolVersion":6,"capabilities":["gfn.deviceAuth","catalog.libraryPages.v1",
                "gfn.accountLibrary","session.allocationSettlement.v1"]},
            "auth.session.get":{"session":{"user":{"userId":"virtual"},"provider":{"idpId":"fixture"}}},
            "network.regions.list":{"providerIdpId":"fixture","regions":[
                {"name":"São Paulo","url":"https://sp.example.invalid/"},
                {"name":"Rio de Janeiro","url":"https://rj.example.invalid/"}]},
            "settings.get":{"settings":{"providerRegions":{"fixture":current}}},
            "settings.set":{},
            "network.regions.ping":{"results":[{"url":"https://sp.example.invalid/","pingMs":16}]},
            "catalog.launch.inspect":{"scope":scope,"appId":"game","variantId":"3133",
                "freshness":"fresh","decision":{"status":"subscription_required"}}}
        print(json.dumps({"ok":True,"type":"response","id":message["id"],"result":replies[message["method"]]}),flush=True)
elif sys.argv[0].endswith("xbox-account"):
    action=json.loads(sys.stdin.readline())
    if action["op"]=="login":
        print(json.dumps({"type":"device","url":"https://www.microsoft.com/link","code":"TEST ONLY"}),flush=True)
        time.sleep(18)
    elif action["op"]=="logout":
        print(json.dumps({"type":"done"}),flush=True)
elif sys.argv[0].endswith("quickgaming-xbox") and "streamPick" in os.environ.get("QI_SURFACES",""):
    import runpy
    runpy.run_path(os.path.join(os.environ["HOME"],"stream_window.py"),run_name="__main__")
else:
    raise AssertionError("No external player should start")
""")
    program.chmod(0o700)
