"""Resolve city/country ordering without requesting automatic user location."""
import json,shutil,subprocess,unittest
from pathlib import Path

SCRIPT=Path(__file__).resolve().parents[1]/'modules/quickintosh/appearance-polish/WeatherPlace.js'

@unittest.skipUnless(shutil.which('node'),'Node is used only to exercise the standalone JS resolver')
class WeatherPlaceTests(unittest.TestCase):
 def evaluate(self,expression):
  source=SCRIPT.read_text().replace('.pragma library','',1)
  command="const vm=require('vm');let scope={};vm.createContext(scope);vm.runInContext("+json.dumps(source)+",scope);console.log(JSON.stringify(vm.runInContext("+json.dumps(expression)+",scope)));"
  return json.loads(subprocess.check_output(['node','-e',command],text=True))
 def test_contagem_in_both_orders_and_country_spellings(self):
  for text in ['Brazil, MG, Contagem','Contagem, MG, Brasil','BR, MG, Contagem','Contagem, MG, BR','Contagem, Minas Gerais, Brasil','Contagem, MG']:
   with self.subTest(text=text):
    query=self.evaluate('parse('+json.dumps(text)+')')
    self.assertEqual(query,dict(name='Contagem',country='BR',region='Minas Gerais'))
 def test_coordinates_are_validated(self):
  self.assertEqual(self.evaluate('parse("-19.93,-44.05")')['coordinates'],'-19.93,-44.05')
  for text in ['91,0','0,-181','',',']:
   self.assertTrue(self.evaluate('parse('+json.dumps(text)+')').get('error'))
 def test_country_and_region_do_not_fall_back_to_another_city(self):
  rows=[dict(name='Contagem',country_code='US',admin1='Minas Gerais',population=1000000),dict(name='Contagem',country_code='BR',admin1='Federal District',population=900000),dict(name='Contagem',country_code='BR',admin1='Minas Gerais',population=100),dict(name='Contagem',country_code='BR',admin1='Minas Gerais',population=627000)]
  found=self.evaluate('pick('+json.dumps(rows)+',parse("Brazil, MG, Contagem"))')
  self.assertEqual(found['population'],627000)
  self.assertIsNone(self.evaluate('pick('+json.dumps(rows[:2])+',parse("Brazil, MG, Contagem"))'))
 def test_accents_and_generic_country_suffix(self):
  self.assertEqual(self.evaluate('normalized("São José")'),'sao jose')
  self.assertEqual(self.evaluate('parse("Porto, PT")'),dict(name='Porto',country='PT',region=''))

if __name__=='__main__':unittest.main()
