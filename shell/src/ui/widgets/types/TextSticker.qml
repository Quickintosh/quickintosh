import QtQuick
import qs.services
WidgetBase{
 id:root
 size:'m'
 fullBleed:true
 readonly property color ink:widgetData?.textColorMode==='custom' ? widgetData.textColor || '#fff':widgetData?.textColorMode==='accent' ? Theme.accent:look?.primary || Theme.textPrimary
 CreativeText{
  anchors.fill:parent;anchors.margins:8
  value:root.widgetData?.textContent || I18n.tr('Make this space yours.')
  options:Object.assign({textStyle:root.widgetData?.variant || 'modern'},root.widgetData || {})
  ink:root.ink;isSnapshot:root.isSnapshot
  animationEnabled:root.desktopWidget && !root.isSnapshot && DesktopFiles.desktopFocused
 }
}
