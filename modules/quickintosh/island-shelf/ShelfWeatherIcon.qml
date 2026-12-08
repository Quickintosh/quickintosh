import QtQuick
import Quickshell
Item {
 id:root
 property int code:3
 property bool daylight:true
 property real size:20
 readonly property string asset:code===0 || code===1 ? (daylight ? 'clear-day':'clear-night'):code===2 ? (daylight ? 'partly-day':'partly-night'):[45,48].includes(code) ? 'fog':[51,53,55].includes(code) ? 'drizzle':[56,57,66,67].includes(code) ? 'sleet':[61,63,65,80,81,82].includes(code) ? 'rain':[71,73,75,77,85,86].includes(code) ? 'snow':code===95 ? 'thunder':[96,99].includes(code) ? 'hail':'overcast'
 implicitWidth:size;implicitHeight:size
 Accessible.ignored:true
 Image{objectName:'weather-condition-image';anchors.centerIn:parent;width:root.size*512/368;height:width;source:Qt.resolvedUrl('icons/weather/'+root.asset+'.png');sourceSize:Qt.size(Math.ceil(width*Screen.devicePixelRatio),Math.ceil(height*Screen.devicePixelRatio));fillMode:Image.PreserveAspectFit;mipmap:true;smooth:true;cache:true}
}
