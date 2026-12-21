"""Reject stale QSB blobs even when their GLSL sources have been corrected."""
from pathlib import Path
import os,subprocess,unittest
SOURCE=os.getenv('QUICKINTOSH_TEST_SHELL_SOURCE');QSB=os.getenv('QUICKINTOSH_TEST_QSB')
@unittest.skipUnless(SOURCE and QSB,'Compiled shell and qsb required')
class BakedGlass(unittest.TestCase):
 def dump(self,name):
  p=Path(SOURCE)/'assets/shaders/liquidglass'/name
  return subprocess.check_output([QSB,'--dump',str(p)+'.frag.qsb'],text=True)
 def test_baked_glyphs_match_their_qml_interfaces(self):
  for name in ['GlyphGlass','WidgetGlyphGlass']:
   with self.subTest(shader=name):
    baked=self.dump(name)
    for uniform in ['maskSize','sceneAxisX','sceneAxisY']:self.assertIn(uniform,baked)
  for name in ['PersonalClock','CreativeText']:
   qml=(Path(SOURCE)/'ui/widgets/types'/f'{name}.qml').read_text()
   for uniform in ['maskSize','sceneAxisX','sceneAxisY']:self.assertIn('property vector2d '+uniform+':',qml)
 def test_password_contrast_is_in_the_installed_shader_and_lock_field(self):
  source=Path(SOURCE)
  baked=subprocess.check_output([QSB,'--dump',str(source/'ui/lockscreen/mac/liquidglass.frag.qsb')],text=True)
  self.assertIn('textContrast',baked)
  self.assertIn('protectTextContrast: true',(source/'ui/lockscreen/LockSurface.qml').read_text())
 def test_baked_materials_have_antialiasing_and_no_debug_magenta(self):
  baked=self.dump('LiquidGlass')
  self.assertIn('fwidth',baked)
  self.assertNotIn('return vec4(1.0, 0.0, 1.0, 1.0);',baked)
  self.assertNotIn('discard;',baked)
 def test_shelf_material_overrides(self):
  source=Path(SOURCE)
  wrapper=(source/'components/glass/PrismSurface.qml').read_text()
  shelf=(source/'island-shelf/ShelfPanelMaterial.qml').read_text()
  for name in ('refractionWidth','highlightStrength'):
   with self.subTest(property=name):
    self.assertIn(name+':',shelf)
    self.assertIn('property real '+name+':',wrapper)
    self.assertIn('surface.'+name,wrapper)
 def test_panel_and_search_materials(self):
  source=Path(SOURCE)
  shaders=source/'assets/shaders/prism'
  wrapper=(source/'components/glass/PrismSurface.qml').read_text()
  self.assertIn('PrismSurface PrismSurface.qml',(source/'components/glass/qmldir').read_text())
  for name in ['Prism', 'SearchPrism']:
   with self.subTest(name=name):
    path=shaders/(name+'.frag.qsb')
    baked=subprocess.check_output([QSB,'--dump',str(path)],text=True)
    self.assertIn('GLSL 100 es',baked)
    self.assertIn('GLSL 150',baked)
    self.assertIn('fwidth',baked)
    self.assertIn('qt_TexCoord0',baked)
    for key in ('scene','bounds','plate','optics','finish','shade','viewport'):
     self.assertIn('"name": "'+key+'"',baked)
     self.assertIn(' '+key+':',wrapper)
    for i in range(4):
     self.assertEqual('"name": "shortcut'+str(i)+'"' in baked, name=='SearchPrism')
  for filename in ['components/glass/BoxGlass.qml','components/glass/SplitGlass.qml','tahoedock/TahoeDockSurface.qml']:
   self.assertIn('PrismSurface',(source/filename).read_text())
  self.assertFalse((source/'THIRD_PARTY_LICENSES/history').exists())
if __name__=='__main__':unittest.main()
