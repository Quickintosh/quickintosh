"""Parse real LRC/Enhanced LRC without fabricating per-word timestamps."""
from pathlib import Path
import json,shutil,subprocess,unittest
SCRIPT=Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf/LyricsTiming.js'

@unittest.skipUnless(shutil.which('node'),'Node exercises the shared Qt JavaScript library')
class LyricsTimingTests(unittest.TestCase):
 def evaluate(self,expression):
  source=SCRIPT.read_text().replace('.pragma library','',1)
  command="const vm=require('vm'),scope={};vm.createContext(scope);vm.runInContext("+json.dumps(source)+",scope);console.log(JSON.stringify(vm.runInContext("+json.dumps(expression)+",scope)));"
  return json.loads(subprocess.check_output(['node','-e',command],text=True))
 def parse(self,text):return self.evaluate('parseLrc('+json.dumps(text)+')')
 def test_plain_lrc_unicode_multistamps_and_sort(self):
  self.assertEqual(self.parse('[ar:Fixture]\r\n[00:02.50]Ol\u00e1\r\n[00:01][00:03]One'),[dict(t=1,text='One'),dict(t=2.5,text='Ol\u00e1'),dict(t=3,text='One')])
  self.assertNotIn('words',self.parse('[00:01]No word timing here')[0])
 def test_explicit_words_keep_spaces_and_punctuation(self):
  line=self.parse('[00:10.00]<00:10.25>Hello, <00:10.80>world!<00:12.00>')[0]
  self.assertEqual(line,dict(t=10,text='Hello, world!',words=[dict(t=10.25,text='Hello, '),dict(t=10.8,text='world!')]))
 def test_repeat_shifts_only_explicit_relative_word_times(self):
  rows=self.parse('[00:10][00:30]<00:10.2>Again <00:11>now')
  self.assertEqual([w['text'] for w in rows[1]['words']],['Again ','now'])
  self.assertAlmostEqual(rows[1]['words'][0]['t'],30.2,places=7)
  self.assertEqual(rows[1]['words'][1]['t'],31)
 def test_nonmonotonic_word_data_falls_back_to_line(self):
  self.assertEqual(self.parse('[00:10]<00:11>One <00:10>two'),[dict(t=10,text='One two')])
 def test_markup_highlights_only_known_time_and_escapes_text(self):
  line=self.parse('[00:01]<00:01>A & <b> <00:02>\"B\"')[0]
  first=self.evaluate('markup('+json.dumps(line)+',1.5)')
  self.assertIn('color:#ffffff',first);self.assertIn('color:#88888e',first);self.assertIn('A &amp; &lt;b&gt;',first);self.assertIn('&quot;B&quot;',first)
  self.assertNotIn('color:#88888e',self.evaluate('markup('+json.dumps(line)+',2.1)'))
 def test_untimed_lines_and_metadata_do_not_create_words(self):
  self.assertEqual(self.parse('[ar:Fixture]\nUntimed line\n'),[])
  self.assertEqual(self.evaluate('markup({text:"<literal>"},123)'),'&lt;literal&gt;')

if __name__=='__main__':unittest.main()
