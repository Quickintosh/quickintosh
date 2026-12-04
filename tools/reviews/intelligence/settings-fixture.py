"""Render actual packaged Settings page in the enclosing private compositor."""
import json,os,subprocess,time,re
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent
root=r/'settings-review';root.mkdir()
for child in source.iterdir():
    (root/child.name).symlink_to(Path(os.environ['QUICKINTOSH_REVIEW_CONTROL_SOURCE']) if child.name=='intelligence' and os.environ.get('QUICKINTOSH_REVIEW_CONTROL_SOURCE') else child)
qml=root/'web-settings.qml'
qml.write_text('''import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.ui.settings.pages
FloatingWindow {
 id:window;implicitWidth:760;implicitHeight:460;color:'#202022';visible:true
 AiSettingsPage{id:page;anchors.fill:parent}
 property int stage:0
 function find(item){if(item.label===I18n.tr('Voice'))return item;for(const child of item.children || []){const result=find(child);if(result)return result}if(item.contentItem){const result=find(item.contentItem);if(result)return result}return null}
 Timer{interval:1000;repeat:true;running:true;onTriggered:{
  if(window.stage===0 && IntelligenceState.session.status==='authenticated' && !IntelligenceState.busy){
   const row=window.find(page);if(!row || row.choices.length!==9)throw Error('Voice row unavailable');
   console.log('WEB_SETTINGS_READY',I18n.lang,IntelligenceState.session.status,row.choices.length);
   IntelligenceState.selectVoice('cove');window.stage=1;
  }else if(window.stage===1 && IntelligenceState.voice==='cove'){
   window.stage=2;page.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'web-settings.png'))+''');console.log('PASS Settings voice preference and native layout');Qt.quit()});
  }
 }}
 Timer{interval:12000;running:true;onTriggered:{console.log('FAIL Settings did not become ready',IntelligenceState.error);Qt.quit()}}
}
''')
e=dict(os.environ)
package=Path(os.environ['QUICKINTOSH_REVIEW_PACKAGE'])
wrapper=(package/'bin/quickintosh').read_text()
for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH']:
    match=re.search(r'^export '+key+r'="([^"]+)"',wrapper,re.M)
    if match:e[key]=match[1].replace('${'+key+':-}',e.get(key,''))
with (r/'settings-review.log').open('w') as log:
    result=subprocess.run([os.environ['QUICKINTOSH_TEST_QS'],'-p',str(qml),'--no-duplicate'],env=e,stdout=log,stderr=log,timeout=18)
text=(r/'settings-review.log').read_text()
print(text,flush=True)
assert result.returncode==0 and 'PASS Settings' in text
