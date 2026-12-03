"""Capture the real cloud-drive Settings in a previously created private compositor.
Run cloud-settings-fixture.py first. Requires its environment plus
QUICKINTOSH_REVIEW_OUTPUT and QUICKINTOSH_TEST_RCLONE. Uses a local temporary
WebDAV server, dummy OAuth requests and explicitly labelled simulated OTP layout;
never signs into personal accounts. Requires a clean private cloud registry.
"""
import json,os,subprocess,time,sys
from pathlib import Path
p=Path(os.environ['QUICKINTOSH_PRIVATE_REVIEW']).resolve();assert str(p).startswith('/tmp/');e=json.loads((p/'qt-env.json').read_text());qs=os.environ['QUICKINTOSH_TEST_QS'];root=p/'review/settings.qml';out=Path(os.environ['QUICKINTOSH_REVIEW_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
def call(method,*args):
 r=subprocess.run([qs,'-p',str(root),'ipc','call','settingsWindow',method,*map(str,args)],env=e,capture_output=True,text=True,timeout=15,check=True)
 return r.stdout

def resize(width,height):
 clients=json.loads(subprocess.check_output(['hyprctl','-j','clients'],env=e,text=True));item=next(v for v in clients if v.get('class')=='org.quickintosh.Settings');address='address:'+item['address']
 code=f'hl.dispatch(hl.dsp.window.float({{action="enable",window="{address}"}}));hl.dispatch(hl.dsp.window.resize({{x={width},y={height},window="{address}"}}));hl.dispatch(hl.dsp.window.move({{x={(1280-width)//2},y={(900-height)//2},window="{address}"}}))'
 subprocess.run(['hyprctl','eval',code],env=e,check=True,capture_output=True)
 time.sleep(.3)
 actual=next(v for v in json.loads(subprocess.check_output(['hyprctl','-j','clients'],env=e,text=True)) if v['address']==item['address']);assert actual['size']==[width,height],actual['size']

def state():return json.loads(call('qaState'))
def wait(predicate,timeout=15):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  try:s=state()
  except (subprocess.CalledProcessError,ValueError):time.sleep(.1);continue
  if predicate(s):return s
  time.sleep(.1)
 raise AssertionError(s)
def capture(name):
 time.sleep(.4);subprocess.run(['grim','-o','QACLOUD',str(out/(name+'.png'))],env=e,check=True)

import socket
server=None
wait(lambda s:s['loaded'] and not s.get('accounts'),20)
call('qaLanguage','en')
try:
 wait(lambda s:s['loaded'] and s.get('providers',0)>0)
 call('qaTheme','dark');wait(lambda s:s.get('theme')=='dark');capture('dark-empty')
 call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');capture('dark-providers')
 call('qaHover','cloud-provider-google-drive');capture('provider-hover')
 call('qaClick','cloud-provider-google-drive');wait(lambda s:s.get('stage')=='form');assert state()['valid'];capture('dark-google')
 call('qaClick','cloud-connect');wait(lambda s:s.get('stage')=='question');assert state()['question']=='config_shared_client_id';capture('google-connection-method')
 call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaClick','cloud-provider-google-drive');wait(lambda s:s.get('stage')=='form');call('qaButton','Options…');call('qaType','cloud-field-client_id','private-qa.apps.googleusercontent.com');call('qaType','cloud-field-client_secret','synthetic-qa-client-secret');call('qaClick','cloud-connect');wait(lambda s:s.get('stage')=='browser',30);capture('browser-signin')
 call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaClick','cloud-provider-icloud');wait(lambda s:s.get('stage')=='form');assert not state()['valid'];capture('dark-icloud')
 call('qaType','cloud-field-apple_id','qa@example.invalid');call('qaType','cloud-field-password','private-test-only');assert state()['valid'];capture('icloud-password-masked')
 call('qaQuestion');assert not state()['answerValid'];capture('icloud-verification-simulated')
 call('qaEscape');wait(lambda s:not s.get('stage'));assert not state().get('error'),state()
 print('Native provider selection, hover, Google OAuth browser/cancellation, iCloud fields and verification layout passed.')
 (out/'initial-ui.json').write_text(json.dumps(state(),indent=2))

 wait(lambda s:s['loaded'] and s.get('providers',0)>0)
 rclone=os.environ['QUICKINTOSH_TEST_RCLONE']
 remote=p/'remote';remote.mkdir(exist_ok=True);(remote/'welcome.txt').write_text('Private cloud review\n')
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 server=subprocess.Popen([rclone,'serve','webdav',str(remote),'--addr',f'127.0.0.1:{port}'],env=dict(e,RCLONE_USER='review',RCLONE_PASS='private-review-only'),stdout=(p/'webdav.log').open('w'),stderr=subprocess.STDOUT);(p/'webdav.pid').write_text(str(server.pid))
 time.sleep(.4)
 for name in ['Personal Cloud','Studio Documents']:
  call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaClick','cloud-provider-webdav');wait(lambda s:s.get('stage')=='form')
  call('qaType','cloud-field-name',name);call('qaType','cloud-field-url',f'http://127.0.0.1:{port}');call('qaType','cloud-field-user','review');call('qaType','cloud-field-pass','private-review-only');assert state()['valid'];capture('webdav-form')
  call('qaClick','cloud-connect');wait(lambda s:s.get('stage')=='complete',30);capture('drive-added');call('qaClick','cloud-done');wait(lambda s:not s.get('stage'))
 wait(lambda s:len(s['accounts'])==2 and all(v['status']=='connected' for v in s['accounts']),30);capture('dark-connected')
 ident=state()['accounts'][0]['id'];call('qaClick','cloud-drive-'+ident);capture('drive-details')
 call('qaType','cloud-field-name','Personal Library');call('qaButton','Save');wait(lambda s:any(v['name']=='Personal Library' for v in s['accounts']));capture('renamed-drive')
 call('qaClick','cloud-drive-'+ident);call('qaButton','Sign In Again…');wait(lambda s:s.get('stage')=='form');assert state()['valid'];capture('reauth-preserved');call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 for lang in ['en','pt_BR','es','fr']:
  call('qaLanguage',lang);time.sleep(.3);call('qaTheme','light');wait(lambda s:s.get('theme')=='light');capture(lang+'-light-connected');call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');capture(lang+'-providers');call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 call('qaLanguage','en');call('qaTheme','dark')
 for provider in ['onedrive','dropbox','box','pcloud','nextcloud','s3','b2','sftp','smb']:
  call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaClick','cloud-provider-'+provider);wait(lambda s:s.get('stage')=='form');capture('form-'+provider);call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 call('qaClick','cloud-drive-'+ident);call('qaButton','Disconnect…');capture('disconnect-confirm');call('qaButton','Cancel');call('qaClick','cloud-drive-'+ident);call('qaButton','Disconnect…');call('qaButton','Disconnect');wait(lambda s:len(s['accounts'])==1,20);assert (remote/'welcome.txt').exists();capture('after-disconnect')
 (out/'full-ui.json').write_text(json.dumps(state(),indent=2));print('Real GUI connection of two FUSE drives, rename, preserved reauthentication, 4 languages, 9 other provider forms, confirmation/cancel/disconnect passed.')

 wait(lambda s:s['loaded'] and s.get('providers',0)>0)
 call('qaTheme','dark');wait(lambda s:s.get('theme')=='dark');call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaButton','Other Services…');call('qaSearch','Proton');capture('other-services-search');call('qaSearch','');call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');call('qaClick','cloud-provider-webdav');wait(lambda s:s.get('stage')=='form');call('qaType','cloud-field-url','not-a-server');assert not state()['valid'];capture('invalid-address');call('qaType','cloud-field-url','http://127.0.0.1:1');call('qaButton','Options…');capture('advanced-options');call('qaClick','cloud-connect');wait(lambda s:s.get('stage')=='error',30);assert state()['sheetError'];capture('connection-error');call('qaButton','Back');wait(lambda s:s.get('stage')=='form');call('qaClick','cloud-cancel');wait(lambda s:not s.get('stage'))
 resize(920,680);call('qaLanguage','fr');call('qaClick','cloud-add-drive');wait(lambda s:s.get('stage')=='providers');capture('compact-french-providers');call('qaClick','cloud-provider-s3');wait(lambda s:s.get('stage')=='form');capture('compact-s3');call('qaEscape');wait(lambda s:not s.get('stage'));resize(1200,820);call('qaLanguage','en');print('Search, Other Services, invalid URL, advanced options, genuine connection error/back/cancel, compact French provider/S3 layouts passed.')
finally:
 # Only this disposable HOME is affected. The tested local data is not removed.
 for item in state().get('accounts',[]):
  subprocess.run([sys.executable,'-c','import cloud,sys;cloud.disconnect(sys.argv[1])',item['id']],env=dict(e,PYTHONPATH=os.environ['QUICKINTOSH_REVIEW_SOURCE']+'/settingsapp'),capture_output=True,timeout=25,check=True)
 if server:server.terminate();server.wait(timeout=5)
