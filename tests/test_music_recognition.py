import importlib.util,unittest
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/recognize_music.py';spec=importlib.util.spec_from_file_location('music',p);music=importlib.util.module_from_spec(spec);spec.loader.exec_module(music)
class MusicRecognition(unittest.TestCase):
 def test_no_match(self):self.assertIsNone(music.track_result({}));self.assertIsNone(music.track_result({'track':None}))
 def test_dictionary_response(self):self.assertEqual(music.track_result({'track':{'title':'Song','subtitle':'Artist','url':'https://www.shazam.com/track/123'}}),{'title':'Song','artist':'Artist','url':'https://www.shazam.com/track/123'})
 def test_untrusted_link_is_replaced(self):self.assertTrue(music.track_result({'track':{'title':'A & B','url':'file:///etc/passwd'}})['url'].startswith('https://www.shazam.com/search/'))
 def test_typed_response(self):
  from types import SimpleNamespace as S
  self.assertEqual(music.track_result(S(track=S(title='Title',subtitle='Artist',shazam_url='https://www.shazam.com/track/1')))['artist'],'Artist')
 def test_capture_reads_only_output_and_is_bounded(self):
  import tempfile,os,sys,wave
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);sink=root/'pactl';sink.write_text('#!'+sys.executable+'\nprint("fixture-output")\n');sink.chmod(0o755)
   source=root/'parec';source.write_text('#!'+sys.executable+'\nimport sys\nassert "--device=fixture-output.monitor" in sys.argv\nsys.stdout.buffer.write(b"\\0"*384000)\n');source.chmod(0o755)
   with patch.dict(os.environ,{'PATH':d+os.pathsep+os.environ['PATH']}):music.capture(root/'sample.wav')
   with wave.open(str(root/'sample.wav')) as audio:self.assertEqual(audio.getnframes(),64000);self.assertEqual(audio.getframerate(),16000);self.assertEqual(audio.getnchannels(),1)
 def test_fast_match_does_not_capture_again(self):
  import asyncio
  from unittest.mock import patch,AsyncMock
  with patch.object(music,'capture') as capture,patch.object(music,'recognize',new=AsyncMock(return_value={'title':'Song'})):
   self.assertEqual(asyncio.run(music.recognize_progressively(Path('/tmp/fixture.wav'))),{'title':'Song'})
   self.assertEqual(capture.call_args_list[0].args[1],4);self.assertEqual(capture.call_count,1)
 def test_no_match_retries_with_longer_sample_once(self):
  import asyncio
  from unittest.mock import patch,AsyncMock
  with patch.object(music,'capture') as capture,patch.object(music,'recognize',new=AsyncMock(side_effect=[None,{'title':'Song'}])):
   self.assertEqual(asyncio.run(music.recognize_progressively(Path('/tmp/fixture.wav'))),{'title':'Song'})
   self.assertEqual([call.args[1] for call in capture.call_args_list],[4,8])
if __name__=='__main__':unittest.main()
