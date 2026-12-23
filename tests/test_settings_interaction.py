import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('backend',Path(__file__).resolve().parents[1]/'shell/src/settingsapp/backend.py')
backend=importlib.util.module_from_spec(spec);spec.loader.exec_module(backend)

class InteractionTests(unittest.TestCase):
 def test_alias_conflict(self):
  binds=[{'modmask':68,'key':'Return','description':'Terminal'}]
  with self.assertRaisesRegex(ValueError,'Terminal'):backend.check_shortcut_conflicts('Browser','Ctrl+Super+Enter',binds)
 def test_existing_mouse_bindings_do_not_break_keyboard_recording(self):
  backend.check_shortcut_conflicts('Browser','Super+H',[{'modmask':64,'key':'mouse:272','description':'Move window'},{'modmask':0,'key':'','keycode':0}])
 def test_same_action_is_editable(self):
  backend.check_shortcut_conflicts('Terminal','Super+Return',[{'modmask':64,'key':'Return','description':'Terminal'}])
 def test_restoration_compares_final_chords(self):
  binds=[{'modmask':64,'key':'R','description':'Browser'}]
  backend.check_shortcut_conflicts('Terminal','Super+R',binds,{'Browser':'Super+B'})
  with self.assertRaises(ValueError):backend.check_shortcut_conflicts('Terminal','Super+B',binds,{'Browser':'Super+B'})
 def test_malformed_chords_rejected(self):
  for value in ['Super+','Super+$(touch x)','Imaginary+A','Super+code:0']:
   with self.subTest(value=value),self.assertRaises(ValueError):backend.shortcut_signature(value)
 def test_xkb_catalog(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'evdev.xml';path.write_text('<xkbConfigRegistry><layoutList><layout><configItem><name>us</name><description>English</description></configItem><variantList><variant><configItem><name>intl</name><description>International</description></configItem></variant></variantList></layout></layoutList></xkbConfigRegistry>')
   backend.keyboard_layouts.cache_clear()
   with patch.dict(os.environ,{'QUICKINTOSH_XKB_RULES':str(path)}):
    catalog=backend.keyboard_layouts();self.assertEqual(catalog[0]['variants'],[{'id':'','label':'Default'},{'id':'intl','label':'International'}])
   backend.keyboard_layouts.cache_clear()
 def test_failed_save_has_no_disk_mutation(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'shortcuts.tsv';path.write_text('Browser\tSuper+B\n')
   binds=[{'modmask':64,'key':'B','description':'Browser'},{'modmask':64,'key':'R','description':'Terminal'}]
   with patch.object(backend,'shortcut_path',return_value=path),patch.object(backend,'shortcut_defaults',return_value={'Browser':'Super+H'}),patch.object(backend,'run',return_value=__import__('json').dumps(binds)):
    with self.assertRaises(ValueError):backend.save_shortcut({'label':'Browser','value':'Super+R'})
   self.assertEqual(path.read_text(),'Browser\tSuper+B\n')
 def test_conflicting_reset_has_no_disk_mutation(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'shortcuts.tsv';path.write_text('Browser\tSuper+B\n')
   binds=[{'modmask':64,'key':'B','description':'Browser'},{'modmask':64,'key':'H','description':'Terminal'}]
   with patch.object(backend,'shortcut_path',return_value=path),patch.object(backend,'shortcut_defaults',return_value={'Browser':'Super+H'}),patch.object(backend,'run',return_value=__import__('json').dumps(binds)):
    with self.assertRaises(ValueError):backend.save_shortcut({'reset':True,'label':'Browser'})
   self.assertEqual(path.read_text(),'Browser\tSuper+B\n')

if __name__=='__main__':unittest.main()
