"""Populate the disposable, offline console gallery using production storage."""
import json
import os
from pathlib import Path
import sys
import time

home = Path.home().resolve()
ui = Path(sys.argv[1]).resolve()
if (os.getenv("QUICKINTOSH_ISOLATED") != "1" or ui.parent != home
        or not home.name.startswith("qi-review-gaming-") or home.parent not in (Path("/tmp"), Path("/dev/shm"))):
    raise SystemExit("Expected a private gaming-headless home")

sys.path.insert(0, str(ui / "tahoedock"))
import game_records
import game_social

art = home / ".cache/quickintosh/game-art/1"
manual = json.loads((home / ".config/quickintosh/games.json").read_text())["manual"]
games = [(k, g) for k, g in manual.items() if not g.get("media")]
order = ["1551360", "1977170", "383870", "384190", "638230"]
games.sort(key=lambda x: order.index(x[1]["steamId"]) if x[1].get("steamId") in order else len(order))
contacts = (
    ("Lia Martins", "683320", "banner", "Me avisa quando terminar a corrida?"),
    ("Rafa Lima", "638230", "banner", "Mais uma volta?"),
    ("Luna", "1382070", "still1", "Amanhã às oito, então!"),
    ("Marcos P.", "1551360", "still2", "Mandei a captura."),
    ("Nina Souza", "384190", "still2", "Que trilha linda!"),
    ("Theo", "753640", "still0", "Até mais."),
)
db = game_records.database()
service = game_social.Social(db, lambda **event: None)
owner = service.selected


def picture(key, app, kind):
    image = next((art / app).glob(kind + "-*.webp"), ui / "assets/wallpapers/jonatan.jpg")
    service.action(dict(op="portrait", owner=owner, id=key, value=str(image)))


try:
    service.update("name", "Pedro")
    picture("", "1977170", "still1")
    now = int(time.time())
    with db:
        for i, (k, game) in enumerate(games[:5]):
            db.execute("INSERT INTO playtime(owner,game,title,app,seconds,played) VALUES (?,?,?,?,?,?)",
                       (owner, "manual:" + k, game["name"], game.get("steamId", ""), 29859 - i * 6050, now - i * 2390))
    for i, (name, app, kind, msg) in enumerate(contacts):
        key = chr(65 + i) * 64
        recent = [g["name"] for _, g in games if g.get("steamId") == app]
        if not i:
            recent += [g["name"] for _, g in games[:3] if g["name"] not in recent]
        profile = dict(name=name, avatar="sun", seconds=168000 - i * 7200, earned=36 - i, recent=recent,
                       gameCount=12, recentSeconds=[8150, 3600, 480, 120][:len(recent)],
                       badges=["Na estrada", "Horizonte"] if not i else [])
        with db:
            db.execute("INSERT INTO friends(owner,public,alias,relation,activity) VALUES (?,?,?,'friend',?)",
                       (owner, key, name, json.dumps(profile)))
        picture(key, app, kind)
        service.conversation = key
        service.store_chat(key, "Vamos jogar mais tarde?", False)
        service.store_chat(key, "Depois das oito!", True)
        service.conversation = ""
        service.store_chat(key, msg, False)
        with db:
            db.execute("UPDATE friends SET last=?,unread=? WHERE owner=? AND public=?",
                       (now - i * 370, 2 if i == 0 else 0, owner, key))
finally:
    service.close()
    db.close()
