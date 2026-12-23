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


def lookup(profile,title,url,sites=None):
 site=origin(url);urls=[url] if site else []
 chromium=(profile/'Favicons').is_file()
 if not site and len(title.strip())>=4:
  history=profile/('History' if chromium else 'places.sqlite')
  table='urls' if chromium else 'moz_places';visited='last_visit_time' if chromium else 'last_visit_date'
  found=query(history,f'SELECT url FROM {table} WHERE title=? COLLATE NOCASE ORDER BY {visited} DESC LIMIT 8',(title,))
  if not found:
   found=query(history,f'SELECT url FROM {table} WHERE instr(lower(title),lower(?))>0 ORDER BY {visited} DESC LIMIT 8',(title,))
  # Never take a different site's icon just because it reuses a song title.
  matches={origin(row[0]) for row in found if origin(row[0])}
  if len(matches)==1:site=matches.pop();urls=[row[0] for row in found if origin(row[0])==site]
 if not site:return b''
 if sites is not None:sites.append(site)
 db=profile/('Favicons' if chromium else 'favicons.sqlite')
 pattern=site.replace('!','!!').replace('%','!%').replace('_','!_')+'/%'
 if chromium:
  found=query(db,'SELECT b.image_data FROM icon_mapping m JOIN favicon_bitmaps b ON b.icon_id=m.icon_id WHERE m.page_url LIKE ? ESCAPE "!" ORDER BY b.width*b.height DESC LIMIT 8',(pattern,))
 else:
  found=query(db,'SELECT i.data FROM moz_pages_w_icons p JOIN moz_icons_to_pages m ON m.page_id=p.id JOIN moz_icons i ON i.id=m.icon_id WHERE p.page_url LIKE ? ESCAPE "!" ORDER BY i.width DESC LIMIT 8',(pattern,))
 return max((row[0] for row in found),key=image_quality,default=b'')


def image_quality(data):
 try:
  if not data or len(data)>2*1024*1024:return 0
  with Image.open(io.BytesIO(data)) as image:return min(image.size)
 except (OSError,ValueError,Image.DecompressionBombError):return 0


