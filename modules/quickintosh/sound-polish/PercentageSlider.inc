 Component{id:slider;Item{
  implicitHeight:32
  RowLayout{anchors.fill:parent;spacing:10
   Text{objectName:'settings-slider-value';visible:root.livePercentage || !!root.value;Layout.preferredWidth:visible ? Math.max(44,implicitWidth):0;text:root.livePercentage ? Math.round(control.value*100)+'%':root.value;color:Theme.textSecondary;font.pixelSize:11;horizontalAlignment:Text.AlignRight;elide:Text.ElideRight}
   TahoeSlider{
    id:control;objectName:'settings-slider-control';Layout.fillWidth:true;fillColor:Theme.accent;from:root.minimum;to:root.maximum;stepSize:root.step
    property bool pending:false
    property string gestureIdentity:''
    function finish(pointer){
     if(root.livePercentage && pointer && gestureIdentity!==root.valueIdentity)return
     pending=root.livePercentage && Math.abs(root.number-value)>Math.max(.001,root.step/2)
     root.committed(value)
     if(pending)settle.restart()
    }
    Binding{target:control;property:'value';value:root.number;when:!root.livePercentage || (!control.pressed && !control.pending);restoreMode:Binding.RestoreNone}
    onPressedChanged:{if(pressed){gestureIdentity=root.valueIdentity;pending=root.livePercentage;settle.stop()}else finish(true)}
    onMoved:{
     if(pressed && root.liveVolume && gestureIdentity===root.valueIdentity)root.committed(value)
     if(root.livePercentage && !pressed){pending=true;settle.restart()}
    }
    Keys.onReleased:event=>{if([Qt.Key_Left,Qt.Key_Right,Qt.Key_Home,Qt.Key_End,Qt.Key_Up,Qt.Key_Down,Qt.Key_PageUp,Qt.Key_PageDown].includes(event.key))finish(false)}
    Connections{target:root
     function onNumberChanged(){if(!control.pressed && control.pending && Math.abs(root.number-control.value)<=Math.max(.001,root.step/2)){control.pending=false;settle.stop()}}
     function onValueIdentityChanged(){control.pending=false;settle.stop()}
    }
    Timer{id:settle;interval:1500;onTriggered:control.pending=false}
   }
  }
 }}
