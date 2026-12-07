"""Keep chat input available while removing optional footer actions on errors."""
from pathlib import Path
import sys

def patch(path):
 s=Path(path).read_text()
 anchor='    property string currentChatId:   ""'
 if s.count(anchor)!=1:raise ValueError('AI session anchor changed')
 s=s.replace(anchor,anchor+'\n    property bool errorState:false',1)
 anchor='                function appendError(msg) {'
 if s.count(anchor)!=1:raise ValueError('AI error anchor changed')
 s=s.replace(anchor,anchor+'\n                    root.errorState=true\n                    win.recentsOpen=false',1)
 for anchor in ['                function sendMessage(txt) {','                function appendReply(content) {']:
  if s.count(anchor)!=1:raise ValueError('AI recovery anchor changed')
  s=s.replace(anchor,anchor+'\n                    root.errorState=false',1)
 s=s.replace('conversationModel.clear()', 'root.errorState=false; conversationModel.clear()')
 for name in ['errEntry','errEntry2']:
  s=s.replace('conversationModel.append('+name+')','root.errorState=true; win.recentsOpen=false; conversationModel.append('+name+')')
 anchor='''                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 8
                        visible: conversationModel.count > 0'''
 if s.count(anchor)!=1:raise ValueError('AI footer anchor changed')
 s=s.replace(anchor,'''                    Row {
                        objectName:"ai-optional-footer"
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 8
                        visible: conversationModel.count > 0 && !root.errorState
                        height:visible ? implicitHeight:0''',1)
 s=s.replace('visible: win.recentsOpen','visible: win.recentsOpen && !root.errorState')
 Path(path).write_text(s)
if __name__=='__main__':patch(sys.argv[1])
