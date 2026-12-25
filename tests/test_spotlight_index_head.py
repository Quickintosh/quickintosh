"""The shell keeps the newest index entries; the complete list stays on disk."""
from pathlib import Path
import os,re,tempfile,time,unittest
from unittest.mock import patch
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')

FOLDER=Path(SOURCE)/'ui/topbar/statusarea/spotlight'
CONFIG="""pragma Singleton
import QtQuick
import Quickshell
Singleton{readonly property var options:({spotlight:{sources:{files:true},indexing:{excludePaths:["node_modules"],incrementalMinutes:MINUTES,fullReindexHours:HOURS}}})}
"""

@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class IndexHead(unittest.TestCase):
 def shell(self,directory,body,recent='[]',minutes='5',hours='24'):
  root=Path(directory)
  for name in ('Library.js','FileIndex.qml','SpotlightSearch.qml'):(root/name).write_bytes((FOLDER/name).read_bytes())
  busy='HardwareTier','GameMode','SettingsPreferences' # What makes a scan wait.
  (root/'services').mkdir();(root/'services/ShellConfig.qml').write_text(CONFIG.replace('MINUTES',minutes).replace('HOURS',hours))
  for name in busy:(root/'services'/(name+'.qml')).write_text('pragma Singleton\nimport Quickshell\nSingleton{property bool scarce:false;property bool enabled:false;property bool locked:false}\n')
  with patch.dict('os.environ',HOME=directory+'/home'):
   return qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import "Library.js" as Library
