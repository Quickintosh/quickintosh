"""MPRIS 2.2 service for QuickGaming's local player and the desktop shelf."""
from pathlib import Path
import urllib.parse

from gi.repository import Gio, GLib

import music_library as songs

ROOT="org.mpris.MediaPlayer2"
PLAYER=ROOT+".Player"
TRACKS=ROOT+".TrackList"
PROPERTIES="org.freedesktop.DBus.Properties"
BUS=ROOT+".QuickGaming"
PATH="/org/mpris/MediaPlayer2"
NONE=PATH+"/TrackList/NoTrack"
EXT="org.quickintosh.Music.Queue"
WRITABLE={"LoopStatus","Volume","Rate","Shuffle","Fullscreen"}
VARIANT=GLib.Variant

# Introspection and dispatch use the same typed properties.
INTERFACE={
    ROOT:{"Raise":("",""),"Quit":("","")},
    PLAYER:{"Play":("",""),"PlayPause":("",""),"Stop":("",""),"Pause":("",""),"Next":("",""),
            "Previous":("",""),"Seek":("x",""),"SetPosition":("ox",""),"OpenUri":("s","")},
    TRACKS:{"AddTrack":("sob",""),"RemoveTrack":("o",""),"GoTo":("o",""),"GetTracksMetadata":("ao","aa{sv}")},
    EXT:{"Move":("ooss","")}}
SIGNALS={PLAYER:{"Seeked":("x",)},TRACKS:{"TrackListReplaced":("ao","o"),"TrackAdded":("a{sv}","o"),
                                        "TrackRemoved":("o",),"TrackMetadataChanged":("o","a{sv}")}}


def introspect(properties):
    xml="<node>"
    for iface, methods in INTERFACE.items():
        xml+=f'<interface name="{iface}">'
        for name,(args,result) in methods.items():
            xml+=f'<method name="{name}">'
            for arg in (["ao"] if args=="ao" else args):xml+=f'<arg type="{arg}" direction="in"/>'
            if result:xml+=f'<arg type="{result}" direction="out"/>'
            xml+='</method>'
        for name,(kind,_) in properties[iface].items():
            access="readwrite" if name in WRITABLE else "read"
            xml+=f'<property name="{name}" type="{kind}" access="{access}"/>'
        for name,types in SIGNALS.get(iface,{}).items():
            xml+=f'<signal name="{name}">'+''.join(f'<arg type="{k}"/>' for k in types)+'</signal>'
        xml+='</interface>'
    return Gio.DBusNodeInfo.new_for_xml(xml+"</node>")


def metadata(item):
    if not item:return {}
    fields={"mpris:trackid":VARIANT("o",item["handle"]),"mpris:length":VARIANT("x",int(item["seconds"]*1_000_000)),
            "xesam:title":VARIANT("s",item["title"]),"xesam:artist":VARIANT("as",[item["artist"]] if item["artist"] else []),
            "xesam:album":VARIANT("s",item["album"])}
    if item["art"]:fields["mpris:artUrl"]=VARIANT("s",item["art"])
    return fields


