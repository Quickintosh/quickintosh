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
  for name in ['LiquidGlass','SplitLiquidGlass']:
   baked=self.dump(name)
   self.assertIn('fwidth',baked)
   self.assertNotIn('return vec4(1.0, 0.0, 1.0, 1.0);',baked)
   if name=='LiquidGlass':self.assertNotIn('discard;',baked)
if __name__=='__main__':unittest.main()
