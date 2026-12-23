"""Bounded persistent Discord image cache; downloads never block call events."""
import asyncio,hashlib,os,re,time,urllib.request
from urllib.parse import urlsplit
from pathlib import Path
def normalize_image(value):
    """Canonicalize Discord CDN renditions without accepting arbitrary hosts."""
    try:
        url=urlsplit(str(value))
        if url.scheme!='https' or url.netloc!='cdn.discordapp.com':return ''
        match=re.fullmatch(r'/((?:avatars|icons|channel-icons)/[0-9]{1,24}|guilds/[0-9]{1,24}/users/[0-9]{1,24}/avatars)/([a-zA-Z0-9_]+)\.(?:png|webp|gif|jpeg|jpg)',url.path)
        if match:return f'https://cdn.discordapp.com/{match[1]}/{match[2]}.png?size=256'
        match=re.fullmatch(r'/embed/avatars/([0-5])\.(?:png|webp)',url.path)
        if match:return 'https://cdn.discordapp.com/embed/avatars/'+match[1]+'.png?size=256'
    except (TypeError,ValueError):pass
    return ''
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
class AvatarCache:
    def __init__(self,publish,directory=None,fetch=None):
        self.root=Path(directory or Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'quickintosh/voice-images')
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.publish=publish; self.fetch=fetch or self.download
        self.checked={}; self.tasks={}; self.needed=set(); self.semaphore=asyncio.Semaphore(3)
    def paths(self,url):
        digest=hashlib.sha256(url.encode()).hexdigest()
        # Each default avatar is its own subject, unlike photo revisions.
        subject=digest if '/embed/avatars/' in url else hashlib.sha256(url.rsplit('/',1)[0].encode()).hexdigest()
        return self.root/(digest+'.png'),self.root/(subject+'.last.png')
    @staticmethod
    def complete(path):
        try:
            with path.open('rb') as f:
                if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
                size=f.seek(0,2)
                if not 57<=size<=1024*1024:return False
                f.seek(-12,2)
                return f.read(12)==b'\0\0\0\0IEND\xaeB\x60\x82'
        except OSError:return False
    def usable(self,path):
        try:stamp=path.stat().st_mtime_ns
        except OSError:return False
        if self.checked.get(path)==stamp:return True
        if not self.complete(path):return False
        self.checked[path]=stamp
        return True
    def image(self,url):
        url=normalize_image(url)
        if not url:return ''
        self.needed.add(url)
        path,last=self.paths(url)
        if self.usable(path):return path.as_uri()
        if url not in self.tasks:
            self.tasks[url]=asyncio.create_task(self.load(url))
        return last.as_uri() if self.usable(last) else ''
    @staticmethod
    def download(url):
        request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'image/png'})
        with urllib.request.build_opener(NoRedirect).open(request,timeout=5) as response:
            data=response.read(1024*1024+1)
        if len(data)>1024*1024 or not data.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Invalid avatar image')
        return data
    def write(self,path,data):
        temp=path.with_suffix('.tmp');temp.write_bytes(data);temp.chmod(0o600);temp.replace(path)
    def prune(self):
        files=sorted(self.root.glob('*.png'),key=lambda p:p.stat().st_mtime,reverse=True)
        # Retain current photos before older revisions and fallback copies.
        active={self.paths(url)[0] for url in self.needed}
        files.sort(key=lambda p:p not in active)
        total=0
        for index,path in enumerate(files):
            total+=path.stat().st_size
            if index>=256 or total>24*1024*1024:
                path.unlink(missing_ok=True)
                self.checked.pop(path,None)
    async def load(self,url):
        try:
            for delay in (0,2,5,15,30,60):
                if delay:await asyncio.sleep(delay)
                if url not in self.needed:return
                try:
                    async with self.semaphore:data=await asyncio.to_thread(self.fetch,url)
                    if not (57<=len(data)<=1024*1024 and data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'\0\0\0\0IEND\xaeB\x60\x82')):raise ValueError('Invalid image')
                    path,last=self.paths(url);self.write(path,data);self.write(last,data);self.prune()
                    self.publish();return
                except (OSError,ValueError):continue
        finally:self.tasks.pop(url,None)
