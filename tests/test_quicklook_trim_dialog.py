"""Exercise the actual trim popup without desktop, files or notification access."""
from pathlib import Path
import tempfile,unittest
import test_qml_interface as qml
ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(qml.QS,'Set QUICKINTOSH_TEST_QS')
class TrimDialog(unittest.TestCase):
 def test_portuguese_layout_range_save_cancel_and_empty_media(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);services=root/'services';services.mkdir()
   (root/'TrimDialog.qml').write_bytes((ROOT/'shell/src/quicklook/TrimDialog.qml').read_bytes())
   (services/'qmldir').write_text('module qs.services\nsingleton Theme Theme.qml\nsingleton I18n I18n.qml\nsingleton MenuBarMetrics MenuBarMetrics.qml\n')
   (services/'MenuBarMetrics.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property color submenuFill:"#eee";property color submenuBorder:"#ccc"}')
   (services/'Theme.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool isLight:false}')
   (services/'I18n.qml').write_text('''pragma Singleton
import QtQuick
QtObject{function tr(s){return ({'Trim Video':'Recortar vídeo','Trim Audio':'Recortar áudio','Trim start':'Início','Trim end':'Fim','Duration':'Duração','Trim selection':'Trecho selecionado','Cancel':'Cancelar','Save Copy':'Salvar cópia','The selection will be saved as a new file.':'A seleção será salva em um novo arquivo.'})[s] || s}}''')
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import QtTest
import Quickshell
import qs.services
Scope {
 FloatingWindow {
  id:win;visible:true;implicitWidth:460;implicitHeight:320;color:'#171820'
  property int phase:0
  property int saves:0
  property real savedStart:0
  property real savedEnd:0
  property int previews:0
  TestCase{id:pointer;when:false}
  TrimDialog{id:dialog;parent:win.contentItem;fileName:'Video_2026-12-13_20-10-37-com-um-nome-de-arquivo-muito-longo.mp4';durationMs:36400
   onTrimAccepted:(start,end)=>{win.saves++;win.savedStart=start;win.savedEnd=end}
   onPreviewRequested:win.previews++
  }
  function find(item,name){if(item.objectName===name)return item;for(const c of item.children || []){const found=win.find(c,name);if(found)return found}return null}
  function assertCondition(ok,label){if(!ok){console.error(label);Qt.exit(81)}}
  function layout(){
   win.assertCondition(dialog.x>=0 && dialog.y>=0 && dialog.x+dialog.width<=win.width && dialog.y+dialog.height<=win.height,'popup must fit minimum window')
   const save=win.find(dialog.contentItem,'trim-save-copy'),cancel=win.find(dialog.contentItem,'trim-cancel')
   win.assertCondition(!save.contentItem.truncated && save.text==='Salvar cópia','full translated save label')
   win.assertCondition(save.width>=save.contentItem.implicitWidth+30,'button has text padding')
   win.assertCondition(cancel.x+cancel.width<save.x,'footer buttons do not overlap')
  }
  Timer {interval:100;running:true;repeat:true;onTriggered:{
   if(win.phase===0){dialog.open();win.phase++;return}
   if(win.phase===1){win.layout();win.assertCondition(dialog.startMs===0 && dialog.endMs===36400,'full duration on open');win.assertCondition(dialog.timestamp(3661123)==='1:01:01.1','hour and tenth formatting');const range=win.find(dialog.contentItem,'trim-range');pointer.mouseDrag(range.first.handle,7,14,100,0,Qt.LeftButton);win.phase++;return}
   if(win.phase===2){win.assertCondition(dialog.startMs>0 && win.previews>0,'range movement previews start');const save=win.find(dialog.contentItem,'trim-save-copy');pointer.mouseClick(save,save.width/2,save.height/2);win.phase++;return}
   if(win.phase===3){win.assertCondition(win.saves===1 && win.savedStart>0 && win.savedEnd===36400 && !dialog.opened,'save emits exact selected range and closes');Theme.isLight=true;win.width=880;win.height=650;dialog.mediaKind='audio';dialog.open();win.phase++;return}
   if(win.phase===4){win.layout();win.assertCondition(dialog.startMs===0,'opening resets selection');const cancel=win.find(dialog.contentItem,'trim-cancel');pointer.mouseClick(cancel,cancel.width/2,cancel.height/2);win.phase++;return}
   if(win.phase===5){win.assertCondition(win.saves===1 && !dialog.opened,'cancel does not save');dialog.durationMs=0;dialog.open();win.phase++;return}
   if(win.phase===6){win.assertCondition(!win.find(dialog.contentItem,'trim-save-copy').enabled,'empty media cannot save');console.log('TRIM_DIALOG_LAYOUT_AND_ACTIONS_OK');Qt.quit()}
  }}
 }
}''')
   self.assertIn('TRIM_DIALOG_LAYOUT_AND_ACTIONS_OK',output)
   for error in ['ReferenceError','TypeError','Binding loop']:
    self.assertNotIn(error,output)

if __name__=='__main__':unittest.main()
