#!/usr/bin/env python3
"""Expose actual mpv playback over MPRIS on a PRIVATE D-Bus for recording."""
import argparse,json,os,socket
from pathlib import Path
import gi
gi.require_version('Gio','2.0')
from gi.repository import Gio,GLib
p=argparse.ArgumentParser();p.add_argument('--socket',type=Path,required=True);p.add_argument('--art',type=Path,required=True);a=p.parse_args()
address=os.environ.get('DBUS_SESSION_BUS_ADDRESS','');assert address.startswith('unix:path=/tmp/'),'Private bus required'
assert a.socket.resolve().is_relative_to('/tmp'),'Private mpv required'
player='org.mpris.MediaPlayer2.Player';base='org.mpris.MediaPlayer2';path='/org/mpris/MediaPlayer2'
metadata={'mpris:trackid':GLib.Variant('o',path+'/track/snowfall'),'xesam:title':GLib.Variant('s','Snowfall'),'xesam:artist':GLib.Variant('as',['Scott Buckley']),'mpris:artUrl':GLib.Variant('s',a.art.resolve().as_uri()),'mpris:length':GLib.Variant('x',248406000)}
props={base:{'Identity':('s','Quickintosh Audio Preview'),'CanQuit':('b',False),'CanRaise':('b',False),'HasTrackList':('b',False),'DesktopEntry':('s','mpv')},player:{'PlaybackStatus':('s','Playing'),'Metadata':('a{sv}',metadata),'Position':('x',0),'Volume':('d',.6),'Rate':('d',1.),'MinimumRate':('d',1.),'MaximumRate':('d',1.),'CanControl':('b',True),'CanPlay':('b',True),'CanPause':('b',True),'CanSeek':('b',True),'CanGoNext':('b',False),'CanGoPrevious':('b',False)}}
methods='<method name="PlayPause"/><method name="Play"/><method name="Pause"/><method name="Seek"><arg type="x" direction="in"/></method><method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method><signal name="Seeked"><arg type="x"/></signal>'
xml='<node>'+''.join('<interface name="'+i+'">'+(methods if i==player else '')+''.join('<property name="'+k+'" type="'+v[0]+'" access="read"/>' for k,v in ps.items())+'</interface>' for i,ps in props.items())+'</node>'
conn=Gio.DBusConnection.new_for_address_sync(address,Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
conn.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',GLib.Variant('(su)',(base+'.quickintoshPresentation',0)),None,Gio.DBusCallFlags.NONE,2000,None)
serial=0
def command(args):
 global serial
 serial+=1
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
  s.settimeout(.5);s.connect(str(a.socket));s.sendall((json.dumps({'command':args,'request_id':serial})+'\n').encode());stream=s.makefile('rb')
  for line in stream:
   result=json.loads(line)
   if result.get('request_id')==serial:return result.get('data')
def method(c,s,p,i,name,args,reply):
 values=args.unpack()
 if name=='PlayPause':command(['cycle','pause'])
 elif name in ['Play','Pause']:command(['set_property','pause',name=='Pause'])
 elif name=='SetPosition':command(['seek',values[1]/1e6,'absolute'])
 elif name=='Seek':command(['seek',values[0]/1e6,'relative'])
 reply.return_value(GLib.Variant('()',()))
for info in Gio.DBusNodeInfo.new_for_xml(xml).interfaces:conn.register_object(path,info,method,lambda c,s,p,i,k:GLib.Variant(*props[i][k]),None)
def tick():
 try:
  pos=command(['get_property','time-pos']);paused=command(['get_property','pause'])
  if pos is not None:
   props[player]['Position']=('x',int(pos*1e6));conn.emit_signal(None,path,player,'Seeked',GLib.Variant('(x)',(int(pos*1e6),)))
  state='Paused' if paused else 'Playing'
  if state!=props[player]['PlaybackStatus'][1]:
   props[player]['PlaybackStatus']=('s',state);conn.emit_signal(None,path,'org.freedesktop.DBus.Properties','PropertiesChanged',GLib.Variant('(sa{sv}as)',(player,{'PlaybackStatus':GLib.Variant('s',state)},[])))
 except (OSError,ValueError):pass
 return True
GLib.timeout_add(200,tick);GLib.MainLoop().run()
