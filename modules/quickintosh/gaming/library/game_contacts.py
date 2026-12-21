"""Small, single-threaded adapter to the public c-toxcore 0.2 API.

Network activity is explicit. An offline identity is generated without UDP,
discovery or bootstrap nodes. Invites are never auto-approved. Peer data is
type-checked text, not commands, file paths, media or rich links.
"""
from __future__ import annotations

import ctypes as c
import ipaddress
import json
import re
import secrets
import time
import urllib.request

LIBRARY="@toxcore@"
KEY=re.compile("[0-9A-F]{64}")
ADDRESS=re.compile("[0-9A-F]{76}")
PACKET=b"\xa8QG1\0"
UINT=c.c_uint32
SIZE=c.c_size_t
PTR=c.c_void_p
ERR=c.POINTER(c.c_int)


class PeerError(ValueError):
    pass


def safe(value,size=80):
    if not isinstance(value,str):return ""
    return " ".join("".join(ch for ch in value if ch.isprintable()).split())[:size]


def parse_nodes(raw):
    body=json.loads(raw)
    result=[]
    if not isinstance(body,dict) or not isinstance(body.get("nodes"),list):return []
    for row in body["nodes"][:120]:
        if not isinstance(row,dict):continue
        try:host=ipaddress.IPv4Address(str(row.get("ipv4")))
        except ValueError:continue
        key=row.get("public_key","")
        port=row.get("port")
        if (not host.is_global or not isinstance(key,str) or not KEY.fullmatch(key.upper())
                or not row.get("status_udp") or type(port) is not int or not 1024<=port<=65535):
            continue
        tcp=row.get("tcp_ports",[])
        ports=[n for n in tcp[:8] if type(n) is int and (1024<=n<=65535 or n in (80,443))] if isinstance(tcp,list) else []
        result.append((str(host),port,key.upper(),ports))
    return result


def node_list(cache):
    if cache.is_file() and cache.stat().st_size<262144 and time.time()-cache.stat().st_mtime<7*86400:
        try:
            nodes=parse_nodes(cache.read_bytes())
            if nodes:return nodes
        except ValueError:pass
    try:
        req=urllib.request.Request("https://nodes.tox.st/json",headers={"User-Agent":"QuickGaming/1"})
        with urllib.request.urlopen(req,timeout=7) as response:
            if not response.geturl().startswith("https://"):raise PeerError("network")
            raw=response.read(262145)
        if len(raw)>262144:raise PeerError("network")
        nodes=parse_nodes(raw)
        if not nodes:raise PeerError("network")
        cache.write_bytes(raw)
        return nodes
    except (OSError,ValueError,RecursionError):
        if cache.is_file() and cache.stat().st_size<=262144:return parse_nodes(cache.read_bytes())
        raise PeerError("network")


def api(filename):
    lib=c.CDLL(filename)
    def bind(name,result,*args):
        fn=getattr(lib,"tox_"+name)
        fn.restype=result
        fn.argtypes=list(args)
    for name in ("address_size","public_key_size","max_message_length","max_custom_packet_size","version_major","version_minor"):
        bind(name,UINT)
    if (lib.tox_version_major()!=0 or lib.tox_version_minor()!=2 or lib.tox_address_size()!=38 or
        lib.tox_public_key_size()!=32):raise PeerError("version")
    bind("options_new",PTR,ERR)
    bind("options_free",None,PTR)
    for key in ("ipv6_enabled","udp_enabled","local_discovery_enabled","hole_punching_enabled"):
        bind("options_set_"+key,None,PTR,c.c_bool)
    bind("options_set_savedata_type",None,PTR,c.c_int)
    bind("options_set_savedata_data",c.c_bool,PTR,PTR,SIZE)
    bind("new",PTR,PTR,ERR)
    bind("kill",None,PTR)
    bind("iterate",None,PTR,PTR)
    bind("iteration_interval",UINT,PTR)
    bind("get_savedata_size",SIZE,PTR)
    bind("get_savedata",None,PTR,PTR)
    bind("self_get_address",None,PTR,PTR)
    bind("self_get_dht_id",None,PTR,PTR)
    bind("self_get_udp_port",c.c_uint16,PTR,ERR)
    bind("self_set_name",c.c_bool,PTR,PTR,SIZE,ERR)
    bind("self_set_status",None,PTR,c.c_int)
    bind("self_get_connection_status",c.c_int,PTR)
    bind("self_get_friend_list_size",SIZE,PTR)
    bind("self_get_friend_list",None,PTR,PTR)
    bind("friend_get_public_key",c.c_bool,PTR,UINT,PTR,ERR)
    bind("friend_get_name_size",SIZE,PTR,UINT,ERR)
    bind("friend_get_name",c.c_bool,PTR,UINT,PTR,ERR)
    bind("friend_get_connection_status",c.c_int,PTR,UINT,ERR)
    bind("friend_add",UINT,PTR,PTR,PTR,SIZE,ERR)
    bind("friend_add_norequest",UINT,PTR,PTR,ERR)
    bind("friend_delete",c.c_bool,PTR,UINT,ERR)
    bind("friend_send_message",UINT,PTR,UINT,c.c_int,PTR,SIZE,ERR)
    bind("friend_send_lossless_packet",c.c_bool,PTR,UINT,PTR,SIZE,ERR)
    for name in ("bootstrap","add_tcp_relay"):bind(name,c.c_bool,PTR,c.c_char_p,c.c_uint16,PTR,ERR)
    for kind in ("friend_request","friend_connection_status","friend_message","friend_read_receipt","friend_lossless_packet"):
        bind("callback_"+kind,None,PTR,PTR)
    return lib


