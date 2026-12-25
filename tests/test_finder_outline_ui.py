"""Measure every native GTK drop-outline edge without sacrificing glass/corners."""
from pathlib import Path
import argparse,json,os,re,select,shlex,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','bundle','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--scale',type=float,choices=[1,1.25,1.5],default=1);p.add_argument('--stylesheet',type=Path);p.add_argument('--pointer',type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);repo=Path(__file__).resolve().parents[1];e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 for key in ['QT_SCALE_FACTOR','GDK_SCALE','GDK_DPI_SCALE','DISPLAY']:e.pop(key,None)
 probe=out/'layout-probe.so';flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','gtk4'],text=True));subprocess.run(['cc','-shared','-fPIC','-O2',*flags,str(repo/'tests/fixtures/finder-layout.c'),'-o',str(probe)],check=True)
 original=json.loads(subprocess.check_output(['hyprctl','monitors','-j'],env=e,text=True))[0]
 def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,stderr=subprocess.STDOUT,timeout=8)
 def monitor(scale):ctl('eval','hl.monitor({output='+json.dumps(original['name'])+',mode="'+str(original['width'])+'x'+str(original['height'])+'@60",position="'+str(original['x'])+'x'+str(original['y'])+'",scale='+str(scale)+'})')
 app=bus=pointer=None;records=[]
 try:
  monitor(a.scale)
  with tempfile.TemporaryDirectory(prefix='qi-finder-outline-') as tmp:
   home=Path(tmp);folder=home/'Files';folder.mkdir()
   for name in ['Desktop','Documents','Downloads','Pictures','Music','Videos']+[f'Folder{i:02}' for i in range(60)]:(folder/name).mkdir()
   e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_DATA_HOME=tmp+'/.local/share',XDG_CACHE_HOME=tmp+'/.cache',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',GSETTINGS_BACKEND='memory',GIO_USE_VFS='local',GDK_BACKEND='wayland',GSK_RENDERER='gl',GTK_THEME='MacTahoe-Dark',GTK_A11Y='none',QI_LAYOUT_DUMP=str(out/'tree.txt'))
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
   with (out/'profile.log').open('w') as f:subprocess.run([str(a.bundle/'runtime/bin/quickintosh-desktop-profile'),'enter'],env=e,check=True,stdout=f,stderr=f,timeout=40)
   css=home/'.config/gtk-4.0/quickintosh-live.css';compiledCSS=css.read_text()
   if a.stylesheet:
    assets=re.search(r'url\("([^\"]+)/titlebutton-close-dark.png',compiledCSS).group(1);css.write_text(a.stylesheet.read_text().replace('@FINDER_WINDOW_ASSETS@',assets))
   e['LD_PRELOAD']=str(probe)
   with (out/'finder.log').open('w') as f:app=subprocess.Popen([str(a.bundle/'runtime/bin/quickintosh-finder'),str(folder)],env=e,stdout=f,stderr=f)
   def window():return next((c for c in json.loads(ctl('clients','-j')) if 'nautilus' in c.get('class','').lower()),None)
   deadline=time.monotonic()+25;w=None
   while time.monotonic()<deadline:
    assert app.poll() is None,(out/'finder.log').read_text()[-4000:]
    w=window()
    if w:break
    time.sleep(.1)
   assert w;selector=json.dumps('address:'+w['address']);ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));hl.dispatch(hl.dsp.focus({window='+selector+'}))');time.sleep(1)
   def command(name):
    path=out/'tree.txt.command';path.write_text(name);end=time.monotonic()+6
    while path.exists() and time.monotonic()<end:time.sleep(.05)
    assert not path.exists(),name
    time.sleep(.3)
   def bounds(kind):
    for line in (out/'tree.txt').read_text().splitlines():
     m=re.search(r'\b'+kind+r' (-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+) visible=1',line)
     if m and float(m[3])>0:return [float(x) for x in m.groups()]
    raise AssertionError(kind)
   def capture(label,require_outline=True):
    picture=out/'tree.txt.png';picture.unlink(missing_ok=True);command('frame');end=time.monotonic()+6
    while not picture.exists() and time.monotonic()<end:time.sleep(.05)
    time.sleep(.1);im=Image.open(picture).convert('RGBA');im.save(out/(label+'.png'));x,y,width,height=map(round,bounds('NautilusGridView'))
    def blue(px,py):
     r,g,b,alpha=im.getpixel((px,py));return b-r>55 and g-r>15 and b>100 and alpha>200
    rows=range(y+20,y+height-20);columns=range(x+20,x+width-20)
    coverage={
     'left':sum(any(blue(px,py) for px in range(x+1,x+8)) for py in rows)/len(rows),
     'right':sum(any(blue(px,py) for px in range(x+width-8,x+width-1)) for py in rows)/len(rows),
     'top':sum(any(blue(px,py) for py in range(y+1,y+8)) for px in columns)/len(columns),
     'bottom':sum(any(blue(px,py) for py in range(y+height-8,y+height-1)) for px in columns)/len(columns)}
    if require_outline:assert min(coverage.values())>.99,(label,coverage)
    cornerCounts=[]
    if require_outline:
     for right,bottom in [(False,False),(True,False),(False,True),(True,True)]:
      count=sum(blue(x+width-1-dx if right else x+dx,y+height-1-dy if bottom else y+dy) for dx in range(16) for dy in range(16));cornerCounts.append(count);assert 5<count<128,(label,cornerCounts)
      assert not blue(x+width-3 if right else x+2,y+height-3 if bottom else y+2),(label,'square outline corner')
    pane=next(line for line in (out/'tree.txt').read_text().splitlines() if 'AdwBin ' in line and '.sidebar-pane' in line)
    sx,sy,sw,sh=[float(v) for v in re.search(r'AdwBin (-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)',pane).groups()]
    points=[(round(sx),0),(round(sx+sw+5),0),(round(sx),im.height-1),(round(sx+sw+5),im.height-1)];corners=[im.getpixel(p) for p in points];assert all(c==(36,36,36,255) for c in corners),(label,points,corners)
    glass=im.getpixel((round(sx+sw/2),round(im.height*.6)));assert 0<glass[3]<220,(label,glass)
    records.append(dict(case=label,scale=a.scale,view=[x,y,width,height],edges=coverage,outlineCorners=cornerCounts,frameCorners=corners,glass=glass))
   for label,width,height in [('normal',1060,700),('narrow',760,600),('maximized',0,0)]:
    if width:ctl('eval','hl.dispatch(hl.dsp.window.resize({x='+str(width)+',y='+str(height)+',window='+selector+'}))')
    else:ctl('eval','hl.dispatch(hl.dsp.window.fullscreen_state({internal=1,client=0,action="set",layout_aware=false,window='+selector+'}))')
    time.sleep(.8);command('drop');capture(label+'-drop');command('select-scroll');capture(label+'-selected-scrolled');command('undrop');capture(label+'-focus',False)
   # Real Wayland DND on the normal-size window, cancelled over empty desktop.
   ctl('eval','hl.dispatch(hl.dsp.window.fullscreen_state({internal=0,client=0,action="set",layout_aware=false,window='+selector+'}));hl.dispatch(hl.dsp.window.resize({x=1060,y=700,window='+selector+'}))');time.sleep(.8);command('scroll-top')
   pointer=subprocess.Popen([str(a.pointer)],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
   def event(text):
    pointer.stdin.write(text+'\n');pointer.stdin.flush();assert select.select([pointer.stdout],[],[],5)[0],'Pointer timed out';assert pointer.stdout.readline().strip()=='ok'
   w=window();ix,iy,iw,ih=bounds('NautilusImage');vx,vy,vw,vh=bounds('NautilusGridView')
   def point(x,y):event('at '+str(round((w['at'][0]+x)*a.scale))+' '+str(round((w['at'][1]+y)*a.scale)))
   point(ix+iw/2,iy+ih/2);event('down');time.sleep(.12)
   for step in range(1,9):point(ix+iw/2+(vx+6-ix-iw/2)*step/8,iy+ih/2+(vy+120-iy-ih/2)*step/8);time.sleep(.07)
   time.sleep(.4);command('frame');dragLine=next(line for line in (out/'tree.txt').read_text().splitlines() if 'NautilusGridView ' in line and 'visible=1' in line);assert int(re.search(r'state=(\d+)',dragLine)[1]) & 4096,dragLine;capture('native-drag')
   event('at 1 1');event('up');time.sleep(.4);capture('native-drag-cancelled',False)
   assert len(list(folder.iterdir()))==66 and all(p.is_dir() for p in folder.iterdir())
   log=(out/'finder.log').read_text();assert 'Theme parser error' not in log and 'Gtk-CRITICAL' not in log,log[-4000:]
   (out/'result.json').write_text(json.dumps(dict(cases=records,stylesheetOverride=bool(a.stylesheet)),indent=2));print('PASS native GTK full outline/four rounded corners, gray frame and translucent pane: normal/narrow/maximized, focus/selection/scroll and real cancelled Wayland DND at scale '+str(a.scale))
 finally:
  for proc in [pointer,app,bus]:
   if proc and proc.poll() is None:proc.terminate();proc.wait(timeout=5)
  monitor(original['scale'])

if __name__=='__main__':main()
