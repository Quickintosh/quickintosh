import QtQuick
import Quickshell
import QtQuick.Layouts
import qs.components
import qs.services
import qs.settingsapp
import qs.ui.settings.widgets
ContentPage {
 id: root
    signal navigate(string page)
 Component.onCompleted:{if(String(WidgetState.dimWidgets)==='true')WidgetState.dimWidgets='auto';else if(String(WidgetState.dimWidgets)==='false')WidgetState.dimWidgets='never'}
 SettingsCard{title:I18n.tr('Desktop Widgets')
  SettingsRow{label:I18n.tr('Show Widgets');kind:'switch';checked:WidgetState.showDesktopWidgets;onToggled:value=>WidgetState.showDesktopWidgets=value}
  SettingsRow{label:I18n.tr('Appearance');kind:'navigate';value:I18n.tr('Icons & Widgets');onActivated:root.navigate('appearance')}
  SettingsRow{label:I18n.tr('Surface');kind:'choice';choices:['Liquid Glass','Solid','Transparent'];selection:['glass','solid','transparent'].indexOf(WidgetState.widgetMaterial);onPicked:index=>WidgetState.widgetMaterial=['glass','solid','transparent'][index]}
  SettingsRow{label:I18n.tr('Dim Widgets');kind:'choice';choices:['Automatically','Always','Never'];selection:Math.max(0,['auto','always','never'].indexOf(WidgetState.dimWidgets));onPicked:index=>WidgetState.dimWidgets=['auto','always','never'][index]}
  SettingsRow{label:I18n.tr('Placement Grid');description:I18n.tr('How finely widgets snap when you move them.');kind:'choice';choices:['Coarse','Fine','Finer'];selection:['coarse','fine','finer'].indexOf(WidgetState.placementGrid);onPicked:index=>WidgetState.widgetGrid=['coarse','fine','finer'][index]}
  SettingsRow{label:I18n.tr('Free Placement with Control');kind:'switch';checked:WidgetState.allowCtrlFreePlacement;onToggled:value=>WidgetState.allowCtrlFreePlacement=value}
  SettingsRow{label:I18n.tr('Avoid Desktop Icons');kind:'switch';checked:WidgetState.avoidDesktopIcons;onToggled:value=>WidgetState.avoidDesktopIcons=value;separator:false}
 }
 SettingsCard{title:I18n.tr('Widget Gallery')
  SettingsRow{label:I18n.tr('Desktop Widgets');kind:'button';buttonText:I18n.tr('Edit Widgets…');onActivated:Quickshell.execDetached(['quickintosh','ipc','call','rice','widgetGallery','desktop'])}
  SettingsRow{label:I18n.tr('Notification Center');kind:'button';buttonText:I18n.tr('Edit Widgets…');onActivated:Quickshell.execDetached(['quickintosh','ipc','call','rice','widgetGallery','notifCenter']);separator:false}
 }
 SettingsCard{title:I18n.tr('Personalization')
  SettingsRow{label:I18n.tr('Weather');kind:'navigate';onActivated:root.navigate('weather');separator:false}
 }
}
