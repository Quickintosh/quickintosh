import QtQuick
import "../../island-shelf"
import qs.services
Item{
 id:slot
 property string kind:''
 property color tint:'white'
 property real size:28
 property bool live:true
 property string taskGlyph:''
 property string result:''
 property string icon:''
 property real load:0
 property real progress:-1
 property var context:({})
 width:size;height:size
 ActivityData{id:eventData;kind:slot.kind;fraction:slot.progress;context:Object.assign({result:slot.result,progress:slot.progress},slot.context);label:slot.result==='ok' ? I18n.tr('Completed'):''}
 ActivitySurface{anchors.fill:parent;visible:slot.kind!=='sys';presentation:'satellite';activity:eventData.value}
 Loader{anchors.fill:parent;active:slot.kind==='sys';sourceComponent:Component{LegacyActivitySlot{kind:slot.kind;tint:slot.tint;size:slot.size;live:slot.live;load:slot.load}}}
}