def save_png(data,cache):
 if not data or len(data)>2*1024*1024:return ''
 try:
  with Image.open(io.BytesIO(data)) as image:
   if image.width*image.height>4*1024*1024:return ''
   image.load();image=image.convert('RGBA')
   # Favicon artwork must remain contained, never cropped like an album cover.
   image.thumbnail((224,224),Image.Resampling.LANCZOS)
   if max(image.size)<224:
    ratio=224/max(image.size);image=image.resize((max(1,round(image.width*ratio)),max(1,round(image.height*ratio))),Image.Resampling.LANCZOS)
   canvas=Image.new('RGBA',(256,256));canvas.alpha_composite(image,((256-image.width)//2,(256-image.height)//2));image=canvas
   cache.mkdir(parents=True,exist_ok=True,mode=0o700)
   path=cache/(hashlib.sha256(b'contained-v2'+data).hexdigest()+'.png')
   if not path.exists():
    tmp=path.with_suffix('.tmp');image.save(tmp,format='PNG');tmp.chmod(0o600);tmp.replace(path)
   for old in sorted(cache.glob('*.png'),key=lambda p:p.stat().st_mtime,reverse=True)[64:]:old.unlink(missing_ok=True)
   return path.as_uri()
 except (OSError,ValueError,Image.DecompressionBombError):return ''


def fetch_origin_icon(url):
 # Prefer the site's larger published touch/manifest icons over its 16px tab icon.
 from urllib.request import Request,build_opener,HTTPRedirectHandler
 from urllib.parse import urljoin
 from html.parser import HTMLParser
 site=origin(url)
 if not site:return b''
 class SameOrigin(HTTPRedirectHandler):
  def redirect_request(self,request,fp,code,msg,headers,newurl):
   if origin(newurl)!=site:return None
   return super().redirect_request(request,fp,code,msg,headers,newurl)
 opener=build_opener(SameOrigin());deadline=time.monotonic()+4
 def fetch(target,limit):
  if origin(target)!=site or time.monotonic()>=deadline:return b''
  try:
   request=Request(target,headers={'User-Agent':'Quickintosh favicon','Accept':'image/*,text/html;q=0.5'})
   with opener.open(request,timeout=min(1.2,max(.1,deadline-time.monotonic()))) as response:
    data=response.read(limit+1);return data if len(data)<=limit else b''
  except Exception:return b''
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.icons=[];self.manifest=''
  def handle_starttag(self,tag,attrs):
   if tag!='link':return
   a=dict(attrs);rel=a.get('rel','').lower().split();target=urljoin(site+'/',a.get('href',''))
   if origin(target)!=site:return
   if 'manifest' in rel:self.manifest=target
   if any(r in rel for r in ['icon','apple-touch-icon','apple-touch-icon-precomposed']):
    try:size=max(int(n.split('x')[0]) for n in a.get('sizes','0').split())
    except ValueError:size=0
    self.icons.append((size or (180 if 'apple-touch-icon' in rel else 0),target))
 links=Links()
 try:links.feed(fetch(site+'/',384*1024).decode('utf-8',errors='replace'))
 except Exception:pass
 if links.manifest:
  try:
   manifest=json.loads(fetch(links.manifest,128*1024));base=links.manifest
   for entry in manifest.get('icons',[])[:16]:
    target=urljoin(base,entry.get('src',''))
    if origin(target)!=site:continue
    try:size=max(int(n.split('x')[0]) for n in entry.get('sizes','0').split())
    except ValueError:size=0
    links.icons.append((size,target))
  except (ValueError,TypeError,AttributeError):pass
 candidates=sorted(links.icons,reverse=True)+[(180,site+'/apple-touch-icon.png'),(32,site+'/favicon.ico')]
 best=b'';visited=set()
 for _,target in candidates[:6]:
  if target in visited:continue
  visited.add(target);data=fetch(target,512*1024)
  if image_quality(data)>image_quality(best):best=data
  if image_quality(best)>=256:break
 return best


def remote_icon(url,cache):
 site=origin(url)
 if not site:return ''
 cache=Path(cache);index=cache/(hashlib.sha256(('hires-v2:'+site).encode()).hexdigest()+'.json')
 try:
  saved=json.loads(index.read_text())
  if time.time()-index.stat().st_mtime<86400:
   path=cache/saved['name']
   if path.parent==cache and path.is_file():return path.as_uri()
 except (OSError,ValueError,KeyError):pass
 data=fetch_origin_icon(url);art=save_png(data,cache)
 if art:
  temp=index.with_suffix('.tmp');temp.write_text(json.dumps({'name':Path(urlsplit(art).path).name,'quality':image_quality(data)}));temp.chmod(0o600);temp.replace(index)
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
 cache=Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'quickintosh/media-favicons'
 candidates=[];sites=[]
 for profile in profiles(Path.home(),args,str(props.get('Identity','')),str(props.get('DesktopEntry','')),executable,config_root):
  image=lookup(profile,title,url,sites)
  if image:candidates.append(image)
 best=max(candidates,key=image_quality,default=b'')
 if image_quality(best)>=128:return save_png(best,cache)
 site=origin(url) or (sites[0] if len(set(sites))==1 else '')
 remote=remote_icon(site,cache) if site else ''
 if remote:
  try:
   # Normalized remote icons include 16px padding; assess original resolution
   # before save through the cache entry, which records source dimensions.
   index=cache/(hashlib.sha256(('hires-v2:'+site).encode()).hexdigest()+'.json')
   if json.loads(index.read_text()).get('quality',0)>image_quality(best):return remote
  except (OSError,ValueError):pass
 return save_png(best,cache) if best else remote

if __name__=='__main__':
 request=sys.argv[1] if len(sys.argv)>1 else ''
 try:
  bus,title,url=json.loads(request);art=resolve(bus,title,url)
 except Exception:art=''
 print(json.dumps({'request':request,'art':art}))
