import "../../../island-shelf"
pragma ComponentBehavior: Bound

import qs.settingsapp
import QtQuick
import Quickshell
import QtQuick.Layouts
import qs.components
import qs.services
import qs.ui.settings.widgets

ContentPage {
    id: root
    signal navigate(string page)

    property string glassTarget: "*"
    readonly property bool advanced:appearanceControls.advanced

    readonly property var accents: [
        { name: I18n.tr("Bleu"),     hex: "#0088ff" },
        { name: I18n.tr("Violet"),   hex: "#cb30e0" },
        { name: I18n.tr("Rose"),     hex: "#ff2d55" },
        { name: I18n.tr("Rouge"),    hex: "#ff383c" },
        { name: I18n.tr("Orange"),   hex: "#ff8d28" },
        { name: I18n.tr("Jaune"),    hex: "#ffcc00" },
        { name: I18n.tr("Vert"),     hex: "#34c759" },
        { name: I18n.tr("Graphite"), hex: "#8e8e93" }
    ]

    component StyleTile: Item {
        id: tile

        required property string label
        required property bool selected
        property string palette: "glass"
        property color windowTint: tile.pal.window
        property color sidebarTint: tile.pal.panel
        signal picked()

        readonly property var pal: Theme.palettes[tile.palette]

        implicitWidth: 132
        implicitHeight: 84 + 8 + _label.implicitHeight

        Rectangle {
            id: _preview
            width: 132
            height: 84
            radius: 10
            clip: true
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#3a6fd8" }
                GradientStop { position: 0.55; color: "#8a5bd0" }
                GradientStop { position: 1.0; color: "#e0728a" }
            }

            Rectangle {
                x: 10
                y: 10
                width: 84
                height: 52
                radius: 6
                color: tile.windowTint
                border.width: 1
                border.color: tile.pal.panelRim
                clip: true

                Rectangle {
                    width: 22
                    height: parent.height
                    color: tile.sidebarTint
                }

                Rectangle { x: 28; y: 8;  width: 40; height: 4; radius: 2; color: tile.pal.textSecondary }
                Rectangle { x: 28; y: 18; width: 52; height: 3; radius: 1.5; color: tile.pal.textTertiary }
                Rectangle { x: 28; y: 25; width: 46; height: 3; radius: 1.5; color: tile.pal.textTertiary }
                Rectangle { x: 28; y: 36; width: 20; height: 7; radius: 3.5; color: tile.pal.accent }
            }

            Rectangle {
                width: 38
                height: 5
                radius: 2.5
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 5
                color: "#66ffffff"
            }
        }

        Rectangle {
            anchors.fill: _preview
            anchors.margins: -4
            radius: 14
            color: "transparent"
            border.width: 3
            border.color: Theme.accent
            visible: tile.selected
        }

        CFText {font.family:'SF Pro Text';
            id: _label
            anchors.top: _preview.bottom
            anchors.topMargin: 8
            anchors.horizontalCenter: _preview.horizontalCenter
            text: tile.label
            font.pixelSize: 12
            font.weight: tile.selected ? Font.DemiBold : Font.Normal
            gray: !tile.selected
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: tile.picked()
        }
    }

    component ParamSlider: ConfigSlider {
        id: ps

        property real source: 0
        signal committed(real v)

        Binding {
            target: ps
            property: "value"
            value: ps.source
        }

        onMoved: function(v) { ps.committed(v) }
    }

    component ParamSwitch: ConfigSwitch {
        id: pw

        property bool source: false
        signal committed(bool v)

        Binding {
            target: pw
            property: "checked"
            value: pw.source
        }

        onToggled: function(v) { pw.committed(v) }
    }

    component BlurParam: Loader {
        id: param

        required property var spec

        Layout.fillWidth: true
        sourceComponent: param.spec.type === "bool" ? _boolComp : _numComp

        Component {
            id: _numComp

            ParamSlider {
                text: param.spec.label
                from: param.spec.min
                to: param.spec.max
                decimals: param.spec.type === "int" ? 0 : (param.spec.max <= 2 ? 3 : 1)
                source: Number(Theme.blurValue(param.spec.key))
                onCommitted: function(v) {
                    Theme.setBlurParam(param.spec.key, param.spec.type === "int" ? Math.round(v) : v)
                }
            }
        }

        Component {
            id: _boolComp

            ParamSwitch {
                text: param.spec.label
                source: Theme.blurValue(param.spec.key) === true
                onCommitted: function(v) { Theme.setBlurParam(param.spec.key, v) }
            }
        }
    }

    AppearanceControls{id:appearanceControls;onNavigate:page=>root.navigate(page)}

    ContentSection {
        title: I18n.tr("Interface Scale")
        visible:root.advanced
        SettingsFormRow {
            Layout.fillWidth: true
            CFText {font.family:'SF Pro Text'; text: I18n.tr("Shell Scale"); color: Theme.textPrimary; Layout.fillWidth: true }
            TahoeCombo {
                model: ["75%", "90%", "100%", "110%", "125%", "150%", "175%", "200%"]
                currentIndex: [.75,.9,1,1.1,1.25,1.5,1.75,2].indexOf(ShellConfig.options.general.shellScale)
                onActivated: index => ShellConfig.options.general.shellScale=[.75,.9,1,1.1,1.25,1.5,1.75,2][index]
            }
            TahoeButton { settingsAction:true;
                text: I18n.tr("Apply & Reload")
                onClicked: Quickshell.execDetached(["systemd-run","--user","--scope","--slice=session.slice","--collect","--quiet","--","sh","-c","sleep 0.7; rice-shell restart"])
            }
        }
    }
    ColumnLayout{Layout.fillWidth:true;visible:root.advanced;spacing:24
    ContentSection {
        title: I18n.tr("Personnalisation du style")

        ParamSlider {
            text: I18n.tr("Intensité de la teinte du verre")
            from: 0
            to: 0.9
            decimals: 2
            source: Theme.isLight ? ShellConfig.options.appearance.glassTintLight : ShellConfig.options.appearance.glassTintDark
            onCommitted: function(v) {
                if (Theme.isLight)
                    ShellConfig.options.appearance.glassTintLight = v
                else
                    ShellConfig.options.appearance.glassTintDark = v
            }
        }

        ConfigSwitch {
            text: I18n.tr("Assombrir le verre sur fond clair")
            description: I18n.tr("Teinte plus sombrement le verre quand ce qui se trouve derrière lui (fond, vidéo, fenêtre) est trop lumineux")
            checked: ShellConfig.options.appearance.glassAutoDarken
            onToggled: function(v) { ShellConfig.options.appearance.glassAutoDarken = v }
        }

        ParamSlider {
            visible: ShellConfig.options.appearance.glassAutoDarken
            text: I18n.tr("Seuil de luminosité")
            from: 0.3
            to: 0.95
            decimals: 2
            source: ShellConfig.options.appearance.glassDarkenThreshold
            onCommitted: function(v) { ShellConfig.options.appearance.glassDarkenThreshold = v }
        }

        ParamSlider {
            visible: ShellConfig.options.appearance.glassAutoDarken
            text: I18n.tr("Force de l'assombrissement")
            from: 0
            to: 0.8
            decimals: 2
            source: ShellConfig.options.appearance.glassDarkenStrength
            onCommitted: function(v) { ShellConfig.options.appearance.glassDarkenStrength = v }
        }

    }
    ContentSection {
        title: I18n.tr("Liquid Glass par élément")

        

        GlassFilters {
            Layout.fillWidth: true
            selected: root.glassTarget
            onPicked: target => root.glassTarget = target
        }

        Repeater {
            model: Theme.elementSpecs

            ParamSlider {
                id: gs

                required property var modelData

                Layout.fillWidth: true
                text: gs.modelData.label
                from: gs.modelData.min
                to: gs.modelData.max
                decimals: gs.modelData.max <= 2 ? 2 : 1
                source: Theme.glassValue(root.glassTarget, gs.modelData.key)
                onCommitted: function(v) { Theme.setGlassParam(root.glassTarget, gs.modelData.key, v) }
            }
        }

        TahoeButton { settingsAction:true;objectName:'reset-glass-element';Layout.alignment:Qt.AlignRight;text:I18n.tr("Réinitialiser cet élément");onClicked:Theme.resetGlassElement(root.glassTarget)
            
        }
    }

    ContentSection {
        title: I18n.tr("Thème de flou Hyprland")

        

        Flow {
            Layout.fillWidth: true
            spacing: 20

            StyleTile {
                label: I18n.tr("Aucun")
                selected: !Theme.compositorBlur
                palette: "glass"
                windowTint: "#40ffffff"
                sidebarTint: "#30ffffff"
                onPicked: Theme.setBlurPreset("")
            }

            Repeater {
                model: Theme.blurPresets

                StyleTile {
                    id: presetTile

                    required property var modelData

                    label: presetTile.modelData.name
                    selected: Theme.blurPreset === presetTile.modelData.id
                    palette: "glass"
                    windowTint: "#a0101010"
                    sidebarTint: "#50101010"
                    onPicked: Theme.setBlurPreset(presetTile.modelData.id)
                }
            }
        }

        CFText {font.family:'SF Pro Text';
            Layout.fillWidth: true
            visible: Theme.compositorBlur && Theme.blurPresetData !== null
            text: Theme.blurPresetData ? Theme.blurPresetData.description : I18n.tr("")
            font.pixelSize: 12
            gray: true
            wrapMode: Text.WordWrap
        }

        CFText {font.family:'SF Pro Text';
            Layout.fillWidth: true
            visible: Theme.compositorBlur && ShellConfig.options.appearance.blurStatus.length > 0 && ShellConfig.options.appearance.blurStatus !== "ok"
            text: ShellConfig.options.appearance.blurStatus === "ok" ? I18n.tr("Hyprland a accepté le préréglage et les règles de couches.") : I18n.tr("Hyprland a répondu : ") + ShellConfig.options.appearance.blurStatus
            font.pixelSize: 12
            color: ShellConfig.options.appearance.blurStatus === "ok" ? Theme.textSecondary : "#ff453a"
            wrapMode: Text.WordWrap
        }
    }

    ContentSection {
        title: I18n.tr("Fenêtres et couches")

        ParamSlider {
            text: I18n.tr("Opacité des fenêtres actives")
            from: 0.3
            to: 1.0
            decimals: 2
            source: Theme.blurWindowOpacity
            onCommitted: function(v) { ShellConfig.options.appearance.blurWindowOpacity = v }
        }

        ParamSlider {
            text: I18n.tr("Opacité des fenêtres inactives")
            from: 0.3
            to: 1.0
            decimals: 2
            source: Theme.blurWindowOpacityInactive
            onCommitted: function(v) { ShellConfig.options.appearance.blurWindowOpacityInactive = v }
        }

        ParamSwitch {
            text: I18n.tr("Appliquer le flou aux couches Quickshell")
            description: I18n.tr("Barre, dock, panneaux, Spotlight, notifications et OSD.")
            source: ShellConfig.options.appearance.blurLayers
            onCommitted: function(v) { ShellConfig.options.appearance.blurLayers = v }
        }

        ParamSwitch {
            text: I18n.tr("Flou des menus des couches")
            source: ShellConfig.options.appearance.blurLayerPopups
            onCommitted: function(v) { ShellConfig.options.appearance.blurLayerPopups = v }
        }

        ParamSlider {
            text: I18n.tr("Seuil de transparence des couches")
            from: 0
            to: 1
            decimals: 2
            source: ShellConfig.options.appearance.layerIgnoreAlpha
            onCommitted: function(v) { ShellConfig.options.appearance.layerIgnoreAlpha = v }
        }

        ParamSlider {
            text: I18n.tr("Opacité des surfaces du shell")
            from: 0
            to: 1
            decimals: 2
            source: ShellConfig.options.appearance.blurSurfaceAlpha
            onCommitted: function(v) { ShellConfig.options.appearance.blurSurfaceAlpha = v }
        }
    }

    ContentSection {
        title: I18n.tr("Réglages du flou")

        Repeater {
            model: Theme.blurGeneral

            BlurParam {
                required property var modelData
                spec: modelData
            }
        }
        TahoeButton { settingsAction:true;Layout.alignment:Qt.AlignRight;Layout.rightMargin:-8;text:I18n.tr("Réinitialiser le flou");onClicked:Theme.resetBlurParams()
        
    }
    }

    ContentSection {
        title: Theme.blurPresetData ? I18n.tr("Réglages ") + Theme.blurPresetData.name : ""
        visible: Theme.variantSpecList.length > 0

        Repeater {
            model: Theme.variantSpecList

            BlurParam {
                required property var modelData
                spec: modelData
            }
        }
    }



    }
}
