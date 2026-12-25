"""The freeze report against a compositor that stops answering, and its verdicts on known numbers."""
from pathlib import Path
import importlib.util,os,socket,subprocess,sys,tempfile,threading,time,unittest

TOOL=Path(__file__).resolve().parents[1]/'shell/src/tools/freeze-report.py'
spec=importlib.util.spec_from_file_location('freeze_report',TOOL);tool=importlib.util.module_from_spec(spec);spec.loader.exec_module(tool)

class CauseTests(unittest.TestCase):
 calm=dict(span=1,swapin=0,swapout=0,reread=0,available=8<<30,cpu_some=0,cpu_full=0,memory_some=0,memory_full=0,io_some=0,io_full=0)
 def cause(self,video=None,**change):return tool.cause(self.calm|change,video)
 def test_each_cause_is_named_and_a_calm_computer_is_not_blamed(self):
  self.assertIn('back from swap',self.cause(swapin=300<<20,memory_some=.6)[0])
  self.assertIn('video memory',self.cause(.97)[0])
  self.assertIn('disk',self.cause(io_full=.5)[0]);self.assertIn('processor',self.cause(cpu_some=.8)[0])
  self.assertIn('none of',self.cause(.5)[0])
 def test_swap_is_not_reported_as_a_slow_disk(self):
  self.assertEqual(len(self.cause(swapin=300<<20,memory_some=.6,io_full=.5)),1)
 def test_shares_are_of_the_time_that_passed(self):
  row=dict(time=10,swapin=0,swapout=0,reread=0,available=5,total=9,swapused=0,memory_some=0,memory_full=0)
  change=tool.between([row,row|dict(time=12,swapin=4096,memory_some=1_000_000,available=3)],10.5,11)
  self.assertEqual((change['memory_some'],change['swapin'],change['available']),(.5,4096,3))

class ShellTests(unittest.TestCase):
 def watch(self,code,seconds=2.4):
  child=subprocess.Popen([sys.executable,'-Ic',code]);shell=tool.Shell()
  try:
   end=time.monotonic()+seconds
   while time.monotonic()<end:shell.sample([child.pid],time.monotonic());time.sleep(.1)
  finally:child.kill();child.wait()
  return shell.stalls()
 def test_a_main_thread_that_only_computes_is_stuck(self):
  stalls=self.watch("import time,select\nselect.select([],[],[],.6)\nend=time.monotonic()+1\nwhile time.monotonic()<end:pass\nselect.select([],[],[],9)")
  self.assertEqual(len(stalls),1);begin,end,busy=stalls[0]
  self.assertTrue(.7<end-begin<1.5,stalls);self.assertGreater(busy,0) # how much depends on what else runs
 def test_one_that_wants_a_crowded_processor_is_stuck_too(self):
  mine=os.sched_getaffinity(0);crowd=[]
  try:
   for _ in range(5):crowd.append(subprocess.Popen([sys.executable,'-Ic',f'import os\nos.sched_setaffinity(0,{{{min(mine)}}})\nwhile True:pass']))
   stalls=self.watch(f"import os\nos.sched_setaffinity(0,{{{min(mine)}}})\nwhile True:pass")
  finally:
   for other in crowd:other.kill();other.wait()
  self.assertTrue(stalls);begin,end,busy=stalls[0];self.assertGreater(end-begin,1);self.assertLess(busy,.5)
 def test_one_that_waits_for_events_or_works_in_turns_is_not(self):
  self.assertEqual(self.watch("import time,select\nwhile True:\n end=time.monotonic()+.05\n while time.monotonic()<end:pass\n select.select([],[],[],.05)"),[])

class RunTests(unittest.TestCase):
 def test_a_compositor_that_stops_is_seen_and_titles_are_not_told(self):
  with tempfile.TemporaryDirectory() as runtime:
   folder=Path(runtime,'hypr/test');folder.mkdir(parents=True);(folder/'hyprland.lock').write_text(f'{os.getpid()}\nwayland-1\n')
   questions,events=(socket.socket(socket.AF_UNIX) for _ in range(2))
   questions.bind(str(folder/'.socket.sock'));events.bind(str(folder/'.socket2.sock'))
   for server in (questions,events):server.listen()
   begun=time.monotonic();frozen=[]
   def answer():
    while True:
     try:link,_=questions.accept()
     except OSError:return
     with link:
      link.recv(99)
      if not frozen and time.monotonic()-begun>1:frozen.append(1);time.sleep(.6)
      link.sendall(b'ok')
   def tell():
    link,_=events.accept()
    with link:time.sleep(.6);link.sendall(b'activewindow>>heavy.app,A private title\nactivewindowv2>>1\nactivewindow>>,\n');time.sleep(2)
   threads=[threading.Thread(target=answer,daemon=True),threading.Thread(target=tell,daemon=True)]
   for thread in threads:thread.start()
   env={k:v for k,v in os.environ.items() if k!='HYPRLAND_INSTANCE_SIGNATURE'}|{'XDG_RUNTIME_DIR':runtime,'PATH':'/nonexistent'}
   run=subprocess.run([sys.executable,'-I',str(TOOL),'2.2'],env=env,capture_output=True,text=True,timeout=20)
   questions.close();events.close()
  self.assertEqual((run.returncode,run.stderr),(0,''))
  self.assertIn('Freezes of the whole desktop: 1',run.stdout);self.assertRegex(run.stdout,r'for 0\.[67]\d s')
  self.assertIn('Switches to another program: 1',run.stdout);self.assertIn('heavy.app',run.stdout);self.assertNotIn('private title',run.stdout)
 def test_without_a_desktop_it_says_so(self):
  with tempfile.TemporaryDirectory() as runtime:
   run=subprocess.run([sys.executable,'-I',str(TOOL),'1'],env={'XDG_RUNTIME_DIR':runtime},capture_output=True,text=True,timeout=20)
  self.assertNotEqual(run.returncode,0);self.assertIn('desktop session',run.stderr);self.assertNotIn('Traceback',run.stderr)

if __name__=='__main__':unittest.main()
