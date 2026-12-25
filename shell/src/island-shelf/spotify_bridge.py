"""Authenticated loopback-only queue snapshots from the user's Spicetify extension.

Never accesses Spotify credentials. The random local bridge key is unrelated to
Spotify and is readable only by the current user. Snapshots expire after 15s.
"""
from collections import Counter
from pathlib import Path
import hmac,json,threading,time,re,uuid
PORT=43891
ORIGINS={'https://xpui.app.spotify.com','https://zlink.app.spotify.com'}
class SpotifyBridge:
 def __init__(self,root):self.root=Path(root);self.snapshot=None;self.received=0;self.server=None;self.on_update=None;self.revision="";self.reorderable=False;self.commands={};self.condition=threading.Condition(threading.RLock())
 def queue(self,bus):
  with self.condition:return self._queue(bus)
 def _queue(self,bus):
  if self.snapshot is None or not re.fullmatch(r'org\.mpris\.MediaPlayer2\.spotify(?:\.[A-Za-z0-9_-]+)*',bus or '') or time.monotonic()-self.received>15:return None
  return dict(type='queue',player=bus,supported=True,editable=False,reorderable=self.reorderable,revision=self.revision,provider='spicetify',fetched=True,current='',items=self.snapshot or [])
 def accept(self,value):
  if not isinstance(value,dict) or not isinstance(value.get('items'),list):raise ValueError('Expected queue items')
  rows=[]
  for index,item in enumerate(value['items'][:200]):
   if not isinstance(item,dict):continue
   uri=str(item.get('uri',''))
   if not re.fullmatch(r'spotify:(?:track|episode):[A-Za-z0-9]{10,64}',uri):continue
   art=str(item.get('art',''))
   if not art.startswith('https://'):art=''
   uid=str(item.get('uid',''))[:256]
   rows.append(dict(id='uid:'+uid if uid else str(index)+':'+uri,uid=uid,uri=uri,title=str(item.get('title',''))[:300],artist=str(item.get('artist',''))[:300],art=art[:2048],length=max(0,min(86400,float(item.get('length',0) or 0)))))
  uids=Counter(r['uid'] for r in rows if r['uid']);uris=Counter(r['uri'] for r in rows);occurrences=Counter()
  for row in rows:
   base='uid:'+row['uid'] if row['uid'] and uids[row['uid']]==1 else row['uid']+':'+row['uri']
   occurrences[base]+=1
   row['id']=base+':'+str(occurrences[base]) if uids[row['uid']]>1 or not row['uid'] else base
   row['reorderable']=bool(row['uid'] and uids[row['uid']]==1) or uris[row['uri']]==1
  now=time.monotonic()
  # Identical snapshots are heartbeats, not queue changes. Renew freshness on
  # every accepted POST; still publish recovery after the previous lease expired.
  revision=str(value.get('revision',''))[:256]
  reorderable=value.get('reorderable') is True and bool(revision)
  with self.condition:
   changed=self.snapshot is None or rows!=self.snapshot or now-self.received>15 or revision!=self.revision or reorderable!=self.reorderable
   self.snapshot=rows;self.received=now;self.revision=revision;self.reorderable=reorderable
   for result in value.get('completed',[])[:32] if isinstance(value.get('completed',[]),list) else []:
    if not isinstance(result,dict):continue
    command=self.commands.get(str(result.get('id','')))
    if command is not None:
     command['result']={'ok':result.get('ok') is True,'error':str(result.get('error','Queue reorder failed'))[:300]}
   self.condition.notify_all()
  if changed and self.on_update:self.on_update()
 def outgoing(self):
  with self.condition:
   return [c['payload'] for c in self.commands.values() if c['deadline']>time.monotonic() and 'result' not in c]
 def move(self,bus,track,anchor,position,revision,timeout=8):
  with self.condition:
   queue=self.queue(bus)
   if not queue or not queue.get('reorderable'):raise ValueError('Spotify is not connected for queue reordering')
   if revision!=self.revision:raise ValueError('The queue changed. Try dragging the track again.')
   by_id={row['id']:row for row in self.snapshot}
   if track not in by_id or anchor not in by_id or track==anchor or position not in ('before','after'):raise ValueError('Choose two different tracks in the current queue')
   selected,neighbor=by_id[track],by_id[anchor]
   for row in (selected,neighbor):
    if not row['reorderable']:raise ValueError('Spotify did not identify this repeated track uniquely')
   token=uuid.uuid4().hex
   command={'deadline':time.monotonic()+timeout,'payload':dict(id=token,action='move',track={k:selected[k] for k in ('uid','uri')},anchor={k:neighbor[k] for k in ('uid','uri')},position=position,revision=self.revision,expiresAt=time.time()*1000+max(0,timeout-.5)*1000)}
   self.commands[token]=command
   try:
    while 'result' not in command:
     remaining=command['deadline']-time.monotonic()
     if remaining<=0:raise ValueError('Spotify did not confirm the queue change. Try again.')
     self.condition.wait(remaining)
    if not command['result']['ok']:raise ValueError(command['result']['error'])
    return self.queue(bus)
   finally:self.commands.pop(token,None)
 def start(self,port=PORT):
  if self.server is not None:return True
  key=self.root/'spotify-bridge-token'
  if not key.is_file() or key.is_symlink() or key.stat().st_mode&0o077:return False
  token=key.read_text().strip()
  if len(token)<32:return False
  from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer # 6 MB, and only for those who paired Spotify.
  bridge=self
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def reply(self,status,payload=None):
    body=b'' if payload is None else json.dumps(payload).encode()
    self.send_response(status)
    origin=self.headers.get('Origin','')
    if origin in ORIGINS:self.send_header('Access-Control-Allow-Origin',origin)
    self.send_header('Access-Control-Allow-Private-Network','true');self.send_header('Access-Control-Allow-Headers','Content-Type, X-Quickintosh-Key');self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers()
    if body:self.wfile.write(body)
   def do_OPTIONS(self):self.reply(204 if self.headers.get('Origin') in ORIGINS else 403)
   def do_POST(self):
    self.connection.settimeout(2)
    if self.path!='/queue' or self.headers.get('Origin') not in ORIGINS or not hmac.compare_digest(self.headers.get('X-Quickintosh-Key',''),token):self.reply(403);return
    try:
     size=int(self.headers.get('Content-Length','0'))
     if not 0<size<=262144:raise ValueError('size')
     bridge.accept(json.loads(self.rfile.read(size)));self.reply(200,{'commands':bridge.outgoing()})
    except (ValueError,TypeError,TimeoutError):self.reply(400)
  try:self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
  except OSError:return False
  self.server.daemon_threads=True;threading.Thread(target=self.server.serve_forever,daemon=True,name='spotify-local-queue').start();return True
