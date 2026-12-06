"""Private D-Bus logind fixture: returns a real descriptor, no host bus access."""
import json,os,sys
from gi.repository import Gio,GLib
address,record=sys.argv[1:3]
assert address.startswith('unix:')
connection=Gio.DBusConnection.new_for_address_sync(address,Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
xml='''<node><interface name="org.freedesktop.login1.Manager"><method name="Inhibit"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="h" direction="out"/></method></interface></node>'''
info=Gio.DBusNodeInfo.new_for_xml(xml)
def call(conn,sender,path,interface,method,parameters,invocation):
 with open(record,'a') as stream:stream.write(json.dumps(parameters.unpack())+'\n')
 descriptors=Gio.UnixFDList.new();fd=os.open('/dev/null',os.O_RDONLY);index=descriptors.append(fd);os.close(fd)
 invocation.return_value_with_unix_fd_list(GLib.Variant('(h)',(index,)),descriptors)
connection.register_object('/org/freedesktop/login1',info.interfaces[0],call,None,None)
Gio.bus_own_name_on_connection(connection,'org.freedesktop.login1',Gio.BusNameOwnerFlags.NONE,lambda *args:print('ready',flush=True),None)
GLib.MainLoop().run()
