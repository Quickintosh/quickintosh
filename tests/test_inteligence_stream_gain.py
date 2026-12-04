"""Run with the packaged PySide interpreter; no real audio devices are touched."""
import importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('gain',Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/stream_gain.py');gain=importlib.util.module_from_spec(spec);spec.loader.exec_module(gain)
class Ownership(unittest.TestCase):
 def test_own_webengine_descendant(self):
  row={'properties':{'application.process.id':'42','application.process.binary':'QtWebEngineProcess','application.id':'org.chromium.Chromium'}}
  self.assertTrue(gain.owned_stream(row,7,lambda pid:{42:20,20:7}.get(pid,1)))
  self.assertFalse(gain.owned_stream(row,8,lambda pid:{42:20,20:7}.get(pid,1)))
 def test_foreign_and_missing_process_never_match(self):
  self.assertFalse(gain.owned_stream({'properties':{'application.name':'Inteligence','application.process.id':'42','application.process.binary':'Discord'}},7,lambda pid:7))
  self.assertFalse(gain.owned_stream({'properties':{'application.id':gain.APP_ID}},7))
if __name__=='__main__':unittest.main()
