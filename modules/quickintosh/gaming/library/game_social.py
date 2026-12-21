"""Profiles, play-time tracking and optional serverless chat over Tox."""
from __future__ import annotations

import fcntl
import io
import json
import os
from pathlib import Path
import secrets
import select
import signal
import sqlite3
import stat
import sys
import threading
import time
from urllib.parse import unquote,urlsplit

import game_contacts as contacts
import game_records as records
from game_contacts import safe, PeerError
from game_records import RecordError


AVATARS=("game","moon","sun","coffee","music","image","cloud","camera","watch","play","volume","grid")
BACKGROUND="@background"
FLAGS=("show_game","show_time","show_awards","alerts")
STATUS=("available","busy","away")
ERRORS=(ValueError,TypeError,KeyError,IndexError,AttributeError,sqlite3.Error,OSError,OverflowError,RecursionError)


def portrait(token):
    # The shell only receives sanitized local copies. No path received from a
    # contact is ever used as an image source.
    if not isinstance(token,str) or len(token)!=32 or any(c not in "abcdef0123456789" for c in token):return None
    return records.root()/("portrait-"+token+".jpg")


def portrait_url(token):
    path=portrait(token)
    return path.as_uri() if path and not path.is_symlink() and path.is_file() else ""


def set_portrait(db,owner,subject,path):
    previous=db.execute("SELECT token FROM portraits WHERE owner=? AND subject=?",(owner,subject)).fetchone()
    saved=None
    try:
        if path:
            from PIL import Image,ImageOps
            if path.startswith("file:"):
                url=urlsplit(path)
                if url.netloc or url.query or url.fragment:raise PeerError("portrait")
                path=unquote(url.path)
            file=Path(path)
            if not file.is_absolute() or not file.is_file() or file.is_symlink():raise PeerError("portrait")
            fd=os.open(file,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,"rb") as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=12*1024*1024:raise PeerError("portrait")
                with Image.open(stream,formats=("JPEG","PNG","WEBP")) as raw:
                    if raw.width*raw.height>24_000_000:raise PeerError("portrait")
                    size=(1920,1080) if subject.startswith(BACKGROUND) else (384,384)
                    raw.draft("RGB",size)
                    image=ImageOps.fit(ImageOps.exif_transpose(raw).convert("RGB"),size,method=Image.Resampling.LANCZOS)
            image.info.clear()
            dst=io.BytesIO()
            image.save(dst,"JPEG",quality=91,optimize=True)
            token=secrets.token_hex(16)
            file=portrait(token)
            fd=os.open(file,os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_WRONLY,0o600)
            saved=file
            with os.fdopen(fd,"wb") as stream:stream.write(dst.getvalue())
        with db:
            if saved:db.execute("INSERT OR REPLACE INTO portraits VALUES(?,?,?)",(owner,subject,token))
            else:db.execute("DELETE FROM portraits WHERE owner=? AND subject=?",(owner,subject))
    except Exception as exc:
        if saved:saved.unlink(missing_ok=True)
        if isinstance(exc,sqlite3.Error):raise
        raise PeerError("portrait") from exc
    if previous:
        old=portrait(previous[0])
        if old:old.unlink(missing_ok=True)


def view_profile(db,owner):
    row=records.profile(db,owner)
    return {k:row[k] for k in ("id","name","avatar","bio","status","address",*FLAGS)}


def shared(doc):
    if not isinstance(doc,dict):return {}
    def bounded(val):
        return max(0,min(val,2**31-1)) if type(val) is int else None
    recent=doc.get("recent",[])
    durations=doc.get("recentSeconds",[])
    pairs=[(safe(t,60),bounded(durations[i]) if isinstance(durations,list) and i<len(durations) else None)
           for i,t in enumerate(recent[:4]) if isinstance(t,str)] if isinstance(recent,list) else []
    awards=doc.get("badges",[])
    return dict(name=safe(doc.get("name"),28),bio=safe(doc.get("bio"),96),avatar=doc.get("avatar") if doc.get("avatar") in AVATARS else AVATARS[0],
        status=doc.get("status") if doc.get("status") in STATUS else "available",game=safe(doc.get("game"),80),
        seconds=bounded(doc.get("seconds")),earned=bounded(doc.get("earned")),gameCount=bounded(doc.get("gameCount")),
        recent=[t for t,_ in pairs],recentSeconds=[duration for _,duration in pairs],
        badges=[safe(t,60) for t in awards[:4] if isinstance(t,str)] if isinstance(awards,list) else [])


