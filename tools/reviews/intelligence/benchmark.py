"""Compare old packaged and checkout popup in a private headless compositor."""
import os,sys,json,tempfile,subprocess,time,signal
from pathlib import Path
here=Path(__file__).parent.resolve();output=Path(tempfile.mkdtemp(prefix='qi-popup-bench-'));print('BENCH_OUTPUT',output,flush=True)
for kind,source in [('before',Path(sys.argv[1])),('after',here.parents[2]/'modules/quickintosh/intelligence')]:
 if len(sys.argv)>2 and kind!=sys.argv[2]:continue
 root=output/kind;(root/'runtime').mkdir(parents=True,mode=0o700);(root/'home').mkdir()
 env=dict(os.environ,HOME=str(root/'home'),XDG_RUNTIME_DIR=str(root/'runtime'),XDG_STATE_HOME=str(root/'home/state'),XDG_CONFIG_HOME=str(root/'home/config'),XDG_CACHE_HOME=str(root/'home/cache'),XDG_DATA_HOME=str(root/'home/data'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland',QTWEBENGINE_CHROMIUM_FLAGS='--use-fake-device-for-media-stream --disable-features=WebRtcHideLocalIpsWithMdns',WLR_BACKENDS='headless',WLR_HEADLESS_OUTPUTS='1',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',QUICKINTOSH_REVIEW_SOURCE=str(source),QUICKINTOSH_REVIEW_DIR=str(root),QUICKINTOSH_BENCH_KIND=kind,QUICKINTOSH_REVIEW_IDLE_MS='4000')
 for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','SWAYSOCK']:env.pop(key,None)
 (root/'sway.conf').write_text('output * mode 1920x1080\noutput * bg #329dc9 solid_color\nseat seat0 fallback true\nxwayland disable\n')
 processes=[]
 def run(command,name):
  p=subprocess.Popen(command,env=env,stdout=(root/name).open('w'),stderr=subprocess.STDOUT,start_new_session=True);processes.append(p);return p
 try:
  sway=run([env['QUICKINTOSH_TEST_SWAY'],'-c',str(root/'sway.conf')],'sway.log')
  for _ in range(60):
   sockets=[p for p in (root/'runtime').glob('wayland-*') if not p.name.endswith('.lock')]
   if sockets:break
   time.sleep(.1)
  env['WAYLAND_DISPLAY']=sockets[0].name
  server=run(['node',str(here/'server-fixture.mjs')],'server.log');time.sleep(.5)
  env['QUICKINTOSH_BENCH_LAUNCH']=str(time.monotonic())
  child=run([env['QUICKINTOSH_TEST_PYSIDE'],str(here/'benchmark-window.py')],'window.log');child.wait(timeout=35)
  assert child.returncode==0,(root/'window.log').read_text()
  data=json.loads((root/'metrics.json').read_text());assert data.get('voice_connected'),data
  if kind=='after':assert data.get('warm_same_process') and data.get('suspended'),data
  print(kind,json.dumps(data),flush=True)
 finally:
  for p in reversed(processes):
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
  for p in reversed(processes):
   try:p.wait(timeout=4)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
print('PASS benchmark completed',flush=True)
