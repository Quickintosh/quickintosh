"""Install only the approved capture/phone actions; leave other controls alone."""
import json
import shutil


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Control actions anchor ({text.count(old)}): {old[:90]}')
    return text.replace(old, new, 1)


def integrate_actions(root, here, block):
    destination = root / 'ui/topbar/statusarea/controlcenter'
    for name in ['ControlActions.qml', 'ControlTooltip.qml']:
        shutil.copyfile(here / name, destination / name)
    qmldir = destination / 'qmldir'
    # A directory without qmldir exports its QML files implicitly. Never replace
    # that with a partial manifest that would hide the existing panel types.
    if qmldir.exists():
        qmldir.write_text(qmldir.read_text() + '\nControlActions ControlActions.qml\nControlTooltip ControlTooltip.qml\n')
    path = destination / 'ControlCenter.qml'
    text = path.read_text()
    # Glass Display/Sound tracks keep the pale fill in both themes. Other
    # TahoeSlider consumers (notably Settings) retain their accent default.
    for widget in ['displayWidget', 'volumeWidget']:
        start = text.index('                                id: ' + widget)
        end = block(text, text.rfind('delegate: BoxButton {', 0, start))
        section = replace_once(text[start:end], '                                CFSlider {',
                               '                                CFSlider {\n                                    fillColor: "#f5f5f7"')
        text = text[:start] + section + text[end:]
    # Playback is event-driven; the old three-second playerctl status poll made
    # the transport glyph lag behind audio in both compact and expanded cards.
    text = replace_once(text, '    property bool   musicPlaying: false',
                        '    readonly property bool musicPlaying: MprisState.isPlaying')
    start = text.index('    Process {\n        id: _pStatus')
    text = text[:start] + text[block(text, start):]
    text = replace_once(text, '            _pStatus.running = true\n', '')
    for process, action in [('_pPlay', 'togglePlaying'), ('_pPrev', 'previous'), ('_pNext', 'next')]:
        start = text.index('    Process { id: ' + process + ';')
        text = text[:start] + text[block(text, start):]
        text = text.replace(process + '.running = true', 'MprisState.' + action + '()')
    # Resolve the producing application exactly as the island does, without
    # using tiny website favicons or track covers in the compact control card.
    text = replace_once(text, '    property string musicArt:     ""',
                        "    readonly property string musicArt: !MprisState.hasPlayer ? '' : MprisState.applicationArtUrl || IconResolver.forApp(MprisState.playerApplication) || IconResolver.byName(MprisState.activePlayer.desktopEntry || MprisState.activePlayer.identity.toLowerCase())")
    text = replace_once(text, '    property string musicTitle:  "Not Playing"',
                        '    readonly property string musicTitle: MprisState.trackTitle || "Not Playing"')
    text = replace_once(text, '    property string musicArtist: ""',
                        '    readonly property string musicArtist: MprisState.trackArtist')
    for process in ['_pTitle', '_pArtist', '_pArt']:
        start = text.index('    Process {\n        id: ' + process)
        text = text[:start] + text[block(text, start):]
    start = text.index('    Timer {\n        interval: 3000')
    text = text[:start] + text[block(text, start):]
    start = text.index('                                    PlayerArt {\n                                        id: artRect')
    end = block(text, start)
    text = text[:start] + '''                                    Image {
                                        id: artRect
                                        objectName: "control-media-application-icon"
                                        x:12; y:12; width:52; height:52
                                        source:root.musicArt
                                        sourceSize:Qt.size(Math.ceil(width*Screen.devicePixelRatio*2),Math.ceil(height*Screen.devicePixelRatio*2))
                                        fillMode:Image.PreserveAspectFit
                                        smooth:true; mipmap:true; asynchronous:true
                                        visible:root.musicArt.length>0
                                    }''' + text[end:]
    text = replace_once(text, '    Process { id: _kdeConnect; command: ["kdeconnect-app"] }', '''    ControlActions {
        id: ccActions
        overlayActive: root._ccLoaderActive
        onCloseRequested: root.closing()
    }''')
    text = replace_once(text, '    property bool recording: false\n', '')
    start = text.index('    Process { id: _shOn;')
    end = block(text, text.index('    Process {\n        id: _screenshotCmd', start))
    text = text[:start] + text[end:]
    # menu-review already waits for the real presence animation before removing
    # this Loader. Observe that existing lifecycle, without adding a capture timer.
    if 'function finishControlCenterClose()' not in text:
        raise ValueError('Control actions require the menu-review presence lifecycle')
    text = replace_once(text, '            _ccCloseTimer.stop()\n',
                        "            _ccCloseTimer.stop()\n            ccActions.pendingCapture = ''\n")
    # Banner belongs to the persistent controller, not a short-lived subprocess.
    text = replace_once(text, '                WidgetContextMenu {\n', '''                Rectangle {
                    objectName: "control-phone-error"
                    anchors.top: ccContent.bottom
                    anchors.right: ccContent.right
                    anchors.topMargin: 52
                    width: ccContent.width
                    height: phoneErrorText.implicitHeight + 24
                    visible: ccActions.phoneError !== '' && root.opened
                    Accessible.role: Accessible.Button
                    Accessible.name: phoneErrorText.text
                    Accessible.description: I18n.tr('Dismiss')
                    Accessible.onPressAction: ccActions.dismissPhoneError()
                    radius: 12
                    color: Theme.isLight ? '#f5f5f7' : '#1d1d1f'
                    Text {
                        id: phoneErrorText
                        anchors.fill: parent
                        anchors.margins: 12
                        text: I18n.tr(ccActions.phoneError)
                        color: Theme.textPrimary
                        wrapMode: Text.WordWrap
                        font.pixelSize: 13
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: ccActions.dismissPhoneError() }
                }
                WidgetContextMenu {
''')
    for widget, icon, size, label, action in [
        ('adWidget', 'phone', 30, 'Open KDE Connect', 'ccActions.openPhone()'),
        ('stageWidget', 'capture', 24, 'Capture Region', "ccActions.requestCapture('region')"),
        ('shareWidget', 'monitor', 26, 'Capture Monitor', "ccActions.requestCapture('fullscreen')"),
    ]:
        start = text.index('                                id: ' + widget)
        end = block(text, text.rfind('delegate: BoxButton {', 0, start))
        section = text[start:end]
        section = section.replace('enabled: root.recording', 'enabled: true')
        a = section.index('                                CFVI {')
        b = block(section, a)
        section = section[:a] + f"                                GalleryPngIcon {{ foreground: '#ffffff'; anchors.centerIn: parent; size: {size}; iconName: '{icon}' }}" + section[b:]
        a = section.index('                                    onClicked: {')
        b = block(section, a)
        section = section[:a] + f'''                                    hoverEnabled: true
                                    onClicked: {action}''' + section[b:]
        text = text[:start] + section + text[end:]
    path.write_text(text)

    path = root / 'services/ControlCatalog.qml'
    text = path.read_text()
    # Keep persisted widget IDs, dimensions and positions intact.
    text = replace_once(text, 'title: I18n.tr("Screenshot")', 'title: I18n.tr("Capture Region")')
    text = replace_once(text, 'title: I18n.tr("Screen Share")', 'title: I18n.tr("Capture Monitor")')
    path.write_text(text)
    for language, entries in json.loads((here / 'action-labels.json').read_text()).items():
        path = root / 'assets/i18n' / (language + '.json')
        catalog = json.loads(path.read_text()) if path.exists() else {}
        catalog.update(entries)
        path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + '\n')
