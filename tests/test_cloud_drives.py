"""Provider-independent regression tests. No credentials, mounts or user units are used."""
import importlib.util
import json
import os
import re
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock,patch

spec=importlib.util.spec_from_file_location('cloud',Path(__file__).resolve().parents[1]/'shell/src/settingsapp/cloud.py');cloud=importlib.util.module_from_spec(spec);spec.loader.exec_module(cloud)

class CloudTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='qi-cloud-unit-');base=Path(self.tmp.name)
  self.home=base/'home';self.home.mkdir();self.patches=[]
  for name,relative in [('HOME','home'),('CONFIG','config'),('STATE','state'),('CACHE','cache'),('RUNTIME','run')]:
   p=patch.object(cloud,name,base/relative);p.start();self.patches.append(p)
  p=patch.object(cloud,'REGISTRY',base/'config/accounts.json');p.start();self.patches.append(p)
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
  self.tmp.cleanup()
 def drive(self):
  ident='a'*32;mount=self.home/'Cloud/QA';mount.mkdir(parents=True)
  value={'id':ident,'name':'QA','mount':str(mount),'provider':'webdav','providerName':'WebDAV','type':'webdav','icon':'folder-cloud','cacheMiB':512,'readOnly':False}
  cloud.atomic_json(cloud.REGISTRY,{'version':1,'accounts':[value]});return value
 def test_crashed_mount_cleanup_uses_normal_unmount_and_preserves_cache(self):
  item=self.drive();cache=cloud.cache_path(item['id']);cache.mkdir(parents=True);(cache/'pending').write_text('retained')
  with patch.object(cloud,'mounted_paths',side_effect=[{item['mount']},set()]),patch.object(cloud,'fuse_helper',return_value='/helper'),patch.object(cloud,'run') as run:
   cloud.cleanup(item['id']);self.assertEqual(run.call_args.args[0],['/helper','-u',item['mount']])
  self.assertEqual((cache/'pending').read_text(),'retained')
 def test_cloud_translations_cover_labels_and_all_languages(self):
  settings=Path(__file__).resolve().parents[1]/'shell/src/settingsapp'
  labels=set(cloud.LABELS.values())
  for page in settings.glob('Cloud*.qml'):labels|=set(re.findall(r"I18n\.tr\('([^']*[A-Za-z][^']*)'\)",page.read_text()))
  labels|=set(re.findall(r":'([^']+)'",(settings/'CloudStrings.js').read_text()))
  self.assertGreater(len(labels),60)
  for lang in ['pt_BR','es','fr']:
   catalog=json.loads((settings.parent/f'assets/i18n/{lang}.json').read_text())
   for label in labels:self.assertTrue(catalog.get(label),(lang,label))
 def test_saved_form_defaults_never_include_secrets(self):
  item=self.drive();path=cloud.config_path(item['id']);path.parent.mkdir(parents=True);path.write_text('[cloud]\ntype = webdav\nurl = https://files.example.invalid/\nuser = qa\npass = obscured-secret-value\n')
  catalog=[{'id':'webdav','fields':[{'name':'url','secret':False},{'name':'user','secret':False},{'name':'pass','secret':True}]}]
  values,saved=cloud.connection_fields(item,catalog);self.assertEqual(values,{'url':'https://files.example.invalid/','user':'qa'});self.assertEqual(saved,['pass'])
 def test_missing_systemd_uses_fallback(self):
  with patch.dict(os.environ,{'QUICKINTOSH_CLOUD_NO_SYSTEMD':'0'}),patch.object(cloud,'run',side_effect=cloud.CloudError()):self.assertFalse(cloud.systemd_available())
 def test_renaming_does_not_interrupt_a_mounted_drive(self):
  item=self.drive()
  with patch.object(cloud,'_stop_mount') as stop,patch.object(cloud,'install_service') as install,patch.object(cloud,'bookmark'):
   cloud.action('cloud-settings',{'id':item['id'],'name':'Renamed'})
   stop.assert_not_called();install.assert_not_called();self.assertEqual(cloud.account(item['id'])['name'],'Renamed')
 def test_option_changes_require_safe_remount(self):
  item=self.drive()
  with patch.object(cloud,'_stop_mount') as stop,patch.object(cloud,'install_service') as install,patch.object(cloud,'bookmark'):
   cloud.action('cloud-settings',{'id':item['id'],'cacheMiB':1024,'readOnly':True})
   stop.assert_called_once();install.assert_called_once();self.assertTrue(cloud.account(item['id'])['readOnly'])
 def test_busy_settings_change_preserves_original_options(self):
  item=self.drive()
  with patch.object(cloud,'_stop_mount',side_effect=cloud.CloudError('cloud_drive_busy')):
   with self.assertRaises(cloud.CloudError):cloud.action('cloud-settings',{'id':item['id'],'readOnly':True})
  self.assertFalse(cloud.account(item['id'])['readOnly'])
 def test_verification_answer_uses_private_rc_protocol(self):
  session=object.__new__(cloud.AuthSession);session.phase='question';session.question=cloud.option_view({'Name':'config_2fa','Required':True,'Type':'string'});session.state='2fa_do';session.submit=Mock()
  session.answer('123456');method,payload,phase=session.submit.call_args.args
  self.assertEqual(method,'config/update');self.assertEqual(payload['opt']['result'],'123456');self.assertEqual(payload['opt']['state'],'2fa_do');self.assertTrue(payload['opt']['continue'])
 def test_incorrect_verification_code_is_not_echoed_to_ui(self):
  session=object.__new__(cloud.AuthSession);session.created=time.monotonic();session.job=1;session.phase='working';session.auth_url='';session.socket=Path('/unused');session.provider={'name':'iCloud Drive'};session.id='wizard';session.question=None;session.error=''
  response={'finished':True,'success':True,'output':{'State':'2fa_do','Error':'rejected private verification value','Option':{'Name':'config_2fa','Required':True,'Default':'123456','Type':'string'}}}
  with patch.object(cloud,'rc',return_value=response):result=session.status()
  self.assertEqual(result['phase'],'question');self.assertEqual(result['error'],'cloud_check_answer');self.assertTrue(result['question']['secret']);self.assertEqual(result['question']['default'],'');self.assertNotIn('123456',json.dumps(result))
 def test_private_json_permissions_and_schema(self):
  value=self.drive();self.assertEqual(cloud.account(value['id']),value)
  self.assertEqual(cloud.REGISTRY.stat().st_mode&0o777,0o600);self.assertEqual(cloud.CONFIG.stat().st_mode&0o777,0o700)
 def test_path_traversal_ids_rejected(self):
  for value in ['../../other','a'*31,'G'*32,None,'a'*32+'\n']:
   with self.subTest(value=value),self.assertRaises(cloud.CloudError):cloud.account_id(value)
 def test_sensitive_defaults_never_returned(self):
  for key in ['password','client_secret','config_2fa','config_token']:
   option=cloud.option_view({'Name':key,'IsPassword':key=='password','Default':'do-not-expose','Type':'string'})
   self.assertTrue(option['secret']);self.assertEqual(option['default'],'')
 def test_provider_options_use_metadata(self):
  value=cloud.option_view({'Name':'vendor','Type':'string','Exclusive':True,'Examples':[{'Value':'nextcloud','Help':'Nextcloud\nExtra instructions'}]})
  self.assertTrue(value['exclusive']);self.assertEqual(value['examples'],[{'value':'nextcloud','label':'Nextcloud'}])
 def test_boolean_choices_have_localizable_labels(self):
  value=cloud.option_view({'Name':'env_auth','Type':'bool','Examples':[{'Value':'false','Help':'Provider prose'},{'Value':'true','Help':'Other prose'}]})
  self.assertEqual([v['label'] for v in value['examples']],['No','Yes'])
 def test_google_shared_client_choice_is_explicit(self):
  value=cloud.option_view({'Name':'config_shared_client_id','Type':'bool','Default':False})
  self.assertEqual(value['default'],'false');self.assertEqual(value['examples'][0]['label'],'Use My Own OAuth Application')
 def test_personal_rclone_environment_is_not_inherited(self):
  with patch.dict(os.environ,{'RCLONE_CONFIG':'secret-user-config','RCLONE_CONFIG_PASS':'secret','PATH':'retained'}):
   env=cloud.clean_env();self.assertNotIn('RCLONE_CONFIG',env);self.assertNotIn('RCLONE_CONFIG_PASS',env);self.assertEqual(env['PATH'],'retained')
 def test_unknown_provider_and_missing_fields_rejected_before_process(self):
  m=cloud.CloudManager()
  try:
   with patch.object(cloud,'providers',return_value=[{'id':'icloud','name':'iCloud Drive','type':'iclouddrive','fields':[{'name':'password','required':True,'default':''}]}]),patch.object(cloud,'AuthSession') as auth:
    for args in [{'provider':'other'},{'provider':'icloud','values':{}}]:
     with self.assertRaises(cloud.CloudError):m.begin(args)
    auth.assert_not_called()
  finally:m.close()
 def test_reauthentication_can_preserve_queued_uploads(self):
  item=self.drive()
  with patch.object(cloud,'pending_stats',return_value=(2,123)),patch.object(cloud,'mounted_paths',return_value=set()),patch.object(cloud,'systemd_available',return_value=False),patch.object(cloud,'stop_fallback') as stop:
   cloud._stop_mount(item,preserve_cache=True);stop.assert_called_once();self.assertEqual(len(cloud.accounts()),1)
 def test_disconnect_checks_dirty_cache_before_queue_counter_catches_up(self):
  item=self.drive()
  with patch.object(cloud,'pending_stats',return_value=(0,123)),patch.object(cloud,'dirty_cache',return_value=True),patch.object(cloud,'run') as run:
   with self.assertRaises(cloud.CloudError) as failure:cloud.disconnect(item['id'])
   self.assertEqual(failure.exception.code,'cloud_uploads_pending');run.assert_not_called();self.assertEqual(len(cloud.accounts()),1)
 def test_disconnect_blocks_pending_uploads(self):
  item=self.drive()
  with patch.object(cloud,'pending_stats',return_value=(1,123)),patch.object(cloud,'run') as run:
   with self.assertRaisesRegex(cloud.CloudError,'cloud_uploads_pending'):cloud.disconnect(item['id'])
   run.assert_not_called();self.assertEqual(len(cloud.accounts()),1)
 def test_disconnect_blocks_unknown_live_upload_state(self):
  item=self.drive()
  with patch.object(cloud,'rc',side_effect=cloud.CloudError()),patch.object(cloud,'mounted_paths',return_value={item['mount']}):
   self.assertEqual(cloud.pending_stats(item)[0],-1)
 def test_saved_dirty_cache_blocks_disconnect_after_crash(self):
  item=self.drive();metadata=cloud.cache_path(item['id'])/'vfsMeta/cloud/file';metadata.parent.mkdir(parents=True);metadata.write_text(json.dumps({'Dirty':True}))
  with patch.object(cloud,'rc',side_effect=cloud.CloudError()),patch.object(cloud,'mounted_paths',return_value=set()):self.assertEqual(cloud.pending_stats(item)[0],1)
 def test_busy_unmount_leaves_account_registered(self):
  item=self.drive()
  with patch.object(cloud,'pending_stats',return_value=(0,0)),patch.object(cloud,'mounted_paths',return_value={item['mount']}),patch.object(cloud,'fuse_helper',return_value='fusermount3'),patch.object(cloud,'run',return_value=Mock(returncode=1)):
   with self.assertRaisesRegex(cloud.CloudError,'cloud_drive_busy'):cloud.disconnect(item['id'])
   self.assertEqual(len(cloud.accounts()),1)
 def test_bookmarks_preserve_other_entries(self):
  item=self.drive()
  with patch.dict(os.environ,{'XDG_CONFIG_HOME':str(self.home/'.config')}):
   path=self.home/'.config/gtk-3.0/bookmarks';path.parent.mkdir(parents=True);path.write_text('file:///existing Other\n')
   cloud.bookmark(item);self.assertIn('file:///existing Other',path.read_text())
   cloud.bookmark(dict(item,name='Renamed'));self.assertIn('Renamed',path.read_text());self.assertNotIn(' QA\n',path.read_text())
   cloud.bookmark(item,remove=True);self.assertEqual(path.read_text(),'file:///existing Other\n')
 def test_cancel_cleans_only_owned_authorization(self):
  manager=cloud.CloudManager();a=Mock();b=Mock();manager.sessions={'a':a,'b':b}
  manager.cancel('a');a.close.assert_called_once();b.close.assert_not_called();self.assertIn('b',manager.sessions);manager.close();b.close.assert_called_once()
 def test_browser_url_must_be_actual_loopback_auth_path(self):
  manager=cloud.CloudManager();session=Mock();session.auth_url='https://attacker.example/auth?state=x';manager.sessions['test']=session
  try:
   with patch.object(cloud.subprocess,'Popen') as popen:
    with self.assertRaises(cloud.CloudError):manager.open_browser('test')
    popen.assert_not_called()
  finally:manager.close()
 def test_unit_quoting_escapes_percent_and_space(self):self.assertEqual(cloud.systemd_quote('/home/Name %Test/runner'),'"/home/Name %%Test/runner"')
 def test_runtime_status_does_not_stat_mounted_paths(self):
  item=self.drive()
  with patch.object(cloud,'providers',return_value=[]),patch.object(cloud,'pending_stats',return_value=(0,0)),patch.object(cloud,'mounted_paths',return_value={item['mount']}):
   self.assertEqual(cloud.runtime_state()['accounts'][0]['status'],'connected')

if __name__=='__main__':unittest.main()
