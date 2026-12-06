"""Render actual packaged Settings page in the enclosing private compositor."""
import json,os,subprocess,time,re
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ.get('QUICKINTOSH_REVIEW_SETTINGS_SOURCE',str(Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent)))
if not (source/'services').exists():
    wrapper=(Path(os.environ['QUICKINTOSH_REVIEW_PACKAGE'])/'bin/quickintosh').read_text()
    source=Path(re.search(r'qs -p (/nix/store/[^ ]+-quickintosh-source-[^ ]+)',wrapper)[1])
root=r/'settings-review';root.mkdir()
for child in source.iterdir():
    (root/child.name).symlink_to(Path(os.environ['QUICKINTOSH_REVIEW_CONTROL_SOURCE']) if child.name=='intelligence' and os.environ.get('QUICKINTOSH_REVIEW_CONTROL_SOURCE') else child)
if os.environ.get('QUICKINTOSH_REVIEW_CONTROL_SOURCE'):
    import shutil
    own=Path(os.environ['QUICKINTOSH_REVIEW_CONTROL_SOURCE'])
    for directory in ['services','components','ui']:
        (root/directory).unlink();shutil.copytree(source/directory,root/directory)
        for entry in (root/directory).rglob('*'):
            if not entry.is_symlink():entry.chmod(0o755 if entry.is_dir() else 0o644)
    (root/'services/IntelligenceState.qml').write_text((own/'IntelligenceState.qml').read_text().replace('@PYTHON@',json.dumps(os.environ['QUICKINTOSH_TEST_PYSIDE'])))
    page=root/'ui/settings/pages/AiSettingsPage.qml';old=page.read_text();begin=old.index(" SettingsCard{title:I18n.tr('ChatGPT Account')");end=old.index(" readonly property var providers:",begin) if " readonly property var providers:" in old[begin:] else -1
    # New card block precedes the original provider cards; replace by boundaries.
    boundary=old.index("\n SettingsCard",old.index('id:intelligenceDeleteChat',begin)) if 'id:intelligenceDeleteChat' in old else -1
    if boundary>begin:page.write_text(old[:begin]+(own/'Settings.qml.inc').read_text()+old[boundary:])
page=root/'ui/settings/pages/AiSettingsPage.qml'
# Expose only references inside the isolated copy, leaving production layout intact.
if (root/'ui').is_symlink():
    import shutil
    (root/'ui').unlink();shutil.copytree(source/'ui',root/'ui')
    for entry in (root/'ui').rglob('*'):
        if not entry.is_symlink():entry.chmod(0o755 if entry.is_dir() else 0o644)
