import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Widgets
import qs.services

// Atmospheric backgrounds, never icon glyphs. Noctalia's MIT shader sources
// and attribution ship in assets/shaders/weather (see PROVENANCE.json).
Item {
    id: root
    objectName: 'weather-atmosphere'
    property string kind: ''
    property bool active: true
    property real intensity: 1
    property real speed: 1
    property bool lightning: true
    property color dropColor: '#9cd9ff'
    property int seed: 0
    property bool daylight: !['moon','partlyNight'].includes(kind)
    property real cornerRadius: 16
    property url shaderOverride: ''
    property real shaderTime: seed
    property bool resettingEffect: false
    function resetEffect(){resettingEffect=true;Qt.callLater(()=>root.resettingEffect=false)}
    onShaderKindChanged: resetEffect()
    onShaderOverrideChanged: resetEffect()
    readonly property bool presented: visible && width > 0 && height > 0 && !!Window.window && Window.window.visible
    readonly property bool animating: clock.running || !!rainFilm.item?.playing
    readonly property string shaderKind: kind === 'sun' ? 'sun' : kind === 'moon' ? 'stars' : ['cloud','partly','partlyNight','fog'].includes(kind) ? 'cloud' : ['rain','storm'].includes(kind) ? 'rain' : kind === 'snow' ? 'snow' : ''
    readonly property color skyTop: !kind ? '#242831' : !daylight ? '#172b49' : ['rain','storm'].includes(kind) ? '#35536d' : kind === 'snow' ? '#50677e' : kind === 'fog' ? '#506172' : kind === 'cloud' ? '#48627b' : '#3f6fa7'
    readonly property color skyBottom: !kind ? '#171c25' : !daylight ? '#0c192d' : ['rain','storm'].includes(kind) ? '#1d344a' : kind === 'snow' ? '#2d465e' : kind === 'fog' ? '#334957' : kind === 'cloud' ? '#2c455e' : '#315a89'
    Rectangle {
        id: sky
        objectName:'weather-sky-background'
        anchors.fill: parent
        radius: root.cornerRadius
        gradient: Gradient {
            GradientStop { position: 0; color: root.skyTop }
            GradientStop { position: 1; color: root.skyBottom }
        }
        ClippingRectangle {
            id:rainBackdrop
            objectName:'weather-rain-backdrop'
            anchors.fill:parent
            radius:root.cornerRadius
            color:'transparent'
            Image {
                anchors.fill:parent
                visible:root.shaderKind==='rain' && root.active && root.intensity>0
                source:visible ? Qt.resolvedUrl(Quickshell.shellDir+'/assets/weather-backgrounds/rain.webp'):''
                sourceSize:Qt.size(Math.min(root.width*2,1024),Math.min(root.height*2,768))
                fillMode:Image.PreserveAspectCrop
                opacity:.36
            }
        }
    }
    ShaderEffectSource {
        id:rainBackground;visible:false;sourceItem:rainFilm.active ? sky:null
        hideSource:false;live:root.presented
    }
    Loader {
        id:rainFilm
        anchors.fill:parent
        active:root.presented && root.active && !root.resettingEffect && root.intensity>0 && root.shaderKind==='rain'
        sourceComponent:Item {
            readonly property bool playing:film.playing && film.status===Image.Ready && film.frameCount>1
            AnimatedImage {
                id:film;objectName:'weather-rain-frames';anchors.fill:parent
                source:Qt.resolvedUrl(Quickshell.shellDir+'/assets/weather-frames/rain-loop.webp')
                asynchronous:true;cache:false;smooth:true
                fillMode:Image.Stretch
                playing:root.presented && RenderingState.ambientAnimations && root.speed>0 && optics.status!==ShaderEffect.Error
            }
            ShaderEffectSource {
                id:frameTexture;visible:false;sourceItem:film;hideSource:true;live:film.playing;smooth:true
            }
            ShaderEffect {
                id:optics;objectName:'weather-film-shader';anchors.fill:parent
                property var source:rainBackground
                property var relief:frameTexture
                property real itemWidth:width
                property real itemHeight:height
                property real cornerRadius:Math.min(root.cornerRadius,width/2,height/2)
                fragmentShader:String(root.shaderOverride).length>0 ? root.shaderOverride:Qt.resolvedUrl(Quickshell.shellDir+'/assets/shaders/weather/weather_film.frag.qsb')
            }
        }
    }
    Loader {
        id: effectLoader
        anchors.fill: parent
        active: root.presented && root.active && !root.resettingEffect && RenderingState.ambientAnimations && root.intensity > 0 && !!root.shaderKind && root.shaderKind!=='rain'
        sourceComponent: ShaderEffect {
            objectName: 'weather-atmosphere-shader'
            property real time: root.shaderTime
            property real itemWidth: width
            property real itemHeight: height
            property color bgColor: root.skyTop
            property real cornerRadius: Math.min(root.cornerRadius, width / 2, height / 2)
            property real alternative: root.kind === 'fog' ? 1 : 0
            opacity: Math.min(.65, Math.max(0, root.intensity) * (root.shaderKind === 'sun' ? .28 : root.shaderKind === 'snow' ? .14 : root.shaderKind === 'cloud' ? .35 : .45))
            fragmentShader: String(root.shaderOverride).length > 0 ? root.shaderOverride : Qt.resolvedUrl(Quickshell.shellDir + '/assets/shaders/weather/weather_' + root.shaderKind + '.frag.qsb')
        }
    }
    // Rain plays baked raster frames; only other weather advances this clock.
    // Other atmospheric shaders retain their visibility-aware animation.
    Timer {
        id: clock
        interval: 50
        repeat: true
        running: effectLoader.active && effectLoader.item?.status !== ShaderEffect.Error && root.speed > 0
        onTriggered: root.shaderTime+=.5*Math.max(0,Math.min(3,root.speed))
    }
    Rectangle {
        anchors.fill: parent
        radius: root.cornerRadius
        color: 'white'
        opacity: root.animating && root.kind === 'storm' && root.lightning && root.shaderTime % 310 < 1 ? .06 : 0
    }
    Rectangle {
        anchors.fill: parent
        radius: root.cornerRadius
        gradient: Gradient {
            GradientStop { position: 0; color: '#18000000' }
            GradientStop { position: 1; color: '#30000000' }
        }
    }
}
