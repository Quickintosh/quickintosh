"""PNG catalog bounds, coverage and supplied laptop silhouette."""
from pathlib import Path
import ast,re,json,unittest
from PIL import Image
ROOT=Path(__file__).parents[1]/'modules/quickintosh/island-shelf'
class IconBounds(unittest.TestCase):
 def test_every_mapping_has_bounded_bitmap(self):
  text=(ROOT/'ShelfIcon.qml').read_text();mapping=ast.literal_eval(re.search(r'generated:\((\{.*?\})\)',text)[1])
  self.assertNotIn('CFVI',text);self.assertNotIn('Rectangle',text)
  for asset in set(mapping.values()):
   with self.subTest(asset=asset),Image.open(ROOT/'icons/review'/(asset+'.png')) as im:
    self.assertEqual(im.size,(512,512));self.assertEqual(im.mode,'RGBA');box=im.getchannel('A').getbbox();self.assertIsNotNone(box)
    self.assertGreaterEqual(min(box[:2]),65);self.assertLessEqual(max(box[2:]),447)
    self.assertLessEqual(abs((box[0]+box[2])/2-256),1);self.assertLessEqual(abs((box[1]+box[3])/2-256),1)
 def test_user_laptop_preserves_translucent_screen_and_solid_frame(self):
  with Image.open(ROOT/'icons/review/laptop-reference.png') as im:
   self.assertGreater(im.getpixel((256,230))[3],60);self.assertLess(im.getpixel((256,230))[3],160)
   box=im.getchannel('A').getbbox();self.assertGreater(im.getpixel((256,box[1]+5))[3],240);self.assertGreater(im.getpixel((256,box[3]-5))[3],240)
   self.assertEqual(im.getpixel((0,0))[3],0)
 def test_all_activity_icons_are_registered_pngs(self):
  mapping=json.loads((ROOT/'icons/review/aliases.json').read_text())
  for name in json.loads((ROOT/'icon_policy.json').read_text())['icons']:
   self.assertIn(name,mapping)
if __name__=='__main__':unittest.main()