text=page.read_text();last=text.rfind('}');page.write_text(text[:last]+'''property var reviewSetup:intelligenceHarnessSetup
property var reviewMcp:intelligenceMcpSetup
property var reviewGuide:intelligenceTunnelGuide
property var reviewHistory:intelligenceHistoryDetails
property var reviewClear:intelligenceClearHistory
'''+text[last:])
review_language=os.environ.get('QUICKINTOSH_REVIEW_LANG','en').split('.')[0];review_language='pt_BR' if review_language.startswith('pt') else 'es' if review_language.startswith('es') else 'en'
qml=root/'web-settings.qml'
qml.write_text('''import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import qs.services
import qs.ui.settings.pages
FloatingWindow {
 Component.onCompleted:ShellConfig.options.general.language='''+json.dumps(review_language)+'''
 id:window;implicitWidth:760;implicitHeight:460;color:'#202022';visible:true
 AiSettingsPage{id:page;anchors.fill:parent}
 property int stage:0
 function find(item,label='Voice'){if(item.label===I18n.tr(label))return item;for(const child of item.children || []){const result=find(child,label);if(result)return result}if(item.contentItem){const result=find(item.contentItem,label);if(result)return result}return null}
 Timer{interval:1000;repeat:true;running:true;onTriggered:{
  if(window.stage===0 && I18n.ready && I18n.lang==='''+json.dumps(review_language)+''' && IntelligenceState.session.status==='authenticated' && IntelligenceState.catalog.state==='ready' && !IntelligenceState.busy){
   const row=window.find(page);if(!row || row.choices.length!==9)throw Error('Voice row unavailable');
   const share=window.find(page,'Share voice in calls');if(!share || share.checked)throw Error('Call voice sharing must start disabled');
   console.log('WEB_SETTINGS_READY',I18n.lang,IntelligenceState.session.status,row.choices.length);
   IntelligenceState.selectVoice('cove');IntelligenceState.selectModel(0);window.stage=1;
  }else if(window.stage===1 && !IntelligenceState.busy && IntelligenceState.voice==='cove' && IntelligenceState.features.agentModel==='chatgpt-web/review-model'){
   window.stage=2;page.reviewSetup.open();page.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'web-settings.png'))+''');console.log('PASS Settings voice preference and native layout')});
  }else if(window.stage===2){
   if(IntelligenceState.features.agentModel!=='chatgpt-web/review-model' || IntelligenceState.currentEfforts.length!==2)throw Error('Dynamic model selection did not persist');
   if(!page.reviewSetup.visible || page.reviewSetup.standardButton(Dialog.Save).enabled)throw Error('Empty connector form must not save');
   page.reviewSetup.contentItem.parent.grabToImage(result=>result.saveToFile('''+json.dumps(str(r/'project-connection.png'))+'''));page.reviewSetup.reject();page.reviewMcp.item=null;page.reviewMcp.open();window.stage=3;
  }else if(window.stage===3){
   if(!page.reviewMcp.visible || page.reviewMcp.standardButton(Dialog.Save).enabled)throw Error('Empty MCP form must not save');
   page.reviewMcp.contentItem.parent.grabToImage(result=>result.saveToFile('''+json.dumps(str(r/'mcp-sheet.png'))+'''));page.reviewMcp.reject();IntelligenceState.harness=Object.assign({},IntelligenceState.harness,{tunnel:'ready'});page.reviewGuide.open();window.stage=30;
  }else if(window.stage===30){
   if(!page.reviewGuide.visible)throw Error('Tunnel setup guide must open');page.reviewGuide.contentItem.parent.grabToImage(result=>result.saveToFile('''+json.dumps(str(r/'tunnel-guide.png'))+'''));page.reviewGuide.reject();page.reviewClear.open();window.stage=4;
  }else if(window.stage===4){
   if(!page.reviewClear.visible || Math.abs(page.reviewClear.x-(window.width-page.reviewClear.width)/2)>2)throw Error('Delete confirmation must be centered');
   page.reviewClear.reject();IntelligenceState.selectAccess('auto');window.stage=5;
  }else if(window.stage===5 && !IntelligenceState.busy && IntelligenceState.features.accessMode==='auto'){
   IntelligenceState.selectAccess('ask');IntelligenceState.updateFeatures({edgeDuration:800,screenFps:2});window.stage=6;
  }else if(window.stage===6 && !IntelligenceState.busy && IntelligenceState.features.edgeDuration===800){
   if(IntelligenceState.features.accessMode!=='ask' || IntelligenceState.features.screenFps!==2)throw Error('Settings state did not persist');
   console.log('PASS Settings connector/MCP validation, modal cancellation, centered deletion, access modes and feature persistence');Qt.quit();
  }
 }}
 Timer{interval:20000;running:true;onTriggered:{console.log('FAIL Settings did not become ready',IntelligenceState.error,window.stage,IntelligenceState.features.agentModel,IntelligenceState.catalog.state);Qt.quit()}}
}
''')
e=dict(os.environ)
package=Path(os.environ['QUICKINTOSH_REVIEW_PACKAGE'])
wrapper=(package/'bin/quickintosh').read_text()
for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH']:
    match=re.search(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M)
    if match:e[key]=match[1].replace('${'+key+':-}',e.get(key,''))
with (r/'settings-review.log').open('w') as log:
    result=subprocess.run([os.environ['QUICKINTOSH_TEST_QS'],'-p',str(qml),'--no-duplicate'],env=e,stdout=log,stderr=log,timeout=24)
text=(r/'settings-review.log').read_text()
print(text,flush=True)
assert result.returncode==0 and 'PASS Settings' in text
