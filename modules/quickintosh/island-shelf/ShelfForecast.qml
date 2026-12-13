import QtQuick
import QtQuick.Layouts
import qs.services
import qs.rosa.services
import qs.services as Core
import qs.rosa.services
Item{
 id:root
 property Item weatherBackdropSource:null
 ColumnLayout{anchors.fill:parent;spacing:14
  RowLayout{Layout.fillWidth:true;Text{Layout.fillWidth:true;text:qsTr('Weather background');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}ShelfButton{text:IslandConfig.s('dashboardWeatherBackground')==='glass'?qsTr('Liquid Glass'):qsTr('Atmospheric');onClicked:IslandConfig.setStyle('dashboardWeatherBackground',IslandConfig.s('dashboardWeatherBackground')==='glass'?'atmosphere':'glass')}}
  ShelfWeather{backdropSource:root.weatherBackdropSource;Layout.fillWidth:true;Layout.preferredHeight:170}
  Rectangle{Layout.fillWidth:true;implicitHeight:1;color:ShelfStyle.separator}
  RowLayout{objectName:"forecast-week-row";Layout.fillWidth:true;spacing:6;uniformCellSizes:true
   Repeater{model:WeatherState.forecast.slice(0,7)
    delegate:ColumnLayout{required property var modelData;objectName:"forecast-day-cell";Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredWidth:1;Layout.maximumWidth:Infinity;Layout.horizontalStretchFactor:1;spacing:7
     Text{Layout.alignment:Qt.AlignHCenter;text:Qt.formatDate(new Date(modelData.date+'T12:00:00'),'ddd');font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary}
     ShelfWeatherIcon{Layout.alignment:Qt.AlignHCenter;size:22;Layout.preferredWidth:22;Layout.preferredHeight:22;code:modelData.code}
     Text{Layout.alignment:Qt.AlignHCenter;text:modelData.tempMax+'°';font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold;color:ShelfStyle.primary}
     Text{Layout.alignment:Qt.AlignHCenter;text:modelData.tempMin+'°';font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary}
    }
   }
  }
 }
}
