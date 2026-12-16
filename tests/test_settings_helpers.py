"""Settings reads and saves preferences; background duties belong to the shell."""
from pathlib import Path
import os,re,shutil,subprocess,tempfile,time,unittest
import private_screen
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')
BUS='''<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN" "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:path=@PATH@</listen>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>'''

@unittest.skipUnless(SOURCE and private_screen.AVAILABLE and shutil.which('dbus-daemon'),'Set QUICKINTOSH_TEST_SOURCE, _QS and _SWAY')
class SettingsHelpers(unittest.TestCase):
 def launch(self,body):
  """Run a small root inside a copy of the built shell: its child programs and whether it serves notifications."""
  with tempfile.TemporaryDirectory(prefix='qsh-') as directory:
   home=Path(directory);app=home/'app';app.mkdir();bus=home/'bus'
   for item in Path(SOURCE).iterdir():
    if item.name!='shell.qml':(app/item.name).symlink_to(item)
   (app/'shell.qml').write_text('import QtQuick\nimport Quickshell\nimport qs.services\nShellRoot{'+body+'}\n')
   (home/'bus.conf').write_text(BUS.replace('@PATH@',str(bus)))
   with private_screen.PrivateScreen(home,extra={'DBUS_SESSION_BUS_ADDRESS':f'unix:path={bus}'}) as screen:
    screen.start(['dbus-daemon','--nofork','--config-file',str(home/'bus.conf')],'bus.log')
    while not bus.exists():time.sleep(.02)
    shell=screen.shell(app);seen=set();served=False;deadline=time.monotonic()+7
    while time.monotonic()<deadline:
     self.assertIsNone(shell.poll(),(home/'qs.log').read_text()[-3000:])
     # Short jobs count too: the scheduled cleanup starts after 1.5 seconds.
     rows=subprocess.run(['ps','-eo','ppid=,args='],capture_output=True,text=True).stdout.splitlines()
     seen|={row.split(None,1)[1] for row in rows if row.split()[0]==str(shell.pid)}
     time.sleep(.02)
    names=subprocess.run(['gdbus','call','--session','--dest','org.freedesktop.DBus','--object-path','/org/freedesktop/DBus','--method','org.freedesktop.DBus.ListNames'],env=screen.env,capture_output=True,text=True).stdout
    self.assertIn('org.freedesktop.DBus',names)
    log=(home/'qs.log').read_text();self.assertIn('Configuration Loaded',log,log[-3000:])
    return '\n'.join(sorted(seen)),'org.freedesktop.Notifications' in names

 def test_preferences_start_only_their_own_worker(self):
  children,serves=self.launch('Component.onCompleted:console.log(ShelfState.utilityPreferences)')
  self.assertIn('island-shelf/backend.py',children)
  for duty in ('pipewire-watch.py','wl-paste','--application-job','dashboard_tools.py'):self.assertNotIn(duty,children)
  self.assertFalse(serves,'a second notification server was started')

 def test_shell_still_owns_every_background_duty(self):
  children,_=self.launch('Component.onCompleted:ShelfState.desktop=true')
  for duty in ('island-shelf/backend.py','pipewire-watch.py','--application-job'):self.assertIn(duty,children)

 def test_battery_page_does_not_start_the_shelf(self):
  text=(Path(SOURCE)/'ui/settings/pages/BatteryPage.qml').read_text()
  self.assertNotIn('ShelfState',text);self.assertIn('ShelfRuntime.python',text)
  children,serves=self.launch('Component.onCompleted:if(!ShelfRuntime.python.endsWith("/bin/python3"))Qt.exit(9)')
  self.assertNotIn('backend.py',children);self.assertFalse(serves)

 def test_shell_claims_the_role_and_delivers_notifications(self):
  shell=(Path(SOURCE)/'shell.qml').read_text()
  self.assertTrue('ShelfState.desktop=true' in shell,'the shell does not claim its duties')
  self.assertEqual(len(re.findall(r'\bNotificationServer\s*\{',shell)),1)
  self.assertTrue('NotifService.receive(notification)' in shell)
  service=(Path(SOURCE)/'ui/topbar/statusarea/notifcenter/NotifService.qml').read_text()
  self.assertFalse(re.search(r'\bNotificationServer\s*\{',service));self.assertTrue('function receive(notification)' in service)
  self.assertFalse('ShelfState.desktop' in (Path(SOURCE)/'settings.qml').read_text())
if __name__=='__main__':unittest.main()
