import QtQuick
import QtQuick.Window
import Quickshell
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
    readonly property bool animating: clock.running
    readonly property string shaderKind: kind === 'sun' ? 'sun' : kind === 'moon' ? 'stars' : ['cloud','partly','partlyNight','fog'].includes(kind) ? 'cloud' : ['rain','storm'].includes(kind) ? 'rain' : kind === 'snow' ? 'snow' : ''
    readonly property color skyTop: !kind ? '#242831' : !daylight ? '#172b49' : ['rain','storm'].includes(kind) ? '#35536d' : kind === 'snow' ? '#50677e' : kind === 'fog' ? '#506172' : kind === 'cloud' ? '#48627b' : '#3f6fa7'
    readonly property color skyBottom: !kind ? '#171c25' : !daylight ? '#0c192d' : ['rain','storm'].includes(kind) ? '#1d344a' : kind === 'snow' ? '#2d465e' : kind === 'fog' ? '#334957' : kind === 'cloud' ? '#2c455e' : '#315a89'
    Rectangle {
        id: sky
        anchors.fill: parent
        radius: root.cornerRadius
        gradient: Gradient {
            GradientStop { position: 0; color: root.skyTop }
            GradientStop { position: 1; color: root.skyBottom }
        }
    }
    Loader {
        id: rainParticles
        active: effectLoader.active && root.shaderKind === 'rain'
        sourceComponent: RainParticles { seed: root.seed }
    }
    ShaderEffectSource {
        id: rainTexture
        visible: false
        sourceItem: rainParticles.item
        hideSource: true
        live: root.animating && root.shaderKind === 'rain'
        textureSize: Qt.size(120, 1)
        smooth: false
    }
    Loader {
        id: effectLoader
        anchors.fill: parent
        active: root.presented && root.active && !root.resettingEffect && RenderingState.ambientAnimations && root.intensity > 0 && !!root.shaderKind
        sourceComponent: ShaderEffect {
            objectName: 'weather-atmosphere-shader'
            property var particles: rainTexture
            property int particleCount: rainParticles.item?.count || 0
            property real time: root.shaderTime
            property real itemWidth: width
            property real itemHeight: height
            property color bgColor: root.skyTop
            property real cornerRadius: Math.min(root.cornerRadius, width / 2, height / 2)
            property real alternative: root.kind === 'fog' ? 1 : 0
            opacity: Math.min(1, Math.max(0, root.intensity) * (root.shaderKind === 'rain' ? 1 : root.shaderKind === 'sun' ? .28 : root.shaderKind === 'snow' ? .14 : root.shaderKind === 'cloud' ? .35 : .45))
            fragmentShader: String(root.shaderOverride).length > 0 ? root.shaderOverride : Qt.resolvedUrl(Quickshell.shellDir + '/assets/shaders/weather/weather_' + root.shaderKind + '.frag.qsb')
        }
    }
    // The unchanged static sky remains visible even when a shader cannot load.
    Timer {
        id: clock
        interval: 50
        repeat: true
        running: effectLoader.active && effectLoader.item?.status !== ShaderEffect.Error && root.speed > 0
        onTriggered: {
            const speed=Math.max(0,Math.min(3,root.speed))
            root.shaderTime += (root.shaderKind === 'rain' ? interval / 1000 : .5) * speed
            if(root.shaderKind === 'rain' && rainParticles.item)rainParticles.item.advance(interval / 1000 * speed)
        }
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
