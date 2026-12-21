"""Startup focus is idempotent, event-only, and never evaluated on shell reload."""
from pathlib import Path
import importlib.util,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1];HERE=ROOT/'modules/quickintosh/menu-bar/layout'
class SessionStartup(unittest.TestCase):
 def test_real_lua_event_and_profile_guard(self):
  snippet='''local listeners={};local focused={}
 hl={on=function(name,cb)listeners[name]=cb;return cb end,dsp={focus=function(v)return v end},dispatch=function(v)table.insert(focused,v.workspace)end}
 dofile(arg[1]);assert(#focused==0,'Loading/reloading config stole focus')
 RICE_MANAGER_PROFILE='atual';listeners['hyprland.start']();assert(#focused==0)
 RICE_MANAGER_PROFILE='quickintosh';listeners['hyprland.start']();assert(#focused==1 and focused[1]==1)
 RICE_MANAGER_PROFILE=nil;listeners['hyprland.start']();assert(#focused==2)
 print('STARTUP_ONLY_FOCUS_OK')'''
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'check.lua';p.write_text(snippet)
   subprocess.run(['lua',str(p),str(HERE/'session-start.lua')],check=True)
 def test_installer_preserves_config_and_is_idempotent(self):
  spec=importlib.util.spec_from_file_location('installer',HERE/'install-session-start.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);self.assertFalse(module.install(home));config=home/'.config/rice-manager/common/hyprland.lua';config.parent.mkdir(parents=True)
   original='-- custom monitor/layout bindings\nRiceManagerBootSub = hl.on("hyprland.start", function() end)\n';config.write_text(original)
   self.assertTrue(module.install(home));first=config.read_bytes();self.assertTrue(first.startswith(original.encode()));module.install(home);self.assertEqual(first,config.read_bytes())
 def test_bundled_hook_is_inside_start_event(self):
  text=(ROOT/'modules/hyprland-lua/hyprland.lua').read_text();body=text.split('hl.on("hyprland.start", function()',1)[1].split('\nend)',1)[0]
  self.assertIn('hl.dsp.focus({ workspace = 1 })',body)
if __name__=='__main__':unittest.main()
