import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
Item {
 id:root
 objectName:'shelf-dashboard-tool'
 property string tool:'aiStats'
 property string request:''
 property bool refreshAfterExit:false
 property var result:({})
 property var configuration:({})
 property string error:''
 property bool configuring:false
 property string search:''
 readonly property var shownRows:(result.rows || []).filter(row=>!search || String(row.title+' '+(row.detail || '')).toLocaleLowerCase().includes(search.toLocaleLowerCase()))
 property string revealedId:''
 property string revealedValue:''
 readonly property var titles:({keys:qsTr('License Keys'),openrouter:qsTr('OpenRouter Usage'),aiStats:qsTr('Local AI Stats'),plane:qsTr('Plane Tasks'),stocks:qsTr('Watchlist'),sales:qsTr('Sales · Stripe')})
 function clearSecret(){revealedId='';revealedValue='';secret.text='';expiry.stop()}
 function run(action,extra){
  if(job.running)return
  error='';request=JSON.stringify(Object.assign({action:action,tool:tool},extra || {}));job.running=true
 }
 onToolChanged:{clearSecret();result=({});configuration=({});configuring=false;error=''}
 onVisibleChanged:if(!visible)clearSecret()
 Component.onDestruction:clearSecret()
 Connections{target:IslandBus;function onLockedChanged(){if(IslandBus.locked)root.clearSecret()}}
 Timer{id:expiry;interval:15000;onTriggered:root.clearSecret()}
 Process{
  id:job;stdinEnabled:true
  command:[ShelfState.pythonExecutable,Quickshell.shellPath('island-shelf/dashboard_tools.py')]
  onStarted:{write(root.request+'\n');root.request=''}
  stdout:StdioCollector{onStreamFinished:{
   try{
    const data=JSON.parse(text)
    if(data.error){root.error=data.error;return}
    if(data.configuration!==undefined){root.configuration=data.configuration;root.configuring=true;base.text=data.configuration.base || 'https://api.plane.so';workspace.text=data.configuration.workspace || '';project.text=data.configuration.project || '';symbols.text=(data.configuration.symbols || ['IBM']).join(', ')}
    else if(data.secret!==undefined){if(root.visible && !IslandBus.locked){root.revealedId=data.id;root.revealedValue=data.secret;expiry.restart()}}
    else if(data.message){root.configuring=false;root.error='';root.refreshAfterExit=true}
    else root.result=data
   }catch(_){root.error=qsTr('The tool returned an invalid response.')}
  }}
  onExited:code=>{secret.text='';if(!root.visible || IslandBus.locked)root.clearSecret();if(code!==0)root.error=qsTr('The tool could not finish.');if(root.refreshAfterExit){root.refreshAfterExit=false;Qt.callLater(()=>root.run('query'))}}
 }
 ColumnLayout{
  anchors.fill:parent;spacing:ShelfStyle.gap
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:root.titles[root.tool] || '';color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:ShelfStyle.title;font.weight:Font.DemiBold;elide:Text.ElideRight}
   BusyIndicator{visible:job.running;running:visible;Layout.preferredWidth:20;Layout.preferredHeight:20}
   ShelfButton{visible:!['aiStats','keys'].includes(root.tool);flat:true;icon:'notch/settings.svg';accessibleLabel:qsTr('Configure connection');enabled:!job.running;onClicked:root.run('configuration')}
   ShelfButton{flat:true;icon:'notch/refresh-cw.svg';accessibleLabel:qsTr('Refresh');enabled:!job.running;onClicked:root.run('query')}
  }
  Text{visible:!!root.error;text:root.error;color:'#ffb4aa';font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;wrapMode:Text.WordWrap;Layout.fillWidth:true}
  TextField{visible:!root.configuring && (root.result.rows || []).length>4;Layout.fillWidth:true;placeholderText:qsTr('Search');onTextEdited:root.search=text;color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;background:Rectangle{radius:8;color:'#16ffffff'}}
  ScrollView{
   id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth
   ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
   ColumnLayout{width:scroll.availableWidth;spacing:10
    ColumnLayout{visible:root.configuring;Layout.fillWidth:true;spacing:8
     Text{text:qsTr('Credentials stay in your login keyring.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;Layout.fillWidth:true;wrapMode:Text.WordWrap}
     TextField{id:base;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Plane HTTPS address');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:workspace;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Workspace slug');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:project;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Project ID (empty for all projects)');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:symbols;visible:root.tool==='stocks';Layout.fillWidth:true;placeholderText:qsTr('Symbols, separated by commas');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    }
    TextField{id:licenseName;visible:root.tool==='keys';Layout.fillWidth:true;placeholderText:qsTr('License name');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    TextField{id:secret;visible:root.configuring || root.tool==='keys';Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:root.tool==='keys' ? qsTr('Product key'):qsTr('API key (leave empty to keep current)');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#16ffffff';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    RowLayout{visible:root.configuring || root.tool==='keys';Layout.fillWidth:true
     Item{Layout.fillWidth:true}
     ShelfButton{text:qsTr('Cancel');visible:root.configuring;onClicked:{root.configuring=false;root.clearSecret()}}
     ShelfButton{text:qsTr('Save');enabled:!job.running && (root.tool!=='keys' || (!!licenseName.text.trim() && !!secret.text));onClicked:{if(root.tool==='keys')root.run('saveLicense',{name:licenseName.text,credential:secret.text});else root.run('configure',{base:base.text,workspace:workspace.text,project:project.text,symbols:symbols.text,credential:secret.text})}}
    }
    Repeater{model:root.shownRows
     delegate:Rectangle{
      id:entry;required property var modelData;Layout.fillWidth:true;implicitHeight:root.tool==='keys' ? 88:modelData.detail ? 64:48;radius:ShelfStyle.smallRadius;color:ShelfStyle.surface
      ColumnLayout{anchors.fill:parent;anchors.margins:12;spacing:3
       RowLayout{Layout.fillWidth:true;spacing:10
        Text{text:entry.modelData.title || '';Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;textFormat:Text.PlainText}
        Text{text:entry.modelData.id===root.revealedId ? root.revealedValue:entry.modelData.value || '';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;Layout.maximumWidth:root.width*.5;textFormat:Text.PlainText}
       }
       Text{visible:!!entry.modelData.detail;text:entry.modelData.detail || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;textFormat:Text.PlainText}
       RowLayout{visible:root.tool==='keys';Layout.fillWidth:true
        Item{Layout.fillWidth:true}
        ShelfButton{text:entry.modelData.id===root.revealedId ? qsTr('Hide'):qsTr('Reveal');enabled:!job.running;onClicked:{if(entry.modelData.id===root.revealedId)root.clearSecret();else root.run('revealLicense',{id:entry.modelData.id})}}
        ShelfButton{text:qsTr('Copy');enabled:!job.running;onClicked:root.run('copyLicense',{id:entry.modelData.id})}
        ShelfButton{text:qsTr('Remove');enabled:!job.running;onClicked:{removeDialog.licenseId=entry.modelData.id;removeDialog.open()}}
       }
      }
     }
    }
    Text{visible:!job.running && !root.configuring && (!root.result.rows || root.result.rows.length===0);text:root.result.title ? qsTr('No items to display.'):qsTr('Refresh to load this tool.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;Layout.fillWidth:true;wrapMode:Text.WordWrap}
    Text{visible:!!root.result.note;text:root.result.note || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;Layout.fillWidth:true;wrapMode:Text.WordWrap;textFormat:Text.PlainText}
   }
  }
 }
 Dialog{id:removeDialog;anchors.centerIn:parent; width:Math.min(root.width-24,360);padding:16;palette.text:ShelfStyle.primary;palette.buttonText:ShelfStyle.primary;palette.button:ShelfStyle.surface;palette.window:ShelfStyle.surface;background:Rectangle{radius:16;color:'#ee202024';border.width:1;border.color:'#30ffffff'}property string licenseId:'';title:qsTr('Remove this saved license?');modal:true;standardButtons:Dialog.Ok|Dialog.Cancel;onAccepted:{root.clearSecret();root.run('deleteLicense',{id:licenseId})}}
}
