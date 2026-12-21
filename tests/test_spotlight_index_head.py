"""The shell keeps the newest index entries; the complete list stays on disk."""
from pathlib import Path
import os,re,tempfile,time,unittest
from unittest.mock import patch
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')

@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class IndexHead(unittest.TestCase):
 def setUp(self):
  text=(Path(SOURCE)/'ui/topbar/statusarea/spotlight/SpotlightWindow.qml').read_text()
  block=text[text.index('    readonly property string findExcludes'):text.index('    function startReindex()')]
  self.block=block.replace('ShellConfig.options.spotlight.indexing.excludePaths','["node_modules"]')
  self.library=Path(SOURCE)/'ui/topbar/statusarea/spotlight/Library.js'

 def shell(self,directory,body,recent='[]'):
  (Path(directory)/'Library.js').write_bytes(self.library.read_bytes())
  with patch.dict('os.environ',HOME=directory+'/home'):
   return qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import Quickshell.Io
import "Library.js" as Library
ShellRoot{
 id:root
 property var recent:'''+recent+'''
 property var fileIndex:[]
 property int changes:0
 property bool indexReady:false
 onFileIndexChanged:++changes
 function listed(){return Library.filePaths(recent,fileIndex,"",[],["node_modules"])}
'''+self.block+body+'''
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
    output=self.shell(directory,''' Timer{interval:20;running:true;repeat:true;onTriggered:if(root.indexReady){console.log("LIST",root.listed().join("|"));console.log("HELD",root.fileIndex.length);Qt.quit()}}''',recent)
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
 Process{id:create;command:["touch",Quickshell.env("HOME")+"/docs/new file.txt",Quickshell.env("HOME")+"/docs/399.txt"];onExited:incrementalIndexProc.running=true}
 Timer{interval:20;running:true;repeat:true;onTriggered:{
  if(step===0 && root.indexReady){step=1;console.log("FIRST",root.fileIndex[0]);root.changes=0;create.running=true}
  else if(step===1 && root.changes){console.log("HELD",root.fileIndex.length);console.log("TOP",root.fileIndex.slice(0,3).map(p=>p.split("/").pop().replace(" ","_")).sort().join("|"));console.log("TWICE",root.fileIndex.filter(p=>p.endsWith("/399.txt")).length);Qt.quit()}
 }}''')
   self.assertNotIn('TIMEOUT',output)
   self.assertIn('FIRST '+str(home/'docs/0.txt'),output)
   self.assertIn('new_file.txt',self.value(output,'TOP'));self.assertIn('399.txt',self.value(output,'TOP'))
   self.assertEqual(self.value(output,'TWICE'),'1')
   self.assertLessEqual(int(self.value(output,'HELD')),300)
   lines=(home/'.cache/quickintosh/spotlight_file_index.txt').read_text().splitlines()
   docs=[line for line in lines if '/docs/' in line]
   self.assertEqual(len(docs),401);self.assertEqual(len(set(docs)),401)
if __name__=='__main__':unittest.main()