class Service:
    def __init__(self,engine):
        self.engine=engine
        self.registered=[]
        self.cache={}
        try:
            self.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
            self.schema=introspect(self.props())
            for iface in self.schema.interfaces:
                self.registered.append(self.bus.register_object(PATH,iface,self.call,self.get,self.set))
            if self.name("RequestName","(su)",(BUS,4))!=1:
                self.close(release=False)
                raise songs.MusicError("player")
        except GLib.Error as exc:raise songs.MusicError("player") from exc

    def name(self,method,kind,args):
        return self.bus.call_sync("org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus",
               method,VARIANT(kind,args),GLib.VariantType("(u)"),
               Gio.DBusCallFlags.NONE,2000,None).unpack()[0]

    def close(self,release=True):
        for slot in self.registered:self.bus.unregister_object(slot)
        if release:self.name("ReleaseName","(s)",(BUS,))

    def props(self):
        p=self.engine
        prefs=p.preferences
        available=bool(p.queue)
        return {
            ROOT:{"Identity":("s","QuickGaming"),"DesktopEntry":("s","org.quickintosh.QuickGaming"),
                "CanQuit":("b",True),"CanRaise":("b",False),"HasTrackList":("b",True),
                "CanSetFullscreen":("b",False),"Fullscreen":("b",False),
                "SupportedUriSchemes":("as",["file"]),"SupportedMimeTypes":("as",["audio/flac","audio/mpeg","audio/ogg","audio/wav"])},
            PLAYER:{"PlaybackStatus":("s",p.status),"LoopStatus":("s",prefs["loop"]),"Shuffle":("b",prefs["shuffle"]),
                "Volume":("d",prefs["volume"]/100),"Rate":("d",prefs["speed"]),"MinimumRate":("d",.5),"MaximumRate":("d",2.),
                "Metadata":("a{sv}",metadata(p.track)),"Position":("x",int(p.seconds()*1_000_000)),
                "CanGoNext":("b",available and (p.index<len(p.queue)-1 or prefs["loop"]=="Playlist")),
                "CanGoPrevious":("b",available),"CanPlay":("b",available),"CanPause":("b",available),
                "CanControl":("b",True),"CanSeek":("b",bool(p.length and not p.pending))},
            TRACKS:{"Tracks":("ao",[item["handle"] for item in p.queue]),"CanEditTracks":("b",True)},
            EXT:{"Revision":("s",p.revision)}
        }

    def notify(self,queue=False,track=False,seek=False):
        props=self.props()
        values={}
        for name,entry in props[PLAYER].items():
            if name=="Position" or name=="Metadata" and not track:continue
            if name=="Metadata" or entry!=self.cache.get(name):
                self.cache[name]=entry
                values[name]=VARIANT(*entry)
        def signal(iface,name,signature,args):
            self.bus.emit_signal(None,PATH,iface,name,VARIANT(signature,args))
        if values:signal(PROPERTIES,"PropertiesChanged","(sa{sv}as)",(PLAYER,values,[]))
        if seek:signal(PLAYER,"Seeked","(x)",(props[PLAYER]["Position"][1],))
        if queue:
            signal(TRACKS,"TrackListReplaced","(aoo)",(props[TRACKS]["Tracks"][1],self.engine.current or NONE))
            signal(PROPERTIES,"PropertiesChanged","(sa{sv}as)",(TRACKS,{},["Tracks"]))
            signal(PROPERTIES,"PropertiesChanged","(sa{sv}as)",(EXT,{"Revision":VARIANT(*props[EXT]["Revision"])},[]))

    def get(self,connection,sender,path,iface,key):
        if iface==PLAYER and key=="Position":return VARIANT("x",int(self.engine.seconds()*1_000_000))
        return VARIANT(*self.props()[iface][key])

    def set(self,connection,sender,path,iface,key,value):
        if iface!=PLAYER or key not in WRITABLE:return False
        try:
            val=value.unpack()
            if key=="Volume":val=round(max(0,min(1,val))*100)
            self.engine.set({"Volume":"volume","Rate":"speed","Shuffle":"shuffle","LoopStatus":"loop"}[key],val)
            return True
        except (ValueError,TypeError,KeyError):return False

    def local(self,uri):
        parts=urllib.parse.urlsplit(uri)
        if parts.scheme!="file" or parts.netloc not in ("","localhost") or parts.query or parts.fragment:
            raise songs.MusicError("file")
        file=Path(urllib.parse.unquote(parts.path))
        row=songs.read_song(file)
        with self.engine.db:songs.write(self.engine.db,[row],saved=False)
        return row[0]

    def call(self,connection,sender,path,iface,name,params,invocation):
        p=self.engine
        args=params.unpack()
        try:
            if iface==ROOT:
                if name=="Quit":p.loop.quit()
            elif iface==TRACKS:
                if name=="GetTracksMetadata":
                    rows={s["handle"]:s for s in p.queue}
                    result=[metadata(rows[k]) for k in args[0] if k in rows]
                    invocation.return_value(VARIANT("(aa{sv})",(result,)))
                    return
                if name=="GoTo":p.load(args[0])
                elif name=="RemoveTrack":p.remove(args[0])
                elif name=="AddTrack":
                    handle=p.insert([self.local(args[0])],after=args[1])
                    if args[2]:p.load(handle)
            elif iface==EXT:p.move(*args)
            elif name=="Next":p.next(1)
            elif name=="Previous":p.next(-1)
            elif name=="PlayPause":p.action({"op":"toggle"})
            elif name=="Pause":p.pause(True)
            elif name=="Play":p.pause(False)
            elif name=="Stop":p.stop()
            elif name=="Seek":p.seek(p.seconds()+args[0]/1_000_000)
            elif name=="SetPosition" and args[0]==p.current and 0<=args[1]<=p.length*1_000_000:p.seek(args[1]/1_000_000)
            elif name=="OpenUri":p.insert([self.local(args[0])],"play")
            invocation.return_value(VARIANT("()",()))
        except (OSError,ValueError,TypeError,KeyError,IndexError,songs.mutagen.MutagenError,songs.sqlite3.Error):
            invocation.return_dbus_error("org.quickintosh.Music.Unavailable","Track or operation unavailable.")
