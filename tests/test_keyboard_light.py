"""The keyboard light indicator follows changes without starting programs."""
from pathlib import Path
import mmap,os,re,subprocess,tempfile,threading,time,unittest
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')

@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class KeyboardLight(unittest.TestCase):
 def run_light(self,steps,key=True,light=True,quiet=0):
  """Run the built reader on a simulated light. Each step is (file, value) after 0.6 s."""
  text=(Path(SOURCE)/'ui/osd/OSD.qml').read_text()
  block=text[text.index('    Process {\n        id: _kbdInitProc'):text.index('    Component.onCompleted: {')]
  with tempfile.TemporaryDirectory() as directory:
   leds=Path(directory)/'leds';leds.mkdir();(leds/'input3::capslock').mkdir()
   device=leds/'asus::kbd_backlight'
   if light:
    device.mkdir();(device/'brightness').write_text('1\n');(device/'max_brightness').write_text('3\n')
    if key:(device/'brightness_hw_changed').write_text('')
   (Path(directory)/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
Scope{
 id:root
 property real kbdBrtValue:0
 property string _kbdPath:""
 property string _kbdMaxPath:""
 property bool _kbdFound:false
 property bool _kbdReady:false
 property real _lastKbdValue:-1
 onKbdBrtValueChanged:if(_kbdReady)console.log("SHOWN",kbdBrtValue.toFixed(2))
'''+block.replace('/sys/class/leds',str(leds))+'''
 Component.onCompleted:{_kbdInitProc.running=true;console.log("STARTED")}
}''')
   (Path(directory)/'runtime').mkdir(mode=0o700)
   env=dict(os.environ,QT_QPA_PLATFORM='offscreen',XDG_RUNTIME_DIR=directory+'/runtime',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   for name in ('DISPLAY','WAYLAND_DISPLAY'):env.pop(name,None)
   shell=subprocess.Popen([qml.QS,'-p',directory],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   try:
    time.sleep(1.5);started=self.forks(shell.pid)
    for name,value in steps:
     # sysfs writes keep the same file, so write in place.
     with (device/name.lstrip('~')).open('r+b') as file:
      if name[0]=='~':
       # Firmware changes the value without any event on this file.
       with mmap.mmap(file.fileno(),0) as data:data[0:1]=value.encode()
      else:file.write(value.encode()+b'\n')
     time.sleep(.6)
    time.sleep(quiet);started=self.forks(shell.pid)-started
   finally:
    shell.terminate();output=shell.communicate(timeout=5)[0]
  self.assertIn('STARTED',output,output)
  return re.findall(r'SHOWN ([\d.]+)',output),started

 def forks(self,pid):
  # A reaped child leaves its page faults in the parent's counters.
  fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
  return int(fields[8])

 def test_changes_from_programs_and_the_hardware_key_are_shown(self):
  shown,_=self.run_light([('brightness','2'),('brightness','3'),('brightness','0')])
  self.assertEqual(shown,['0.67','1.00','0.00'])
  # The key changes the light in firmware; only the second file announces it.
  shown,_=self.run_light([('~brightness','2'),('brightness_hw_changed','2'),('~brightness','0'),('brightness_hw_changed','0')])
  self.assertEqual(shown,['0.67','0.00'])

 def test_nothing_is_shown_at_start_or_for_the_same_value(self):
  self.assertEqual(self.run_light([('brightness','1')])[0],[])

 def test_idle_starts_no_programs(self):
  self.assertEqual(self.run_light([],quiet=3)[1],0)

 def test_keyboards_that_cannot_announce_the_key_are_still_followed(self):
  shown,started=self.run_light([('~brightness','3')],key=False,quiet=2)
  self.assertEqual(shown,['1.00']);self.assertEqual(started,0)
  text=(Path(SOURCE)/'ui/osd/OSD.qml').read_text()
  timer=text[text.index('id: _kbdPoll'):];timer=timer[:timer.index('\n    }')]
  self.assertIn('interval: 300',timer);self.assertRegex(timer,r'running:\s*root\._kbdFound && !root\._kbdNotifies')

 def test_computers_without_a_keyboard_light(self):
  self.assertEqual(self.run_light([],light=False,quiet=1),([],0))
if __name__=='__main__':unittest.main()
