"""Resolve missing web-media artwork from the owning browser, never its cookies.

Chromium/Gecko derivatives share their respective favicon database formats.
Queries are bounded, read-only, and tied to the MPRIS owner's profile. No polling.
"""
from pathlib import Path
from contextlib import closing
from urllib.parse import urlsplit
import hashlib,io,json,os,re,sqlite3,sys,time
from PIL import Image


def origin(value):
 try:
  p=urlsplit(str(value));host=p.hostname
  if p.scheme not in ('http','https') or not host or p.username or p.password:return ''
  return p.scheme+'://'+p.netloc.lower()
 except ValueError:return ''


def query(path,sql,args=()):
 if not path.is_file():return []
 # Chromium may hold an exclusive lock. Immutable reads use its last committed
 # checkpoint without touching WAL/SHM files or copying the user's database.
 for mode in ('mode=ro','immutable=1'):
  try:
   with closing(sqlite3.connect(path.as_uri()+'?'+mode,uri=True,timeout=.05)) as db:
    deadline=time.monotonic()+.12
    db.set_progress_handler(lambda:time.monotonic()>deadline,1000)
    return db.execute(sql,args).fetchall()
  except sqlite3.Error:continue
 return []


def flag(args,name):
 for i,arg in enumerate(args):
  if arg.startswith(name+'='):return arg.split('=',1)[1]
  if arg==name and i+1<len(args):return args[i+1]
 return ''


def profiles(home,args,identity,desktop,executable,config_root=None):
 home=Path(home);config=Path(config_root or os.environ.get('XDG_CONFIG_HOME',str(home/'.config')))
 custom=flag(args,'--user-data-dir');gecko=flag(args,'-profile') or flag(args,'--profile')
 if custom:roots=[Path(custom).expanduser()]
 elif gecko:return [Path(gecko).expanduser()]
 else:
  names=' '.join((identity,desktop,executable)).lower()
  families={
   'ardia':['ardia'],'brave':['BraveSoftware/Brave-Browser','BraveSoftware/Brave-Browser-Beta','BraveSoftware/Brave-Browser-Nightly'],
   'chrome':['google-chrome','google-chrome-beta','google-chrome-unstable'],
   'chromium':['chromium'],'vivaldi':['vivaldi','vivaldi-snapshot'],
   'edge':['microsoft-edge','microsoft-edge-beta','microsoft-edge-dev'],
   'opera':['opera','opera-beta','opera-developer'],'thorium':['thorium'],'helium':['helium'],
   'firefox':['mozilla/firefox'],'zen':['zen'],'floorp':['floorp'],'librewolf':['librewolf']}
  locations=[value for key,values in families.items() if key in names for value in values]
  # Engine derivatives need no per-product code when their config directory
  # follows DesktopEntry or the executable's name.
  for name in (desktop,executable,identity.lower()):
   name=name.removesuffix('.desktop')
   if re.fullmatch(r'[A-Za-z0-9_.-]{2,80}',name):locations.append(name)
  roots=[config/p for p in dict.fromkeys(locations)]
  for key,path in [('firefox','.mozilla/firefox'),('zen','.zen'),('floorp','.floorp'),('librewolf','.librewolf')]:
   if key in names:roots.append(home/path)
  appid=next((a.split('=',1)[1] for a in args if a.startswith('--flatpak-id=')),None)
  if appid:
   roots.extend(home/'.var/app'/appid/'config'/p for p in locations)
   roots.extend(home/'.var/app'/appid/p for p in ['.mozilla/firefox','.zen','.floorp','.librewolf'] if any(key in names for key in ['firefox','zen','floorp','librewolf']))
 result=[];selected=flag(args,'--profile-directory')
 for root in roots:
  children=[root/selected] if selected else [root,root/'Default',*sorted(root.glob('Profile *'))[:16],*sorted(root.glob('*.default*'))[:16]]
  # Firefox profiles need not have a .default suffix.
  if (root/'profiles.ini').is_file():
   import configparser
   ini=configparser.ConfigParser(interpolation=None)
   try:
    ini.read(root/'profiles.ini')
    for section in ini.sections():
     path=ini.get(section,'Path',fallback='')
     if path:children.append(root/path if ini.get(section,'IsRelative',fallback='1')=='1' else Path(path))
   except (OSError,configparser.Error):pass
  for child in children:
   if child not in result and ((child/'Favicons').is_file() or (child/'favicons.sqlite').is_file()):result.append(child)
 return result[:32]


def lookup(profile,title,url):
 site=origin(url);urls=[url] if site else []
 chromium=(profile/'Favicons').is_file()
 if not site and len(title.strip())>=4:
  history=profile/('History' if chromium else 'places.sqlite')
  table='urls' if chromium else 'moz_places';visited='last_visit_time' if chromium else 'last_visit_date'
  found=query(history,f'SELECT url FROM {table} WHERE title=? COLLATE NOCASE ORDER BY {visited} DESC LIMIT 8',(title,))
  if not found:
   found=query(history,f'SELECT url FROM {table} WHERE instr(lower(title),lower(?))>0 ORDER BY {visited} DESC LIMIT 8',(title,))
  # Never take a different site's icon just because it reuses a song title.
  sites={origin(row[0]) for row in found if origin(row[0])}
  if len(sites)==1:site=sites.pop();urls=[row[0] for row in found if origin(row[0])==site]
 if not site:return b''
 db=profile/('Favicons' if chromium else 'favicons.sqlite')
 if chromium:
  sql='SELECT b.image_data FROM icon_mapping m JOIN favicon_bitmaps b ON b.icon_id=m.icon_id WHERE m.page_url=? ORDER BY b.width*b.height DESC LIMIT 1'
  for page in urls:
   found=query(db,sql,(page,))
   if found:return found[0][0]
  found=query(db,'SELECT b.image_data FROM icon_mapping m JOIN favicon_bitmaps b ON b.icon_id=m.icon_id WHERE m.page_url LIKE ? ESCAPE "!" ORDER BY b.width*b.height DESC LIMIT 1',(site.replace('!','!!').replace('%','!%').replace('_','!_')+'/%',))
 else:
  sql='SELECT i.data FROM moz_pages_w_icons p JOIN moz_icons_to_pages m ON m.page_id=p.id JOIN moz_icons i ON i.id=m.icon_id WHERE p.page_url=? ORDER BY i.width DESC LIMIT 1'
  for page in urls:
   found=query(db,sql,(page,))
   if found:return found[0][0]
  found=query(db,'SELECT i.data FROM moz_pages_w_icons p JOIN moz_icons_to_pages m ON m.page_id=p.id JOIN moz_icons i ON i.id=m.icon_id WHERE p.page_url LIKE ? ESCAPE "!" ORDER BY i.width DESC LIMIT 1',(site.replace('!','!!').replace('%','!%').replace('_','!_')+'/%',))
 return found[0][0] if found else b''


