"""Drive the compiled Finder's real location/completion UI on a private display."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--keyboard',type=Path,required=True);p.add_argument('--shim',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-finder-location-') as tmp:
  home=Path(tmp);folder=home/'Files';folder.mkdir()
  for name in ['Only one','Multi alpha','Multi beta','Multi gamma']:(folder/name).mkdir()
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_DATA_HOME=tmp+'/.local/share',XDG_CACHE_HOME=tmp+'/.cache',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',GSETTINGS_BACKEND='memory',GIO_USE_VFS='local',GDK_BACKEND='wayland',GSK_RENDERER='cairo',GTK_THEME='MacTahoe-Dark',GTK_A11Y='none')
  e['PATH']=str(a.bundle/'runtime/bin')+':'+e['PATH']
  for key in ['DISPLAY','LD_PRELOAD','LD_LIBRARY_PATH','G_DEBUG','GTK_DEBUG']:e.pop(key,None)
  if a.shim:e['LD_PRELOAD']=str(a.shim)
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();app=None;keyboard=None
  def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,stderr=subprocess.STDOUT,timeout=8)
  def type_keys(*args):subprocess.run([str(a.keyboard),*args],env=e,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=10)
  def locations():return subprocess.check_output(['gdbus','call','--session','--dest','org.freedesktop.FileManager1','--object-path','/org/freedesktop/FileManager1','--method','org.freedesktop.DBus.Properties.Get','org.freedesktop.FileManager1','OpenLocations'],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def capture(name):subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=15)
  try:
   with (a.output/'profile.log').open('w') as f:subprocess.run([str(a.bundle/'runtime/bin/quickintosh-desktop-profile'),'enter'],env=e,stdout=f,stderr=f,check=True,timeout=40)
   keyboard=subprocess.Popen([str(a.keyboard),'-k','Shift_L','-s','60000'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   with (a.output/'finder.log').open('w') as f:app=subprocess.Popen([str(a.bundle/'runtime/bin/quickintosh-finder'),str(folder)],env=e,stdout=f,stderr=f)
   end=time.monotonic()+25;window=None
   while time.monotonic()<end:
    assert app.poll() is None,(a.output/'finder.log').read_text()[-3000:]
    clients=json.loads(ctl('clients','-j'));window=next((w for w in clients if 'nautilus' in w.get('class','').lower()),None)
    if window:break
    time.sleep(.1)
   assert window,(a.output/'finder.log').read_text()[-3000:];selector=json.dumps('address:'+window['address'])
   ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));hl.dispatch(hl.dsp.window.resize({x=1060,y=700,window='+selector+'}));hl.dispatch(hl.dsp.focus({window='+selector+'}))');time.sleep(.5)
   records=[]
   for prefix,label in [('Only','one-suggestion'),('Multi','multiple-suggestions')]:
    type_keys('-M','ctrl','-k','l','-m','ctrl','-s','120',str(folder/prefix),'-s','800');capture(label);records.append({'case':label,'locations':locations()})
    if prefix=='Only':type_keys('-k','Escape','-k','Escape')
   type_keys('-k','Down','-s','250');capture('keyboard-row-selected');type_keys('-k','Return','-s','250');capture('accepted-suggestion')
   # Native GtkEntryCompletion accepts the row first; a second Return opens it.
   type_keys('-k','Return','-s','1000')
   end=time.monotonic()+8;opened=''
   while time.monotonic()<end:
    opened=locations()
    if any((folder/name).as_uri() in opened for name in ['Multi alpha','Multi beta','Multi gamma']):break
    time.sleep(.1)
   assert any((folder/name).as_uri() in opened for name in ['Multi alpha','Multi beta','Multi gamma']),opened
   capture('keyboard-selected-folder');records.append({'case':'keyboard-enter','locations':opened})
   (a.output/'navigation.json').write_text(json.dumps(records,indent=2)+'\n')
   log=(a.output/'finder.log').read_text();assert 'Failed to set text from markup' not in log and 'Gtk-CRITICAL' not in log,log[-3000:]
   print('PASS compiled Finder location focus, one/multiple completion screenshots and Down/Return accepts and Return opens a real temporary folder')
  finally:
   for process in [app,keyboard,bus]:
    if process and process.poll() is None:process.terminate();process.wait(timeout=5)
if __name__=='__main__':main()
