"""Offline catalog coverage, placeholders, intentional fragments and context."""
from pathlib import Path
import ast,collections,json,os,re,unittest
ROOT=Path(__file__).resolve().parents[1];HERE=ROOT/'modules/quickintosh/localization'
def catalogs():
 data=json.loads((HERE/'catalogs.json').read_text())
 for code in ['en','pt_BR','es']:
  p=HERE/f'reviewed-{code}.json'
  if p.exists():data[code].update(json.loads(p.read_text()))
 for line in (HERE/'authored.tsv').read_text().splitlines():
  if not line or line.startswith('#'):continue
  key,pt,es=[v.replace('\\n','\n').replace('\\s',' ') for v in line.split('|')];data['pt_BR'][key]=pt;data['es'][key]=es;data['en'].setdefault(key,key.split('::',1)[-1])
 return data
class Catalogs(unittest.TestCase):
 def test_settings_choice_labels_in_brazilian_portuguese(self):
  pt=catalogs()["pt_BR"]
  for key,expected in {"Manually":"Manualmente","In 1 Hour":"Daqui a 1 hora","This Evening":"Hoje à noite","Activity Monitor":"Monitor de Atividade","focus::Sleep":"Sono"}.items():
   self.assertEqual(pt[key],expected)
 def test_languages_cover_same_presentation_keys(self):
  c=catalogs()
  for lang in ['pt_BR','es']:
   self.assertFalse(set(c['en'])-set(c[lang]),lang)
   self.assertTrue(all(isinstance(v,str) and (v.strip() or not k.strip()) for k,v in c[lang].items()))
 def test_qt_placeholders_remain_unchanged(self):
  c=catalogs()
  for lang in ['en','pt_BR','es']:
   for key,value in c[lang].items():
    self.assertEqual(collections.Counter(re.findall(r'%L?\d+|%n',key)),collections.Counter(re.findall(r'%L?\d+|%n',value)),(lang,key,value))
 def test_menu_and_short_labels_are_localized(self):
  c=catalogs()
  for key,pt,es in [('Help','Ajuda','Ayuda'),('Go','Ir','Ir'),('Window','Janela','Ventana'),('Clear','Limpar','Limpiar'),('Finder Help','Ajuda do Finder','Ayuda de Finder'),('Done','Concluído','Listo'),('General','Geral','General'),('Displays','Telas','Pantallas')]:
   self.assertEqual(c['pt_BR'][key],pt);self.assertEqual(c['es'][key],es)
 def test_plural_api_is_not_string_concatenation(self):
  s=(HERE/'I18n.qml').read_text();self.assertIn('function plural(one,many,n,context)',s);self.assertIn('Math.abs(n)===1',s)
 @unittest.skipUnless(os.environ.get('QUICKINTOSH_TEST_SOURCE'),'requires compiled shell source')
 def test_compiled_literal_calls_have_every_requested_locale(self):
  source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);tables={lang:json.loads((source/'assets/i18n'/f'{lang}.json').read_text()) for lang in ['en','pt_BR','es']}
  for path in source.rglob('*.qml'):
   for match in re.finditer(r"\bI18n\.tr\(\s*(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')",path.read_text()):
    try:key=ast.literal_eval(match[1])
    except (SyntaxError,ValueError):continue
    if not key:continue
    for lang,table in tables.items():self.assertIn(key,table,(lang,str(path.relative_to(source)),key))
 def test_no_runtime_translation_network(self):
  s=(HERE/'I18n.qml').read_text();self.assertNotIn('XMLHttpRequest',s);self.assertIn('blockLoading:true',s);self.assertIn("context+'::'+text",s)
if __name__=='__main__':unittest.main()
