"""Seed only loopback jobs, so the private runs can exercise the real scheduler."""
import json
import os
from pathlib import Path
import re
import sys

home=Path.home().resolve()
url=(home/"shop-url").read_text()
if (os.getenv("QUICKINTOSH_ISOLATED")!="1" or os.getenv("WLR_BACKENDS")!="headless"
        or home!=Path.cwd() or not home.name.startswith("qi-review-gaming-")
        or not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+/Aurora\.zip",url)):
    raise SystemExit(1)
sys.path.insert(0,str(home/"ui/tahoedock"))
import game_transfers as transfers
import game_sources as sources

data=json.loads((home/".config/quickintosh/games.json").read_text())
games=[g for g in data["manual"].values() if not g.get("media")][:4]
assert len(games)==4
db=sources.database()
sources.configure(db,"parallel",1)
sources.configure(db,"rate",1)
sources.configure(db,"gameRate",1)
catalog={"name":"Acervo pessoal","downloads":[]}
owned=[]
for i,game in enumerate(games):
    name=game["name"]
    steam=game.get("steamId",str(1100+i))
    catalog["downloads"].append({"title":name,"steamId":steam,"uris":[f"https://downloads.example.invalid/item-{i}"]})
    owned.append({"name":name,"appid":int(steam)})
    command={"link":url+"?item="+str(i)}
    command["signature"]=transfers.describe(db,command)[0]["signature"]
    key=transfers.enqueue(db,command)
    with db:
        db.execute("UPDATE jobs SET name=?,steam=?,source=?,stage=? WHERE id=?",
                   (name,steam,"Acervo pessoal","paused" if i>0 else "waiting",key))
path=home/"list.json"
path.write_text(json.dumps(catalog))
review=sources.import_catalog(db,str(path))["preview"]
sources.import_catalog(db,str(path),review["revision"])
sources.import_steam(db,json.dumps({"response":{"games":owned}}))
db.close()