class Peer:
    def __init__(self,saved=b"", *, online=False, filename=LIBRARY):
        self.online=online
        self.lib=lib=api(filename)
        self.events=[]
        self.callbacks=[]
        self.handle=None
        self.peers={}
        self.numbers={}
        error=c.c_int()
        options=lib.tox_options_new(c.byref(error))
        if not options or error.value:raise PeerError("memory")
        try:
            lib.tox_options_set_ipv6_enabled(options,False)
            lib.tox_options_set_udp_enabled(options,online)
            lib.tox_options_set_hole_punching_enabled(options,online)
            lib.tox_options_set_local_discovery_enabled(options,False)
            if saved:
                if not isinstance(saved,bytes) or len(saved)>16*1024**2:raise PeerError("identity")
                lib.tox_options_set_savedata_type(options,1)
                if not lib.tox_options_set_savedata_data(options,saved,len(saved)):raise PeerError("identity")
            self.handle=lib.tox_new(options,c.byref(error))
        finally:lib.tox_options_free(options)
        if error.value or not self.handle:
            self.close()
            raise PeerError("identity")
        for name,types,callback in (
                ("friend_request",(PTR,PTR,SIZE),self.invite),
                ("friend_message",(UINT,c.c_int,PTR,SIZE),self.message),
                ("friend_connection_status",(UINT,c.c_int),self.connected),
                ("friend_read_receipt",(UINT,UINT),self.received),
                ("friend_lossless_packet",(UINT,PTR,SIZE),self.activity)):
            cb=c.CFUNCTYPE(None,PTR,*types,PTR)(callback)
            self.callbacks.append(cb)
            getattr(lib,"tox_callback_"+name)(self.handle,cb)
        self.refresh()

    def refresh(self):
        lib,p=self.lib,self.handle
        count=lib.tox_self_get_friend_list_size(p)
        if count>5000:raise PeerError("limit")
        array=(UINT*count)()
        if count:lib.tox_self_get_friend_list(p,array)
        result={}
        for index in array:
            key=c.create_string_buffer(32)
            if lib.tox_friend_get_public_key(p,index,key,None):
                result[index]=key.raw.hex().upper()
        self.peers=result
        self.numbers={key:index for index,key in result.items()}

    def close(self):
        if self.handle:
            self.lib.tox_kill(self.handle)
            self.handle=None
            self.callbacks.clear()

    def __enter__(self):return self
    def __exit__(self,*_):self.close()

    @property
    def address(self):
        buf=c.create_string_buffer(38)
        self.lib.tox_self_get_address(self.handle,buf)
        return buf.raw.hex().upper()

    @property
    def status(self):return self.lib.tox_self_get_connection_status(self.handle)

    def identity(self):
        size=self.lib.tox_get_savedata_size(self.handle)
        if not 0<size<=16*1024**2:raise PeerError("identity")
        raw=c.create_string_buffer(size)
        self.lib.tox_get_savedata(self.handle,raw)
        return raw.raw

    def name(self,value,status="available"):
        data=safe(value,28).encode()
        if not data or not self.lib.tox_self_set_name(self.handle,data,len(data),None):raise PeerError("name")
        self.lib.tox_self_set_status(self.handle,{"away":1,"busy":2}.get(status,0))

    def bootstrap(self,nodes):
        if not self.online:raise PeerError("offline")
        connected=0
        for host,port,public,relays in secrets.SystemRandom().sample(nodes,min(6,len(nodes))):
            if not KEY.fullmatch(public) or not 0<port<65536:continue
            address=str(ipaddress.ip_address(host)).encode()
            raw=bytes.fromhex(public)
            if self.lib.tox_bootstrap(self.handle,address,port,raw,None):connected+=1
            for tcp in relays[:2]:self.lib.tox_add_tcp_relay(self.handle,address,tcp,raw,None)
        if not connected:raise PeerError("network")

    def loopback(self):
        if not self.online:raise PeerError("offline")
        dht=c.create_string_buffer(32)
        self.lib.tox_self_get_dht_id(self.handle,dht)
        return ("127.0.0.1",self.lib.tox_self_get_udp_port(self.handle,None),dht.raw.hex().upper(),[])

    def tick(self):
        if not self.online:return []
        self.lib.tox_iterate(self.handle,None)
        events,self.events=self.events,[]
        return events

    @property
    def delay(self):
        return min(.25,max(.01,self.lib.tox_iteration_interval(self.handle)/1000))

    def invite(self,p,key,data,length,user):
        if length<=1400:
            who=c.string_at(key,32).hex().upper()
            self.events.append(("invite",who,safe(c.string_at(data,length).decode(errors="replace"),160)))

    def message(self,p,index,kind,data,length,user):
        if index in self.peers and length<=self.lib.tox_max_message_length():
            value=safe(c.string_at(data,length).decode(errors="replace"),1024)
            if value:self.events.append(("message",self.peers[index],value))

    def connected(self,p,index,status,user):
        if index in self.peers:self.events.append(("connection",self.peers[index],bool(status)))

    def received(self,p,index,number,user):
        if index in self.peers:self.events.append(("delivered",self.peers[index],int(number)))

    def activity(self,p,index,data,length,user):
        if index not in self.peers or not 0<length<=self.lib.tox_max_custom_packet_size():return
        raw=c.string_at(data,length)
        if not raw.startswith(PACKET):return
        try:doc=json.loads(raw[len(PACKET):])
        except (RecursionError,ValueError):return
        if isinstance(doc,dict):self.events.append(("profile",self.peers[index],doc))

    def add(self,address,hello):
        addr="".join(address.split()).upper()
        if (not ADDRESS.fullmatch(addr) or addr[:64]==self.address[:64] or not self.online
                or len(self.peers)>=500):raise PeerError("address")
        message=safe(hello,120).encode() or b"QuickGaming"
        error=c.c_int()
        self.lib.tox_friend_add(self.handle,bytes.fromhex(addr),message,len(message),c.byref(error))
        if error.value:raise PeerError("address")
        self.refresh()
        return addr[:64]

    def accept(self,key):
        if not KEY.fullmatch(key) or len(self.peers)>=500:raise PeerError("address")
        error=c.c_int()
        self.lib.tox_friend_add_norequest(self.handle,bytes.fromhex(key),c.byref(error))
        if error.value:raise PeerError("address")
        self.refresh()

    def remove(self,key):
        if key in self.numbers:self.lib.tox_friend_delete(self.handle,self.numbers[key],None)
        self.refresh()

    def active(self,key):
        return key in self.numbers and self.lib.tox_friend_get_connection_status(self.handle,self.numbers[key],None)>0

    def friend_name(self,key):
        if key not in self.numbers:return ""
        number=self.numbers[key]
        size=self.lib.tox_friend_get_name_size(self.handle,number,None)
        if not 0<size<=128:return ""
        buf=c.create_string_buffer(size)
        if self.lib.tox_friend_get_name(self.handle,number,buf,None):return safe(buf.raw.decode(errors="replace"),28)
        return ""

    def send(self,key,value):
        if not self.active(key):raise PeerError("offline")
        raw=value.encode()
        if not 0<len(raw)<=self.lib.tox_max_message_length():raise PeerError("message")
        error=c.c_int()
        number=self.lib.tox_friend_send_message(self.handle,self.numbers[key],0,raw,len(raw),c.byref(error))
        if error.value:raise PeerError("offline")
        return number

    def share(self,key,document):
        if not self.active(key):return False
        raw=PACKET+json.dumps(document,ensure_ascii=False,separators=(",",":")).encode()
        if len(raw)>self.lib.tox_max_custom_packet_size():return False
        return bool(self.lib.tox_friend_send_lossless_packet(self.handle,self.numbers[key],raw,len(raw),None))
