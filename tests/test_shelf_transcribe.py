"""Transcription cancellation and timeout cleanup without opening any audio device."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from transcribe_backend import LANGUAGES, Transcriber


class TranscribeTests(unittest.TestCase):
    def test_twenty_one_languages_and_automatic(self):
        self.assertEqual(len(set(LANGUAGES)-{'auto'}),21)
        self.assertIn('pt',LANGUAGES)

    def test_every_supported_language_persists_and_unknown_is_ignored(self):
        from backend import Shelf
        with tempfile.TemporaryDirectory() as root:
            shelf=Shelf(root)
            for language in LANGUAGES:
                shelf.handle(dict(action='utilityPreferences',values={'voiceLanguage':language}))
                self.assertEqual(Shelf(root).handle(dict(action='utilityPreferences'))['values']['voiceLanguage'],language)
            result=shelf.handle(dict(action='utilityPreferences',values={'voiceLanguage':'unknown'}))
            self.assertEqual(result['values']['voiceLanguage'],LANGUAGES[-1])

    def test_command_timeout_reaps_owned_child(self):
        worker=Transcriber(lambda _:None)
        with self.assertRaisesRegex(ValueError,'time limit'):
            worker.command([sys.executable,'-c','import time;time.sleep(60)'],.05)
        self.assertIsNotNone(worker.process.poll())

    def test_cancel_kills_owned_process_group(self):
        worker=Transcriber(lambda _:None)
        worker.process=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],start_new_session=True)
        try:
            with self.assertRaises(SystemExit):worker.cancel()
            self.assertEqual(worker.process.returncode,-signal.SIGKILL)
        finally:worker.stop()

    def test_stdin_eof_closes_recording_and_removes_temporary_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);model=root/'model';model.touch()
            fake=root/'ffmpeg'
            fake.write_text('#!'+sys.executable+'\nimport time\ntime.sleep(60)\n')
            fake.chmod(0o755)
            script=Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf/transcribe_backend.py'
            env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'],QUICKINTOSH_WHISPER_MODEL=str(model),TMPDIR=tmp)
            # Real subprocess also verifies main()'s finally path on a closed pipe.
            whisper=root/'whisper-cli';whisper.symlink_to(fake)
            result=subprocess.run([sys.executable,str(script)],input='{"action":"record"}\n',text=True,capture_output=True,env=env,timeout=8)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertIn('Recording cancelled',result.stdout)
            self.assertEqual(list(root.glob('quickintosh-transcribe-*')),[])

    def test_invalid_request_is_reported(self):
        with self.assertRaises(ValueError):Transcriber(lambda _:None).run([])


if __name__=='__main__':unittest.main()