def save_png(data,cache):
 if not data or len(data)>2*1024*1024:return ''
 try:
  with Image.open(io.BytesIO(data)) as image:
   if image.width*image.height>4*1024*1024:return ''
   image.load();image=image.convert('RGBA');image.thumbnail((256,256),Image.Resampling.LANCZOS)
   cache.mkdir(parents=True,exist_ok=True,mode=0o700)
   path=cache/(hashlib.sha256(data).hexdigest()+'.png')
   if not path.exists():
    tmp=path.with_suffix('.tmp');image.save(tmp,format='PNG');tmp.chmod(0o600);tmp.replace(path)
   for old in sorted(cache.glob('*.png'),key=lambda p:p.stat().st_mtime,reverse=True)[64:]:old.unlink(missing_ok=True)
   return path.as_uri()
 except (OSError,ValueError,Image.DecompressionBombError):return ''


def fetch_origin_icon(url):
 # A browser that exposes the site URL needs no profile-specific integration.
 # Contact only that origin, without browsing cookies, auth or third-party APIs.
 from urllib.request import Request,build_opener,HTTPRedirectHandler
 site=origin(url)
 if not site:return b''
 class SameOrigin(HTTPRedirectHandler):
  def redirect_request(self,request,fp,code,msg,headers,newurl):
   if origin(newurl)!=site:return None
   return super().redirect_request(request,fp,code,msg,headers,newurl)
 try:
  request=Request(site+'/favicon.ico',headers={'User-Agent':'Quickintosh favicon','Accept':'image/*'})
  with build_opener(SameOrigin()).open(request,timeout=1.5) as response:
   data=response.read(256*1024+1)
   return data if len(data)<=256*1024 else b''
 except Exception:return b''


def remote_icon(url,cache):
 site=origin(url)
 if not site:return ''
 cache=Path(cache);index=cache/(hashlib.sha256(site.encode()).hexdigest()+'.json')
 try:
  saved=json.loads(index.read_text())
  if time.time()-index.stat().st_mtime<86400:
   path=cache/saved['name']
   if path.parent==cache and path.is_file():return path.as_uri()
 except (OSError,ValueError,KeyError):pass
 art=save_png(fetch_origin_icon(url),cache)
 if art:
  temp=index.with_suffix('.tmp');temp.write_text(json.dumps({'name':Path(urlsplit(art).path).name}));temp.chmod(0o600);temp.replace(index)
  for old in sorted(cache.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)[64:]:old.unlink(missing_ok=True)
 return art


def resolve(bus,title,url):
 import gi
 gi.require_version('Gio','2.0')
 from gi.repository import Gio,GLib
 if not re.fullmatch(r'org\.mpris\.MediaPlayer2\.[A-Za-z0-9_.-]{1,180}',bus):return ''
 connection=Gio.bus_get_sync(Gio.BusType.SESSION,None)
 pid=connection.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetConnectionUnixProcessID',GLib.Variant('(s)',(bus,)),None,Gio.DBusCallFlags.NONE,1000,None).unpack()[0]
 props=connection.call_sync(bus,'/org/mpris/MediaPlayer2','org.freedesktop.DBus.Properties','GetAll',GLib.Variant('(s)',('org.mpris.MediaPlayer2',)),None,Gio.DBusCallFlags.NO_AUTO_START,1000,None).unpack()[0]
 proc=Path('/proc')/str(pid);args=proc.joinpath('cmdline').read_bytes().decode(errors='replace').split('\0');executable=Path(os.readlink(proc/'exe')).name
 # Flatpak's app ID identifies the sandbox's config root, not credentials.
 environment=proc.joinpath('environ').read_bytes().split(b'\0')
 appid=next((x.split(b'=',1)[1].decode() for x in environment if x.startswith(b'FLATPAK_ID=')),None)
 if appid:args.append('--flatpak-id='+appid)
 config_root=next((x.split(b'=',1)[1].decode() for x in environment if x.startswith(b'XDG_CONFIG_HOME=')),None)
 for profile in profiles(Path.home(),args,str(props.get('Identity','')),str(props.get('DesktopEntry','')),executable,config_root):
  image=lookup(profile,title,url)
  if image:return save_png(image,Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'quickintosh/media-favicons')
 return remote_icon(url,Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'quickintosh/media-favicons')

if __name__=='__main__':
 request=sys.argv[1] if len(sys.argv)>1 else ''
 try:
  bus,title,url=json.loads(request);art=resolve(bus,title,url)
 except Exception:art=''
 print(json.dumps({'request':request,'art':art}))
