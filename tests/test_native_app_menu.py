"""Exercise registrar/exported menu/action routing on a private session bus."""
from pathlib import Path
import os,sys,subprocess,json,threading,time
from gi.repository import Gio,GLib
assert os.environ.get('QI_PRIVATE_MENU_BUS')=='1'
root=Path(__file__).resolve().parents[1];bus=Gio.bus_get_sync(Gio.BusType.SESSION,None);actions=[]
xml='''<node><interface name="com.canonical.dbusmenu"><method name="GetLayout"><arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/><arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method><method name="Event"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/><arg type="u" direction="in"/></method></interface></node>'''
def method(conn,sender,path,iface,name,params,call):
 if name=='GetLayout':
  child=GLib.Variant('(ia{sv}av)',(2,{'label':GLib.Variant('s','_New task')},[]))
  menu=GLib.Variant('(ia{sv}av)',(1,{'label':GLib.Variant('s','_Task')},[child]))
  call.return_value(GLib.Variant('(u(ia{sv}av))',(1,(0,{},[menu]))))
 else:actions.append(params.unpack()[0]);call.return_value(None)
bus.register_object('/menu',Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0],method,None,None)
loop=GLib.MainLoop();thread=threading.Thread(target=loop.run,daemon=True);thread.start()
p=subprocess.Popen([sys.executable,str(root/'shell/src/services/appmenu-broker.py')],env=dict(os.environ,DBUS_SYSTEM_BUS_ADDRESS=os.environ['DBUS_SESSION_BUS_ADDRESS']),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
try:
 for _ in range(30):
  try:
   bus.call_sync('com.canonical.AppMenu.Registrar','/com/canonical/AppMenu/Registrar','com.canonical.AppMenu.Registrar','RegisterWindow',GLib.Variant('(uo)',(42,'/menu')),None,Gio.DBusCallFlags.NONE,1000,None);break
  except GLib.Error:time.sleep(.1)
 else:raise AssertionError('Registrar unavailable')
 def command(data):p.stdin.write(json.dumps(data)+'\n');p.stdin.flush()
 command({'focus':os.getpid()})
 for _ in range(4):
  result=json.loads(p.stdout.readline())
  if result['menus']:break
 assert result['menus'][0]['label']=='Task',result
 assert result['menus'][0]['items'][0]['label']=='New task',result
 command({'action':'invoke','owner':bus.get_unique_name(),'id':'2'});time.sleep(.2);assert actions==[2],actions
 command({'focus':0});assert json.loads(p.stdout.readline())['menus']==[]
 # A menu popup temporarily owns focus; invoke the original captured owner.
 command({'action':'invoke','owner':bus.get_unique_name(),'id':'2','targetPid':os.getpid(),'token':41})
 result=json.loads(p.stdout.readline());assert result.get('actionResult')==41 and result['ok'],result
 assert actions==[2,2],actions
 command({'action':'invoke','owner':':999.999','id':'2','targetPid':os.getpid(),'token':42})
 result=json.loads(p.stdout.readline());assert result.get('actionResult')==42 and not result['ok'],result
 assert actions==[2,2],actions
 # The broker reports a location service that starts later, a change of its use, and its end.
 geoclue=Gio.DBusConnection.new_for_address_sync(os.environ['DBUS_SESSION_BUS_ADDRESS'],Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
 used=[True];manager='org.freedesktop.GeoClue2.Manager'
 geoclue.register_object('/org/freedesktop/GeoClue2/Manager',Gio.DBusNodeInfo.new_for_xml('<node><interface name="'+manager+'"><property name="InUse" type="b" access="read"/></interface></node>').interfaces[0],None,lambda *_:GLib.Variant('b',used[0]),None)
 def bus_call(name,args):geoclue.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus',name,args,None,Gio.DBusCallFlags.NONE,1000,None)
 bus_call('RequestName',GLib.Variant('(su)',('org.freedesktop.GeoClue2',4)))
 assert json.loads(p.stdout.readline())=={'location':True}
 def use(value):
  used[0]=value;geoclue.emit_signal(None,'/org/freedesktop/GeoClue2/Manager','org.freedesktop.DBus.Properties','PropertiesChanged',GLib.Variant('(sa{sv}as)',(manager,{'InUse':GLib.Variant('b',value)},[])))
  return json.loads(p.stdout.readline())
 assert use(False)=={'location':False};assert use(True)=={'location':True}
 bus_call('ReleaseName',GLib.Variant('(s)',('org.freedesktop.GeoClue2',)))
 assert json.loads(p.stdout.readline())=={'location':False}
 print('PRIVATE_APP_MENU_REGISTER_LAYOUT_ACTION_FOCUS_OK')
finally:p.terminate();p.wait(timeout=3);loop.quit()
