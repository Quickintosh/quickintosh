"""Verify the real Trash banner reaches the content edge without glass leaks."""
from pathlib import Path
import argparse,json,os,re,shlex,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','bundle','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--scale',type=float,choices=[1,1.25,1.5],default=1)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);repo=Path(__file__).resolve().parents[1]
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,timeout=8)
 monitor=json.loads(ctl('monitors','-j'))[0]
 def scale(value):ctl('eval','hl.monitor({output='+json.dumps(monitor['name'])+',mode="'+str(monitor['width'])+'x'+str(monitor['height'])+'@60",position="'+str(monitor['x'])+'x'+str(monitor['y'])+'",scale='+str(value)+'})')
 probe=out/'layout-probe.so';flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','gtk4'],text=True));subprocess.run(['cc','-shared','-fPIC','-O2',*flags,str(repo/'tests/fixtures/finder-layout.c'),'-o',str(probe)],check=True)
 wrapper=(a.bundle/'runtime/bin/quickintosh-finder').read_text();modules=Path(re.search(r'export GIO_EXTRA_MODULES="([^:"]+)',wrapper)[1]);vfs=modules.parents[2]/'libexec/gvfsd'
 app=bus=daemon=None
 try:
  scale(a.scale)
  with tempfile.TemporaryDirectory(prefix='qi-finder-banner-') as tmp:
   home=Path(tmp);e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_DATA_HOME=tmp+'/.local/share',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache',GDK_BACKEND='wayland',GSK_RENDERER='gl',GTK_THEME='MacTahoe-Dark',GTK_A11Y='none',GSETTINGS_BACKEND='memory',GIO_USE_VFS='gvfs',GIO_EXTRA_MODULES=str(modules),QI_LAYOUT_DUMP=str(out/'tree.txt'),DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
   # Use the profile's installed GTK palette, just like the user's launcher;
   # forcing GTK_THEME changes AdwBanner's material and is not this regression.
   for key in ['DISPLAY','LD_PRELOAD','GDK_SCALE','QT_SCALE_FACTOR','GTK_THEME']:e.pop(key,None)
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
   sample=home/'Sample.txt';sample.write_text('recoverable banner fixture');subprocess.run(['gio','trash',str(sample)],env=dict(e,GIO_USE_VFS='local'),check=True)
   with (out/'profile.log').open('w') as log:subprocess.run([str(a.bundle/'runtime/bin/quickintosh-desktop-profile'),'enter'],env=e,stdout=log,stderr=log,check=True)
   with (out/'gvfs.log').open('w') as log:daemon=subprocess.Popen([str(vfs),'--no-fuse'],env=e,stdout=log,stderr=log)
   e['LD_PRELOAD']=str(probe)
   with (out/'finder.log').open('w') as log:app=subprocess.Popen([str(a.bundle/'runtime/bin/quickintosh-finder'),'trash:///'],env=e,stdout=log,stderr=log)
   w=None
   for _ in range(200):
    assert app.poll() is None,(out/'finder.log').read_text()
    w=next((c for c in json.loads(ctl('clients','-j')) if 'nautilus' in c.get('class','').lower()),None)
    if w and (out/'tree.txt').exists() and 'AdwBanner' in (out/'tree.txt').read_text():break
    time.sleep(.1)
   assert w;sel=json.dumps('address:'+w['address']);ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+sel+'}));hl.dispatch(hl.dsp.focus({window='+sel+'}))')
   records=[]
   for name,width,height in [('normal',1060,700),('narrow',760,600),('maximized',0,0)]:
    if width:ctl('eval','hl.dispatch(hl.dsp.window.resize({x='+str(width)+',y='+str(height)+',window='+sel+'}))')
    else:ctl('eval','hl.dispatch(hl.dsp.window.fullscreen_state({internal=1,client=0,action="set",layout_aware=false,window='+sel+'}))')
    time.sleep(.8);command=out/'tree.txt.command';image=out/'tree.txt.png';image.unlink(missing_ok=True);deadline=time.monotonic()+8
    while not image.exists() and time.monotonic()<deadline:
     if not command.exists():command.write_text('frame')
     time.sleep(.1)
    assert image.exists(),(out/'finder.log').read_text();time.sleep(.1);text=(out/'tree.txt').read_text()
    def bounds(kind,suffix=''):
     for line in text.splitlines():
      m=re.search(r'\b'+kind+r' (-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+) visible=1',line)
      if m and float(m[4])>0 and suffix in line:return [round(float(x)) for x in m.groups()]
     raise AssertionError(kind+' '+suffix)
    x,y,bw,bh=bounds('AdwBanner');cx,cy,cw,ch=bounds('AdwBin','.content-pane');vx,vy,vw,vh=bounds('NautilusGridView');assert x==cx and bw==cw and vy>=y+bh,(x,cx,bw,cw,vy,y,bh)
    im=Image.open(out/'tree.txt.png').convert('RGBA');im.save(out/(name+'.png'));reference=im.getpixel((x+20,y+bh//2));assert reference!=(36,36,36,255),(name,'banner was not visibly painted');assert all(im.getpixel((xx,y+bh//2))==reference for xx in range(x,x+20)),(name,'clipped left banner edge')
    sx,sy,sw,sh=bounds('AdwBin','.sidebar-pane')
    assert sx+sw==x,(name,'gap between glass and banner',sx+sw,x)
    assert all(im.getpixel(pt)==(36,36,36,255) for pt in [(sx,0),(sx+sw-1,0),(sx,im.height-1),(sx+sw-1,im.height-1)]),(name,'frame corner leak')
    assert (home/'.local/share/Trash/files/Sample.txt').read_text()=='recoverable banner fixture'
    records.append(dict(case=name,scale=a.scale,banner=[x,y,bw,bh],fileView=[vx,vy,vw,vh],edge=reference))
   (out/'result.json').write_text(json.dumps(records,indent=2));log=(out/'finder.log').read_text();assert 'Gtk-CRITICAL' not in log and 'Theme parser error' not in log,log
   print('PASS actual nonempty Trash: flush left banner, reserved toolbar/banner height, intact gray corners and preserved items, normal/narrow/maximized at scale '+str(a.scale))
 finally:
  for proc in [app,daemon,bus]:
   if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
  scale(monitor['scale'])

if __name__=='__main__':main()
