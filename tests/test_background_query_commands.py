import importlib.util,json,os,re,subprocess,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('queries',Path(__file__).parents[1]/'modules/quickintosh/background-efficiency/integrate.py');queries=importlib.util.module_from_spec(spec);spec.loader.exec_module(queries)

class QueryCommands(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.player=self.root/'playerctl'
  self.player.write_text('#!/bin/sh\nprintf "%s" "$QUERY_OUTPUT"\nprintf "diagnostic" >&2\nexit "${QUERY_EXIT:-0}"\n');self.player.chmod(0o755)
 def tearDown(self):self.temp.cleanup()
 def run_query(self,command,text,exit=0,missing=False):
  env=dict(os.environ,PATH='/nonexistent' if missing else str(self.root),QUERY_OUTPUT=text,QUERY_EXIT=str(exit))
  return subprocess.run(['/bin/sh','-c',command],env=env,capture_output=True,text=True,timeout=5)
 def normalized(self,command,value):
  text=value.strip()
  if 'position ' in command or 'mpris:length' in command:
   match=re.match(r'^[+-]?(?:\d+\.?\d*|\.\d+)',text);return float(match.group()) if match else 0
  if ' status ' in ' '+command:return text=='Playing'
  if 'metadata title' in command:return text or 'Not Playing'
  return text
 def test_success_empty_unicode_and_failure_preserve_values(self):
  cases=['','  Track á 🎵\n','Playing\n','Paused\n','https://example.org/a:b\n','123.25\n','180000000\n','invalid']
  for old,new in queries.QUERIES.items():
   for text in cases:
    for exit in [0,1]:
     with self.subTest(command=old,text=text,exit=exit):
      a=self.run_query(old,text,exit);b=self.run_query(new,text,exit)
      self.assertEqual(self.normalized(old,a.stdout),self.normalized(old,b.stdout));self.assertEqual(b.stderr,'')
 def test_missing_player_preserves_fallback_without_diagnostic(self):
  for old,new in queries.QUERIES.items():
   a=self.run_query(old,'',missing=True);b=self.run_query(new,'',missing=True)
   self.assertEqual(self.normalized(old,a.stdout),self.normalized(old,b.stdout));self.assertEqual(b.stderr,'')
 def test_integrator_changes_only_the_six_command_literals(self):
  base=Path('/home/pg/.local/state/quickintosh/active-review/qi-quickintosh-source-review/ui/topbar/statusarea/controlcenter/ControlCenter.qml')
  if not base.exists():self.skipTest('Assembled ControlCenter source not present')
  target=self.root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';target.parent.mkdir(parents=True);target.write_text(base.read_text());original=target.read_text();queries.apply(self.root);updated=target.read_text()
  for old,new in queries.QUERIES.items():updated=updated.replace('command: ["sh", "-c", "'+new+'"]','command: ["sh", "-c", "'+old+'"]',1)
  self.assertEqual(original,updated)

if __name__=='__main__':unittest.main()
