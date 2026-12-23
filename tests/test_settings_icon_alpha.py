"""Shipping sidebar PNGs preserve symbols and contain a single padded silhouette."""
from pathlib import Path
import hashlib,json,unittest
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT=Path(__file__).parents[1];ASSETS=ROOT/'shell/src/assets/icons/settings-png'
# These 128 px captures have a shared full-bleed rounded alpha mask.
TAHOE_MASK = '24fe8cb00af2d0ebb52fd8823c512a5b43cae0f734e51b51a8133bfde8b0dec4'

class SidebarAlpha(unittest.TestCase):
 def test_all_reviewed_sidebar_tiles_have_safe_alpha_and_resolution(self):
  manifest=json.loads((ROOT/'artwork/settings-icons/sidebar-alpha-provenance.json').read_text());self.assertEqual(len(manifest['icons']),48)
  for name,entry in {**manifest['icons'], 'hotspot':manifest['lightHotspot'], 'energy':manifest['desktopEnergy'], 'desktop-dark':manifest['desktopDark']}.items():
   with self.subTest(icon=name),Image.open(ASSETS/(name+'.png')) as image:
    edge=entry.get('size',256)
    self.assertEqual(image.size,(edge,edge));self.assertEqual(image.mode,'RGBA');alpha=np.array(image)[:,:,3]
    if entry.get('source')=='Tahoe-Icones-v2':
     self.assertEqual(edge,128)
     self.assertEqual(hashlib.sha256(alpha.tobytes()).hexdigest(),TAHOE_MASK)
    else:
     self.assertFalse(alpha[:2].any());self.assertFalse(alpha[-2:].any());self.assertFalse(alpha[:,:2].any());self.assertFalse(alpha[:,-2:].any())
     for corner in (alpha[:19,:19],alpha[:19,-19:],alpha[-19:,:19],alpha[-19:,-19:]):
      self.assertLess(corner.max(),16,"Matte left in a rounded corner")
    self.assertGreater(np.count_nonzero((alpha>0)&(alpha<255)),200)
    labels,count=nd.label(alpha>16);sizes=np.bincount(labels.ravel())[1:];self.assertEqual(np.count_nonzero(sizes>32),1,'Disconnected atlas noise')
    self.assertEqual(hashlib.sha256((ASSETS/(name+'.png')).read_bytes()).hexdigest(),entry['sha256'])

class ControlTiles(unittest.TestCase):
 def test_control_center_tiles(self):
  controls=ASSETS/'controls'
  names='bt ad share music volume display dark focus stageManager workspaces stage calc gameMode timer alarm stopwatch'.split()
  tiles={controls/(name+'Widget.png') for name in names}
  self.assertEqual(set(controls.glob('*.png')),tiles)
  for path in tiles|{ASSETS/'wifi.png'}:
   with self.subTest(tile=path.name),Image.open(path) as image:
    self.assertEqual(image.size,(128,128) if path.name=='wifi.png' else (256,256))
    self.assertEqual(image.mode,'RGBA')
    pixels=np.asarray(image)
    alpha=pixels[:,:,3]
    if path.name=='wifi.png':
     self.assertEqual(hashlib.sha256(alpha.tobytes()).hexdigest(),TAHOE_MASK)
    else:
     self.assertFalse(alpha[[0,-1],:].any() or alpha[:,[0,-1]].any())
    self.assertGreater(np.mean(alpha>128),0.70)
    self.assertFalse(np.any((pixels[:,:,0]<40)&(pixels[:,:,1]>225)&(pixels[:,:,2]<40)&(alpha>128)))

if __name__=='__main__':unittest.main()
