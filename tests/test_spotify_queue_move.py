import sys,threading,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'modules/quickintosh/island-shelf'))
from spotify_bridge import SpotifyBridge
BUS='org.mpris.MediaPlayer2.spotify'
def item(uid,uri='spotify:track:0123456789AB'):return {'uid':uid,'uri':uri,'title':uid,'length':120}
class QueueMove(unittest.TestCase):
 def setUp(self):
  self.b=SpotifyBridge('/tmp/unused-spotify-move');self.rows=[item('a'),item('b'),item('c')];self.b.accept({'items':self.rows,'revision':'r1','reorderable':True})
 def test_duplicate_tracks_move_by_uid_only_after_native_confirmation(self):
  result={}
  def move():
   try:result['queue']=self.b.move(BUS,'uid:c','uid:a','before','r1')
   except Exception as error:result['error']=str(error)
  t=threading.Thread(target=move);t.start()
  for _ in range(100):
   commands=self.b.outgoing()
   if commands:break
   time.sleep(.001)
  self.assertEqual(len(commands),1);c=commands[0];self.assertEqual(c['track']['uid'],'c');self.assertEqual(c['anchor']['uid'],'a');self.assertEqual(c['position'],'before')
  self.assertEqual([r['uid'] for r in self.b.queue(BUS)['items']],['a','b','c'])
  self.b.accept({'items':[self.rows[2],*self.rows[:2]],'revision':'r2','reorderable':True,'completed':[{'id':c['id'],'ok':True}]});t.join(1)
  self.assertFalse(t.is_alive());self.assertNotIn('error',result);self.assertEqual([r['uid']for r in result['queue']['items']],['c','a','b']);self.assertEqual(self.b.outgoing(),[])
 def test_stale_foreign_unknown_and_ambiguous_moves_cannot_mutate_queue(self):
  for args in [(BUS,'uid:c','uid:a','before','old'),('org.mpris.MediaPlayer2.vlc','uid:c','uid:a','before','r1'),(BUS,'unknown','uid:a','before','r1'),(BUS,'uid:a','uid:a','before','r1')]:
   with self.assertRaises(ValueError):self.b.move(*args)
  self.b.accept({'items':[item(''),item('')],'revision':'r3','reorderable':True})
  with self.assertRaisesRegex(ValueError,'uniquely'):self.b.move(BUS,self.b.snapshot[0]['id'],self.b.snapshot[1]['id'],'before','r3')
  self.assertEqual(self.b.outgoing(),[])
 def test_shared_uid_different_songs_have_unique_ids_and_exact_duplicates_are_inert(self):
  rows=[item('shared','spotify:track:'+c*12) for c in 'abc']
  self.b.accept({'items':rows,'revision':'r2','reorderable':True})
  self.assertEqual(len({r['id'] for r in self.b.snapshot}),3)
  self.assertTrue(all(r['reorderable'] for r in self.b.snapshot))
  self.b.accept({'items':[rows[0],rows[0],rows[1]],'revision':'r3','reorderable':True})
  self.assertEqual(len({r['id'] for r in self.b.snapshot}),3)
  self.assertFalse(self.b.snapshot[0]['reorderable']);self.assertTrue(self.b.snapshot[2]['reorderable'])
 def test_timeout_discards_command_without_fabricating_order(self):
  with self.assertRaisesRegex(ValueError,'confirm'):self.b.move(BUS,'uid:c','uid:a','after','r1',timeout=.015)
  self.assertEqual(self.b.outgoing(),[]);self.assertEqual([r['uid']for r in self.b.snapshot],['a','b','c'])
 def test_client_error_is_returned_without_faking_success(self):
  error=[]
  def request():
   try:self.b.move(BUS,'uid:a','uid:b','after','r1')
   except ValueError as e:error.append(str(e))
  t=threading.Thread(target=request);t.start()
  while not self.b.outgoing():time.sleep(.001)
  c=self.b.outgoing()[0];self.b.accept({'items':self.rows,'revision':'r1','reorderable':True,'completed':[{'id':c['id'],'ok':False,'error':'Spotify refused'}]});t.join(1);self.assertEqual(error,['Spotify refused'])
if __name__=='__main__':unittest.main()
