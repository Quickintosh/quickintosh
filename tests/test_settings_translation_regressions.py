"""Final assembled settings query scope and explicitly localized model captions."""
from pathlib import Path
import importlib.util,json,os,sys,types,unittest
from unittest.mock import patch
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE')
@unittest.skipUnless(SOURCE,'Set QUICKINTOSH_TEST_SOURCE to the compiled source')
class SettingsRegressions(unittest.TestCase):
 def test_compositor_queries_do_not_shadow_global_sys(self):
  sentinel={'ok':True};policy=types.SimpleNamespace(OPTIONS={},HYPRIMATE_OPTIONS={},GLASS_OPTIONS={},query=lambda backend:sentinel,native_glass=types.SimpleNamespace(query=lambda backend:sentinel))
  spec=importlib.util.spec_from_file_location('qa_settings_backend',Path(SOURCE)/'settingsapp/backend.py');backend=importlib.util.module_from_spec(spec)
  with patch.dict(sys.modules,{'compositor_policy':policy,'qa_settings_backend':backend}):
   spec.loader.exec_module(backend)
   self.assertIs(backend.query('compositor'),sentinel);self.assertIs(backend.query('native-glass'),sentinel)
 def test_missing_owned_captions_have_translations_and_bindings(self):
  root=Path(SOURCE)
  for code in ['en','pt_BR','es']:
   table=json.loads((root/'assets/i18n'/f'{code}.json').read_text())
   for key in ['Restore Original Settings','Choose an application','Choose an application…','Choose a rule']:
    self.assertIn(key,table)
    if code!='en':self.assertNotEqual(table[key],key)
  self.assertIn("I18n.tr('Restore Original Settings')",(root/'settingsapp/SettingsContent.qml').read_text())
  for key in ['Choose an application','Choose a rule']:self.assertIn("I18n.tr('"+key+"')",(root/'settingsapp/CompositorPage.qml').read_text())
if __name__=='__main__':unittest.main()
