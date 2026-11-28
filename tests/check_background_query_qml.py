"""Verify Qt StdioCollector fallback behavior without a user's compositor or bus."""
from pathlib import Path
import json,os,signal,subprocess,tempfile,time
from test_background_query_commands import queries
qs=os.environ['QI_TEST_QS']
with tempfile.TemporaryDirectory(prefix='qi-query-qt-') as tmp:
 root=Path(tmp);bin=root/'bin';bin.mkdir();player=bin/'playerctl';player.write_text('#!/bin/sh\nprintf "%s" "$QUERY_OUTPUT"\nexit "${QUERY_EXIT:-0}"\n');player.chmod(0o755)
 commands=[]
 for i,(old,new) in enumerate(queries.QUERIES.items()):
  commands.extend([{'key':str(i)+'-old','command':old},{'key':str(i)+'-new','command':new}])
 qml='''import QtQuick
import QtQml.Models
import Quickshell
import Quickshell.Io
ShellRoot {
 id:root
 property var results:({})
 function accept(key,value){const next=Object.assign({},results);next[key]=value;results=next}
 Instantiator{model:COMMANDS;delegate:Process{
  required property var modelData
  running:true;command:['/bin/sh','-c',modelData.command]
  stdout:StdioCollector{onStreamFinished:root.accept(modelData.key,text)}
 }}
 IpcHandler{target:'queryProof';function state():string{return JSON.stringify(root.results)}}
}
'''.replace('COMMANDS',json.dumps(commands));(root/'shell.qml').write_text(qml)
 results=[]
 for case,text,status in [('success','  Track á 🎵\n',0),('failed','',1),('missing','',0)]:
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',QT_QPA_PLATFORM='offscreen',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',PATH='/nonexistent' if case=='missing' else str(bin),QUERY_OUTPUT=text,QUERY_EXIT=str(status))
  for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
  log=(root/(case+'.log')).open('w');app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  try:
   state={}
   for _ in range(120):
    assert app.poll() is None,(root/(case+'.log')).read_text()
    r=subprocess.run([qs,'-p',tmp,'ipc','call','queryProof','state'],env=env,capture_output=True,text=True,timeout=4)
    if r.returncode==0:
     try:state=json.loads(r.stdout)
     except ValueError:pass
     if len(state)==12:break
    time.sleep(.05)
   assert len(state)==12,(case,state,(root/(case+'.log')).read_text())
   for i,(old,new) in enumerate(queries.QUERIES.items()):
    a=state[str(i)+'-old'].strip();b=state[str(i)+'-new'].strip()
    # Empty stdout and numeric zero are the same existing numeric fallback.
    if 'position ' in old or 'mpris:length' in old:
     def value(text):
      try:return float(text.splitlines()[0])
      except (ValueError,IndexError):return 0
     assert value(a)==value(b),(case,old,a,b)
    else:assert a==b,(case,old,a,b)
   results.append({'case':case,'collectorsFinished':len(state),'pairsEquivalent':6})
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=6)
   log.close()
 print(json.dumps({'cases':results,'status':'passed'},indent=2))
