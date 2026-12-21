pragma Singleton
import QtQuick
import Quickshell
import qs.services

Singleton {
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property int percent:Math.max(85,Math.min(100,prefs.gamingSafePercent))
    readonly property real fraction:GameMode.quickGaming?percent/100:1
    function safeInset(screen) {
        return Math.round(Math.max(screen?.width || 0,screen?.height || 0)*(1-fraction)*.5)
    }
    function time(date,prefix="") {
        return I18n.date(date,prefix+(prefs.gamingClock12?"h:mm AP":"HH:mm"))
    }
    readonly property var languages:["auto","pt_BR","en","es"]
    readonly property var layouts:["QWERTY","AZERTY","QWERTZ"]
    readonly property var styles:["auto","Xbox","PlayStation","Nintendo","Generic","keyboard"]
    function language(value) {
        return ({pt_BR:"Português (Brasil)",en:"English",es:"Español"})[value] || I18n.tr("Automatic")
    }
    // Accessible from both console settings and each controller's menu.
    function promptRows() {
        return styles.map(value=>({
            id:"style."+value,label:style(value),family:value,terminal:true,
            icon:value===prefs.gamingPromptFamily?"check":value==="keyboard"?"keyboard":value==="Generic"?"crosshair":"game",
            value:value===prefs.gamingPromptFamily?I18n.tr("In use"):""
        }))
    }
    function toggle(id,name,preference,icon="") {
        return {id:id,label:I18n.tr(name),icon:icon,toggle:prefs[preference],preference:preference}
    }
    function keyboardRows() {
        return [{id:"keyboardLang",label:I18n.tr("Language"),icon:"globe",stepper:true,
                value:language(prefs.gamingKeyLang==="auto"?I18n.lang:prefs.gamingKeyLang),
                detail:prefs.gamingKeyLang==="auto"?I18n.tr("Follow system language"):""},
            {id:"keyLayout",label:I18n.tr("Layout"),icon:"layout",stepper:true,value:prefs.gamingKeyLayout},
            toggle("lower","Start in lowercase","gamingKeyLower","text"),
            toggle("autoShift","Auto-capitalization","gamingAutoShift","type"),
            toggle("repeatDelete","Hold to delete","controllerDelete","delete"),
            {id:"tryKeys",label:I18n.tr("Test keyboard"),icon:"keyboard"}]
    }
    function applyInputSetting(row,step) {
        if(row.family)prefs.gamingPromptFamily=row.family
        else if(row.preference)prefs[row.preference]=!prefs[row.preference]
        else if(row.id==="keyboardLang" || row.id==="keyLayout") {
            const locale=row.id==="keyboardLang"
            const field=locale?"gamingKeyLang":"gamingKeyLayout"
            const options=locale?languages:layouts
            prefs[field]=options[(Math.max(0,options.indexOf(prefs[field]))+(step || 1)+options.length)%options.length]
        } else return false
        return true
    }
    function style(value) {
        if(value==="keyboard")return I18n.tr("Keyboard")
        if(value==="Generic")return I18n.tr("Button positions")
        return styles.includes(value) && value!=="auto"?value:I18n.tr("Automatic")
    }
}
