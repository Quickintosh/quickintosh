import json
import unittest
import importlib.util
from pathlib import Path
import sys
ROSA=Path(__file__).resolve().parents[1]/'shell/src/rosa'
sys.path.insert(0,str(ROSA))
spec=importlib.util.spec_from_file_location('voice_bridge',ROSA/'voice-bridge.py');bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
clean,Broker=bridge.clean,bridge.Broker
class BridgeTests(unittest.TestCase):
 def event(self,client='canary',**kwargs):
  return dict(type='voice',version=1,client=client,active=True,participants=[dict(id='10',name='Self',self=True,speaking=True,avatar='https://evil.invalid/avatar')],**kwargs)
 def test_validation(self):
  self.assertIsNone(clean({'type':'MESSAGE_NOTIFICATION'}));self.assertIsNone(clean(self.event('unknown')))
  self.assertEqual(clean(self.event())['participants'][0]['avatar'],'')
 def test_cdn_webp_photo_survives_sanitizer_before_answer(self):
  v=self.event(image='https://cdn.discordapp.com/avatars/20/photo.webp?size=256',state='incoming')
  self.assertEqual(clean(v)['image'],'https://cdn.discordapp.com/avatars/20/photo.png?size=256')
 def test_clients_are_isolated(self):
  events=[];b=Broker(events.append);b.update('a',self.event());b.update('b',self.event('stable'))
  self.assertEqual(set(events[-1]['clients']),{'canary','stable'});b.remove('a')
  self.assertEqual(set(events[-1]['clients']),{'stable'});b.remove('b');self.assertEqual(events[-1]['clients'],{})
 def test_reconnect_cleanup(self):
  events=[];b=Broker(events.append);b.update('old',self.event());b.update('new',self.event(channel='New'))
  b.remove('old');self.assertEqual(events[-1]['clients']['canary']['channel'],'New')
 def test_bad_participants(self):
  v=self.event();v['participants']=[{'id':'bad'},None];self.assertEqual(clean(v)['participants'],[])
 def test_privacy_flag(self): self.assertTrue(clean(self.event(streamer=True))['streamer'])
class IncomingTests(unittest.TestCase):
 def test_incoming_state_and_capability_are_kept(self):
  event=dict(type='voice',version=1,client='stable',active=True,state='incoming',incomingControls=True,channelId='22',participants=[])
  value=clean(event)
  self.assertEqual(value['state'],'incoming');self.assertTrue(value['incomingControls'])
 def test_unknown_state_cannot_become_incoming(self):
  event=dict(type='voice',version=1,client='stable',active=True,state='unknown',participants=[])
  self.assertEqual(clean(event)['state'],'active');self.assertFalse(clean(event)['incomingControls'])

class LifeTests(unittest.TestCase):
 def test_it_ends_when_the_last_client_has_left(self):
  import asyncio,contextlib,io,socket
  from unittest import mock
  from websockets.asyncio.client import connect
  with socket.socket() as probe:probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
  async def life():
   running=asyncio.create_task(bridge.main());loop=asyncio.get_running_loop()
   async def client(seconds):
    for _ in range(50):
     try:connection=await connect(f'ws://127.0.0.1:{port}',origin='https://discord.com');break
     except OSError:await asyncio.sleep(.02)
    async with connection as ws:
     await ws.send(json.dumps(BridgeTests().event(channel='Room')));await asyncio.sleep(seconds)
   # Longer than the rest with a client, and again with one that came back in time.
   await client(.9);self.assertFalse(running.done());await asyncio.sleep(.2);await client(.6);left=loop.time()
   self.assertFalse(running.done())
   self.assertEqual(await asyncio.wait_for(running,5),0)
   return loop.time()-left
  output=io.StringIO()
  with mock.patch.multiple(bridge,PORT=port,REST=.4),mock.patch.object(bridge,'AvatarCache',lambda publish:None),contextlib.redirect_stdout(output):rested=asyncio.run(life())
  self.assertGreater(rested,.3)
  lines=[json.loads(line)['clients'] for line in output.getvalue().splitlines()]
  self.assertEqual([line.get('canary',{}).get('channel') for line in lines],[None,'Room',None,'Room',None])

if __name__=='__main__': unittest.main()
