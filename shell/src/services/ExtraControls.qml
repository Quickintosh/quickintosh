pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
Singleton{
 id:root
 readonly property var microphone:Pipewire.defaultAudioSource
 readonly property bool microphoneMuted:!!microphone?.audio?.muted
 PwObjectTracker{objects:root.microphone ? [root.microphone]:[]}
 readonly property var entries:[
  {id:'extra_clipboard',title:I18n.tr('Clipboard'),icon:'notch/clipboard.svg',category:'utilities',w:1,h:1,subtitle:''},
  {id:'extra_notifications',title:I18n.tr('Notifications'),icon:'notch/bell.svg',category:'utilities',w:1,h:1,subtitle:''},
  {id:'extra_microphone',title:I18n.tr('Microphone'),icon:'notch/mic.svg',category:'media',w:1,h:1,subtitle:''},
  {id:'extra_ocr',title:I18n.tr('Copy Text from Screen'),icon:'search.svg',category:'screen',w:1,h:1,subtitle:''},
  {id:'extra_color',title:I18n.tr('Color Picker'),icon:'settings/appearance.svg',category:'screen',w:1,h:1,subtitle:''},
  {id:'extra_wallpaper',title:I18n.tr('Wallpaper'),icon:'notch/image.svg',category:'display',w:1,h:1,subtitle:''},
  {id:'extra_settings',title:I18n.tr('Settings'),icon:'settings/general.svg',category:'utilities',w:1,h:1,subtitle:''},
  {id:'extra_quicknote',title:I18n.tr('Quick Note'),icon:'notch/book.svg',category:'utilities',w:1,h:1,subtitle:''}
 ]
 function available(id){return id!=='extra_microphone' || !!microphone?.audio}
 function active(id){return id==='extra_microphone' && microphoneMuted}
 function run(id){
  if(id==='extra_microphone'){if(microphone?.audio)microphone.audio.muted=!microphone.audio.muted;return}
  const actions={extra_clipboard:['rice','clipboard'],extra_notifications:['rice','notifications'],extra_ocr:['capture','ocr'],extra_color:['capture','colorPicker'],extra_wallpaper:['rice','wallpaper'],extra_settings:['rice','settings'],extra_quicknote:['rice','quickNote']}
  const command=actions[id];if(command)Quickshell.execDetached(['quickintosh','ipc','call'].concat(command))
 }
}
