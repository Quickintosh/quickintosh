import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
import qs.settingsapp
import qs.ui.settings.widgets
SettingsCard{
 title:I18n.tr('Screen Corners')
 readonly property var cfg:ShellConfig.options.edges
 SettingsRow{label:I18n.tr('Rounded screen corners');kind:'switch';checked:cfg.roundedCorners;onToggled:value=>cfg.roundedCorners=value}
 ConfigSlider{visible:cfg.roundedCorners;text:I18n.tr('Radius');from:0;to:80;decimals:0;value:cfg.cornerRadius;onMoved:value=>cfg.cornerRadius=Math.round(value)}
 SettingsRow{label:I18n.tr('Hide corners in full screen');kind:'switch';checked:cfg.hideCornersFullscreen;separator:false;onToggled:value=>cfg.hideCornersFullscreen=value}
}
