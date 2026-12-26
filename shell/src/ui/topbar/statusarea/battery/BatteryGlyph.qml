// COPYRIGHT AND PROVENANCE NOTICE
// Canonical source: https://github.com/lestercorderomurillo/macos-tahoe-liquid-kde
// STRIPPING REQUIRED NOTICES FROM DISTRIBUTED COPIES WILL VIOLATE THE LICENSE.
// Adapted for Quickintosh (Hyprland / Quickshell, no KDE dependencies) on 2026-12-26.
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Menu bar battery capsule: a rounded pill whose translucent track fills to
// the charge level, with the percentage (and charging bolt or plug) cut out
// so the wallpaper/bar shows through.

import QtQuick
import QtQuick.Window
import Qt5Compat.GraphicalEffects
import QtQuick.Shapes
import qs.services

Item {
    id: glyph
    objectName: "batteryGlyph"
    property real percent: 0
    property bool charging: false
    property bool plugged: false
    readonly property bool showPlug: plugged && !charging
    property bool lowPower: false
    property bool showPercent: true
    property color color: "white"

    readonly property real level: Math.max(0, Math.min(100, Number(percent) || 0))
    readonly property bool critical: !charging && !plugged && level <= 10
    readonly property color fillColor: critical ? "#ff3b30" : lowPower ? "#ffcc00" : color
    readonly property string caption: showPercent ? String(Math.round(level)) : ""
    readonly property bool cut: caption.length > 0 || charging || showPlug

    implicitWidth: body.width + 1 + nub.width
    implicitHeight: body.height

    readonly property size layerSize: Qt.size(
        Math.ceil(width * Math.max(1, Screen.devicePixelRatio) * 2),
        Math.ceil(height * Math.max(1, Screen.devicePixelRatio) * 2)
    )

    Item {
        id: art
        anchors.fill: parent
        visible: !glyph.cut
        layer.enabled: glyph.cut
        layer.smooth: true
        layer.textureSize: glyph.layerSize

        Rectangle {
            id: body
            width: 27
            height: 13
            radius: 4.5
            color: glyph.color
            opacity: 0.4
        }

        Item {
            objectName: "batteryFill"
            width: Math.round(body.width * glyph.level / 50) / 2
            height: body.height
            clip: true
            Rectangle {
                width: body.width
                height: body.height
                radius: body.radius
                color: glyph.fillColor
            }
        }

        Rectangle {
            id: nub
            x: body.width + 1
            y: (body.height - height) / 2
            width: 1.5
            height: 4.5
            radius: 0.75
            color: glyph.color
            opacity: 0.4
        }
    }

    OpacityMask {
        anchors.fill: parent
        visible: glyph.cut
        source: art
        maskSource: cutoutSource
        invert: true
    }

    ShaderEffectSource {
        id: cutoutSource
        anchors.fill: parent
        visible: false
        sourceItem: glyph.cut ? cutout : null
        hideSource: true
        smooth: true
        textureSize: glyph.layerSize
    }

    Item {
        id: cutout
        anchors.fill: parent

        Row {
            x: (body.width - width) / 2
            y: (body.height - height) / 2
            spacing: 0.5

            Shape {
                objectName: "batteryGlyphBolt"
                visible: glyph.charging
                width: 6
                height: 10
                anchors.verticalCenter: parent.verticalCenter
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: "transparent"
                    fillColor: "white"
                    startX: 3.9; startY: 0
                    PathLine { x: 0.2; y: 5.8 }
                    PathLine { x: 2.8; y: 5.8 }
                    PathLine { x: 2.1; y: 10 }
                    PathLine { x: 5.8; y: 4.2 }
                    PathLine { x: 3.2; y: 4.2 }
                    PathLine { x: 3.9; y: 0 }
                }
            }

            Shape {
                objectName: "batteryGlyphPlug"
                visible: glyph.showPlug
                width: 6
                height: 10
                anchors.verticalCenter: parent.verticalCenter
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: "transparent"
                    fillColor: "white"
                    startX: 1.5; startY: 0.5
                    PathLine { x: 2.4; y: 0.5 }
                    PathLine { x: 2.4; y: 3.3 }
                    PathLine { x: 3.6; y: 3.3 }
                    PathLine { x: 3.6; y: 0.5 }
                    PathLine { x: 4.5; y: 0.5 }
                    PathLine { x: 4.5; y: 3.3 }
                    PathLine { x: 5.4; y: 3.3 }
                    PathLine { x: 5.4; y: 5.2 }
                    PathLine { x: 4.4; y: 6.7 }
                    PathLine { x: 3.5; y: 6.7 }
                    PathLine { x: 3.5; y: 9.5 }
                    PathLine { x: 2.5; y: 9.5 }
                    PathLine { x: 2.5; y: 6.7 }
                    PathLine { x: 1.6; y: 6.7 }
                    PathLine { x: 0.6; y: 5.2 }
                    PathLine { x: 0.6; y: 3.3 }
                    PathLine { x: 1.5; y: 3.3 }
                    PathLine { x: 1.5; y: 0.5 }
                }
            }

            Text {
                objectName: "batteryGlyphCaption"
                visible: text.length > 0
                anchors.verticalCenter: parent.verticalCenter
                anchors.verticalCenterOffset: 0.25
                text: glyph.caption
                color: "white"
                font.family: "SF Pro Text"
                font.pixelSize: (glyph.charging || glyph.showPlug) && glyph.caption.length > 2 ? 9 : 10
                font.weight: Font.DemiBold
                font.letterSpacing: -0.2
                renderType: TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
            }
        }
    }
}
