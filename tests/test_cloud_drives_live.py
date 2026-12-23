"""Real FUSE/WebDAV integration in a disposable HOME; run explicitly, not during test discovery."""
import importlib.util,json,os,signal,socket,subprocess,tempfile,time,unittest
from pathlib import Path

def main():
 base=Path(tempfile.mkdtemp(prefix='qi-cloud-live-'));home=base/'home';home.mkdir();runtime=base/'run';runtime.mkdir(mode=0o700)
 source=Path(__file__).resolve().parents[1]/'shell/src/settingsapp/cloud.py';rclone=os.environ['QUICKINTOSH_TEST_RCLONE']
 launcher=base/'quickintosh-cloud';launcher.write_text('#!/bin/sh\nexec '+subprocess.check_output(['which','python3'],text=True).strip()+' '+str(source)+' "$@"\n');launcher.chmod(0o700)
 os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_STATE_HOME=str(home/'.local/state'),XDG_CACHE_HOME=str(home/'.cache'),XDG_RUNTIME_DIR=str(runtime),QUICKINTOSH_RCLONE=rclone,QUICKINTOSH_CLOUD_COMMAND=str(launcher),QUICKINTOSH_CLOUD_NO_SYSTEMD='1')
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 remote=base/'remote';remote.mkdir();(remote/'hello.txt').write_text('Cloud Drive test\n')
 server=subprocess.Popen([rclone,'serve','webdav',str(remote),'--addr',f'127.0.0.1:{port}'],env=dict(os.environ,RCLONE_USER='qa',RCLONE_PASS='private-test-password'),stdout=(base/'server.log').open('w'),stderr=subprocess.STDOUT)
 spec=importlib.util.spec_from_file_location('cloud',source);cloud=importlib.util.module_from_spec(spec);spec.loader.exec_module(cloud)
 manager=cloud.CloudManager();drive=None
 try:
  time.sleep(.5)
  result=manager.begin({'provider':'webdav','name':'Test Cloud','values':{'url':f'http://127.0.0.1:{port}','user':'qa','pass':'private-test-password'}});ident=result['id']
  for _ in range(100):
   result=manager.get(ident).status()
   if result['phase'] in ['ready','error','question']:break
   time.sleep(.1)
  print('Auth result',result)
  assert result['phase']=='ready',result
  result=manager.commit(ident);drive=result['account'];print('Saved drive',drive['id'])
  for _ in range(150):
   if drive['mount'] in cloud.mounted_paths():break
   time.sleep(.1)
  assert drive['mount'] in cloud.mounted_paths(),list(base.rglob('*.log'))
  mount=Path(drive['mount']);assert (mount/'hello.txt').read_text()=='Cloud Drive test\n'
  (mount/'upload.txt').write_text('Written through Quickintosh\n')
  try:cloud.disconnect(drive['id'])
  except cloud.CloudError as error:assert error.code in ['cloud_uploads_pending','cloud_drive_busy'];print('Disconnect held until upload finishes')
  else:raise AssertionError('Unsafe disconnect accepted a pending upload')
  for _ in range(120):
   if (remote/'upload.txt').exists() and cloud.pending_stats(drive)[0]==0:break
   time.sleep(.1)
  assert (remote/'upload.txt').read_text()=='Written through Quickintosh\n'
  # An expired password must not deadlock reauthentication while uploads are queued.
  server.terminate();server.wait(timeout=5)
  (mount/'after-reauth.txt').write_text('Queued before renewing credentials\n')
  for _ in range(50):
   if cloud.pending_stats(drive)[0]>0:break
   time.sleep(.1)
  assert cloud.pending_stats(drive)[0]>0
  server=subprocess.Popen([rclone,'serve','webdav',str(remote),'--addr',f'127.0.0.1:{port}'],env=dict(os.environ,RCLONE_USER='qa',RCLONE_PASS='updated-test-password'),stdout=(base/'server-renewed.log').open('w'),stderr=subprocess.STDOUT)
  time.sleep(.4)
  auth=manager.begin({'provider':'webdav','accountId':drive['id'],'name':'Test Cloud','values':{'url':f'http://127.0.0.1:{port}','user':'qa','pass':'updated-test-password'}})
  for _ in range(120):
   auth=manager.get(auth['id']).status()
   if auth['phase'] in ['ready','error']:break
   time.sleep(.1)
  assert auth['phase']=='ready',auth
  renewed=manager.commit(auth['id'])['account'];assert renewed['id']==drive['id'];drive=renewed
  for _ in range(150):
   if (remote/'after-reauth.txt').exists() and cloud.pending_stats(drive)[0]==0:break
   time.sleep(.1)
  assert (remote/'after-reauth.txt').read_text()=='Queued before renewing credentials\n'
  cloud.action('cloud-settings',{'id':drive['id'],'name':'Renamed Cloud','cacheMiB':1024,'readOnly':True});drive=cloud.account(drive['id'])
  for _ in range(100):
   if drive['mount'] in cloud.mounted_paths():break
   time.sleep(.1)
  try:(mount/'read-only.txt').write_text('must not be written')
  except OSError:pass
  else:raise AssertionError('Read-only drive accepted a write')
  assert drive['name']=='Renamed Cloud' and drive['cacheMiB']==1024
  cloud._stop_mount(drive);assert drive['mount'] not in cloud.mounted_paths()
  cloud.restore()
  for _ in range(100):
   if drive['mount'] in cloud.mounted_paths():break
   time.sleep(.1)
  assert drive['mount'] in cloud.mounted_paths(),'Saved drive did not remount'
  assert (mount/'upload.txt').read_text()=='Written through Quickintosh\n'
  # Reload the registry as another process (simulates a fresh Settings instance).
  child=subprocess.check_output([str(launcher),'status'],env=os.environ,text=True);assert json.loads(child)['accounts'][0]['id']==drive['id']
  # A killed mount must not leave a dead FUSE endpoint blocking automatic restore.
  supervisor=cloud.read_json(cloud.fallback_pid(drive['id']))['pid']
  child=int(Path(f'/proc/{supervisor}/task/{supervisor}/children').read_text().split()[0])
  assert str(mount) in Path(f'/proc/{child}/cmdline').read_bytes().decode().split('\0')
  os.kill(child,signal.SIGKILL)
  for _ in range(100):
   if drive['mount'] not in cloud.mounted_paths():break
   time.sleep(.1)
  assert drive['mount'] not in cloud.mounted_paths(),'Dead FUSE endpoint was not detached'
  for _ in range(220):
   if drive['mount'] in cloud.mounted_paths():break
   time.sleep(.1)
  assert (mount/'hello.txt').read_text()=='Cloud Drive test\n'
  cloud.disconnect(drive['id']);assert not cloud.accounts();assert (remote/'hello.txt').exists() and (remote/'upload.txt').exists()
  assert 'private-test-password' not in cloud.REGISTRY.read_text()
  print('PASS: live WebDAV authentication, mount, read/write, pending-upload protection, renewed credentials with queued uploads preserved, read-only options, restore, abrupt mount crash recovery and safe disconnect.')
  print('Artifacts:',base)
 finally:
  manager.close()
  if drive and drive['mount'] in cloud.mounted_paths():
   subprocess.run([cloud.fuse_helper(),'-u',drive['mount']],capture_output=True)
   cloud.stop_fallback(drive['id'])
  server.terminate();server.wait(timeout=5)
  (Path('/tmp/quickintosh-cloud-live-path')).write_text(str(base))

@unittest.skipUnless(os.access('/dev/fuse',os.W_OK),'Mounting needs /dev/fuse, which the sandbox of tests/run.py does not have')
class CloudDrivesLive(unittest.TestCase):
 def test_mount(self):main()
if __name__=='__main__':unittest.main()
