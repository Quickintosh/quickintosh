"""Session appmenu registrar. Only menu metadata/actions; no message contents."""
import json,sys
from gi.repository import Gio,GLib
NAME='com.canonical.AppMenu.Registrar';PATH='/com/canonical/AppMenu/Registrar';IFACE=NAME
XML='''<node><interface name="com.canonical.AppMenu.Registrar">
<method name="RegisterWindow"><arg type="u" direction="in"/><arg type="o" direction="in"/></method>
<method name="UnregisterWindow"><arg type="u" direction="in"/></method>
<method name="GetMenuForWindow"><arg type="u" direction="in"/><arg type="s" direction="out"/><arg type="o" direction="out"/></method>
<method name="GetMenus"><arg type="a(uso)" direction="out"/></method>
<signal name="WindowRegistered"><arg type="u"/><arg type="s"/><arg type="o"/></signal>
<signal name="WindowUnregistered"><arg type="u"/></signal>
</interface></node>'''

def unpack(value):
 while isinstance(value,GLib.Variant):value=value.unpack()
 return value

def item(layout,owner):
 ident,props,children=unpack(layout);props={k:unpack(v) for k,v in props.items()}
 if props.get('visible') is False:return None
 label=str(props.get('label','')).replace('__','\x00').replace('_','').replace('\x00','_')
 node={'label':label,'nativeAction':str(ident),'nativeOwner':owner,'disabled':props.get('enabled') is False}
 if props.get('type')=='separator':node['separator']=True
 nested=[entry for child in children if (entry:=item(child,owner)) is not None]
 if nested:node['submenu']=nested
 return node

class Registrar:
 def __init__(self):
  self.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None);self.entries={};self.pid=0;self.last=None;self.serial=0
  self.bus.register_object(PATH,Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0],self.method,None,None)
  Gio.bus_own_name_on_connection(self.bus,NAME,Gio.BusNameOwnerFlags.NONE,None,None)
  self.bus.signal_subscribe(None,'com.canonical.dbusmenu',None,None,None,Gio.DBusSignalFlags.NONE,self.changed)
  self.bus.signal_subscribe('org.freedesktop.DBus','org.freedesktop.DBus','NameOwnerChanged',None,None,Gio.DBusSignalFlags.NONE,self.owner_changed)
 def emit(self,menus):
  data={'pid':self.pid,'menus':menus};text=json.dumps(data,ensure_ascii=False)
  if text!=self.last:self.last=text;print(text,flush=True)
 def method(self,bus,sender,path,interface,name,parameters,call):
  values=parameters.unpack()
  if name=='RegisterWindow':
   window,path=values
   try:pid=self.bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetConnectionUnixProcessID',GLib.Variant('(s)',(sender,)),None,Gio.DBusCallFlags.NONE,1000,None).unpack()[0]
   except GLib.Error:call.return_dbus_error(IFACE+'.InvalidOwner','Owner unavailable');return
   self.entries[window]=(sender,path,pid);self.bus.emit_signal(None,PATH,IFACE,'WindowRegistered',GLib.Variant('(uso)',(window,sender,path)));self.refresh()
  elif name=='UnregisterWindow':
   window=values[0]
   if window in self.entries and self.entries[window][0]==sender:self.entries.pop(window);self.bus.emit_signal(None,PATH,IFACE,'WindowUnregistered',GLib.Variant('(u)',(window,)));self.refresh()
  elif name=='GetMenuForWindow':
   entry=self.entries.get(values[0],('', '/',0));call.return_value(GLib.Variant('(so)',entry[:2]));return
  elif name=='GetMenus':call.return_value(GLib.Variant('(a(uso))',([(k,v[0],v[1]) for k,v in self.entries.items()],)));return
  call.return_value(None)
 def owner_changed(self,bus,sender,path,interface,signal,parameters):
  name,old,new=parameters.unpack()
  if not new:
   self.entries={k:v for k,v in self.entries.items() if v[0]!=name};self.refresh()
 def changed(self,bus,sender,path,interface,signal,parameters):
  if signal in ('LayoutUpdated','ItemsPropertiesUpdated') and any(v[0]==sender and v[2]==self.pid for v in self.entries.values()):self.refresh()
 def selected(self):return next((v for v in reversed(list(self.entries.values())) if v[2]==self.pid),None)
 def refresh(self):
  self.serial+=1;serial=self.serial;entry=self.selected()
  if not entry:self.emit([]);return
  sender,path,pid=entry
  def done(bus,result):
   if serial!=self.serial:return
   try:
    _,layout=bus.call_finish(result).unpack();root=item(layout,sender);menus=[]
    for child in (root or {}).get('submenu',[]):
     if not child.get('separator'):menus.append(dict(child,items=child.get('submenu',[])))
    self.emit(menus)
   except (GLib.Error,ValueError,TypeError):self.emit([])
  self.bus.call(sender,path,'com.canonical.dbusmenu','GetLayout',GLib.Variant('(iias)',(0,-1,[])),None,Gio.DBusCallFlags.NONE,2000,None,done)
 def command(self,data):
  if 'focus' in data:self.pid=int(data['focus'] or 0);self.refresh();return
  entry=self.selected()
  if not entry or data.get('owner')!=entry[0]:return
  ident=int(data.get('id',0));sender,path,pid=entry
  if data.get('action')=='open':
   self.bus.call(sender,path,'com.canonical.dbusmenu','AboutToShow',GLib.Variant('(i)',(ident,)),None,Gio.DBusCallFlags.NONE,1000,None,None)
  elif data.get('action')=='invoke':
   self.bus.call(sender,path,'com.canonical.dbusmenu','Event',GLib.Variant('(isvu)',(ident,'clicked',GLib.Variant('i',0),0)),None,Gio.DBusCallFlags.NONE,1000,None,None)
 def stdin(self,source,condition):
  line=sys.stdin.readline()
  if not line:loop.quit();return False
  try:self.command(json.loads(line))
  except (ValueError,TypeError,GLib.Error):pass
  return True
if __name__=='__main__':
 loop=GLib.MainLoop();registrar=Registrar();GLib.io_add_watch(sys.stdin,GLib.IO_IN|GLib.IO_HUP,registrar.stdin);loop.run()
