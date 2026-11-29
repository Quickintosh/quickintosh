from pathlib import Path
import runpy,unittest
from PIL import Image
compare=runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/visual/compare_pixels.py'))['compare']
class PixelComparison(unittest.TestCase):
 def test_identical_is_exact(self):
  a=Image.new('RGBA',(4,4),(50,60,70,255));report,_=compare(a,a)
  self.assertTrue(report['pixelIdentical']);self.assertEqual(report['exactPixels'],16)
 def test_small_difference_is_not_called_identical(self):
  a=Image.new('RGBA',(4,4),(50,60,70,255));b=a.copy();b.putpixel((2,1),(52,60,70,255));r,_=compare(a,b)
  self.assertFalse(r['pixelIdentical']);self.assertEqual(r['exactPixels'],15);self.assertEqual(r['within2Percent'],100)
 def test_mismatch_is_not_resized(self):
  with self.assertRaises(ValueError):compare(Image.new('RGB',(4,4)),Image.new('RGB',(5,4)))
 def test_mask_is_explicit_and_empty_rejected(self):
  a=Image.new('RGB',(4,4));b=Image.new('RGB',(4,4),'white')
  with self.assertRaises(ValueError):compare(a,b,Image.new('L',(4,4)))
if __name__=='__main__':unittest.main()
