"""Loopback call metadata broker. Only bounded avatar images are cached on disk.

The shell starts it when a client first calls the port, and it ends once no client is left. Calls without
the companion are recognised from the PipeWire streams, in services/voice-streams.js."""
import asyncio,json,re,sys,os,signal,ctypes,time,uuid
from websockets.asyncio.server import serve
from avatar_cache import AvatarCache, normalize_image
CLIENTS=('canary','ptb','stable','equibop')
PORT=6891
REST=30 # seconds without a client; the companion tries again after 2.5
ORIGINS=('https://canary.discord.com','https://ptb.discord.com','https://discord.com')

def parent_lifetime():
    parent=os.getppid()
    if sys.platform=='linux': ctypes.CDLL(None).prctl(1,signal.SIGTERM,0,0,0)
    if os.getppid()!=parent or parent==1: os.kill(os.getpid(),signal.SIGTERM)

def clean(value):
    if not isinstance(value,dict) or value.get('type')!='voice' or value.get('version')!=1 or value.get('client') not in CLIENTS:
        return None
    participants=[]
    if not isinstance(value.get('participants'),list): return None
    for p in value['participants'][:64]:
        if not isinstance(p,dict) or not re.fullmatch(r'\d{1,24}',str(p.get('id',''))): continue
        avatar=normalize_image(p.get('avatar',''))
        participants.append(dict(id=str(p['id']),name=str(p.get('name','Participant'))[:100],avatar=avatar,
            **{k:p.get(k) is True for k in ('self','muted','deaf','speaking')}))
    return dict(state=value.get('state') if value.get('state') in ('incoming','active','idle') else 'active',incomingControls=value.get('incomingControls') is True,client=value['client'],active=value.get('active') is True,channel=str(value.get('channel',''))[:160],
        channelId=str(value.get('channelId',''))[:24],
        image=normalize_image(value.get('image','')),
        controls=value.get('controls') is True, joinedAt=min(time.time()*1000,max(0,float(value.get('joinedAt') or time.time()*1000))),
        guild=str(value.get('guild',''))[:160],streamer=value.get('streamer') is True,participants=participants)

class Broker:
    def __init__(self,emit): self.sessions={}; self.emit=emit; self.images=None
    def publish(self):
        # One snapshot per client, newest connection wins; never combine accounts.
        clients={}
        for value in self.sessions.values(): clients[value['client']]=value
        if self.images:
            self.images.needed=set()
            cached={}
            for name,call in clients.items():
                data=dict(call);data['image']=self.images.image(call.get('image',''))
                data['participants']=[dict(p,avatar=self.images.image(p.get('avatar',''))) for p in call['participants']]
                cached[name]=data
            clients=cached
        self.emit(dict(clients=clients))
    def update(self,key,value):
        value=clean(value)
        if value is not None:
            previous=self.sessions.get(key,{})
            value['session']=previous.get('session') or uuid.uuid4().hex
            self.sessions[key]=value; self.publish()
    def remove(self,key):
        self.sessions.pop(key,None); self.publish()

async def main():
    broker=Broker(lambda value:print(json.dumps(value,separators=(',',':')),flush=True))
    broker.images=AvatarCache(broker.publish)
    connected=set();empty=asyncio.Event();empty.set();called=asyncio.Event()
    async def connection(ws):
        connected.add(ws);empty.clear();called.set()
        try:
            async for data in ws:
                if not isinstance(data,str): continue
                try:
                    value=json.loads(data)
                    if isinstance(value,dict) and value.get('type')=='control':
                        action=value.get('action')
                        if action not in ('mute','deaf','disconnect','accept','reject'): continue
                        for target,call in list(broker.sessions.items()):
                            if (call.get('incomingControls') and call.get('state')=='incoming' if action in ('accept','reject') else call.get('controls') and call.get('state')!='incoming') and call.get('active') and call.get('session')==value.get('session') and call.get('channelId')==value.get('channelId'):
                                await target.send(json.dumps(dict(type='control',action=action,channelId=call['channelId'])))
                                break
                    else: broker.update(ws,value)
                except (ValueError,TypeError): continue
        finally:
            if ws in broker.sessions: broker.remove(ws)
            connected.discard(ws)
            if not connected: called.clear();empty.set()
    broker.publish()
    try:
        async with serve(connection,'127.0.0.1',PORT,origins=ORIGINS,max_size=65536,max_queue=8,ping_interval=15,ping_timeout=10):
            while True:
                await empty.wait()
                try: await asyncio.wait_for(called.wait(),REST)
                except TimeoutError: return 0
    except OSError:
        # Status goes to UI, never silently reuse an unrelated local service.
        print(json.dumps({'clients':{},'error':f'Voice bridge port {PORT} is already in use'}),flush=True)
        return 1
async def send_control():
    from websockets.asyncio.client import connect
    async with connect(f'ws://127.0.0.1:{PORT}/voice',origin='https://discord.com') as ws:
        await ws.send(json.dumps(dict(type='control',session=sys.argv[2],channelId=sys.argv[3],action=sys.argv[4])))

if __name__=='__main__':
    if len(sys.argv)==5 and sys.argv[1]=='control':
        asyncio.run(send_control()); sys.exit(0)
    parent_lifetime()
    sys.exit(asyncio.run(main()))