class Social:
    def __init__(self,db,send,filename=contacts.LIBRARY):
        self.db=db
        self.send=send
        self.filename=filename
        self.peer=None
        self.network="off"
        self.thread=None
        self.nodes=[]
        self.failed=False
        self.selected=""
        self.running=True
        self.tag=secrets.token_hex(12)
        self.activity=records.Activity(db)
        self.last_attempt=0.
        self.last_sync=0.
        self.last_awards=0.
        self.last_stats=0.
        self.changed=False
        self.last_requests={}
        self.conversation=""
        self.previews=False
        self.current_games=[]
        self.game_data={}
        self.award_snapshots={}
        self.bind_profile()

    def bind_profile(self):
        try:self.selected=records.active(self.db)
        except RecordError:self.create("")
        self.conversation=""

    def create(self,name):
        if self.activity.running:raise PeerError("running")
        if self.db.execute("SELECT count(*) FROM profiles").fetchone()[0]>=12:raise PeerError("limit")
        owner=secrets.token_hex(16)
        with self.db:
            self.db.execute("INSERT INTO profiles(id,name,created) VALUES (?,?,?)",(owner,safe(name,28),time.time_ns()))
        self.switch(owner)

    def switch(self,owner):
        if self.activity.running:raise PeerError("running")
        records.profile(self.db,owner)
        self.disconnect()
        with self.db:self.db.execute("INSERT OR REPLACE INTO options VALUES ('current',?)",(owner,))
        self.selected=owner
        self.conversation=""
        self.previews=False

    def remove_profile(self,owner,confirmed):
        if owner!=self.selected or confirmed is not True:raise PeerError("profile")
        if self.activity.running:raise PeerError("running")
        # Keep the backup index intact. A profile operation never deletes a
        # backup, a linked game directory or the user's original artwork.
        if self.db.execute("SELECT 1 FROM backups WHERE owner=? LIMIT 1",(owner,)).fetchone():
            raise PeerError("backups")
        self.disconnect()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if records.active(self.db)!=owner:raise PeerError("profile")
            if self.db.execute("SELECT 1 FROM backups WHERE owner=? LIMIT 1",(owner,)).fetchone():
                raise PeerError("backups")
            tokens=[r[0] for r in self.db.execute("SELECT token FROM portraits WHERE owner=?",(owner,))]
            other=self.db.execute("SELECT id FROM profiles WHERE id<>? ORDER BY created LIMIT 1",(owner,)).fetchone()
            current=other[0] if other else secrets.token_hex(16)
            if not other:
                self.db.execute("INSERT INTO profiles(id,name,created) VALUES (?,'',?)",(current,time.time_ns()))
            self.db.execute("UPDATE options SET value=? WHERE key='current'",(current,))
            self.db.execute("DELETE FROM profiles WHERE id=?",(owner,))
        self.bind_profile()
        self.previews=False
        for token in tokens:
            image=portrait(token)
            if image:image.unlink(missing_ok=True)

    def update(self,key,value):
        if key in ("name","bio"):
            value=safe(value,28 if key=="name" else 96)
            if key=="name" and not value:raise PeerError("name")
        elif key=="status":
            if value not in STATUS:raise PeerError("status")
        elif key=="avatar":
            if value not in AVATARS:raise PeerError("avatar")
            set_portrait(self.db,self.selected,"","")
        elif key in FLAGS:
            if not isinstance(value,bool):raise PeerError("setting")
            value=int(value)
        else:raise PeerError("setting")
        with self.db:self.db.execute("UPDATE profiles SET "+key+"=? WHERE id=?",(value,self.selected))
        if self.peer:
            row=records.profile(self.db,self.selected)
            self.peer.name(row["name"],row["status"])
            self.persist()
            self.share()

    def persist(self):
        if self.peer:
            with self.db:self.db.execute("UPDATE profiles SET identity=?,address=? WHERE id=?",
                 (self.peer.identity(),self.peer.address,self.selected))

    def ensure_address(self):
        record=records.profile(self.db,self.selected)
        if not record["name"]:raise PeerError("name")
        if not record["address"]:
            with contacts.Peer(record["identity"] or b"",filename=self.filename) as peer:
                peer.name(record["name"],record["status"])
                with self.db:
                    self.db.execute("UPDATE profiles SET identity=?,address=? WHERE id=?",(peer.identity(),peer.address,self.selected))

    def disconnect(self):
        if self.peer:
            self.persist()
            self.peer.close()
            self.peer=None
        self.nodes=[]
        self.thread=None
        self.network="off"
        self.last_requests.clear()
        self.tag=secrets.token_hex(12)

    def connect(self,local=False):
        if self.peer:return
        if not local and os.getenv("WLR_BACKENDS")=="headless":raise PeerError("offline")
        self.ensure_address()
        row=records.profile(self.db,self.selected)
        self.peer=contacts.Peer(row["identity"],online=True,filename=self.filename)
        self.peer.name(row["name"],row["status"])
        self.network="connecting"
        self.last_attempt=time.monotonic()
        self.failed=False
        if local:return
        tag=self.tag
        cache=records.root()/"bootstrap.json"
        def load():
            try:nodes=contacts.node_list(cache)
            except ERRORS:nodes=[]
            if tag==self.tag:
                self.nodes=nodes
                self.failed=not bool(nodes)
        self.thread=threading.Thread(target=load,daemon=True,name="contacts-directory")
        self.thread.start()

    def document(self):
        row=view_profile(self.db,self.selected)
        doc={k:row[k] for k in ("name","bio","avatar","status")}
        k=self.activity.focus
        if row["show_game"] and k:doc["game"]=self.activity.running[k]["title"][:70]
        if row["show_time"]:
            stats=records.game_stats(self.db,self.selected,"")
            if stats["seconds"] is not None:
                doc["seconds"]=stats["seconds"]
                doc["gameCount"]=stats["gameCount"]
                doc["recentSeconds"]=[g["seconds"] for g in stats["games"][:3]]
                doc["recent"]=[g["title"][:45] for g in stats["games"][:3]]
        if row["show_awards"]:
            entries=self.db.execute("SELECT name FROM achievements WHERE owner=? AND unlocked=1 ORDER BY stamp DESC",(self.selected,)).fetchall()
            if entries:
                doc["earned"]=len(entries)
                doc["badges"]=[r[0][:48] for r in entries[:3]]
        while len(json.dumps(doc,ensure_ascii=False).encode())>1260:
            if doc.get("badges"):doc["badges"].pop()
            elif doc.get("recent"):
                doc["recent"].pop()
                doc["recentSeconds"].pop()
            else:break
        return doc

    def share(self,who=None):
        if not self.peer:return
        keys=[who] if who else list(self.peer.numbers)
        data=None
        for key in keys:
            if self.peer.active(key) and self.friend(key,"friend"):
                if data is None:data=self.document()
                self.peer.share(key,data)

    def friend(self,key,status=""):
        row=self.db.execute("SELECT * FROM friends WHERE owner=? AND public=?",(self.selected,key)).fetchone()
        if not row or status and row["relation"]!=status:return None
        return row

    def manage(self,op,key,value=""):
        if not contacts.KEY.fullmatch(key):raise PeerError("address")
        row=self.friend(key)
        if op=="add":
            if not self.peer:raise PeerError("offline")
            if row:raise PeerError("exists")
            name=records.profile(self.db,self.selected)["name"]
            if self.peer.add(value,name)!=key:raise PeerError("address")
            with self.db:self.db.execute("INSERT INTO friends(owner,public,alias,relation) VALUES (?,?,?,'pending')",
                (self.selected,key,""))
        elif not row:raise PeerError("address")
        elif op=="accept":
            if not self.peer:raise PeerError("offline")
            if row["relation"]!="request":raise PeerError("request")
            self.peer.accept(key)
            with self.db:self.db.execute("UPDATE friends SET relation='friend' WHERE owner=? AND public=?",(self.selected,key))
        elif op=="mute":
            with self.db:self.db.execute("UPDATE friends SET muted=1-muted WHERE owner=? AND public=?",(self.selected,key))
        elif op in ("block","remove"):
            if self.peer:self.peer.remove(key)
            elif row["relation"] in ("friend","pending"):
                identity=records.profile(self.db,self.selected)["identity"]
                with contacts.Peer(identity,filename=self.filename) as peer:
                    peer.remove(key)
                    with self.db:self.db.execute("UPDATE profiles SET identity=? WHERE id=?",(peer.identity(),self.selected))
            with self.db:
                self.db.execute("DELETE FROM updates WHERE owner=? AND kind IN ('message','request') AND target=?",(self.selected,key))
                if op=="block":self.db.execute("UPDATE friends SET relation='blocked',unread=0,activity='{}' WHERE owner=? AND public=?",(self.selected,key))
                else:self.db.execute("DELETE FROM friends WHERE owner=? AND public=?",(self.selected,key))
            set_portrait(self.db,self.selected,key,"")
            set_portrait(self.db,self.selected,BACKGROUND+key,"")
            if key==self.conversation:self.conversation=""
        else:raise PeerError("command")
        self.persist()

    def store_chat(self,key,message,mine):
        value=safe(message,1024)
        if not value or len(value.encode())>1350:raise PeerError("message")
        row=self.friend(key,"friend")
        if not row:raise PeerError("address")
        receipt=None
        if mine and self.peer and self.peer.active(key):
            receipt=self.peer.send(key,value)
        stamp=time.time_ns()
        unread=int(not mine and self.conversation!=key)
        with self.db:
            self.db.execute("INSERT INTO chat(owner,public,mine,message,date,receipt,session) VALUES (?,?,?,?,?,?,?)",
                            (self.selected,key,int(mine),value,stamp,receipt,self.tag))
            self.db.execute("UPDATE friends SET last=?,unread=unread+? WHERE owner=? AND public=?",(stamp,unread,self.selected,key))
            self.db.execute("""DELETE FROM chat WHERE owner=? AND public=? AND id NOT IN
             (SELECT id FROM chat WHERE owner=? AND public=? ORDER BY id DESC LIMIT 2500)""",(self.selected,key,self.selected,key))
        if unread and not row["muted"]:self.notice("message",row["alias"] or key[:10],"",key)

    def flush(self,key):
        if not self.peer or not self.peer.active(key):return
        rows=self.db.execute("""SELECT * FROM chat WHERE owner=? AND public=? AND mine=1 AND receipt IS NULL
            ORDER BY id LIMIT 32""",(self.selected,key)).fetchall()
        for row in rows:
            receipt=self.peer.send(key,row["message"])
            with self.db:self.db.execute("UPDATE chat SET receipt=?,session=? WHERE id=?",(receipt,self.tag,row["id"]))

    def notice(self,kind,title,detail,target=""):
        item=records.notify(self.db,self.selected,kind,title,detail if kind!="message" else "",target)
        current=records.profile(self.db,self.selected)
        self.send(notification={**item,"alert":bool(current["alerts"] and current["status"]!="busy")})

    def incoming(self,event):
        op,key,value=event
        row=self.friend(key)
        if op in ("profile","message"):
            stamp=time.monotonic()
            previous,count=self.last_requests.get((key,op),(stamp,0))
            if stamp-previous>=5:previous,count=stamp,0
            self.last_requests[(key,op)]=(previous,count+1)
            if count>=(4 if op=="profile" else 50):return
        if op=="invite":
            if row:return
            if self.db.execute("SELECT count(*) FROM friends WHERE owner=? AND relation='request'",(self.selected,)).fetchone()[0]>=80:return
            with self.db:self.db.execute("INSERT INTO friends(owner,public,alias,relation) VALUES (?,?,?,'request')",(self.selected,key,safe(value,28)))
            self.notice("request",safe(value,28) or key[:10],"",key)
            return
        if not row or row["relation"] not in ("friend","pending"):return
        if op=="connection" and value:
            name=self.peer.friend_name(key) or row["alias"]
            with self.db:self.db.execute("UPDATE friends SET alias=?,relation='friend' WHERE owner=? AND public=?",(name,self.selected,key))
            self.share(key)
            self.flush(key)
        if op=="message" and row["relation"]=="friend":self.store_chat(key,value,False)
        elif op=="profile" and row["relation"]=="friend":
            doc=shared(value)
            alias=doc["name"] or row["alias"]
            with self.db:self.db.execute("UPDATE friends SET activity=?,alias=? WHERE owner=? AND public=?",
                                         (json.dumps(doc),alias,self.selected,key))
        elif op=="delivered":
            with self.db:self.db.execute("UPDATE chat SET delivered=1 WHERE owner=? AND public=? AND mine=1 AND receipt=? AND session=?",
                                         (self.selected,key,value,self.tag))

    def snapshot(self,key=""):
        self.activity.flush()
        photos={r[0]:portrait_url(r[1]) for r in self.db.execute("SELECT subject,token FROM portraits WHERE owner=?",(self.selected,))}
        friends=[]
        previews={}
        if self.previews:
            previews={r[0]:safe(r[1],96) for r in self.db.execute("""SELECT public,
                (SELECT message FROM chat c WHERE c.owner=f.owner AND c.public=f.public ORDER BY id DESC LIMIT 1)
                FROM friends f WHERE f.owner=? AND relation='friend' ORDER BY last DESC LIMIT 600""",(self.selected,)) if r[1]}
        for item in self.db.execute("SELECT * FROM friends WHERE owner=? ORDER BY unread DESC,last DESC,alias LIMIT 600",(self.selected,)):
            public=item["public"]
            friends.append(dict(id=public,name=item["alias"] or public[:10],relation=item["relation"],muted=bool(item["muted"]),
                 background=photos.get(BACKGROUND+public,"") if item["relation"]=="friend" else "",
                 picture=photos.get(public,"") if item["relation"]=="friend" else "",excerpt=previews.get(public,""),
                 online=bool(self.peer and self.peer.active(public) and item["relation"]=="friend"),
                 profile=shared(json.loads(item["activity"])),unread=item["unread"]))
        messages=[]
        if self.conversation:
            messages=[dict(row) for row in self.db.execute("""SELECT id,mine,message,date/1000000000 AS date,delivered,
                receipt IS NULL AS queued FROM chat WHERE owner=? AND public=? ORDER BY id DESC LIMIT 150""",
                (self.selected,self.conversation))]
            messages.reverse()
        profiles=[dict(id=r[0],name=r[1],avatar=r[2],picture=portrait_url(r[3])) for r in self.db.execute(
            "SELECT id,name,avatar,token FROM profiles LEFT JOIN portraits ON owner=id AND subject='' ORDER BY created")]
        updates=[dict(r) for r in self.db.execute("SELECT * FROM updates WHERE owner=? ORDER BY id DESC LIMIT 80",(self.selected,))]
        replies={str(r[0]):r[1] for r in self.db.execute("SELECT slot,text FROM replies WHERE owner=?",(self.selected,))}
        has_backups=bool(self.db.execute("SELECT 1 FROM backups WHERE owner=? LIMIT 1",(self.selected,)).fetchone())
        return {"profile":dict(view_profile(self.db,self.selected),picture=photos.get("",""),
                               background=photos.get(BACKGROUND,""),replies=replies,hasBackups=has_backups),
                "avatars":AVATARS,"profiles":profiles,"friends":friends,
                "network":self.network,"messages":messages,"conversation":self.conversation,"updates":updates,
                "openGames":self.activity.overlay(self.selected),
                **records.game_stats(self.db,self.selected,key)}

    def check_awards(self,game):
        if game.get("streaming") or game["uid"].startswith("cloud:"):
            return
        key,title,_=records.game_info(game)
        row=self.db.execute("SELECT path,link FROM watched WHERE owner=? AND game=?",(self.selected,key)).fetchone()
        if not row:
            self.award_snapshots.pop(key,None)
            return
        path=row["path"]
        previous=self.award_snapshots.get(key)
        try:
            # Only report a transition observed during this launch. A file
            # may have changed while the game was away or before attachment.
            snapshot=(row["link"],records.signature(Path(path).lstat()))
            if previous==snapshot:return
            names=records.import_awards(self.db,self.selected,game,path,row["link"])
        except ERRORS:
            # The game may still be writing. Keep the previous good snapshot.
            return
        self.award_snapshots[key]=snapshot
        if previous and previous[0]==row["link"]:
            for name in names[:10]:self.notice("achievement",name,title,key)
        self.changed=True

    def poll_achievements(self):
        for game in self.current_games:self.check_awards(game)

    def action(self,data):
        if not isinstance(data,dict):raise PeerError("command")
        op,key=data.get("op"),data.get("id","")
        if op=="games":
            games=data["games"]
            ended=self.activity.sync(self.selected,games,key)
            self.current_games=games
            closed=data.get("closed") or []
            for old in ended:
                confirmed=isinstance(closed,list) and old["game"] in closed
                # Pick up writes between the last poll and an observed
                # window close. Leaving the console is not a game close.
                if confirmed and old["game"] in self.game_data:
                    self.check_awards(self.game_data[old["game"]])
                self.award_snapshots.pop(old["game"],None)
                # Closing a player never requests a backup of the local edition.
                if (not confirmed or old["game"].startswith("cloud:") or
                        self.game_data.get(old["game"],{}).get("streaming")):continue
                setting=self.db.execute("SELECT auto FROM savedata WHERE owner=? AND game=?",
                                        (old["owner"],old["game"])).fetchone()
                if setting and setting[0]:
                    self.send(ended={"owner":old["owner"],"game":self.game_data.pop(old["game"],{"uid":old["game"],"name":old["title"]})})
            for game in games:
                if game["uid"] not in self.game_data:self.check_awards(game)
            self.game_data={g["uid"]:g for g in games}
            self.share()
        elif op=="create":
            if not safe(data.get("name"),28):raise PeerError("name")
            self.create(data["name"])
        elif op=="switch":self.switch(key)
        elif op=="update":self.update(data["key"],data["value"])
        elif op=="removeProfile":self.remove_profile(data.get("owner"),data.get("confirmed"))
        elif op=="reply":
            slot=data.get("slot")
            if data.get("owner")!=self.selected or type(slot) is not int or not 0<=slot<6:raise PeerError("profile")
            if not isinstance(data.get("value"),str):raise PeerError("command")
            value=safe(data["value"],160)
            with self.db:
                if value:self.db.execute("INSERT OR REPLACE INTO replies VALUES(?,?,?)",(self.selected,slot,value))
                else:self.db.execute("DELETE FROM replies WHERE owner=? AND slot=?",(self.selected,slot))
        elif op in ("portrait","background"):
            if data.get("owner")!=self.selected or not isinstance(data.get("value"),str):raise PeerError("profile")
            if key and not self.friend(key,"friend"):raise PeerError("address")
            set_portrait(self.db,self.selected,BACKGROUND+key if op=="background" else key,data["value"])
        elif op=="address":self.ensure_address()
        elif op=="connect":self.connect()
        elif op=="disconnect":self.disconnect()
        elif op=="add":
            addr="".join(data["value"].split()).upper()
            self.manage(op,addr[:64],addr)
        elif op in ("accept","block","remove","mute"):self.manage(op,key)
        elif op=="previews":self.previews=data.get("enabled") is True and data.get("owner")==self.selected
        elif op=="chat":
            if key and not self.friend(key,"friend"):raise PeerError("address")
            self.conversation=key
            if key:
                with self.db:
                    self.db.execute("UPDATE friends SET unread=0 WHERE owner=? AND public=?",(self.selected,key))
                    self.db.execute("UPDATE updates SET unread=0 WHERE owner=? AND target=? AND kind='message'",(self.selected,key))
        elif op=="message":self.store_chat(key,data["value"],True)
        elif op in ("clear","read"):
            tokens=data.get("tokens")
            if (not isinstance(tokens,list) or len(tokens)>80 or
                    any(not isinstance(t,str) or len(t)!=32 for t in tokens)):raise PeerError("command")
            sql="DELETE FROM updates" if op=="clear" else "UPDATE updates SET unread=0"
            with self.db:
                self.db.executemany(sql+" WHERE owner=? AND token=?",((self.selected,t) for t in tokens))
        elif op=="notice":
            info=(safe(data["kind"],30),safe(data["title"],120),safe(data.get("detail"),150))
            if data.get("silent") is True:records.notify(self.db,self.selected,*info)
            else:self.notice(*info)
        elif op=="quit":self.running=False;return
        elif op=="state":self.activity.flush()
        else:raise PeerError("command")
        self.changed=True

    def poll(self):
        now=time.monotonic()
        if self.activity.running:
            if now-self.last_awards>=4:
                self.last_awards=now
                self.poll_achievements()
            if now-self.last_stats>=30:
                self.last_stats=now
                self.activity.flush()
        if self.peer:
            if self.thread and not self.thread.is_alive():
                self.thread=None
                if self.failed:self.disconnect();raise PeerError("network")
                self.peer.bootstrap(self.nodes)
            if self.nodes and not self.peer.status and now-self.last_attempt>=55:
                self.last_attempt=now
                self.peer.bootstrap(self.nodes)
            state="online" if self.peer.status else "connecting"
            if self.network!=state:self.network=state;self.changed=True
            for event in self.peer.tick():
                self.incoming(event)
                self.changed=True
            if now-self.last_sync>=60:
                self.last_sync=now
                self.persist()
                self.share()
                for key in self.peer.numbers:self.flush(key)
        if self.changed:
            self.changed=False
            self.send(state=self.snapshot())

    def close(self):
        self.activity.flush()
        self.disconnect()

    def serve(self):
        pending=b""
        fd=sys.stdin.fileno()
        # The process may exist before it owns the lock or has loaded the
        # selected profile. Only accept queued commands after this handshake.
        self.send(ready=True)
        while self.running:
            try:self.poll()
            except ERRORS as err:self.send(error=reason(err))
            delay=self.peer.delay if self.peer else 4 if self.activity.running else None
            streams,_,_=select.select([fd],[],[],delay)
            if not streams:continue
            chunk=os.read(fd,65536)
            if not chunk or len(pending)>1024**2:break
            pending+=chunk
            while self.running and b"\n" in pending:
                raw,pending=pending.split(b"\n",1)
                try:self.action(json.loads(raw))
                except ERRORS as err:self.send(error=reason(err))


def reason(error):
    return str(error) if isinstance(error,(PeerError,RecordError)) else "state"


def main():
    os.umask(0o077)
    def send(**event):
        print(json.dumps(event,separators=(",",":")),flush=True)
    def end(*_):raise SystemExit
    signal.signal(signal.SIGTERM,end)
    signal.signal(signal.SIGINT,end)
    try:
        lock=(records.root()/"presence.lock").open("a")
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        social=Social(records.database(),send)
        try:social.serve()
        finally:social.close()
    except BrokenPipeError:return
    except ERRORS as err:send(error=reason(err))


if __name__=="__main__":main()
