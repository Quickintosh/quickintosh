import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import qs.components
import qs.services
import qs.services as Core
import qs.rosa.services
import "../ui/widgets/types" as WeatherVisual
Rectangle {
 id:root
 objectName:'shelf-weather'
 property Item backdropSource:null
 signal activated()
 readonly property bool embedded:ShelfState.editing || IslandConfig.s('shelfWidgetCards')
 readonly property bool weatherGlass:IslandConfig.s('dashboardWeatherBackground')==='glass'
 readonly property bool compact:height<160
 readonly property bool tight:height<140
 radius:embedded ? 0:24;color:embedded ? 'transparent':'#08ffffff'
 border.width:embedded ? 0:1;border.color:'#12ffffff'
 function icon(code){return WeatherState._iconFor(code)}
 function hour(value,index){if(index===0)return Core.I18n.lang.toLowerCase().startsWith('pt') ? 'Agora':qsTr('Now');const d=new Date(value);return isNaN(d.getTime()) ? String(value).slice(-5):Qt.formatTime(d,Core.I18n.lang.toLowerCase().startsWith('pt') ? 'HH:mm':'hAP')}
 // This inset is composited over the island itself; no wallpaper/native backdrop registration.
 ShaderEffectSource{id:localBackdrop;visible:false;sourceItem:root.weatherGlass?root.backdropSource:null;live:root.visible && root.weatherGlass;hideSource:false;sourceRect:{if(!sourceItem)return Qt.rect(0,0,1,1);const p=root.mapToItem(sourceItem,0,0);return Qt.rect(p.x,p.y,root.width,root.height)}}
 MultiEffect{anchors.fill:parent;visible:root.weatherGlass && !!root.backdropSource;source:localBackdrop;blurEnabled:true;blur:.45;blurMax:24;autoPaddingEnabled:false}
 Rectangle{anchors.fill:parent;visible:root.weatherGlass;radius:root.embedded?12:root.radius;gradient:Gradient{GradientStop{position:0;color:'#1effffff'}GradientStop{position:1;color:'#08ffffff'}} border.width:1;border.color:'#24ffffff'}
 WeatherVisual.WeatherAtmosphere{visible:!root.weatherGlass;anchors.fill:parent;kind:WeatherState.available ? WeatherState.kind:'';daylight:WeatherState.isDay;conditionCode:WeatherState.weatherCode;cornerRadius:root.embedded ? 12:root.radius}
 Item{id:weatherForeground;anchors.fill:parent
 ColumnLayout{anchors.fill:parent;anchors.margins:root.tight ? 8:root.compact ? 10:14;spacing:root.compact ? 3:5
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:IslandConfig.s('dashboardWeatherLocation') && WeatherState.city ? WeatherState.city:Core.I18n.tr('Weather');color:'#e7e7eb';font.family:ShelfStyle.textFamily;font.pixelSize:13;font.weight:Font.DemiBold;elide:Text.ElideRight;textFormat:Text.PlainText}
   ShelfIcon{visible:WeatherState.available && IslandConfig.s('dashboardWeatherLocation');size:12;Layout.preferredWidth:12;Layout.preferredHeight:12;icon:'notch/navigation.svg';color:'#dedee5'}
  }
  RowLayout{Layout.fillWidth:true;spacing:10
   Text{text:WeatherState.available ? Math.round(WeatherState.tempC)+'°':'—°';font.family:ShelfStyle.displayFamily;font.pixelSize:root.tight ? 30:root.compact ? 36:42;font.weight:Font.Light;color:'white'}
   ColumnLayout{Layout.fillWidth:true;spacing:2
    ShelfWeatherIcon{Layout.alignment:Qt.AlignRight;size:21;Layout.preferredWidth:21;Layout.preferredHeight:21;visible:WeatherState.available;code:WeatherState.weatherCode;daylight:WeatherState.isDay}
    Text{Layout.fillWidth:true;text:WeatherState.available ? WeatherState.description:(Core.I18n.lang.toLowerCase().startsWith('pt') ? 'Indisponível':qsTr('Unavailable'));horizontalAlignment:Text.AlignRight;elide:Text.ElideRight;font.family:ShelfStyle.textFamily;font.pixelSize:12;color:'#ededf1';textFormat:Text.PlainText}
    Text{Layout.alignment:Qt.AlignRight;visible:WeatherState.forecast.length>0;text:WeatherState.forecast.length ? qsTr('H:%1° L:%2°').arg(WeatherState.forecast[0].tempMax).arg(WeatherState.forecast[0].tempMin):'';font.family:ShelfStyle.textFamily;font.pixelSize:10;color:'#edf2fa'}
   }
  }
  Item{Layout.fillHeight:true;Layout.minimumHeight:0}
  RowLayout{id:hours;Layout.fillWidth:true;spacing:root.compact ? 4:8
   Repeater{model:WeatherState.hourly.slice(0,4)
    delegate:ColumnLayout{required property var modelData;required property int index;Layout.fillWidth:true;Layout.preferredWidth:1;Layout.minimumWidth:0;Layout.horizontalStretchFactor:1;spacing:root.compact ? 2:3
     Text{Layout.alignment:Qt.AlignHCenter;text:root.hour(modelData.time,index);font.family:ShelfStyle.textFamily;font.pixelSize:10;color:'#edf2fa'}
     ShelfWeatherIcon{Layout.alignment:Qt.AlignHCenter;size:root.tight ? 12:root.compact ? 14:16;Layout.preferredWidth:size;Layout.preferredHeight:size;code:modelData.code;daylight:modelData.isDay!==false}
     Text{Layout.alignment:Qt.AlignHCenter;text:Math.round(modelData.temp)+'°';font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.Medium;color:'white'}
    }
   }
  }
 }
 }
 TapHandler{onTapped:root.activated()}
}
