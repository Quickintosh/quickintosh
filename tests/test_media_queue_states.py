"""Queue failures must complete the request, including a vanished bus owner."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from media_queue import MediaQueue,GLib,Gio

class QueueStates(unittest.TestCase):
 def test_remote_errors_are_distinct(self):
  for remote,expected in [('UnknownInterface','unsupported'),('UnknownMethod','unsupported'),('UnknownProperty','unsupported'),('NameHasNoOwner','unavailable'),('ServiceUnknown','unavailable'),('NoReply','error')]:
   with self.subTest(remote=remote):
    class Broken(MediaQueue):
     def queue_property(self,*args):raise Gio.DBusError.new_for_dbus_error('org.freedesktop.DBus.Error.'+remote,'Owned test failure')
    data=Broken().queue_fetch('org.mpris.MediaPlayer2.quickintoshQA')
    self.assertTrue(data['fetched']);self.assertFalse(data['supported']);self.assertEqual(data['status'],expected);self.assertEqual(data['items'],[])
 def test_stock_spotify_without_companion_does_not_retry_unsupported_dbus(self):
  class StockSpotify(MediaQueue):
   def queue_property(self,*args):raise AssertionError('Spotify has no TrackList; do not retry it')
  data=StockSpotify().queue_fetch('org.mpris.MediaPlayer2.spotify')
  self.assertTrue(data['fetched']);self.assertEqual(data['status'],'bridge_required');self.assertEqual(data['items'],[])
 def test_no_player_is_completed(self):
  self.assertTrue(MediaQueue().queue_fetch('')['fetched'])

if __name__=='__main__':unittest.main()
