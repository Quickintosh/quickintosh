import importlib.util,tempfile,unittest,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('init',Path(__file__).resolve().parents[1]/'modules/quickintosh/intelligence/popup_state_init.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class PopupState(unittest.TestCase):
 def test_clean_boot_creates_state_and_preserves_running_popup(self):
  with tempfile.TemporaryDirectory() as root:
   p=Path(root)/'runtime/quickintosh-intelligence/popup-state.json';module.initialize(p)
   self.assertEqual(json.loads(p.read_text()),{'visible':False,'pid':0});self.assertEqual(p.stat().st_mode&0o777,0o600)
   p.write_text('{"visible":true,"pid":123}');module.initialize(p);self.assertEqual(json.loads(p.read_text()),{'visible':True,'pid':123})
if __name__=='__main__':unittest.main()
