import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
Item {
 id:root;objectName:'shelf-terminal'
 property int active:0
 property int nextTab:2
 readonly property var session:pages.count>active ? pages.itemAt(active):null
 readonly property string output:session?.output || ''
 function run(){session?.run()}
 ListModel{id:tabs;ListElement{number:1}}
 ColumnLayout{anchors.fill:parent;spacing:8
  RowLayout{Layout.fillWidth:true;spacing:4
   Repeater{model:tabs
    delegate:ShelfButton{
     required property int index
     required property int number
     text:'›_ '+number;selected:root.active===index
     accessibleLabel:I18n.tr('Terminal %1').arg(number)
     selectedColor:'#234339';foreground:selected ? '#86efb3':ShelfStyle.secondary
     onClicked:root.active=index
    }
   }
   ShelfButton{icon:'notch/plus.svg';flat:true;enabled:tabs.count<4;accessibleLabel:I18n.tr('New terminal');onClicked:{tabs.append({number:root.nextTab++});root.active=tabs.count-1}}
   ShelfButton{icon:'notch/x.svg';flat:true;enabled:tabs.count>1 && !root.session?.busy;accessibleLabel:I18n.tr('Close tab');onClicked:{
    const closing=root.active
    root.active=Math.max(0,closing-1)
    tabs.remove(closing)
   }}
   Item{Layout.fillWidth:true}
   ShelfButton{icon:'external';flat:true;accessibleLabel:I18n.tr('Open Terminal');onClicked:Quickshell.execDetached(['kitty','--directory',root.session.cwd])}
  }
  Item{Layout.fillWidth:true;Layout.fillHeight:true
   Repeater{id:pages;model:tabs
    delegate:ColumnLayout{
     id:page;required property int index
     anchors.fill:parent;visible:index===root.active;spacing:8
     property string cwd:Quickshell.env('HOME')
     property string output:''
     property string request:''
     property string status:''
     property bool held:false
     readonly property bool busy:job.running
     function run(){
      if(job.running || !command.text.trim())return
      request=JSON.stringify({command:command.text,cwd:cwd})
      output=(output+'$ '+command.text+'\n').slice(-262144)
      status=''
      job.running=true
     }
     function consume(line){
      const event=JSON.parse(line)
      if(event.type==='output' || event.type==='error')output=(output+event.text).slice(-262144)
      if(event.type==='error')status=I18n.tr('Failed')
      if(event.type==='exit'){
       cwd=event.cwd || cwd
       status=I18n.tr('Exit code %1').arg(event.code)
       if(!output.endsWith('\n'))output+='\n'
      }
     }
     Process{id:job;command:[ShelfState.pythonExecutable,Quickshell.shellPath('island-shelf/terminal_backend.py')];stdinEnabled:true
      onStarted:{write(page.request+'\n');page.request=''}
      stdout:SplitParser{onRead:line=>{try{page.consume(line)}catch(_){page.status=I18n.tr('Invalid response')}}}
      onRunningChanged:{if(page.held!==running){page.held=running;ShelfState.interaction(running)}}
     }
     Component.onDestruction:if(held)ShelfState.interaction(false)
     RowLayout{Layout.fillWidth:true
      ShelfButton{flat:true;text:'~';accessibleLabel:I18n.tr('Reset to home folder');enabled:!job.running;onClicked:page.cwd=Quickshell.env('HOME')}
      Text{Layout.fillWidth:true;text:page.cwd;textFormat:Text.PlainText;elide:Text.ElideLeft;color:'#86efb3';font.family:'SF Mono';font.pixelSize:12}
      Text{text:job.running ? I18n.tr('Running…'):page.status;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
      ShelfButton{flat:true;text:I18n.tr('Clear');enabled:!job.running;onClicked:{page.output='';page.status='';command.clear()}}
     }
     ScrollView{clip:true;rightPadding:16;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{} Layout.fillWidth:true;Layout.fillHeight:true
      ShelfTextArea{objectName:'terminal-output';text:page.output;textFormat:TextEdit.PlainText;readOnly:true;onTextChanged:cursorPosition=length;placeholderText:I18n.tr('Quick Terminal · Open Terminal for interactive commands.');font.family:'SF Mono';font.pixelSize:12}
     }
     RowLayout{Layout.fillWidth:true
      ScrollView{clip:true;rightPadding:16;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{} Layout.fillWidth:true;Layout.preferredHeight:52
       ShelfTextArea{id:command;objectName:'terminal-command';placeholderText:I18n.tr('Enter a shell command · Ctrl+Enter to run');textFormat:TextEdit.PlainText;font.family:'SF Mono';font.pixelSize:12;Keys.onPressed:event=>{if(event.key===Qt.Key_Return && (event.modifiers & Qt.ControlModifier)){page.run();event.accepted=true}}}
      }
      ShelfButton{text:job.running ? I18n.tr('Stop'):I18n.tr('Run');selected:true;enabled:job.running || !!command.text.trim();onClicked:{if(job.running){job.running=false;page.status=I18n.tr('Stopped')}else page.run()}}
     }
    }
   }
  }
 }
}
