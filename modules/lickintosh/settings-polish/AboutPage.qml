import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.settingsapp
import qs.ui.settings.widgets
ContentPage {
 id:root
 signal navigate(string page)
 property bool details:false
 readonly property var system:SettingsState.data.system || ({})
 Component.onCompleted:SettingsState.query('system')
 SettingsCard{
  Item{
   Layout.fillWidth:true;implicitHeight:174
   ColumnLayout{
    anchors.centerIn:parent;spacing:8
    Image{Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:62;Layout.preferredHeight:62;source:Quickshell.shellDir+'/assets/pngs/linux-logo.png';layer.enabled:!Theme.isLight;layer.effect:MultiEffect{brightness:1} fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}
    Text{Layout.alignment:Qt.AlignHCenter;text:'Quickintosh';font.family:'SF Pro Text';font.pixelSize:22;font.weight:Font.DemiBold;color:Theme.textPrimary}
    Text{Layout.alignment:Qt.AlignHCenter;text:'Hyprland · Quickshell · '+(root.system.os || 'Linux');font.family:'SF Pro Text';font.pixelSize:12;color:Theme.textSecondary}
   }
  }
 }
 SettingsCard{
  SettingsRow{label:'Configuração';value:'~/.config/lickintosh'}
  SettingsRow{label:'Abrir pasta de configuração';kind:'button';buttonText:'Abrir';onActivated:Qt.openUrlExternally('file://'+Quickshell.env('HOME')+'/.config/lickintosh')}
 }
 SettingsCard{
  SettingsRow{label:'Atualização de software';description:'Consulte as atualizações pelo fluxo existente do sistema.';kind:'button';buttonText:'Abrir…';onActivated:root.navigate('updates')}
 }
 SettingsCard{
  SettingsRow{label:'Janelas e efeitos';description:'Ajuste os efeitos ou restaure os padrões dessa página.';kind:'button';buttonText:'Configurar…';onActivated:root.navigate('compositor')}
 }
 SettingsCard{title:'Créditos'
  SettingsRow{label:'Quickintosh';description:'Projeto do ambiente de trabalho';kind:'button';buttonText:'GitHub';onActivated:Qt.openUrlExternally('https://github.com/anglesofsin/quikintosh')}
  SettingsRow{label:'MacShell · Rickky';description:'Referência de organização e componentes adaptados sob licença MIT';kind:'button';buttonText:'GitHub';onActivated:Qt.openUrlExternally('https://github.com/0-ss/MacShell')}
 }
 Text{Layout.fillWidth:true;text:'Adaptado para Linux, preservando suas preferências.';horizontalAlignment:Text.AlignHCenter;font.family:'SF Pro Text';font.pixelSize:11;color:Theme.textSecondary;wrapMode:Text.WordWrap}
 SettingsCard{
  SettingsRow{label:'Informações do computador';kind:'button';buttonText:root.details ? 'Ocultar':'Mostrar';onActivated:root.details=!root.details}
  SettingsRow{visible:root.details;label:'Modelo';value:root.system.model || root.system.vendor || '—'}
  SettingsRow{visible:root.details;label:'Processador';value:root.system.cpu || '—'}
  SettingsRow{visible:root.details;label:'Memória';value:SettingsState.bytes(root.system.memory)}
  SettingsRow{visible:root.details;label:'Arquitetura';value:root.system.architecture || '—'}
  SettingsRow{visible:root.details;label:'Kernel';value:root.system.kernel || '—'}
  SettingsRow{visible:root.details;label:'Nome do computador';value:root.system.hostname || '—'}
  SettingsRow{visible:root.details;label:'Armazenamento';kind:'navigate';onActivated:root.navigate('storage')}
 }
}