ShellRoot{
 id:root
 property var recent:'''+recent+'''
 property int changes:0
 property alias fileIndex:index.newest
 FileIndex{id:index;onNewestChanged:++root.changes}
 function listed(){return Library.filePaths(recent,fileIndex,"",[],["node_modules"])}
'''+body+'''
 Timer{interval:8000;running:true;onTriggered:{console.log("TIMEOUT");Qt.quit()}}
}''')

 def index(self,directory,count):
  path=Path(directory)/'home/.cache/quickintosh/spotlight_file_index.txt';path.parent.mkdir(parents=True)
  path.write_text(''.join(f'/data/file-{i}.txt\n' for i in range(count)));return path

 def value(self,output,name):return re.search(name+r' (\S+)',output)[1]

 def test_loaded_index_shows_the_same_files_without_holding_them_all(self):
  for recent,expected in (
   ('[]',[f'/data/file-{i}.txt' for i in range(150)]),
   ('Array.from({length:140},(_,i)=>"/data/file-"+i+".txt").reverse()',[f'/data/file-{i}.txt' for i in reversed(range(140))]+[f'/data/file-{i}.txt' for i in range(140,150)]),
   ('["/elsewhere/a b.txt"]',['/elsewhere/a b.txt']+[f'/data/file-{i}.txt' for i in range(149)]),
  ):
   with self.subTest(recent=recent),tempfile.TemporaryDirectory() as directory:
    path=self.index(directory,20000)
    output=self.shell(directory,''' Timer{interval:20;running:true;repeat:true;onTriggered:if(root.fileIndex.length){console.log("LIST",root.listed().join("|"));console.log("HELD",root.fileIndex.length);Qt.quit()}}''',recent)
    listed=re.search(r'LIST (.*)',output)[1].strip().split('|')
    self.assertEqual(listed,expected)
    self.assertLessEqual(int(self.value(output,'HELD')),300)
    self.assertEqual(len(path.read_text().splitlines()),20000)

 def test_first_scan_and_new_files_keep_the_complete_list_on_disk(self):
  with tempfile.TemporaryDirectory() as directory:
   home=Path(directory)/'home';(home/'docs').mkdir(parents=True);old=time.time()-3600
   for i in range(400):
    file=home/'docs'/f'{i}.txt';file.touch();os.utime(file,(old-i,old-i))
   output=self.shell(directory,''' property int step:0
 Process{id:create;command:["touch",Quickshell.env("HOME")+"/docs/new file.txt",Quickshell.env("HOME")+"/docs/399.txt"]}
 Timer{interval:20;running:true;repeat:true;onTriggered:{
  if(step===0 && root.fileIndex.length){step=1;console.log("FIRST",root.fileIndex[0]);root.changes=0;create.running=true}
  else if(step===1 && root.changes){console.log("HELD",root.fileIndex.length);console.log("TOP",root.fileIndex.slice(0,3).map(p=>p.split("/").pop().replace(" ","_")).sort().join("|"));console.log("TWICE",root.fileIndex.filter(p=>p.endsWith("/399.txt")).length);Qt.quit()}
 }}''',minutes='.02')
   self.assertNotIn('TIMEOUT',output)
   self.assertIn('FIRST '+str(home/'docs/0.txt'),output)
   self.assertIn('new_file.txt',self.value(output,'TOP'));self.assertIn('399.txt',self.value(output,'TOP'))
   self.assertEqual(self.value(output,'TWICE'),'1')
   self.assertLessEqual(int(self.value(output,'HELD')),300)
   lines=(home/'.cache/quickintosh/spotlight_file_index.txt').read_text().splitlines()
   docs=[line for line in lines if '/docs/' in line]
   self.assertEqual(len(docs),401);self.assertEqual(len(set(docs)),401)

 def test_timers_scan_recent_files_often_and_everything_rarely(self):
  with tempfile.TemporaryDirectory() as directory:
   path=self.index(directory,3);home=Path(directory)/'home';(home/'Documents').mkdir();(home/'node_modules').mkdir()
   for name in ('Documents/old.txt','node_modules/hidden.txt','.secret'):(home/name).touch();os.utime(home/name,(1e9,1e9))
   (home/'Documents/new.txt').touch()
   output=self.shell(directory,''' property double started:Date.now()
 onChangesChanged:console.log("SEEN",Date.now()-started>1500 ? "late":"early",fileIndex.map(p=>p.split("/").pop()).join("|"))
 Timer{interval:2600;running:true;onTriggered:Qt.quit()}''',minutes='.01',hours='.0005')
   self.assertNotIn('TIMEOUT',output);seen=re.findall(r'SEEN (\w+) (\S+)',output)
   self.assertEqual(seen[0],('early','file-0.txt|file-1.txt|file-2.txt'))
   self.assertIn(('early','new.txt|file-0.txt|file-1.txt|file-2.txt'),seen)
   self.assertEqual(sorted(seen[-1][1].split('|')),['new.txt','old.txt']);self.assertEqual(seen[-1][0],'late')
   self.assertEqual(sorted(path.read_text().splitlines()),[str(home/'Documents'/name) for name in ('new.txt','old.txt')])
 def test_a_scan_waits_while_the_memory_is_short_and_then_looks_back(self):
  with tempfile.TemporaryDirectory() as directory:
   self.index(directory,3);home=Path(directory)/'home'
   output=self.shell(directory,''' property int step:0
 Process{id:create;command:["sh","-c","touch ~/late.txt"]}
 Component.onCompleted:HardwareTier.scarce=true
 Timer{interval:1500;running:true;repeat:true;onTriggered:{
  if(step===0){create.running=true;step=1}
  else if(step===1){console.log("WAITED",root.fileIndex.length,index.due);HardwareTier.scarce=false;step=2}
  else{console.log("CAUGHT",root.fileIndex[0]);Qt.quit()}
 }}''',minutes='.01')
   self.assertNotIn('TIMEOUT',output)
   self.assertIn('WAITED 3 true',output)
   self.assertIn('CAUGHT '+str(home/'late.txt'),output)

 def test_a_scan_finds_what_changed_since_the_last_session(self):
  with tempfile.TemporaryDirectory() as directory:
   path=self.index(directory,3);home=Path(directory)/'home';now=time.time();os.utime(path,(now-86400,)*2)
   for name,age in (('yesterday.txt',80000),('known.txt',90000)):(home/name).touch();os.utime(home/name,(now-age,)*2)
   output=self.shell(directory,''' onChangesChanged:if(fileIndex.length>3){console.log("FOUND",fileIndex.map(p=>p.split("/").pop()).join("|"));Qt.quit()}''',minutes='.01')
   self.assertIn('FOUND yesterday.txt|file-0.txt|file-1.txt|file-2.txt',output)
   self.assertGreater(path.stat().st_mtime,now-5)

 def test_a_scan_leaves_the_list_in_place_until_the_new_one_is_complete(self):
  source=(FOLDER/'FileIndex.qml').read_text()
  self.assertNotIn('> \\"$idx\\"',source)

if __name__=='__main__':unittest.main()
