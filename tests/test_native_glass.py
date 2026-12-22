from pathlib import Path
import importlib.util,json,unittest,tempfile,types
spec=importlib.util.spec_from_file_location('glass',Path(__file__).resolve().parents[1]/'modules/quickintosh/compositor/native_glass.py')
glass=importlib.util.module_from_spec(spec);spec.loader.exec_module(glass)
class Api:
 @staticmethod
 def lua(v):
  if isinstance(v,dict):return '{'+','.join('['+json.dumps(k)+']='+Api.lua(x) for k,x in v.items())+'}'
  if isinstance(v,bool):return 'true' if v else 'false'
  return json.dumps(v)
class GlassTests(unittest.TestCase):
 def test_menubar_material_does_not_disable_optics_or_leak_switch_to_plugin(self):
  for liquid in (True,False):
   command=glass.commands(Api,{'native-glass:menubar:liquid':liquid,'native-glass:menubar:enabled':True})
   profile=command.split('preset("quickintosh-ui-menubar",')[1].split(');')[0]
   self.assertNotIn('"liquid"',profile)
   self.assertIn('"refraction_strength"]='+('0.65' if liquid else '0'),profile)
  with self.assertRaises(ValueError):glass.validate({'native-glass:menubar:liquid':1})
 def test_only_the_desktop_configuration_enables_the_window_cache(self):
  # The shell can run beside the plugin of the previous version until the next login.
  root=Path(__file__).resolve().parents[1]
  self.assertIn('background_cache=true',(root/'modules/hyprland-lua/hyprland.lua').read_text())
  for name in ('load-plugin.py','native_glass.py'):
   self.assertNotRegex((root/'modules/quickintosh/compositor'/name).read_text(),'background_cache *=')
  self.assertNotIn("background_cache':",(root/'modules/quickintosh/compositor/NativeGlassPage.qml').read_text())
 def test_background_source_is_typed_and_persistent(self):
  for xray in [False,True]:
   values={'native-glass:windows:xray':xray}
   self.assertEqual(glass.validate(values)['windows']['xray'],xray)
   self.assertIn('"xray"]='+('true' if xray else 'false'),glass.commands(Api,values))
  with self.assertRaises(ValueError):glass.validate({'native-glass:windows:xray':1})
 def test_all_menu_layers_follow_native_glass_profiles(self):
  namespaces=next(t["namespaces"] for t in glass.TARGETS if t["id"]=="menus")
  self.assertTrue({"quickshell:traymenu","quickintosh-sharing-panel","quickshell:globalmenu",
                   "quickintosh:dock-stack","quickshell:dockmenu"}.issubset(namespaces))
  for values in [{},{"native-glass:menus:blur_strength":.7},{"native-glass:menus:enabled":False}]:
   commands=glass.commands(Api,values,["menus"]).split(";")
   for ns in namespaces:
    with self.subTest(namespace=ns,profile=values):
     command,=[c for c in commands if 'hl.plugin.hyprglass.layer('+json.dumps(ns)+',' in c]
     self.assertEqual('"exclude"]=true' in command,values.get("native-glass:menus:enabled") is False)
     self.assertIn("quickintosh-ui-menus" if values else "quickintosh-menu",command)
     if ns in ("quickintosh:dock-stack","quickintosh:dock-confirm"):
      self.assertIn('"mask_mode"]="region"',command)
     else:
      self.assertIn('"mask_mode"]="alpha"',command)
      self.assertIn('"mask_feather"]=0.004',command)
      self.assertIn('"mask_threshold"]=0.004',command)
 def test_native_panel_defaults_and_customization(self):
  for options in ({},{'native-glass:spotlight:blur_strength':2},{'native-glass:cc:enabled':False}):
   commands=glass.commands(Api,options).split(';')
   for namespace in ('quickshell:spotlight','quickshell:cc','quickshell:ai','quickshell:notifcenter','quickintosh:notification-banners','quickshell:osd'):
    layer,=[line for line in commands if 'layer("'+namespace+'"' in line]
    self.assertIn('"mask_mode"]="contour"',layer)
    self.assertIn('"live_resample"]=true',layer)
    self.assertEqual('"exclude"]=true' in layer, namespace=='quickshell:cc' and 'native-glass:cc:enabled' in options)
 def test_strict_profiles(self):
  for values in [{'native-glass:anything:enabled':True},{'native-glass:windows:blur_strength':float('nan')},{'native-glass:windows:tint_color':-1},{'native-glass:windows:enabled':1}]:
   with self.assertRaises(ValueError):glass.validate(values)
 def test_customization_keeps_other_native_surfaces(self):
  cmd=glass.commands(Api,{'native-glass:menus:blur_strength':.7})
  for ns in ['quickshell:dock','quickintosh-island-dashboard','quickintosh-quickshot-controls','quickintosh-sharing-panel','quickshell:traymenu','quickshell:applemenu']:self.assertIn(json.dumps(ns),cmd)
  self.assertNotIn('quickshell:desktop',cmd)
 def test_dock_preserves_plate_region_when_customizing_or_restoring(self):
  for values,previous in [({'native-glass:menus:blur_strength':.7},()),({'native-glass:dock:blur_strength':.8},()),({},['dock'])]:
   command=glass.commands(Api,values,previous)
   dock=next(part for part in command.split(';') if 'hl.plugin.hyprglass.layer("quickshell:dock"' in part)
   self.assertIn('"mask_mode"]="region"',dock)
   self.assertNotIn('"mask_mode"]="contour"',dock)
 def test_island_fade_keeps_transparent_native_material(self):
  cmd=glass.commands(Api,{'native-glass:menus:blur_strength':.7})
  self.assertIn('"quickintosh-island"',cmd)
  self.assertIn('"mask_threshold"]=0.004',cmd)
  island=next(c for c in cmd.split(';') if 'hl.plugin.hyprglass.layer("quickintosh-island-dashboard"' in c)
  self.assertIn('"mask_feather"]=0.12',island)
  self.assertIn('"mask_mode"]="alpha"',island)
  self.assertIn('"tint_color"]=0',cmd)
  self.assertEqual(next(t for t in glass.TARGETS if t['id']=='island')['base'],'quickintosh-island')
 def test_removing_windows_profile_restores_live_default(self):
  cmd=glass.commands(Api,{},['windows','menus'])
  self.assertIn('live_resample=true',cmd)
  self.assertNotIn('background_cache',cmd)
  self.assertIn('"quickshell:dock"',cmd)
  self.assertNotIn('quickintosh-ui-menus',cmd)
 def test_color_preserves_full_rgba(self):
  self.assertEqual(glass.validate({'native-glass:dock:tint_color':0xffffff80})['dock']['tint_color'],0xffffff80)
 def test_menubar_is_blur_only_and_island_live(self):
  cmd=glass.commands(Api,{'native-glass:menubar:enabled':True,'native-glass:menubar:refraction_strength':2})
  self.assertIn('"refraction_strength"]=0',cmd)
  self.assertIn('"lens_distortion"]=0',cmd)
  self.assertIn('"live_resample"]=true',cmd)
 def test_profiles_are_committed_by_real_reload_only_when_changed(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   api=types.SimpleNamespace(STATE=Path(tmp),os=types.SimpleNamespace(environ={'HYPRLAND_INSTANCE_SIGNATURE':'qa'}),lua=Api.lua,write_json=lambda path,value:path.write_text(json.dumps(value)))
   def run(args):calls.append(args);return 'ok' if args[1]=='reload' else ''
   api.run=run
   values={'native-glass:menubar:blur_strength':2}
   glass.apply(api,values)
   include=Path(tmp)/'native-glass-config.lua'
   self.assertIn('quickintosh-ui-menubar',include.read_text())
   self.assertEqual(calls.count(['hyprctl','reload']),1)
   self.assertFalse(any('eval' in call for call in calls))
   glass.apply(api,dict(values));self.assertEqual(calls.count(['hyprctl','reload']),1)
   glass.apply(api,{'native-glass:menubar:blur_strength':3});self.assertEqual(calls.count(['hyprctl','reload']),2)
   glass.apply(api,{},restore=True);self.assertTrue(include.exists());self.assertNotIn('quickintosh-ui-menubar',include.read_text());self.assertIn('\"mask_mode\"]=\"alpha\"',include.read_text());self.assertFalse((Path(tmp)/'native-glass-runtime.json').exists());self.assertEqual(calls.count(['hyprctl','reload']),3)
 def test_empty_preferences_commit_baseline_once_and_keep_it_on_restore(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   api=types.SimpleNamespace(STATE=Path(tmp)/'fresh',os=types.SimpleNamespace(environ={'HYPRLAND_INSTANCE_SIGNATURE':'qa'}),lua=Api.lua,write_json=lambda path,value:path.write_text(json.dumps(value)))
   def run(args):calls.append(args);return 'ok' if args[1]=='reload' else ''
   api.run=run
   glass.apply(api,{})
   include=Path(tmp)/'fresh/native-glass-config.lua';content=include.read_text()
   island=next(line for line in content.split(';') if 'layer("quickintosh-island-dashboard"' in line)
   self.assertIn('"mask_mode"]="alpha"',island);self.assertIn('"mask_threshold"]=0.004',island);self.assertIn('"mask_feather"]=0.12',island)
   glass.apply(api,{});glass.apply(api,{},restore=True)
   self.assertEqual(calls.count(['hyprctl','reload']),1);self.assertEqual(include.read_text(),content)
 def test_finder_material_preserves_global_window_overrides(self):
  baseline=glass.commands(Api,{})
  finder=next(c for c in baseline.split(';') if 'preset("quickintosh-finder"' in c)
  self.assertIn('"refraction_strength"]=2.0',finder)
  self.assertIn('"blur_strength"]=1.8',finder)
  self.assertIn('quickintosh-finder-material',baseline)
  custom=glass.commands(Api,{'native-glass:windows:blur_strength':2,'native-glass:windows:enabled':False})
  finder=next(c for c in custom.split(';') if 'preset("quickintosh-finder"' in c)
  self.assertIn('"inherits"]="quickintosh-ui-windows"',finder)
  self.assertNotIn('blur_strength',finder)
  self.assertIn('+hyprglass_disabled',custom)
  self.assertNotIn('+hyprglass_enabled',custom)
 def test_failed_reload_restores_previous_profile_file(self):
  with tempfile.TemporaryDirectory() as tmp:
   include=Path(tmp)/'native-glass-config.lua';include.write_text('-- previous valid include')
   calls=[]
   def run(args):
    calls.append(args)
    if args==['hyprctl','reload'] and calls.count(args)==1:raise RuntimeError('reload failed')
    return ''
   api=types.SimpleNamespace(STATE=Path(tmp),os=types.SimpleNamespace(environ={}),lua=Api.lua,run=run,write_json=lambda *_:None)
   with self.assertRaises(RuntimeError):glass.apply(api,{'native-glass:menubar:enabled':True})
   self.assertEqual(include.read_text(),'-- previous valid include')
   self.assertEqual(calls.count(['hyprctl','reload']),2)
if __name__=='__main__':unittest.main()
