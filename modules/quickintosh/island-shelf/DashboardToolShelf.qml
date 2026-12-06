import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.ui.topbar.notch.dashboard
Item {
 id:root
 objectName:'shelf-dashboard-tool'
 property string tool:'aiStats'
 property string request:''
 property string lastAction:''
 property string editingLicense:''
 property bool licenseDetails:false
 readonly property bool compact:width<450 || height<260
 property bool refreshAfterExit:false
 property var result:({})
 property var configuration:({})
 property string error:''
 readonly property bool salesHidden:tool==='sales' && (result.hideAmounts===true || (result.hideWhileSharing!==false && (MediaCaptureState.detected || []).some(entry=>entry.kind==='screen')))
 function salesRow(row){return salesHidden ? Object.assign({},row,{value:'••••',detail:qsTr('Amounts hidden')}):row}
 property bool configuring:false
 property string search:''
 property bool pinnedOnly:false
 property string stateFilter:''
 property var selectedTask:null
 property string selectedScope:'account'
 property int refreshSeconds:0
 readonly property var refreshIntervals:tool==='aiStats' ? [86400,43200,21600,3600,0]:[900,300,60,0]
 readonly property var shownRows:(result.rows || []).filter(row=>(tool!=='plane' || ((!pinnedOnly && !compact) || row.pinned) && (!stateFilter || row.value===stateFilter)) && (!search || String(row.title+' '+(row.detail || '')).toLocaleLowerCase().includes(search.toLocaleLowerCase())))
 property string revealedId:''
 property string revealedValue:''
 readonly property var titles:({keys:qsTr('License Keys'),openrouter:qsTr('OpenRouter Usage'),aiStats:qsTr('Local AI Stats'),plane:qsTr('Plane Tasks'),stocks:qsTr('Watchlist'),sales:qsTr('Sales')})
 function stockChanged(data){result=Object.assign({},result,{alerts:data.alerts || []});ShelfState.reloadMarketMonitoring()}
 function clearSecret(){cryptoSecret.text='';twelveSecret.text='';revealedId='';revealedValue='';secret.text='';expiry.stop()}
 function resetLicenseForm(){editingLicense='';licenseName.text='';secret.text='';vendor.text='';purchaseEmail.text='';productUrl.text='';paid.text='';retail.text='';currency.text='USD';licenseNotes.text='';licenseDetails=false}
 function editLicense(row){editingLicense=row.id;licenseName.text=row.title || '';secret.text='';vendor.text=row.vendor || '';purchaseEmail.text=row.email || '';productUrl.text=row.url || '';paid.text=row.paid || '';retail.text=row.retail || '';currency.text=row.currency || 'USD';licenseNotes.text=row.notes || '';licenseDetails=true}
 function configurationValues(){return Object.assign({},tool==='sales' ? salesOptions.values:tool==='aiStats' ? aiOptions.values:tool==='stocks' ? {symbols:symbols.text,provider:stockProvider.currentIndex ? 'alpha':'yahoo',intraday:stockIntraday.checked,monitor:stockMonitor.checked,ticker:stockTicker.currentIndex>0 ? stockTicker.model[stockTicker.currentIndex]:'',cryptoCredential:cryptoSecret.text,twelveCredential:twelveSecret.text}:{base:base.text,workspace:workspace.text,project:project.text},{refreshSeconds:root.refreshIntervals[refreshChoice.currentIndex],credential:secret.text})}
 function run(action,extra){
  if(job.running)return
  error='';lastAction=action;request=JSON.stringify(Object.assign({action:action,tool:tool,scope:selectedScope},extra || {}));job.running=true
 }
 onToolChanged:{clearSecret();result=({});configuration=({});configuring=false;error=''}
 onVisibleChanged:if(!visible)clearSecret()
 Component.onCompleted:if(root.tool==='stocks'){if(ShelfState.marketData.rows)root.result=ShelfState.marketData;else Qt.callLater(()=>root.run('query'))}
 Component.onDestruction:clearSecret()
 Connections{target:ShelfState;function onSalesUpdated(data){if(root.tool==='sales' && !job.running && !root.configuring){root.result=data;root.error=''}}function onMarketUpdated(data){if(root.tool==='stocks' && !job.running && !root.configuring){root.result=data;root.error=''}}}
 Connections{target:IslandBus;function onLockedChanged(){if(IslandBus.locked)root.clearSecret()}}
 Timer{interval:Math.max(1,root.refreshSeconds)*1000;repeat:true;running:root.visible && !root.configuring && root.refreshSeconds>0 && !(root.tool==='stocks' && ShelfState.marketMonitoring) && !(root.tool==='sales' && ShelfState.salesMonitoring);onTriggered:root.run('query')}
 Timer{id:expiry;interval:15000;onTriggered:root.clearSecret()}
 Process{
  id:job;stdinEnabled:true
  command:[ShelfState.pythonExecutable,Quickshell.shellPath('island-shelf/dashboard_tools.py')]
  onStarted:{write(root.request+'\n');root.request=''}
  stdout:StdioCollector{onStreamFinished:{
   try{
    const data=JSON.parse(text)
    if(data.error){root.error=data.error;return}
    if(data.configuration!==undefined){root.configuration=data.configuration;root.configuring=true;base.text=data.configuration.base || 'https://api.plane.so';workspace.text=data.configuration.workspace || '';project.text=data.configuration.project || '';symbols.text=(data.configuration.symbols || ['IBM']).join(', ');refreshChoice.currentIndex=Math.max(0,root.refreshIntervals.indexOf(data.configuration.refreshSeconds || 0));stockProvider.currentIndex=data.configuration.provider==='alpha' ? 1:0;stockIntraday.checked=data.configuration.intraday!==false;stockMonitor.checked=data.configuration.monitor===true;stockTicker.currentIndex=Math.max(0,stockTicker.model.indexOf(data.configuration.ticker || ''))}
    else if(data.secret!==undefined){if(root.visible && !IslandBus.locked){root.revealedId=data.id;root.revealedValue=data.secret;expiry.restart()}}
    else if(root.tool==='stocks' && data.alerts!==undefined && !data.rows){root.stockChanged(data)}
    else if(data.pinnedIds!==undefined){root.result=Object.assign({},root.result,{rows:(root.result.rows || []).map(row=>Object.assign({},row,{pinned:data.pinnedIds.includes(row.id)}))})}
    else if(data.readTaskIds!==undefined){root.result=Object.assign({},root.result,{newTasks:[]})}
    else if(data.message){root.configuring=false;root.error='';root.refreshAfterExit=true;if(root.tool==='stocks')ShelfState.reloadMarketMonitoring();if(root.tool==='sales')ShelfState.reloadSalesMonitoring();if(root.tool==='aiStats')ShelfState.reloadAiReceipts()}
    else {root.result=data;root.refreshSeconds=data.refreshSeconds || 0;if(root.lastAction==='saveLicense')root.resetLicenseForm();if(root.tool==='stocks')ShelfState.consumeMarketData(data);if(root.tool==='sales')ShelfState.consumeSalesData(data);if(root.tool==='plane' && (data.notifyTasks || []).length && root.visible && !IslandBus.locked)ShelfState.send({action:'activity',activity:{id:'plane-assignment',kind:'task',title:qsTr('New assigned tasks'),subtitle:qsTr('%1 new tasks').arg(data.notifyTasks.length),ttl:8}})}
   }catch(_){root.error=qsTr('The tool returned an invalid response.')}
  }}
  onExited:code=>{secret.text='';cryptoSecret.text='';twelveSecret.text='';if(!root.visible || IslandBus.locked)root.clearSecret();if(code!==0)root.error=qsTr('The tool could not finish.');if(root.refreshAfterExit){root.refreshAfterExit=false;Qt.callLater(()=>root.run('query'))}}
 }
 ColumnLayout{
  anchors.fill:parent;spacing:ShelfStyle.gap
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:root.titles[root.tool] || '';color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:ShelfStyle.title;font.weight:Font.DemiBold;elide:Text.ElideRight}
   BusyIndicator{visible:job.running;running:visible;Layout.preferredWidth:20;Layout.preferredHeight:20}
   ShelfButton{visible:!root.compact && root.tool!=='keys';flat:true;icon:'notch/settings.svg';accessibleLabel:qsTr('Configure connection');enabled:!job.running;onClicked:root.run('configuration')}
   ShelfButton{visible:root.compact;flat:true;icon:'external';accessibleLabel:qsTr('Open tool');onClicked:ShelfState.openDetail(root.tool)}
   ShelfButton{flat:true;icon:'notch/refresh-cw.svg';accessibleLabel:qsTr('Refresh');enabled:!job.running;onClicked:root.run('query')}
  }
  Text{visible:!!root.error;text:root.error;color:'#ffb4aa';font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;wrapMode:Text.WordWrap;Layout.fillWidth:true}
  TextField{visible:root.tool!=='aiStats' && !root.configuring && (root.result.rows || []).length>4;Layout.fillWidth:true;placeholderText:qsTr('Search');onTextEdited:root.search=text;color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;background:Rectangle{radius:8;color:'#2b2b30'}}
  RowLayout{visible:!root.compact && root.tool==='plane' && !root.configuring;Layout.fillWidth:true
   ShelfButton{text:qsTr('All')+((root.result.newTasks || []).length ? ' ('+root.result.newTasks.length+')':'');selected:!root.pinnedOnly;onClicked:{root.pinnedOnly=false;root.run('readTasks')}}
   ShelfButton{text:qsTr('Pinned');selected:root.pinnedOnly;onClicked:root.pinnedOnly=true}
   Item{Layout.fillWidth:true}
   ShelfChoice{Layout.preferredWidth:180;model:[qsTr('All statuses')].concat(root.result.states || []);currentIndex:Math.max(0,(root.result.states || []).indexOf(root.stateFilter)+1);onActivated:index=>root.stateFilter=index ? root.result.states[index-1]:''}
  }
  RowLayout{visible:!root.compact && root.tool==='aiStats' && !root.configuring;Layout.fillWidth:true
   ShelfChoice{Layout.fillWidth:true;model:[qsTr('All time'),qsTr('Today'),qsTr('This week'),qsTr('This month')];currentIndex:Math.max(0,['all','today','week','month'].indexOf(root.selectedScope));onActivated:index=>{root.selectedScope=['all','today','week','month'][index];root.run('query')}}
  }
  RowLayout{visible:!root.compact && root.tool==='openrouter' && !root.configuring;Layout.fillWidth:true
   ShelfChoice{visible:(root.result.scopes || []).length>0;Layout.fillWidth:true;model:(root.result.scopes || []).map(s=>s.title);currentIndex:Math.max(0,(root.result.scopes || []).findIndex(s=>s.id===root.selectedScope));onActivated:index=>{root.selectedScope=root.result.scopes[index].id;root.run('query')}}
   Item{visible:!(root.result.scopes || []).length;Layout.fillWidth:true}
   ShelfButton{text:qsTr('Add credits…');onClicked:Qt.openUrlExternally('https://openrouter.ai/settings/credits')}
  }
  ProgressBar{id:usageBar;visible:!root.configuring && root.tool==='openrouter' && root.result.progress!==null && root.result.progress!==undefined;Layout.fillWidth:true;value:root.result.progress || 0;from:0;to:1
   background:Rectangle{implicitHeight:4;radius:2;color:ShelfStyle.surfaceHover}
   contentItem:Item{implicitHeight:4;Rectangle{width:parent.width*usageBar.visualPosition;height:parent.height;radius:2;color:'#0a84ff'}}
  }
  StockCards{visible:root.tool==='stocks' && !root.configuring && (root.result.rows || []).length>0;Layout.fillWidth:true;Layout.fillHeight:root.compact;Layout.preferredHeight:root.compact ? Math.max(110,root.height-44):152;Layout.maximumHeight:root.compact ? Infinity:152;quotes:root.shownRows}
  Text{visible:root.tool==='stocks' && root.compact && !(root.result.rows || []).length && !job.running;Layout.fillWidth:true;Layout.fillHeight:true;text:qsTr('Refresh to load the watchlist.');verticalAlignment:Text.AlignVCenter;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
  ScrollView{
   id:scroll;objectName:'dashboard-tool-scroll-view';visible:!(root.tool==='stocks' && root.compact);Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:availableWidth;rightPadding:16
   ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
   ScrollBar.vertical:ScrollBar{id:toolScroll;objectName:'dashboard-tool-scrollbar';parent:scroll;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom;implicitWidth:10;hoverEnabled:true;policy:ScrollBar.AsNeeded
    contentItem:Item{implicitWidth:10;implicitHeight:20
     Rectangle{objectName:'dashboard-tool-scroll-thumb';anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;width:toolScroll.hovered || toolScroll.pressed ? 8:4;height:parent.height;radius:width/2;color:'#98989e';opacity:toolScroll.active || toolScroll.hovered || toolScroll.pressed ? .85:0
      Behavior on width{NumberAnimation{duration:110}}
      Behavior on opacity{NumberAnimation{duration:150}}
     }
    }
   }
   ColumnLayout{objectName:'dashboard-tool-form';width:scroll.availableWidth;spacing:10
    ColumnLayout{visible:root.configuring;Layout.fillWidth:true;spacing:8
     Text{visible:root.tool!=='aiStats';text:qsTr('Credentials stay in your login keyring.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;Layout.fillWidth:true;wrapMode:Text.WordWrap}
     TextField{id:base;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Plane HTTPS address');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:workspace;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Workspace slug');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:project;visible:root.tool==='plane';Layout.fillWidth:true;placeholderText:qsTr('Project ID (empty for all projects)');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
     TextField{id:symbols;visible:root.tool==='stocks';Layout.fillWidth:true;placeholderText:qsTr('Symbols, separated by commas');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    }
    ColumnLayout{visible:root.configuring && root.tool==='stocks';Layout.fillWidth:true;spacing:8
     Text{Layout.fillWidth:true;text:qsTr('Symbols: AAPL, RELIANCE.NS, ^NSEI, CRYPTO:BITCOIN. Free providers may rate-limit requests.');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
     RowLayout{Layout.fillWidth:true
      Text{text:qsTr('Stock provider');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
      ShelfChoice{id:stockProvider;objectName:'stock-provider';Layout.preferredWidth:180;model:['Yahoo Finance','Alpha Vantage']}
     }
     RowLayout{Layout.fillWidth:true
      Text{text:qsTr('Load intraday charts');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
      Switch{id:stockIntraday;checked:true}
     }
     RowLayout{Layout.fillWidth:true
      Text{text:qsTr('Ticker beside the island');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
      ShelfChoice{id:stockTicker;Layout.preferredWidth:180;model:[qsTr('None')].concat(symbols.text.split(',').map(s=>s.trim().toUpperCase()).filter(s=>s && (!stockProvider.currentIndex || s.startsWith('CRYPTO:'))))}
     }
     RowLayout{Layout.fillWidth:true
      Text{text:qsTr('Monitor alerts and ticker');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
      Switch{id:stockMonitor}
     }
     Text{Layout.fillWidth:true;text:qsTr('Monitoring runs while unlocked, even with this panel closed. Manual refresh uses a five-minute monitoring interval. Alpha Vantage intraday data may require a paid entitlement. Continuous stock tickers use Yahoo market-session metadata; crypto tickers are always available.');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
     TextField{id:twelveSecret;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:qsTr('Twelve Data key (optional Yahoo fallback)');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;background:Rectangle{radius:8;color:'#2b2b30'}}
     TextField{id:cryptoSecret;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:qsTr('CoinGecko demo key (optional)');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;background:Rectangle{radius:8;color:'#2b2b30'}}
    }
    AiOptions{id:aiOptions;visible:root.configuring && root.tool==='aiStats';Layout.fillWidth:true;configuration:root.configuration}
    SalesOptions{id:salesOptions;visible:root.configuring && root.tool==='sales';Layout.fillWidth:true;configuration:root.configuration}
    RowLayout{visible:root.configuring;Layout.fillWidth:true
     Text{text:qsTr('Refresh while open');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
     ShelfChoice{id:refreshChoice;Layout.preferredWidth:160;model:root.tool==='aiStats' ? [qsTr('24 hours'),qsTr('12 hours'),qsTr('6 hours'),qsTr('1 hour'),qsTr('Manual')]:[qsTr('15 minutes'),qsTr('5 minutes'),qsTr('1 minute'),qsTr('Manual')];currentIndex:3}
    }
    TextField{id:licenseName;visible:!root.compact && root.tool==='keys';Layout.fillWidth:true;placeholderText:qsTr('License name');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    TextField{id:secret;visible:(root.configuring && root.tool!=='aiStats') || (!root.compact && root.tool==='keys');Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:root.tool==='keys' ? (root.editingLicense ? qsTr('Leave empty to keep current key'):qsTr('Product key')):root.tool==='stocks' ? qsTr('Alpha Vantage key (optional with Yahoo)'):qsTr('API key (leave empty to keep current)');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{color:'#2b2b30';radius:8}leftPadding:10;rightPadding:10;Accessible.name:placeholderText}
    RowLayout{visible:root.configuring || (!root.compact && root.tool==='keys');Layout.fillWidth:true
     Item{Layout.fillWidth:true}
     ShelfButton{text:qsTr('Cancel');visible:root.configuring;onClicked:{root.configuring=false;root.clearSecret()}}
     ShelfButton{objectName:'tool-config-save';text:qsTr('Save');enabled:!job.running && (root.tool!=='keys' || (!!licenseName.text.trim() && (!!secret.text || !!root.editingLicense)));onClicked:{if(root.tool==='keys')root.run('saveLicense',{id:root.editingLicense,name:licenseName.text,credential:secret.text,vendor:vendor.text,email:purchaseEmail.text,url:productUrl.text,paid:paid.text,retail:retail.text,currency:currency.text,notes:licenseNotes.text});else root.run('configure',root.configurationValues())}}
    }
    ShelfButton{visible:!root.compact && root.tool==='keys';text:root.licenseDetails ? qsTr('Hide purchase details'):qsTr('Purchase details');onClicked:root.licenseDetails=!root.licenseDetails}
    ColumnLayout{visible:!root.compact && root.tool==='keys' && root.licenseDetails;Layout.fillWidth:true;spacing:8
     TextField{id:vendor;Layout.fillWidth:true;placeholderText:qsTr('Developer / vendor');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
     TextField{id:purchaseEmail;Layout.fillWidth:true;placeholderText:qsTr('Purchase email');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
     TextField{id:productUrl;Layout.fillWidth:true;placeholderText:qsTr('Product / download URL');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
     RowLayout{Layout.fillWidth:true
      TextField{id:paid;Layout.fillWidth:true;placeholderText:qsTr('Paid');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
      TextField{id:retail;Layout.fillWidth:true;placeholderText:qsTr('Retail value');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
      TextField{id:currency;Layout.preferredWidth:70;text:'USD';maximumLength:3;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
     }
     TextField{id:licenseNotes;Layout.fillWidth:true;placeholderText:qsTr('Purchase notes');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
     ShelfButton{visible:!!root.editingLicense;text:qsTr('Cancel editing');onClicked:root.resetLicenseForm()}
    }
    Rectangle{visible:root.tool==='plane' && !!root.selectedTask && !root.configuring;Layout.fillWidth:true;implicitHeight:taskDetails.implicitHeight+24;radius:12;color:ShelfStyle.surface
     ColumnLayout{id:taskDetails;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:12;spacing:8
      RowLayout{Layout.fillWidth:true
       Text{Layout.fillWidth:true;text:root.selectedTask?.title || '';wrapMode:Text.WordWrap;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold;textFormat:Text.PlainText}
       ShelfButton{flat:true;icon:'close';accessibleLabel:qsTr('Close details');onClicked:root.selectedTask=null}
      }
      Text{Layout.fillWidth:true;text:[root.selectedTask?.project,root.selectedTask?.value,root.selectedTask?.dueDate].filter(Boolean).join(' · ');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;textFormat:Text.PlainText}
      Text{Layout.fillWidth:true;text:root.selectedTask?.description || qsTr('No description.');wrapMode:Text.WordWrap;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
     }
    }
    Text{visible:!!root.result.summary;text:root.result.summary || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;Layout.fillWidth:true;wrapMode:Text.WordWrap;textFormat:Text.PlainText}
    AiReceipt{visible:root.tool==='aiStats' && !root.compact && !root.configuring;Layout.fillWidth:true;report:root.result;onDaySelected:day=>{root.selectedScope=day;root.run('query')}}
    Repeater{model:root.configuring || root.tool==='stocks' || (root.tool==='aiStats' && !root.compact) ? []:root.tool==='sales' ? root.shownRows.map(row=>root.salesRow(row)):root.shownRows
     delegate:Rectangle{
      id:entry;required property var modelData;Layout.fillWidth:true;implicitHeight:root.tool==='stocks' ? (modelData.chart || []).length>1 ? 126:76:['keys','plane'].includes(root.tool) && !root.compact ? 96:modelData.detail ? 64:48;radius:ShelfStyle.smallRadius;color:ShelfStyle.surface
      ColumnLayout{anchors.fill:parent;anchors.margins:12;spacing:3
       RowLayout{Layout.fillWidth:true;spacing:10
        Text{text:entry.modelData.title || '';Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;textFormat:Text.PlainText}
        Text{text:entry.modelData.id===root.revealedId ? root.revealedValue:entry.modelData.value || '';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;Layout.maximumWidth:root.width*.5;textFormat:Text.PlainText}
       }
       Text{visible:!!entry.modelData.detail;Layout.fillWidth:true;elide:Text.ElideRight;text:entry.modelData.detail || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;textFormat:Text.PlainText}
       Sparkline{visible:root.tool==='stocks' && (entry.modelData.chart || []).length>1;Layout.fillWidth:true;Layout.preferredHeight:42;values:entry.modelData.chart || [];lineColor:(entry.modelData.change || 0)>=0 ? '#30d158':'#ff453a';backgroundColor:'transparent'}
       Text{visible:root.tool==='stocks';Layout.fillWidth:true;text:entry.modelData.stale ? qsTr('Cached · %1').arg(entry.modelData.error || ''):[entry.modelData.provider,entry.modelData.rangeLabel,(entry.modelData.chart || []).length<2 ? qsTr('Chart unavailable'):''].filter(Boolean).join(' · ');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;textFormat:Text.PlainText}
       RowLayout{visible:!root.compact && root.tool==='plane';Layout.fillWidth:true
        Item{Layout.fillWidth:true}
        ShelfButton{text:qsTr('Details');onClicked:root.selectedTask=entry.modelData}
        ShelfButton{text:entry.modelData.pinned ? qsTr('Unpin'):qsTr('Pin');enabled:!job.running;onClicked:root.run('pinTask',{id:entry.modelData.id})}
       }
       RowLayout{visible:!root.compact && root.tool==='keys';Layout.fillWidth:true
        Item{Layout.fillWidth:true}
        ShelfButton{visible:!!entry.modelData.url;text:qsTr('Product page');onClicked:Qt.openUrlExternally(entry.modelData.url)}
        ShelfButton{text:qsTr('Edit');enabled:!job.running;onClicked:root.editLicense(entry.modelData)}
        ShelfButton{text:entry.modelData.id===root.revealedId ? qsTr('Hide'):qsTr('Reveal');enabled:!job.running;onClicked:{if(entry.modelData.id===root.revealedId)root.clearSecret();else root.run('revealLicense',{id:entry.modelData.id})}}
        ShelfButton{text:qsTr('Copy');enabled:!job.running;onClicked:root.run('copyLicense',{id:entry.modelData.id})}
        ShelfButton{text:qsTr('Remove');enabled:!job.running;onClicked:{removeDialog.licenseId=entry.modelData.id;removeDialog.open()}}
       }
      }
     }
    }
    SalesReport{visible:root.tool==='sales' && !root.configuring && !root.compact;Layout.fillWidth:true;report:root.result;hideAmounts:root.salesHidden}
    Rectangle{visible:root.tool==='stocks' && !root.compact && !root.configuring && (root.result.rows || []).length>0;Layout.fillWidth:true;implicitHeight:alertsForm.implicitHeight+24;radius:ShelfStyle.cardRadius;color:'#e6202024'
     ColumnLayout{id:alertsForm;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:12;spacing:8
     Text{text:qsTr('Price alerts');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
     RowLayout{Layout.fillWidth:true
      ShelfChoice{id:alertSymbol;objectName:'stock-alert-symbol';Layout.fillWidth:true;model:(root.result.rows || []).map(row=>row.id)}
      ShelfChoice{id:alertMode;objectName:'stock-alert-mode';Layout.preferredWidth:120;model:[qsTr('Above'),qsTr('Below'),qsTr('Change %')]}
      TextField{id:alertThreshold;objectName:'stock-alert-threshold';Layout.preferredWidth:90;placeholderText:qsTr('Threshold');color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;background:Rectangle{radius:8;color:'#2b2b30'}}
      ShelfButton{objectName:'stock-alert-add';text:qsTr('Add');enabled:!job.running && !!alertThreshold.text.trim() && Number.isFinite(Number(alertThreshold.text)) && Number(alertThreshold.text)>=0;onClicked:root.run('saveAlert',{symbol:alertSymbol.model[alertSymbol.currentIndex],mode:['above','below','change'][alertMode.currentIndex],threshold:alertThreshold.text})}
     }
     Text{Layout.fillWidth:true;text:qsTr('An alert fires once after crossing its threshold, not on its initial baseline. Adding an alert enables monitoring.');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
     Repeater{model:root.result.alerts || []
      RowLayout{required property var modelData;Layout.fillWidth:true
       Text{Layout.fillWidth:true;text:modelData.symbol+' · '+({above:qsTr('Above'),below:qsTr('Below'),change:qsTr('Change %')})[modelData.mode]+' '+modelData.threshold+(modelData.fired ? ' · '+qsTr('Triggered'):'');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;textFormat:Text.PlainText}
       ShelfButton{visible:!!modelData.fired;text:qsTr('Rearm');enabled:!job.running;onClicked:root.run('rearmAlert',{id:modelData.id})}
       ShelfButton{text:qsTr('Remove');enabled:!job.running;onClicked:root.run('deleteAlert',{id:modelData.id})}
      }
     }
    }
    }
    Text{visible:!job.running && !root.configuring && root.shownRows.length===0;text:root.result.title ? (root.tool==='plane' && root.compact ? qsTr('Pin tasks in full view to show them here.'):qsTr('No items to display.')):qsTr('Refresh to load this tool.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;Layout.fillWidth:true;wrapMode:Text.WordWrap}
    Rectangle{visible:!!root.result.note;Layout.fillWidth:true;implicitHeight:providerNote.implicitHeight+16;radius:ShelfStyle.smallRadius;color:'#cc1c1c20'
     Text{id:providerNote;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:8;text:root.result.note || '';color:'#d1d1d6';font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;wrapMode:Text.WordWrap;textFormat:Text.PlainText}
    }
   }
  }
 }
 Dialog{id:removeDialog;anchors.centerIn:parent; width:Math.min(root.width-24,360);padding:16;palette.text:ShelfStyle.primary;palette.buttonText:ShelfStyle.primary;palette.button:ShelfStyle.surface;palette.window:ShelfStyle.surface;background:Rectangle{radius:16;color:'#ee202024';border.width:1;border.color:'#30ffffff'}property string licenseId:'';title:qsTr('Remove this saved license?');modal:true;standardButtons:Dialog.Ok|Dialog.Cancel;onAccepted:{root.clearSecret();root.run('deleteLicense',{id:licenseId})}}
}
