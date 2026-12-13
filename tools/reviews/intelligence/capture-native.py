"""Real native popup/HyprGlass review, private headless Sway + nested Hyprland."""
from pathlib import Path
import tempfile,os,subprocess,time,json,signal
here=Path(__file__).resolve().parent;repo=here.parents[2]
r=Path(tempfile.mkdtemp(prefix='qp-'));(r/'runtime').mkdir(mode=0o700);(r/'home').mkdir()
e=dict(os.environ,HYPRLAND_CMD='1',HOME=str(r/'home'),XDG_RUNTIME_DIR=str(r/'runtime'),XDG_CONFIG_HOME=str(r/'home/config'),XDG_STATE_HOME=str(r/'home/state'),XDG_CACHE_HOME=str(r/'home/cache'),XDG_DATA_HOME=str(r/'home/data'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_HEADLESS_OUTPUTS='1',QT_QPA_PLATFORM='wayland',QTWEBENGINEPROCESS_PATH=os.environ['QUICKINTOSH_TEST_WEBENGINE_PROCESS'],QTWEBENGINE_CHROMIUM_FLAGS='--disable-gpu --use-fake-device-for-media-stream --disable-features=WebRtcHideLocalIpsWithMdns',QUICKINTOSH_REVIEW_DIR=str(r),LANG=os.environ.get('QUICKINTOSH_REVIEW_LANG','en_US.UTF-8'))
for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','SWAYSOCK','QT_WAYLAND_SHELL_INTEGRATION']:e.pop(key,None)
processes=[]
def start(argv,name,**kwargs):
 p=subprocess.Popen(argv,env=e,stdout=(r/name).open('w'),stderr=subprocess.STDOUT,start_new_session=True,**kwargs);processes.append(p);return p
try:
 (r/'sway.conf').write_text('output * mode 1920x1080\noutput * bg #329dc9 solid_color\nseat seat0 fallback true\nxwayland disable\ndefault_border none\nfor_window [app_id=".*"] fullscreen enable\n')
 sway=start([e['QUICKINTOSH_TEST_SWAY'],'-c',str(r/'sway.conf')],'sway.log')
 for _ in range(200):
  sockets=[p for p in (r/'runtime').glob('wayland-*') if not p.name.endswith('.lock')]
  if sockets:break
  if sway.poll() is not None:raise RuntimeError('Private Sway failed')
  time.sleep(.1)
 if not sockets:raise RuntimeError('Private compositor did not expose its socket: '+(r/'sway.log').read_text()[-1500:])
 e['WAYLAND_DISPLAY']=sockets[0].name;e['AQ_DRM_DEVICES']='/dev/dri/renderD128';e['AQ_NO_KMS_REQUIRE']='1'
 subprocess.run(['cc','-shared','-fPIC','-O2',str(repo/'tools/presentation/studio/parent-compat.c'),'-ldl','-o',str(r/'parent.so')],check=True)
 e['LD_PRELOAD']=str(r/'parent.so')
 source=(repo/'modules/hyprland-lua/hyprland.lua').read_text();rules=source[source.index('-- Inteligence is a fixed layer popup'):]
 (r/'hyprland.lua').write_text('''hl.monitor({output="WAYLAND-1",mode="1920x1080@60",position="0x0",scale=1})
hl.config({general={border_size=0},decoration={rounding=20,blur={enabled=true}},misc={disable_hyprland_logo=true,disable_splash_rendering=true},animations={enabled=false},xwayland={enabled=false}})
'''+'hl.plugin.load('+json.dumps(e['QUICKINTOSH_TEST_GLASS'])+')\nif hl.plugin.hyprglass then hl.plugin.hyprglass.config({enabled=true,default_preset="pomme",layers={enabled=true}}) end\n'+rules+'''
local memory=dofile('''+json.dumps(str(repo/'modules/hyprland-lua/remember-floating.lua'))+''')
local controller=memory.install(hl,{profile=function() return 'test' end,load=function() return memory.read('''+json.dumps(str(r/'floating-memory'))+''') end,save=function(_,values) memory.write('''+json.dumps(str(r/'floating-memory'))+''',values) end,eligible=function(w) return w.class=='org.quickintosh.FloatingFixture' end})
hl.on('window.open',controller.open)
''')
 if e.get('QUICKINTOSH_STUDIO_VIDEO'):
  with (r/'hyprland.lua').open('a') as file:
   file.write('\nhl.window_rule({name="studio",match={class=".*"},float=true,center=true,tag="+hyprglass_enabled"})\n')
 if e.get('QUICKINTOSH_TOUR'):
  studio=(repo/'tools/presentation/studio/hyprland.lua').read_text().splitlines()
  (r/'hyprland.lua').write_text('hl.monitor({output="WAYLAND-1",mode="1920x1080@60",position="0x0",scale=1})\nhl.plugin.load('+json.dumps(e['QUICKINTOSH_TEST_GLASS'])+')\n'+'\n'.join(studio[2:]))
 hypr=start([e['QUICKINTOSH_TEST_HYPRLAND'],'--config',str(r/'hyprland.lua')],'hypr.log')
 for _ in range(200):
  signatures=[p for p in (r/'runtime/hypr').glob('*') if (p/'.socket.sock').exists()]
  if signatures:break
  if hypr.poll() is not None:raise RuntimeError('Private Hyprland failed: '+(r/'hypr.log').read_text()[-1000:])
  time.sleep(.1)
 e['HYPRLAND_INSTANCE_SIGNATURE']=signatures[0].name
 sockets=[p for p in (r/'runtime').glob('wayland-*') if not p.name.endswith('.lock') and p.name!=e['WAYLAND_DISPLAY']];e['WAYLAND_DISPLAY']=sockets[0].name;e.pop('LD_PRELOAD',None)
 def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=3)
 assert not ctl('configerrors').strip(),ctl('configerrors')
 assert 'hyprglass' in ctl('plugin','list')
 if e.get('QUICKINTOSH_TOUR'):
  print('TOUR',r,flush=True)
  from runpy import run_path
  run_path(str(repo/'tools/presentation/native_tour.py'))['studio'](e,r,start)
  raise SystemExit(0)
 if not e.get('QUICKINTOSH_STUDIO_VIDEO'):start([e['QUICKINTOSH_TEST_SWAYBG'],'-i',e['QUICKINTOSH_TEST_WALLPAPER'],'-m','fill'],'wallpaper.log')
 if e.get('QUICKINTOSH_STUDIO_VIDEO'):
  print('STUDIO',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'activity-period-fixture.py')],env=e,check=True,timeout=85)
  raise SystemExit(0)
 start(['node',str(here/'server-fixture.mjs')],'server.log');time.sleep(.7)
 if e.get('QUICKINTOSH_REVIEW_GLOW_VISUAL')=='1':
  print('PRIVATE_GLOW_VISUAL_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-visual-compare.py')],env=e,check=True,timeout=25)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_GLOW_POPUP_BENCHMARK')=='1':
  print('PRIVATE_POPUP_GLOW_BENCHMARK_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-popup-benchmark.py')],env=e,check=True,timeout=75)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_DOCK_REGION')=='1':
  print('PRIVATE_DOCK_REGION_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'dock-region-fixture.py')],env=e,check=True,timeout=40)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_DESKTOP_INPUT')=='1':
  print('PRIVATE_DESKTOP_INPUT_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'desktop-input-fixture.py')],env=e,check=True,timeout=30)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_GLASS_LIVE')=='1':
  print('PRIVATE_GLASS_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glass-live-fixture.py')],env=e,check=True,timeout=30)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_GLOW_ONLY')=='1':
  print('PRIVATE_GLOW_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-fixture.py')],env=e,check=True,timeout=20)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_MOTION')=='1':
  print('PRIVATE_MOTION_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'motion-fixture.py')],env=e,check=True,timeout=25)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_VERIFICATION')=='1':
  print('PRIVATE_VERIFICATION_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'verification-fixture.py')],env=e,check=True,timeout=25)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_ROUTING')=='1':
  print('PRIVATE_ROUTING_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'routing-fixture.py')],env=e,check=True,timeout=60)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_MENUBAR_CONTROLS')=='1':
  print('PRIVATE_MENUBAR_CONTROLS_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'menubar-controls-fixture.py')],env=e,check=True,timeout=45)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_ACTIVITY_PERIOD')=='1':
  print('PRIVATE_ACTIVITY_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'activity-period-fixture.py')],env=e,check=True,timeout=35)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_TRAY_MATERIAL')=='1':
  print('PRIVATE_TRAY_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'tray-material-fixture.py')],env=e,check=True,timeout=20)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_WEATHER_MATERIAL')=='1':
  print('PRIVATE_WEATHER_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'weather-material-fixture.py')],env=e,check=True,timeout=20)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_FULL_SHELL')=='1':
  print('PRIVATE_FULL_SHELL_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'full-shell-fixture.py')],env=e,check=True,timeout=28)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_APPROVAL')=='1':
  print('PRIVATE_APPROVAL_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'approval-fixture.py')],env=e,check=True,timeout=35)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_SETTINGS_ONLY')=='1':
  print('PRIVATE_SETTINGS_OUTPUT',r,flush=True)
  subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'settings-fixture.py')],env=e,check=True,timeout=25)
  if e.get('QUICKINTOSH_REVIEW_GLOW')=='1':subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-fixture.py')],env=e,check=True,timeout=15)
  raise SystemExit(0)
 if e.get('QUICKINTOSH_REVIEW_EXCLUSIVITY'):
  check=subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'exclusivity.py')],env=e,stdout=(r/'exclusivity.log').open('w'),stderr=subprocess.STDOUT,timeout=100)
  print('PRIVATE_EXCLUSIVITY_OUTPUT',r,flush=True);print((r/'exclusivity.log').read_text(),flush=True)
  raise SystemExit(check.returncode)
 if e.get('QUICKINTOSH_LIVE_DESCRIPTOR'):
  live=start([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'live-check.py')],'live.log')
  live.wait(timeout=70);print('PRIVATE_LIVE_OUTPUT',r,flush=True);print((r/'live.log').read_text(),flush=True)
  raise SystemExit(live.returncode)
 window=start([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'window-fixture.py')],'window.log')
 for _ in range(150):
  if (r/'native-ready').exists():break
  if window.poll() is not None:raise RuntimeError((r/'window.log').read_text())
  time.sleep(.1)
 assert (r/'native-ready').exists(),'Native startup timed out'
 began=time.monotonic()
 print('PRIVATE_REVIEW',r,flush=True)
 states=[(3,'account')] if e.get('QUICKINTOSH_REVIEW_AUTH_REVOKED')=='1' else [(3,'text'),(7.5,'response'),(13,'voice'),(20,'limit')]
 for seconds,state in states:
  time.sleep(max(0,began+seconds-time.monotonic()))
  clients=json.loads(ctl('-j','clients'));assert not any(w['pid']==window.pid for w in clients),'Assistant must not be an application window'
  layers=json.loads(ctl('-j','layers'));entries=[entry for monitor in layers.values() for group in monitor['levels'].values() for entry in group]
  popup=next((p for p in entries if p.get('namespace')=='quickintosh-inteligence'),None)
  assert popup is not None,entries
  monitors=json.loads(ctl('-j','monitors'));monitor=monitors[0]
  assert popup['w']==350 and 46<=popup['h']<=600,popup
  assert popup['x']==monitor['width']-350-14 and popup['y']==43,popup
  print('LAYER_'+state,json.dumps(popup),flush=True)
  subprocess.run(['grim',str(r/f'desktop-{state}.png')],env=e,check=True,timeout=5)
 if len(states)>1:
  # Pointer-follow-focus and an application focus change must not close voice.
  (r/'focus.qml').write_text('import QtQuick; Rectangle { color:"#345060"; width:300; height:200 }')
  focus=start([e['QUICKINTOSH_TEST_PYSIDE'],'-c',"from PySide6.QtGui import QGuiApplication;from PySide6.QtQuick import QQuickView;from PySide6.QtCore import QUrl,QTimer;a=QGuiApplication([]);w=QQuickView();w.setTitle('Focus fixture');w.setSource(QUrl.fromLocalFile("+repr(str(r/'focus.qml'))+"));w.show();w.requestActivate();QTimer.singleShot(4000,a.quit);a.exec()"],'focus.log')
  time.sleep(.4)
  ctl('eval','hl.dispatch(hl.dsp.cursor.move({x=200,y=200}))')
  time.sleep(.3);assert window.poll() is None,'Pointer/focus must not dismiss the popup'
  print('PASS pointer motion and focus change keep popup alive',flush=True)
  window.wait(timeout=35)
 else:window.wait(timeout=10)
 print((r/'window.log').read_text(),flush=True);assert window.returncode==0
 print('PASS native layer role, position, size, glass plugin and voice lifecycle',flush=True)
 if e.get('QUICKINTOSH_REVIEW_SETTINGS')=='1':subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'settings-fixture.py')],env=e,check=True,timeout=28)
 if e.get('QUICKINTOSH_REVIEW_GLOW')=='1':subprocess.run([e['QUICKINTOSH_TEST_PYSIDE'],str(here/'glow-fixture.py')],env=e,check=True,timeout=15)
 if not e.get('QUICKINTOSH_REVIEW_AUTH_REVOKED'):
  (r/'floating.qml').write_text('import QtQuick; Rectangle { color: "#496a88"; width:640; height:480 }')
  code="from PySide6.QtGui import QGuiApplication;from PySide6.QtQuick import QQuickView;from PySide6.QtCore import QUrl;a=QGuiApplication([]);a.setDesktopFileName('org.quickintosh.FloatingFixture');w=QQuickView();w.setTitle('Floating fixture');w.setSource(QUrl.fromLocalFile("+repr(str(r/'floating.qml'))+"));w.show();a.exec()"
  def fixture():
   process=start([e['QUICKINTOSH_TEST_PYSIDE'],'-c',code],'floating.log')
   for _ in range(60):
    matches=[w for w in json.loads(ctl('-j','clients')) if w['pid']==process.pid]
    if matches:return process,matches[0]
    time.sleep(.1)
   raise AssertionError('Floating fixture failed to map')
  first,w=fixture();assert not w['floating']
  address='address:'+w['address']
  ctl('eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+json.dumps(address)+'}))')
  ctl('eval','hl.dispatch(hl.dsp.window.resize({x=800,y=560,window='+json.dumps(address)+'}))')
  time.sleep(.3);ctl('eval','hl.dispatch(hl.dsp.window.close({window='+json.dumps(address)+'}))');first.wait(timeout=4)
  second,w=fixture();time.sleep(.4)
  w=next(w for w in json.loads(ctl('-j','clients')) if w['pid']==second.pid)
  print('RESTORED_FLOAT',json.dumps({k:w[k] for k in ['floating','size']}),flush=True)
  assert w['floating'] and w['size']==[800,560],w
  second.terminate();second.wait(timeout=4)

finally:
 for p in reversed(processes):
  if p.poll() is None:p.terminate()
 for p in reversed(processes):
  try:p.wait(timeout=4)
  except subprocess.TimeoutExpired:
   try:p.kill()
   except ProcessLookupError:pass
   p.wait()

 for entry in Path('/proc').iterdir():
  if not entry.name.isdigit():continue
  try:
   command=(entry/'cmdline').read_bytes()
   if b'Hyprland' in command and ('--config\0'+str(r/'hyprland.lua')+'\0').encode() in command:os.kill(int(entry.name),signal.SIGKILL)
  except (OSError,ProcessLookupError):pass
