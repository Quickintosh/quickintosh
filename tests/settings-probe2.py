"""Run against a clean temporary HOME via settings-headless.sh BUNDLE OUT probe2."""
from pathlib import Path
import json, os, subprocess, sys, time

out=Path(sys.argv[1])
assert Path.home().is_relative_to('/tmp') and os.environ['WLR_BACKENDS']=='headless'
def call(*args):
    return subprocess.check_output(sys.argv[2:]+['ipc','call','settingsWindow',*args],text=True,timeout=8)
def capture(name):
    time.sleep(.85)
    subprocess.run(['grim',str(out/(name+'.png'))],check=True)
def show(page):
    call('navigate',page)
    time.sleep(.5)
    state=json.loads(call('state'))
    assert state['page']==page and state['loaded'] and not state['loadError'],state

show('menubar')
assert json.loads(call('testMenuModes'))==['always','never',[[True,True],[True,False],[False,True],[False,False]]]
print('PASS menu policy and legacy preferences',flush=True)
show('storage')
assert not json.loads(call('testDisk','false'))
for i,name in enumerate(['Documents','Music','Downloads'],1):
    directory=Path.home()/name
    directory.mkdir(exist_ok=True)
    (directory/'sample').write_bytes(os.urandom(i*16384))
call('testDisk','true')
for _ in range(20):
    time.sleep(.2)
    folders=json.loads(call('testDisk','false'))
    if folders:break
assert {'Documents','Music','Downloads'}<={f['name'] for f in folders if f['size']>0},folders
capture('categories')
print('PASS storage on demand',flush=True)
show('desktop')
call('testDock','bottom','40','true')
capture('bottom')
initial=float(call('testDockHover','true'))
capture('zoom')
zoom=float(call('testDockHover','false'))
print('Dock size',initial,zoom,flush=True)
assert zoom>initial>0
for pos in ['left','right']:
    call('testDock',pos,'74','true')
    capture(pos)
call('testDock','bottom','44','false')
capture('disabled')
print('PASS Dock preview',flush=True)
show('appearance')
socket=next(Path(os.environ['XDG_RUNTIME_DIR']).glob('sway-ipc.*.sock'))
for lang,width in [('pt_BR',640),('es',840),('en',1024)]:
    call('testLayout',lang,'1',str(lang!='en').lower())
    subprocess.run(['swaymsg','-s',str(socket),f'[app_id="org.quickintosh.Settings"] resize set width {width} px height 740 px, move position center'],check=True)
    capture(lang)
print('PASS appearance captures')
