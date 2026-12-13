"""Local, opt-in foreground activity using ActivityWatch's heartbeat/event model.

Independent implementation: no network listener, URL collection or AW web UI.
Timestamps are UTC epoch seconds; charts use the user's local calendar boundaries.
"""
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
import json
import math
import os
import sqlite3
import tempfile
import time

CATEGORIES=('work','communication','entertainment','other')

def app_category(app, overrides, catalog=None):
    # Explicit user choices win, including an intentional Other selection.
    if app in overrides:
        return overrides[app] if overrides[app] in CATEGORIES else 'other'
    identity=catalog.resolve(app) if catalog is not None else None
    tags=set((identity or {}).get('categories',[]))
    if tags & {'InstantMessaging','Chat','IRCClient','Telephony','VideoConference','Email'}:
        return 'communication'
    if tags & {'Game','AudioVideo','Audio','Video','Player','TV'}:
        return 'entertainment'
    if tags & {'Office','Development','Graphics','Education','Science','IDE','TextEditor','TerminalEmulator'}:
        return 'work'
    # Network and Utility alone do not imply a particular activity category.
    return 'other'


class ActivityStore:
    def __init__(self, state):
        self.state=Path(state);self.path=self.state/'activity.sqlite3'
    @contextmanager
    def connection(self):
        self.state.mkdir(parents=True,exist_ok=True)
        connection=sqlite3.connect(self.path,timeout=3)
        os.chmod(self.path,0o600)
        connection.execute('PRAGMA busy_timeout=3000')
        connection.execute('CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,start REAL NOT NULL,end REAL NOT NULL,app TEXT NOT NULL,title TEXT NOT NULL DEFAULT "",status TEXT NOT NULL DEFAULT "active")')
        connection.execute('CREATE INDEX IF NOT EXISTS events_time ON events(start,end)')
        connection.execute('CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
        try:
            with connection:yield connection
        finally:connection.close()
    def sample(self, args, prefs, now=None):
        if not prefs.get('enabled',False) or prefs.get('paused',False):return {'recorded':False}
        start=float(args.get('start',0));end=float(args.get('end',0));now=time.time() if now is None else now
        if not all(math.isfinite(v) for v in [start,end]) or not 0<end-start<=30 or end>now+5 or start<now-60:
            raise ValueError('Invalid activity heartbeat')
        app=args.get('app','');status=args.get('status','active')
        if status not in ('active','idle'):raise ValueError('Invalid activity state')
        if not isinstance(app,str) or len(app)>200 or any(ord(c)<32 for c in app):raise ValueError('Invalid application')
        if app in prefs.get('excludedApps',[]):return {'recorded':False}
        title=str(args.get('title',''))[:500] if prefs.get('recordTitles',False) else ''
        if status=='idle':app='';title=''
        elif not app:return {'recorded':False}
        retention=max(7,min(365,int(prefs.get('retentionDays',90))))
        with self.connection() as db:
            last=db.execute('SELECT id,start,end,app,title,status FROM events ORDER BY id DESC LIMIT 1').fetchone()
            # Never fill a suspended/disabled gap or double-count overlapping samples.
            if last:
                start=max(start,last[2])
                if end<=start:return {'recorded':False}
            if last and last[3:]==(app,title,status) and 0<=start-last[2]<.5:
                db.execute('UPDATE events SET end=? WHERE id=?',(end,last[0]))
            else:db.execute('INSERT INTO events(start,end,app,title,status) VALUES(?,?,?,?,?)',(start,end,app,title,status))
            stamp=str(date.today())
            saved=db.execute('SELECT value FROM metadata WHERE key="pruned"').fetchone()
            if not saved or saved[0]!=stamp:
                db.execute('DELETE FROM events WHERE end<?',(now-retention*86400,))
                db.execute('INSERT OR REPLACE INTO metadata VALUES("pruned",?)',(stamp,))
        return {'recorded':True}
    def bounds(self,args):
        days=int(args.get('days',1))
        if days not in (1,7,30):raise ValueError('Choose a day, week or month')
        anchor=date.fromisoformat(args.get('date') or date.today().isoformat())
        first=anchor-timedelta(days=days-1)
        return first,anchor,datetime.combine(first,dtime()).timestamp(),datetime.combine(anchor+timedelta(days=1),dtime()).timestamp()
    def summary(self,args,prefs,catalog=None):
        first,anchor,start,end=self.bounds(args);app_filter=str(args.get('app',''))[:200]
        categories=prefs.get('categories',{});apps=defaultdict(lambda:{'seconds':0.,'sessions':0});daily=defaultdict(float);hours=[0.]*24;timeline=[];idle=0.;total=0.;session_count=0
        with self.connection() as db:
            cursor=db.execute('SELECT start,end,app,title,status FROM events WHERE end>? AND start<? ORDER BY start',(start,end))
            for a,b,app,title,status in cursor:
                a=max(a,start);b=min(b,end);duration=max(0,b-a)
                if status=='idle':idle+=duration;continue
                if app_filter and app!=app_filter:continue
                total+=duration;session_count+=1;apps[app]['seconds']+=duration;apps[app]['sessions']+=1
                timeline.append({'start':a,'end':b,'app':app,'title':title if prefs.get('recordTitles',False) else '', 'seconds':duration})
                if len(timeline)>200:timeline.pop(0)
                while a<b:
                    current=datetime.fromtimestamp(a);day=current.date().isoformat()
                    # Epoch boundaries handle repeated/skipped local DST hours.
                    boundary=min(b,a+(60-current.minute)*60-current.second-current.microsecond/1e6,datetime.combine(current.date()+timedelta(days=1),dtime()).timestamp())
                    if boundary<=a:break
                    daily[day]+=boundary-a;hours[current.hour]+=boundary-a;a=boundary
            legacy={}
            try:legacy=json.loads((self.state/'usage.json').read_text())
            except (OSError,ValueError):pass
            # Historical JSON had day totals only. Keep it distinct rather than inventing sessions.
            legacy_total=0.
            for day,values in legacy.items():
                if not first.isoformat()<=day<=anchor.isoformat() or not isinstance(values,dict):continue
                for app,seconds in values.items():
                    if app_filter and app_filter!=app:continue
                    if isinstance(seconds,(int,float)) and math.isfinite(seconds) and seconds>0:
                        legacy_total+=seconds;apps[app]['seconds']+=seconds;daily[day]+=seconds
        category_totals=defaultdict(float);rows=[]
        for app,values in apps.items():
            category=app_category(app,categories,catalog)
            category_totals[category]+=values['seconds'];rows.append(dict(app=app,category=category,**values))
        rows.sort(key=lambda item:item['seconds'],reverse=True)
        all_total=total+legacy_total
        days=[{'date':(first+timedelta(days=i)).isoformat(),'seconds':daily[(first+timedelta(days=i)).isoformat()]} for i in range((anchor-first).days+1)]
        return {'start':start,'end':end,'date':anchor.isoformat(),'days':days,'hours':hours,'apps':rows,'categories':[{'id':key,'seconds':category_totals[key],'percent':category_totals[key]/all_total*100 if all_total else 0} for key in CATEGORIES],
                'total':all_total,'idle':idle,'sessions':session_count,'average':all_total/len(days),'legacySeconds':legacy_total,
                'timeline':list(reversed(timeline)),'timelineLimited':session_count>200,'selectedApp':app_filter}
    def clear(self,app=None):
        with self.connection() as db:
            if app:db.execute('DELETE FROM events WHERE app=?',(app,))
            else:db.execute('DELETE FROM events');db.execute('DELETE FROM metadata')
        if not app:(self.state/'usage.json').unlink(missing_ok=True)
        return {'cleared':True}
    def privacy(self,prefs):
        with self.connection() as db:
            if not prefs.get('recordTitles',False):db.execute('UPDATE events SET title="" WHERE title!=""')
            for app in prefs.get('excludedApps',[]):db.execute('DELETE FROM events WHERE app=?',(app,))
            retention=max(7,min(365,int(prefs.get('retentionDays',90))))
            db.execute('DELETE FROM events WHERE end<?',(time.time()-retention*86400,))
        legacy_path=self.state/'usage.json'
        if prefs.get('excludedApps') and legacy_path.is_file():
            try:
                legacy=json.loads(legacy_path.read_text())
                for values in legacy.values():
                    if isinstance(values,dict):
                        for app in prefs['excludedApps']:values.pop(app,None)
                fd,tmp=tempfile.mkstemp(prefix='.activity-legacy-',dir=self.state)
                try:
                    with os.fdopen(fd,'w') as out:json.dump(legacy,out)
                    os.replace(tmp,legacy_path)
                finally:Path(tmp).unlink(missing_ok=True)
            except (OSError,ValueError,AttributeError):pass
        return {'updated':True}
    def export(self,args,prefs):
        _,_,start,end=self.bounds(args);destination=Path(args.get('path','')).expanduser()
        if not destination.is_absolute() or destination.suffix.lower()!='.json':raise ValueError('Choose a JSON export file')
        events=[];afk=[]
        with self.connection() as db:
            for identifier,a,b,app,title,status in db.execute('SELECT id,start,end,app,title,status FROM events WHERE end>? AND start<? ORDER BY start',(start,end)):
                a=max(a,start);b=min(b,end)
                timestamp=datetime.fromtimestamp(a,timezone.utc).isoformat()
                data={'app':app,'title':title if prefs.get('recordTitles',False) else ''}
                common={'id':identifier,'timestamp':timestamp,'duration':b-a}
                if status=='active':events.append(dict(common,data=data))
                afk.append(dict(common,data={'status':'afk' if status=='idle' else 'not-afk'}))
        buckets={}
        for name,kind,items in [('quickintosh-window','currentwindow',events),('quickintosh-afk','afkstatus',afk)]:
            buckets[name]={'id':name,'name':name,'type':kind,'client':'quickintosh','hostname':'local','created':datetime.now(timezone.utc).isoformat(),'events':items}
        # Same bucket/event JSON structure as ActivityWatch exports; no web service required.
        fd,tmp=tempfile.mkstemp(prefix='.quickintosh-activity-',dir=destination.parent)
        try:
            with os.fdopen(fd,'w') as out:json.dump({'buckets':buckets},out,ensure_ascii=False)
            os.replace(tmp,destination)
        finally:Path(tmp).unlink(missing_ok=True)
        return {'path':str(destination),'events':len(events)}
