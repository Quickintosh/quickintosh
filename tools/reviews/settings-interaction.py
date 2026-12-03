"""Interaction checks for the isolated review fixture; never target the live compositor."""
import json,subprocess,time
from pathlib import Path
import os
p=Path(os.environ['QUICKINTOSH_PRIVATE_REVIEW']);
assert str(p).startswith('/tmp/') and str(p) not in ['/tmp','/tmp/']
e=json.loads((p/'qt-env.json').read_text());assert str(e['XDG_RUNTIME_DIR']).startswith(str(p)+'/') and str(e['HOME']).startswith(str(p)+'/');qs=os.environ['QUICKINTOSH_TEST_QS'];root=p/'review/settings.qml'
def call(name,*args):
 r=subprocess.run([qs,'-p',str(root),'ipc','call','settingsWindow',name,*args],env=e,capture_output=True,text=True,check=True);return r.stdout
out=Path(os.environ['QUICKINTOSH_REVIEW_OUTPUT']);out.mkdir(parents=True,exist_ok=True)
def capture(name):subprocess.run(['grim','-o','QATEST',str(out/(name+'.png'))],env=e,check=True)
# Add two uniquely described, editable bindings only to this private compositor.
config=p/'hyprland.lua'
base=config.read_text().split('\nhl.bind(')[0]
config.write_text(base+'''
local keys={}
local file=io.open('REVIEW_SHORTCUTS','r')
if file then for line in file:lines() do local name,chord=line:match('([^\\t]+)\\t(.+)');if name then keys[name]=chord end end;file:close() end
hl.bind(keys['Activity Monitor'] or 'SUPER + K',function()end,{description='Activity Monitor'})
hl.bind(keys['Spotlight'] or 'SUPER + B',function()end,{description='Spotlight'})
'''.replace('REVIEW_SHORTCUTS',str(p/'home/.config/quickintosh/core/shortcuts.tsv')))
subprocess.run(['hyprctl','reload'],env=e,capture_output=True,check=True)
call('navigate','keyboard');time.sleep(.6);call('hoverRow');time.sleep(.2);capture('keyboard-hover')
call('variantMenu');time.sleep(.3);capture('keyboard-options');call('cancelKey')
call('navigate','shortcuts');time.sleep(.8)
print('Shortcut rows',call('reviewState')[:500])
call('beginRecording');time.sleep(.3);a=json.loads(call('recorderState'));print('Recorder',a);assert a['recording'] and a['focus']
capture('shortcut-recording');call('cancelKey');time.sleep(.1);assert not json.loads(call('recorderState'))['recording']
call('beginRecording');time.sleep(.3);call('recordKey');time.sleep(.8)
print('After record',call('state')[:180]);capture('shortcut-recorded')
# The worker reloads the private compositor config; an override file proves receipt.
path=p/'home/.config/quickintosh/core/shortcuts.tsv';assert path.exists(), 'No shortcut received (inhibitor may not be active)';print('Recorded',path.read_text())
# Every registered Settings route, in both themes. No destructive controls activated.
report={}
for theme in ['dark','light']:
 call('theme',theme)
 pages=json.loads(call('state'))['pages']
 for page in pages:
  call('navigate',page);time.sleep(.14)
  state=json.loads(call('state'));assert state['loaded'] and not state['loadError'],state
  rows=json.loads(call('reviewState'));report[theme+'-'+page]={'loaded':state['loaded'],'rows':len(rows)}
  if page in ['keyboard','shortcuts','focus','appearance','activity']:capture(theme+'-'+page)
(out/'routes.json').write_text(json.dumps(report,indent=2));print('Validated routes',len(report))
