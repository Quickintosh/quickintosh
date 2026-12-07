"""Synthetic laptop on a private D-Bus; never exports to the host system bus."""
import os,sys,json
from gi.repository import Gio,GLib
address=os.environ['DBUS_SYSTEM_BUS_ADDRESS'];assert address.startswith('unix:path=/tmp/qi-review-battery-'),address
NAME='org.freedesktop.UPower';ROOT='/org/freedesktop/UPower';DEVICE=ROOT+'/devices/DisplayDevice';IFACE=NAME+'.Device'
HEADSET=ROOT+'/devices/qa_headset'
values={NAME:{'DaemonVersion':('s','1.90.10'),'OnBattery':('b',True),'LidIsClosed':('b',False),'LidIsPresent':('b',True)},IFACE:{'NativePath':('s','qa-battery'),'Vendor':('s','Private fixture'),'Model':('s','Synthetic notebook'),'Serial':('s','QA'),'UpdateTime':('t',1),'Type':('u',2),'PowerSupply':('b',True),'HasHistory':('b',False),'HasStatistics':('b',False),'Online':('b',False),'Energy':('d',6),'EnergyEmpty':('d',0),'EnergyFull':('d',40),'EnergyFullDesign':('d',40),'EnergyRate':('d',8),'Voltage':('d',12),'ChargeCycles':('i',0),'Luminosity':('d',0),'TimeToEmpty':('x',2700),'TimeToFull':('x',0),'Percentage':('d',15),'Temperature':('d',25),'IsPresent':('b',True),'State':('u',2),'IsRechargeable':('b',True),'Capacity':('d',100),'Technology':('u',1),'WarningLevel':('u',3),'BatteryLevel':('u',1),'IconName':('s','battery-low-symbolic')}}
headset=dict(values[IFACE],Model=('s','Private headset'),Type=('u',17),PowerSupply=('b',False),Percentage=('d',80))
connection=Gio.DBusConnection.new_for_address_sync(address,Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
connection.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',GLib.Variant('(su)',(NAME,0)),None,Gio.DBusCallFlags.NONE,2000,None)
def get_property(conn,sender,path,iface,name):return GLib.Variant(*(headset if path==HEADSET else values[iface])[name])
def changed(iface,path,keys):connection.emit_signal(None,path,'org.freedesktop.DBus.Properties','PropertiesChanged',GLib.Variant('(sa{sv}as)',(iface,{key:GLib.Variant(*values[iface][key]) for key in keys},[])))
def call(conn,sender,path,iface,name,args,invocation):
 if name=='EnumerateDevices':result=GLib.Variant('(ao)',([DEVICE,HEADSET],))
 elif name=='GetDisplayDevice':result=GLib.Variant('(o)',(DEVICE,))
 elif name=='GetCriticalAction':result=GLib.Variant('(s)',('PowerOff',))
 elif name=='SetReviewPeripheral':
  percent,charging,present=args.unpack();headset.update(Percentage=('d',percent),State=('u',1 if charging else 2),IsPresent=('b',present));result=GLib.Variant('()',())
 elif name=='SetReviewPower':
  percent,plugged,present=args.unpack();values[NAME]['OnBattery']=('b',not plugged);values[IFACE].update(Percentage=('d',percent),State=('u',1 if plugged else 2),Type=('u',2 if present else 0),PowerSupply=('b',present));changed(NAME,ROOT,['OnBattery']);changed(IFACE,DEVICE,['Percentage','State','Type','PowerSupply']);result=GLib.Variant('()',())
 else:result=GLib.Variant('()',())
 invocation.return_value(result)
methods={NAME:'<method name="EnumerateDevices"><arg type="ao" direction="out"/></method><method name="GetDisplayDevice"><arg type="o" direction="out"/></method><method name="GetCriticalAction"><arg type="s" direction="out"/></method><method name="SetReviewPeripheral"><arg type="d" direction="in"/><arg type="b" direction="in"/><arg type="b" direction="in"/></method><method name="SetReviewPower"><arg type="d" direction="in"/><arg type="b" direction="in"/><arg type="b" direction="in"/></method>',IFACE:''}
for iface,props in values.items():
 xml='<node><interface name="'+iface+'">'+methods[iface]+''.join('<property name="'+name+'" type="'+value[0]+'" access="read"/>' for name,value in props.items())+'</interface></node>'
 connection.register_object(ROOT if iface==NAME else DEVICE,Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0],call,get_property,None)
connection.register_object(HEADSET,Gio.DBusNodeInfo.new_for_xml('<node><interface name="'+IFACE+'">'+''.join('<property name="'+name+'" type="'+value[0]+'" access="read"/>' for name,value in headset.items())+'</interface></node>').interfaces[0],call,get_property,None)
print('UPOWER_QA_READY',flush=True);GLib.MainLoop().run()
