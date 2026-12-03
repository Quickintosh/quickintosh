"""Native D-BusMenu export; GLib handles bus events, Qt owns every action."""
import os
import threading
from gi.repository import Gio, GLib
from PySide6 import QtCore as C

XML='''<node><interface name="com.canonical.dbusmenu">
<method name="GetLayout"><arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/><arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/></method>
<method name="GetGroupProperties"><arg type="ai" direction="in"/><arg type="as" direction="in"/><arg type="a(ia{sv})" direction="out"/></method>
<method name="GetProperty"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
<method name="Event"><arg type="i" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/><arg type="u" direction="in"/></method>
<method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
<signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
<property name="Version" type="u" access="read"/><property name="TextDirection" type="s" access="read"/><property name="Status" type="s" access="read"/>
</interface></node>'''

class AppMenu(C.QObject):
    invoked=C.Signal(int)
    def __init__(self, menus, parent=None):
        super().__init__(parent)
        self.nodes={0:({},[])};self.actions={};self.revision=1;self.bus=None
        def add(items):
            result=[]
            for label, action in items:
                ident=len(self.nodes);properties={'label':GLib.Variant('s',label),'enabled':GLib.Variant('b',True),'visible':GLib.Variant('b',True)}
                self.nodes[ident]=(properties,[]);result.append(ident)
                if isinstance(action,list):
                    properties['children-display']=GLib.Variant('s','submenu');self.nodes[ident]=(properties,add(action))
                elif action is not None:self.actions[ident]=action
                else:properties['type']=GLib.Variant('s','separator')
            return result
        self.nodes[0]=({},add(menus));self.invoked.connect(self.invoke)
        self.thread=threading.Thread(target=self.serve,daemon=True);self.thread.start()
    @C.Slot(int)
    def invoke(self,ident):
        action=self.actions.get(ident)
        if action:action()
    def set_enabled(self,label,enabled):
        for ident,(props,_) in self.nodes.items():
            if props.get('label') == GLib.Variant('s',label):
                props['enabled']=GLib.Variant('b',enabled)
        if self.bus:
            GLib.idle_add(self.publish)
    def publish(self):
        self.revision+=1
        self.bus.emit_signal(None,'/QuickintoshMenu','com.canonical.dbusmenu','LayoutUpdated',GLib.Variant('(ui)',(self.revision,0)))
        return False
    def layout(self,ident,depth):
        props,children=self.nodes[ident]
        return (ident,props,[] if depth==0 else [GLib.Variant('(ia{sv}av)',self.layout(c,depth-1)) for c in children])
    def method(self,bus,sender,path,interface,name,params,call):
        values=params.unpack()
        try:
            if name=='GetLayout':call.return_value(GLib.Variant('(u(ia{sv}av))',(self.revision,self.layout(values[0],values[1]))))
            elif name=='AboutToShow':call.return_value(GLib.Variant('(b)',(False,)))
            elif name=='Event':
                if values[1]=='clicked' and self.nodes[values[0]][0].get('enabled',GLib.Variant('b',True)).unpack():self.invoked.emit(values[0])
                call.return_value(None)
            elif name=='GetGroupProperties':call.return_value(GLib.Variant('(a(ia{sv}))',([(i,self.nodes[i][0]) for i in values[0] if i in self.nodes],)))
            elif name=='GetProperty':call.return_value(GLib.Variant('(v)',(self.nodes[values[0]][0][values[1]],)))
        except (KeyError,ValueError):call.return_dbus_error('com.canonical.dbusmenu.InvalidArgs','Unknown menu item')
    def register(self):
        self.bus.call('com.canonical.AppMenu.Registrar','/com/canonical/AppMenu/Registrar','com.canonical.AppMenu.Registrar','RegisterWindow',GLib.Variant('(uo)',(os.getpid(),'/QuickintoshMenu')),None,Gio.DBusCallFlags.NONE,2000,None,None)
    def serve(self):
        try:
            self.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
            self.bus.register_object('/QuickintoshMenu',Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0],self.method,lambda *args:GLib.Variant('u',3) if args[-1]=='Version' else GLib.Variant('s','ltr' if args[-1]=='TextDirection' else 'normal'),None)
            self.watcher=Gio.bus_watch_name_on_connection(self.bus,'com.canonical.AppMenu.Registrar',Gio.BusNameWatcherFlags.NONE,lambda *args:self.register(),None)
            GLib.MainLoop().run()
        except GLib.Error:
            pass  # App remains usable on sessions without a menu registrar.
