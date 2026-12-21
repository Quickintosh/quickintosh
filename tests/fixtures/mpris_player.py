"""A real MPRIS test service on an explicitly private bus, never the host bus."""
import os,json,sys,time
from pathlib import Path
import gi
gi.require_version('Gio','2.0')
from gi.repository import Gio,GLib
address=os.environ.get('DBUS_SESSION_BUS_ADDRESS','')
home=Path.home()
volatile=(home.parent==Path("/dev/shm") and home.name.startswith("qi-review-gaming-") and
          os.getenv("QUICKINTOSH_ISOLATED")=="1" and os.getenv("WLR_BACKENDS")=="headless" and
          os.getenv("XDG_RUNTIME_DIR")==str(home/"run") and address=="unix:path="+str(home/"music-bus") and
          (home/"music-bus").is_socket())
assert address.startswith('unix:path=/tmp/qi-review-') or volatile,address
ROOT='org.mpris.MediaPlayer2';PLAYER=ROOT+'.Player';OBJECT='/org/mpris/MediaPlayer2'
TRACKS=ROOT+'.TrackList'
status='Playing';position=65_000_000
metadata={'mpris:trackid':GLib.Variant('o','/org/mpris/MediaPlayer2/track/test'),'mpris:length':GLib.Variant('x',203_000_000),'mpris:artUrl':GLib.Variant('s',os.environ.get('QA_MEDIA_ART','')),'xesam:title':GLib.Variant('s','Levitating'),'xesam:artist':GLib.Variant('as',['Dua Lipa']),'xesam:album':GLib.Variant('s','Visual review fixture')}
props={ROOT:{'CanQuit':('b',False),'Fullscreen':('b',False),'CanSetFullscreen':('b',False),'CanRaise':('b',True),'HasTrackList':('b',True),'Identity':('s',os.environ.get('QA_MEDIA_IDENTITY','Quickintosh visual test')),'DesktopEntry':('s',os.environ.get('QA_MEDIA_DESKTOP_ENTRY','quickintosh-qa')),'SupportedUriSchemes':('as',['file']),'SupportedMimeTypes':('as',['audio/flac'])},PLAYER:{'PlaybackStatus':('s',status),'LoopStatus':('s','None'),'Rate':('d',1.),'Shuffle':('b',False),'Metadata':('a{sv}',metadata),'Volume':('d',.6),'Position':('x',position),'MinimumRate':('d',1.),'MaximumRate':('d',1.),'CanGoNext':('b',True),'CanGoPrevious':('b',True),'CanPlay':('b',True),'CanPause':('b',True),'CanSeek':('b',True),'CanControl':('b',True)}}
methods={ROOT:'<method name="Raise"/><method name="Quit"/>',PLAYER:''.join('<method name="'+n+'"/>' for n in ['Next','Previous','PlayPause','Stop','Play','Pause'])+'<method name="Seek"><arg type="x" direction="in"/></method><method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method><method name="OpenUri"><arg type="s" direction="in"/></method><signal name="Seeked"><arg type="x"/></signal>'}
track_one='/org/mpris/MediaPlayer2/track/test';track_two='/org/mpris/MediaPlayer2/track/second'
second=dict(metadata);second['mpris:trackid']=GLib.Variant('o',track_two);second['xesam:title']=GLib.Variant('s','Future Nostalgia')
if 'QA_MEDIA_ART_SECOND' in os.environ:second['mpris:artUrl']=GLib.Variant('s',os.environ['QA_MEDIA_ART_SECOND'])
track_metadata={track_one:metadata,track_two:second}
props[TRACKS]={'Tracks':('ao',[track_one,track_two]),'CanEditTracks':('b',True)}
if os.getenv("QA_MEDIA_GAMING")=="1" and (home/"albums").is_dir():
 # Local metadata for composition checks. There is no network or audio playback.
 samples=[
    ("Midnight City","M83","Hurry Up, We’re Dreaming","midnight",243),
    ("The Less I Know the Better","Tame Impala","Currents","currents",216),
    ("Space Song","Beach House","Depression Cherry","depression",320),
    ("Something About Us","Daft Punk","Discovery","discovery",232),
    ("Outro","M83","Hurry Up, We’re Dreaming","midnight",247),
    ("Let It Happen","Tame Impala","Currents","currents",467),
 ]
 track_metadata.clear()
 props[TRACKS]["Tracks"]=("ao",[])
 props[PLAYER]["Position"]=("x",89_000_000)
 for i,(title,artist,album,cover,seconds) in enumerate(samples):
  key=track_one if i==0 else OBJECT+"/track/queue"+str(i)
  item=metadata if i==0 else {}
  item.update({"mpris:trackid":GLib.Variant("o",key),"mpris:length":GLib.Variant("x",seconds*1_000_000),
               "mpris:artUrl":GLib.Variant("s",(home/"albums"/(cover+".jpg")).as_uri()),
               "xesam:title":GLib.Variant("s",title),"xesam:artist":GLib.Variant("as",[artist]),
               "xesam:album":GLib.Variant("s",album)})
  track_metadata[key]=item
  props[TRACKS]["Tracks"][1].append(key)
