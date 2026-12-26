"""Reject stale QSB blobs even when their GLSL sources have been corrected."""
from pathlib import Path
import os,subprocess,unittest
SOURCE=os.getenv('QUICKINTOSH_TEST_SHELL_SOURCE');QSB=os.getenv('QUICKINTOSH_TEST_QSB')
@unittest.skipUnless(SOURCE and QSB,'Compiled shell and qsb required')
class BakedGlass(unittest.TestCase):
 def dump(self,name):
  p=Path(SOURCE)/'assets/shaders/liquidglass'/name
  return subprocess.check_output([QSB,'--dump',str(p)+'.frag.qsb'],text=True)
 def test_vertex_texture_coordinates(self):
  shaders=Path(SOURCE)/'assets/shaders'
  direct=['liquidglass/'+name for name in ('GlyphGlass','LiquidGlassBlur','SplitLiquidGlass','WindowAlpha')]
  direct.append('tahoeglass/TahoeGlass')
  for name in direct+['liquidglass/LiquidGlass', 'grxframe']:
   with self.subTest(shader=name):
    code=subprocess.check_output([QSB,'--dump',str(shaders/(name+'.vert.qsb'))],text=True)
    varying='qt_TexCoord0' if name=='grxframe' else 'v_TexCoord'
    self.assertIn('varying vec2 '+varying+';',code)
    if name=='liquidglass/LiquidGlass':
     self.assertIn('1.0 - qt_MultiTexCoord0.y',code)
    else:
     self.assertIn(varying+' = qt_MultiTexCoord0;',code)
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
  wrapper=(source/'components/glass/TahoeGlass.qml').read_text()
  shelf=(source/'island-shelf/ShelfPanelMaterial.qml').read_text()
  for name in ('refractionWidth','highlightStrength'):
   with self.subTest(property=name):
    self.assertIn(name+':',shelf)
    self.assertIn('property real '+name+':',wrapper)
    self.assertIn('root.'+name,wrapper)
 def test_panel_and_search_materials(self):
  source=Path(SOURCE)
  components=source/'components/glass'
  for folder,name,component,texture in [('tahoeglass','TahoeGlass','TahoeGlass','texUnit'),
                                        ('liquidglass','SplitLiquidGlass','SplitGlass','backTex')]:
   wrapper=(components/(component+'.qml')).read_text()
   self.assertIn(component+' '+component+'.qml',(components/'qmldir').read_text())
   for stage in ('frag','vert'):
    filename=f'{name}.{stage}.qsb'
    self.assertIn(filename,wrapper)
    baked=subprocess.check_output([QSB,'--dump',str(source/'assets/shaders'/folder/filename)],text=True)
    self.assertIn('GLSL 100 es',baked)
    self.assertIn('GLSL 150',baked)
    if stage=='frag':
     self.assertIn('fwidth',baked)
     for key in (texture,'screenOrigin','refractionWidth','rgbDriftStrength','highlightStrength','centerOpacity'):
      self.assertIn('"name": "'+key+'"',baked)
      self.assertIn(' '+key+':',wrapper)
     if component=='SplitGlass':
      for i in range(4):self.assertIn('"name": "bud'+str(i)+'"',baked)
  for filename in ['components/glass/BoxGlass.qml','tahoedock/TahoeDockSurface.qml']:
   self.assertIn('TahoeGlass',(source/filename).read_text())
  self.assertFalse((components/'PrismSurface.qml').exists())
  self.assertFalse((source/'THIRD_PARTY_LICENSES/history').exists())
if __name__=='__main__':unittest.main()
