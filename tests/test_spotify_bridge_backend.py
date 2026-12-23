import tempfile,unittest
from unittest.mock import Mock,patch
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/island-shelf'))
from spotify_bridge import SpotifyBridge

class QueueHeartbeat(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.bridge=SpotifyBridge(Path(self.temp.name));self.bridge.on_update=Mock()
  self.payload={'items':[dict(uri='spotify:track:1234567890abcdef',title='First',artist='Artist',art='https://example.org/cover',length=180)]}
 def tearDown(self):self.temp.cleanup()
 def test_unchanged_heartbeat_renews_lease_without_republishing(self):
  with patch('spotify_bridge.time.monotonic',return_value=100):self.bridge.accept(self.payload)
  with patch('spotify_bridge.time.monotonic',return_value=110):self.bridge.accept(self.payload)
  self.assertEqual(self.bridge.on_update.call_count,1)
  with patch('spotify_bridge.time.monotonic',return_value=120):self.assertIsNotNone(self.bridge.queue('org.mpris.MediaPlayer2.spotify'))
 def test_recovery_after_expiry_is_published_even_if_content_matches(self):
  with patch('spotify_bridge.time.monotonic',return_value=100):self.bridge.accept(self.payload)
  with patch('spotify_bridge.time.monotonic',return_value=116):self.bridge.accept(self.payload)
  self.assertEqual(self.bridge.on_update.call_count,2)
 def test_changes_reorder_and_clear_are_published_immediately(self):
  self.bridge.accept(self.payload);self.payload['items'][0]['title']='Changed';self.bridge.accept(self.payload)
  other=dict(self.payload['items'][0],uri='spotify:track:fedcba0987654321')
  self.payload['items'].append(other);self.bridge.accept(self.payload)
  self.payload['items'].reverse();self.bridge.accept(self.payload);self.bridge.accept({'items':[]})
  self.assertEqual(self.bridge.on_update.call_count,5);self.assertEqual(self.bridge.snapshot,[])
 def test_invalid_post_does_not_refresh_or_emit(self):
  self.bridge.accept(self.payload);received=self.bridge.received
  with self.assertRaises(ValueError):self.bridge.accept({'items':None})
  self.assertEqual(self.bridge.received,received);self.assertEqual(self.bridge.on_update.call_count,1)

if __name__=='__main__':unittest.main()
