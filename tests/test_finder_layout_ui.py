"""Real Nautilus layout, zoom actions and GTK drop-state rendering on a private compositor."""
from pathlib import Path
import json,os,subprocess,tempfile,time
import argparse,re,shlex

def main():
 p=argparse.ArgumentParser(description='Inspect actual private Nautilus sidebar, drop target and zoom controls')
 for name in ['environment','bundle','output']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--verify-corners',action='store_true')
 p.add_argument('--pointer',type=Path)
 p.add_argument('--parent-gsk-debug',choices=['full-redraw'])
 p.add_argument('--stylesheet',type=Path,default=Path(__file__).resolve().parents[1]/'modules/quickintosh/finder-glass.css')
 a=p.parse_args();repo=Path(__file__).resolve().parents[1];out=a.output;out.mkdir(parents=True,exist_ok=True);bundle=a.bundle;e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 probe=out/'layout-probe.so';flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','gtk4'],text=True));subprocess.run(['cc','-shared','-fPIC','-O2',*flags,str(repo/'tests/fixtures/finder-layout.c'),'-o',str(probe)],check=True)
 with tempfile.TemporaryDirectory(prefix='qi-finder-layout-') as tmp:
  home=Path(tmp);folder=home/'Files';folder.mkdir()
  for n in ['Desktop','Documents','Downloads','Pictures','Music','Videos']:(folder/n).mkdir()
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_DATA_HOME=tmp+'/.local/share',XDG_CACHE_HOME=tmp+'/.cache',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',GSETTINGS_BACKEND='memory',GIO_USE_VFS='local',GDK_BACKEND='wayland',GSK_RENDERER='gl',GTK_THEME='MacTahoe-Dark',GTK_A11Y='none',QI_LAYOUT_DUMP=str(out/'tree.txt'));e['PATH']=str(bundle/'runtime/bin')+':'+e['PATH']
  for k in ['DISPLAY','LD_PRELOAD','LD_LIBRARY_PATH','G_DEBUG','GTK_DEBUG']:e.pop(k,None)
  e.pop('QUICKINTOSH_FINDER_PARENT_GSK_DEBUG',None)
  if a.parent_gsk_debug:e['GSK_DEBUG']=a.parent_gsk_debug
  else:e.pop('GSK_DEBUG',None)
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();app=None;keyboard=None
  def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,stderr=subprocess.STDOUT,timeout=8)
  try:
   with (out/'profile.log').open('w') as f:subprocess.run([str(bundle/'runtime/bin/quickintosh-desktop-profile'),'enter'],env=e,stdout=f,stderr=f,check=True,timeout=40)
   css=home/'.config/gtk-4.0/quickintosh-live.css';old=css.read_text()
   assets=re.search(r'url\("([^\"]+)/titlebutton-close-dark.png',old).group(1);css.write_text(a.stylesheet.read_text().replace('@FINDER_WINDOW_ASSETS@',assets))
   e['LD_PRELOAD']=str(probe)
   with (out/'finder.log').open('w') as f:app=subprocess.Popen([str(bundle/'runtime/bin/quickintosh-finder'),str(folder)],env=e,stdout=f,stderr=f)
   end=time.monotonic()+25;w=None
   while time.monotonic()<end:
    assert app.poll() is None,(out/'finder.log').read_text()[-3000:]
    w=next((c for c in json.loads(ctl('clients','-j')) if 'nautilus' in c.get('class','').lower()),None)
    if w:break
    time.sleep(.1)
   assert w,(out/'finder.log').read_text()[-3000:];sel=json.dumps('address:'+w['address']);ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+sel+'}));hl.dispatch(hl.dsp.window.resize({x=1060,y=700,window='+sel+'}));hl.dispatch(hl.dsp.focus({window='+sel+'}))');time.sleep(2)
   subprocess.run(['grim',str(out/'finder-rounded-pane.png')],env=e,check=True)
   (out/'window.json').write_text(json.dumps(w));print('READY actual private Finder',flush=True)
   def bounds(text,kind,suffix=''):
    found=[]
    for line in text.splitlines():
     m=re.search(r'\b'+kind+r' (-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+) visible=1',line)
     if m and (not suffix or suffix in line) and float(m[3])>0:found.append([float(x) for x in m.groups()])
    return found
   size=lambda text:bounds(text,'NautilusImage')[0][2]
   def command(action,done=lambda text:True):
    (out/'tree.txt.command').write_text(action);time.sleep(1);end=time.monotonic()+10
    while not done((out/'tree.txt').read_text()) and time.monotonic()<end:time.sleep(.1)
    (out/('tree-'+action+'.txt')).write_text((out/'tree.txt').read_text());subprocess.run(['grim',str(out/(action+'.png'))],env=e,check=True)
   command('drop');command('undrop')
   if a.pointer:
    # A Wayland popup requires a seat serial belonging to this surface. The
    # preceding DND test deliberately leaves the pointer on empty desktop.
    current=next(c for c in json.loads(ctl('clients','-j')) if c['address']==w['address'])
    keyboard=subprocess.Popen([str(a.pointer)],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    keyboard.stdin.write('at '+str(current['at'][0]+1020)+' '+str(current['at'][1]+28)+'\n');keyboard.stdin.flush();assert keyboard.stdout.readline().strip()=='ok';time.sleep(.3)
   command('menu',lambda text:any(row[2]>2 for row in bounds(text,'GtkButton','action=view.zoom-in')));initial=size((out/'tree-menu.txt').read_text())
   # Nautilus lays out its grid again some time after the button is pressed.
   command('plus',lambda text:size(text)>initial);command('minus',lambda text:size(text)==initial);command('closemenu');command('frame')
   before=(out/'tree-menu.txt').read_text();plus=(out/'tree-plus.txt').read_text();minus=(out/'tree-minus.txt').read_text()
   assert before.splitlines()[0]=='GSK_DEBUG='+str(a.parent_gsk_debug or '<unset>')+' parent-marker=absent',before.splitlines()[0]
   left=bounds(before,'GtkButton','action=view.zoom-out')[0];right=bounds(before,'GtkButton','action=view.zoom-in')[0]
   assert left[2:]==right[2:] and 28<=left[2]<=34 and left[3]==left[2],(left,right)
   gap=right[0]-left[0]-left[2];assert gap>=6,(left,right)
   assert size(plus)>size(before) and size(minus)==size(before),(size(before),size(plus),size(minus))
   pane=bounds(before,'AdwBin','.sidebar-pane')[0];assert pane[0]==6 and pane[1]==6 and pane[1]+pane[3]==694,pane
   cornerChecks=[]
   if a.verify_corners:
    from PIL import Image
    def check_frame(label):
     command('frame')
     image=Image.open(out/'tree.txt.png').convert('RGBA');image.save(out/(label+'-surface.png'))
     text=(out/'tree.txt').read_text();frame=bounds(text,'AdwBin','.sidebar-pane')[0]
     x,y,width,height=frame;right=round(x+width+5);bottom=image.height-1
     points=[(round(x),0),(right,0),(round(x),bottom),(right,bottom)]
     colors=[image.getpixel(point) for point in points]
     assert all(color[3]==255 for color in colors),(label,points,colors)
     assert len(set(colors))==1,(label,colors)
     middle=image.getpixel((round(x+width/2),round(image.height*.6)))
     assert 0<middle[3]<220,(label,middle)
     cornerChecks.append(dict(label=label,size=image.size,points=points,colors=colors,glass=middle))
    check_frame('normal')
    ctl('eval','hl.dispatch(hl.dsp.window.resize({x=1280,y=800,window='+sel+'}))');time.sleep(1);check_frame('resized')
    ctl('eval','hl.dispatch(hl.dsp.window.fullscreen_state({internal=1,client=0,action="set",layout_aware=false,window='+sel+'}))');time.sleep(1);check_frame('maximized')
    (out/'corner-metrics.json').write_text(json.dumps(cornerChecks,indent=2))
   (out/'metrics.json').write_text(json.dumps(dict(sidebar=pane,zoomOut=left,zoomIn=right,gap=gap,iconSizes=[size(before),size(plus),size(minus)]),indent=2))
   log=(out/'finder.log').read_text();assert 'Theme parser error' not in log and 'Gtk-CRITICAL' not in log,log
   print(f'PASS actual GTK: sidebar 6px gutter, equal square zoom buttons with {gap:g}px gap; real image allocations {size(before):g}→{size(plus):g}→{size(minus):g}; captured native drop-active state',flush=True)
  finally:
   for p in [app,keyboard,bus]:
    if p and p.poll() is None:p.terminate();p.wait(timeout=5)

if __name__=='__main__':main()
