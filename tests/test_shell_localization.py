"""Offline catalog coverage, placeholders, intentional fragments and context."""
from pathlib import Path
import ast,collections,json,os,re,unittest
ROOT=Path(__file__).resolve().parents[1]/'shell/src';I18N=(ROOT/'services/I18n.qml').read_text()
# Old French keys that no component asks for any more.
UNUSED={'OSD et alertes','Assistant IA','Alimentation'}
def catalogs():return {code:json.loads((ROOT/f'assets/i18n/{code}.json').read_text()) for code in ['en','pt_BR','es']}
class Catalogs(unittest.TestCase):
 def test_settings_choice_labels_in_brazilian_portuguese(self):
  pt=catalogs()["pt_BR"]
  for key,expected in {"Manually":"Manualmente","In 1 Hour":"Daqui a 1 hora","This Evening":"Hoje à noite","Activity Monitor":"Monitor de Atividade","focus::Sleep":"Sono"}.items():
   self.assertEqual(pt[key],expected)
 def test_languages_cover_same_presentation_keys(self):
  c=catalogs()
  for lang in ['pt_BR','es']:
   self.assertFalse(set(c['en'])-set(c[lang])-UNUSED,lang)
   self.assertTrue(all(isinstance(v,str) and (v.strip() or not k.strip()) for k,v in c[lang].items()))
 def test_qt_placeholders_remain_unchanged(self):
  c=catalogs()
  for lang in ['en','pt_BR','es']:
   for key,value in c[lang].items():
    self.assertEqual(collections.Counter(re.findall(r'%L?\d+|%n',key)),collections.Counter(re.findall(r'%L?\d+|%n',value)),(lang,key,value))
 def test_menu_and_short_labels_are_localized(self):
  c=catalogs()
  for key,pt,es in [('Help','Ajuda','Ayuda'),('Go','Ir','Ir'),('Window','Janela','Ventana'),('Clear','Limpar','Borrar'),('Finder Help','Ajuda do Finder','Ayuda de Finder'),('Done','Concluído','Listo'),('General','Geral','General'),('Displays','Telas','Pantallas')]:
   self.assertEqual(c['pt_BR'][key],pt);self.assertEqual(c['es'][key],es)
 def test_plural_api_is_not_string_concatenation(self):
  self.assertIn('function plural(one,many,n,context)',I18N);self.assertIn('Math.abs(n)===1',I18N)
 @unittest.skipUnless(os.environ.get('QUICKINTOSH_TEST_SOURCE'),'requires compiled shell source')
 def test_compiled_literal_calls_have_every_requested_locale(self):
  source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);tables={lang:json.loads((source/'assets/i18n'/f'{lang}.json').read_text()) for lang in ['en','pt_BR','es']}
  for path in [*source.rglob('*.qml'),*source.rglob('*.js')]:
   for match in re.finditer(r"\bI18n\.tr\(\s*(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')",path.read_text()):
    try:key=ast.literal_eval(match[1])
    except (SyntaxError,ValueError):continue
    if not key:continue
    for lang,table in tables.items():self.assertIn(key,table,(lang,str(path.relative_to(source)),key))
 def test_no_runtime_translation_network(self):
  self.assertNotIn('XMLHttpRequest',I18N);self.assertIn('blockLoading:true',I18N);self.assertIn("context+'::'+text",I18N)
if __name__=='__main__':unittest.main()
