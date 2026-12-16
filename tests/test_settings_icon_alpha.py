"""Shipping sidebar PNGs preserve symbols and contain a single padded silhouette."""
from pathlib import Path
import hashlib,json,unittest
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT=Path(__file__).parents[1]/'modules/quickintosh/settings-icons'
class SidebarAlpha(unittest.TestCase):
 def test_all_reviewed_sidebar_tiles_have_safe_alpha_and_resolution(self):
  manifest=json.loads((ROOT/'sidebar-alpha-provenance.json').read_text());self.assertEqual(len(manifest['icons']),48)
  for name,entry in {**manifest['icons'], 'energy':manifest['desktopEnergy']}.items():
   with self.subTest(icon=name),Image.open(ROOT/'assets'/(name+'.png')) as image:
    self.assertEqual(image.size,(256,256));self.assertEqual(image.mode,'RGBA');alpha=np.array(image)[:,:,3]
    self.assertFalse(alpha[:2].any());self.assertFalse(alpha[-2:].any());self.assertFalse(alpha[:,:2].any());self.assertFalse(alpha[:,-2:].any())
    for corner in (alpha[:19,:19],alpha[:19,-19:],alpha[-19:,:19],alpha[-19:,-19:]):
     self.assertLess(corner.max(),16,"Matte left in a rounded corner")
    self.assertGreater(np.count_nonzero((alpha>0)&(alpha<255)),200)
    labels,count=nd.label(alpha>16);sizes=np.bincount(labels.ravel())[1:];self.assertEqual(np.count_nonzero(sizes>32),1,'Disconnected atlas noise')
    self.assertEqual(hashlib.sha256((ROOT/'assets'/(name+'.png')).read_bytes()).hexdigest(),entry['sha256'])
if __name__=='__main__':unittest.main()
