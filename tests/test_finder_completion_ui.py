"""Measure real GTK completion sizing and capture the rounded grouped focus."""
from pathlib import Path
import argparse,json,os,shlex,subprocess,tempfile,time
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--finder-source',type=Path,default=ROOT/'modules/quickintosh/finder');p.add_argument('--stylesheet',type=Path,default=ROOT/'modules/quickintosh/finder-glass.css');p.add_argument('--keyboard',type=Path,required=True);p.add_argument('--theme',type=Path,required=True);a=p.parse_args()
 env=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-finder-completion-') as tmp:
  home=Path(tmp);(home/'.config/gtk-4.0').mkdir(parents=True)
  css=a.stylesheet.read_text().replace('@FINDER_WINDOW_ASSETS@',(a.theme/'share/themes/MacTahoe-Dark/gtk-4.0/windows-assets').as_uri());(home/'.config/gtk-4.0/quickintosh-live.css').write_text(css)
  flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gtk4'],text=True));binary=home/'completion'
  with (a.output/'build.log').open('w') as log:subprocess.run([os.getenv('CC','cc'),'-Wall','-Wextra','-I'+str(a.finder_source),str(ROOT/'tests/fixtures/finder-completion.c'),str(a.finder_source/'focus-input.c'),'-o',str(binary),*flags],stdout=log,stderr=log,check=True)
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_DATA_HOME=tmp+'/.local/share',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache',XDG_DATA_DIRS=str(a.theme/'share'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',GDK_BACKEND='wayland',GSK_RENDERER='cairo',GTK_THEME='MacTahoe-Dark',GSETTINGS_BACKEND='memory')
  for key in ['DISPLAY','LD_LIBRARY_PATH','LD_PRELOAD']:env.pop(key,None)
  metrics=a.output/'metrics.jsonl';metrics.unlink(missing_ok=True);process=None;keyboard=None
  try:
   keyboard=subprocess.Popen([str(a.keyboard),'-k','Shift_L','-s','20000'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(.2);assert keyboard.poll() is None,'Private virtual keyboard failed'
   with (a.output/'log').open('w') as log:
    process=subprocess.Popen([str(binary),str(metrics)],env=env,stdout=log,stderr=log)
    seen=0;focused=False;end=time.monotonic()+18
    while process.poll() is None:
     assert time.monotonic()<end,'Completion fixture timed out'
     if not focused:
      clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],env=env,text=True,timeout=5));window=next((w for w in clients if w.get('title')=='Finder completion review'),None)
      if window:
       subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.focus({window='+json.dumps('address:'+window['address'])+'}))'],env=env,check=True,stdout=subprocess.DEVNULL,timeout=5);focused=True
     count=len(metrics.read_text().splitlines()) if metrics.exists() else 0
     if count>seen:
      seen=count;subprocess.run(['grim',str(a.output/('phase-'+str(count)+'.png'))],env=env,check=True,timeout=10)
     time.sleep(.04)
   assert process.returncode==0,(a.output/'log').read_text()[-3000:]
   rows=[json.loads(row) for row in metrics.read_text().splitlines()];assert [r['rows'] for r in rows]==[1,4,1],rows
   for row in rows:assert row['scrollHeight']<=row['rows']*row['rowHeight']+8,row
   print('PASS GTK path completion 1/4/1 rows, native editable focus and grouped rounded focus captures')
  finally:
   for child in [process,keyboard]:
    if child and child.poll() is None:child.terminate();child.wait(timeout=5)
if __name__=='__main__':main()