elif os.getenv("QA_MEDIA_GAMING")=="1":
 metadata['xesam:album']=GLib.Variant('s','Future Nostalgia')
 for i,(title,artist) in enumerate([('Midnight City','M83'),('Dreams','Fleetwood Mac'),('Space Song','Beach House'),('Sunset Lover','Petit Biscuit'),('Electric Feel','MGMT'),('The Less I Know the Better','Tame Impala'),('Dancing Queen','ABBA')]):
  track=OBJECT+'/track/queue'+str(i)
  item=dict(metadata)
  item['xesam:title']=GLib.Variant('s',title)
  item['xesam:artist']=GLib.Variant('as',[artist])
  item['mpris:trackid']=GLib.Variant('o',track)
  item['mpris:length']=GLib.Variant('x',(178+13*i)*1_000_000)
  item['mpris:artUrl']=GLib.Variant('s','')
  props[TRACKS]['Tracks'][1].append(track)
  track_metadata[track]=item
# Optional color-analysis cases are owned by the private test; normal fixtures stay two tracks.
if 'QA_MEDIA_ART_MISSING' in os.environ:
 for suffix,url in [('missing',os.environ['QA_MEDIA_ART_MISSING']),('empty','')]:
  track='/org/mpris/MediaPlayer2/track/'+suffix;item=dict(metadata);item['mpris:trackid']=GLib.Variant('o',track);item['mpris:artUrl']=GLib.Variant('s',url);track_metadata[track]=item;props[TRACKS]['Tracks'][1].append(track)
methods[TRACKS]='<method name="GetTracksMetadata"><arg type="ao" direction="in"/><arg type="aa{sv}" direction="out"/></method><method name="GoTo"><arg type="o" direction="in"/></method><method name="RemoveTrack"><arg type="o" direction="in"/></method><method name="AddTrack"><arg type="s" direction="in"/><arg type="o" direction="in"/><arg type="b" direction="in"/></method><signal name="TrackRemoved"><arg type="o"/></signal><signal name="TrackAdded"><arg type="a{sv}"/><arg type="o"/></signal>'
xml='<node>'+''.join('<interface name="'+iface+'">'+methods[iface]+''.join('<property name="'+name+'" type="'+value[0]+'" access="'+('readwrite' if name in ['Volume','LoopStatus','Shuffle','Rate','Fullscreen'] else 'read')+'"/>' for name,value in fields.items())+'</interface>' for iface,fields in props.items())+'</node>'
connection=Gio.DBusConnection.new_for_address_sync(address,Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
def changed(fields):connection.emit_signal(None,OBJECT,'org.freedesktop.DBus.Properties','PropertiesChanged',GLib.Variant('(sa{sv}as)',(PLAYER,{n:GLib.Variant(*props[PLAYER][n]) for n in fields},[])))
def get_property(conn,sender,path,iface,name):return GLib.Variant(*props[iface][name])
def set_property(conn,sender,path,iface,name,value):props[iface][name]=(value.get_type_string(),value.unpack());changed([name]);return True
def method(conn,sender,path,iface,name,params,invocation):
 with Path(sys.argv[1]).open('a') as f:f.write(json.dumps({'method':name,'params':params.unpack()})+'\n')
 if iface==TRACKS:
  values=params.unpack()
  if name=='GetTracksMetadata':invocation.return_value(GLib.Variant('(aa{sv})',([track_metadata[t] for t in values[0] if t in track_metadata],)));return
  if name=='GoTo':props[PLAYER]['Metadata']=('a{sv}',track_metadata[values[0]]);changed(['Metadata'])
  elif name=='RemoveTrack':
   track=values[0];props[TRACKS]['Tracks']=('ao',[t for t in props[TRACKS]['Tracks'][1] if t!=track]);track_metadata.pop(track,None)
   if props[PLAYER]['Metadata'][1].get('mpris:trackid').unpack()==track:props[PLAYER]['Metadata']=('a{sv}',metadata);changed(['Metadata'])
   connection.emit_signal(None,OBJECT,TRACKS,'TrackRemoved',GLib.Variant('(o)',(track,)))
  elif name=='AddTrack':
   def add_later():
    track='/org/mpris/MediaPlayer2/track/added';item=dict(metadata);item['mpris:trackid']=GLib.Variant('o',track);item['xesam:title']=GLib.Variant('s','Added media');track_metadata[track]=item;props[TRACKS]['Tracks']=('ao',props[TRACKS]['Tracks'][1]+[track]);connection.emit_signal(None,OBJECT,TRACKS,'TrackAdded',GLib.Variant('(a{sv}o)',(item,values[1])));return False
   GLib.timeout_add(120,add_later)
  invocation.return_value(GLib.Variant('()',()));return
 if name in ['PlayPause','Pause','Play','Stop']:
  state=props[PLAYER]['PlaybackStatus'][1];props[PLAYER]['PlaybackStatus']=('s','Paused' if name=='Pause' or (name=='PlayPause' and state=='Playing') else 'Stopped' if name=='Stop' else 'Playing');changed(['PlaybackStatus'])
 elif name in ['SetPosition','Seek']:
  props[PLAYER]['Position']=('x',params.unpack()[-1] if name=='SetPosition' else props[PLAYER]['Position'][1]+params.unpack()[0]);connection.emit_signal(None,OBJECT,PLAYER,'Seeked',GLib.Variant('(x)',(props[PLAYER]['Position'][1],)))
 invocation.return_value(GLib.Variant('()',()))
for info in Gio.DBusNodeInfo.new_for_xml(xml).interfaces:connection.register_object(OBJECT,info,method,get_property,set_property)
connection.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',GLib.Variant('(su)',('org.mpris.MediaPlayer2.quickintoshQA',0)),GLib.VariantType('(u)'),Gio.DBusCallFlags.NONE,2000,None)
print('MPRIS_QA_READY',flush=True)
GLib.MainLoop().run()
