"""Native cloud-drive page and rclone bridge. Run after Settings contributors."""
from pathlib import Path
import json
import shutil
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
for name in ['cloud.py','auth_guard.py','CloudStrings.js','CloudProviderIcon.qml','CloudFormField.qml','CloudConnectionSheet.qml','CloudDrivesPage.qml','CloudDriveDetails.qml']:
    shutil.copy2(here/name,root/'settingsapp'/name)
    (root/'settingsapp'/name).chmod(0o644)
p=root/'settingsapp/qmldir'
p.write_text(p.read_text()+''.join('\n'+name+' '+name+'.qml\n' for name in ['CloudProviderIcon','CloudFormField','CloudConnectionSheet','CloudDrivesPage','CloudDriveDetails']))
p=root/'settingsapp/cloud.py';s=p.read_text().replace('@RCLONE@',sys.argv[2]).replace('@FUSERMOUNT@',sys.argv[3]).replace('@COMMAND@',sys.argv[4]);p.write_text(s)
p=root/'settings.qml';s=p.read_text();anchor="source:window.route==='activity' ?";assert anchor in s
s=s.replace(anchor,"source:window.route==='accounts' ? Quickshell.shellDir+'/settingsapp/CloudDrivesPage.qml':window.route==='activity' ?",1);p.write_text(s)
p=root/'settingsapp/backend.py';s=p.read_text();anchor='def query(page, args=None):';assert anchor in s
s=s.replace(anchor,anchor+"\n    if page in {'cloud','cloud-auth'}:\n        from cloud import query as cloud_query\n        return cloud_query(args)\n",1)
anchor="    if name == 'game-mode':";assert anchor in s
s=s.replace(anchor,"    if name.startswith('cloud-'):\n        from cloud import action as cloud_action\n        return cloud_action(name,args)\n"+anchor,1)
# End staged authorizations on Settings worker shutdown; mounted drives are separate services.
s=s.replace('    pool.shutdown(wait=False, cancel_futures=True)', "    import cloud\n    if cloud._MANAGER is not None:cloud._MANAGER.close()\n    pool.shutdown(wait=False, cancel_futures=True)")
p.write_text(s)
p=root/'services/SettingsState.qml';s=p.read_text().replace(' signal completed(string name,var result)',' signal completed(string name,var result)\n signal failed(string name,string message)')
anchor="if(event.type==='error'){if(!request || request.kind==='action' || request.epoch===root.pageEpoch)root.error=event.message;return}"
assert anchor in s
s=s.replace(anchor,"if(event.type==='error'){if(!request || request.kind==='action' || request.epoch===root.pageEpoch){root.failed(request?.name || event.name || '',event.message);if(!String(request?.name || event.name || '').startsWith('cloud'))root.error=event.message;}return}")
p.write_text(s)
p=root/'settingsapp/catalog.json';catalog=json.loads(p.read_text())
for page in catalog:
    if page['id']=='accounts':page.update(keywords='cloud drive Google Drive iCloud OneDrive Dropbox Nextcloud WebDAV S3 SFTP SMB rclone file servers storage',query='cloud')
p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')
for lang,strings in json.loads((here/'translations.json').read_text()).items():
    p=root/'assets/i18n'/f'{lang}.json';catalog=json.loads(p.read_text());catalog.update(strings);p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')
