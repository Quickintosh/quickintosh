"""Workspace button and overview with real windows on a private nested Hyprland.

Runs the compiled Control Center and overview, native pointer and keyboard input,
and checks the compositor's own state. Never touches the user's session.
"""
from pathlib import Path
import argparse
import json
import os
import re
import shlex
import signal
import statistics
import subprocess
import tempfile
import time

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1920, 1200
COLORS = {'Alpha': '#c0392b', 'Beta': '#27ae60', 'Gamma': '#2980b9', 'Delta': '#f39c12', 'Epsilon': '#8e44ad'}

SHELL = '''import QtQuick
import QtMultimedia
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components.glass
import qs.workspaceoverview
import qs.ui.topbar.statusarea.controlcenter
ShellRoot {
 id: qa
 property bool cc: false
 // The overview should relay the wallpaper video even on an empty desktop.
 PanelWindow {
  anchors { top: true; bottom: true; left: true; right: true }
  WlrLayershell.layer: WlrLayer.Background
  exclusionMode: ExclusionMode.Ignore
  color: "#744414"
  VideoOutput { id: videoOut; anchors.fill: parent }
  MediaPlayer {
   id: movie
   videoOutput: videoOut
   loops: MediaPlayer.Infinite
   readonly property string file: Quickshell.shellDir + "/assets/wallpapers/1760340810.mp4"
   source: "file://" + file
  }
 }
 // Simulate the permanent menu bar and a Dock revealed during overview.
 PanelWindow {
  anchors { top: true; left: true; right: true }
  id: menuBar
  color: "transparent"; implicitHeight: 32; exclusiveZone: 32
  Binding { target: WorkspaceOverviewState; property: "menuBarZone"; value: menuBar.exclusiveZone }
 }
 PanelWindow {
  anchors { bottom: true; left: true; right: true }
  color: "transparent"; implicitHeight: 1; exclusiveZone: 80
  mask: Region {}
 }
 PanelWindow {
  anchors { bottom: true; left: true; right: true }
  WlrLayershell.layer: WorkspaceOverviewState.opened && WorkspaceOverviewState.raiseDock ? WlrLayer.Overlay : WlrLayer.Top
  color: "transparent"; implicitHeight: 80; exclusionMode: ExclusionMode.Ignore
  Rectangle {
   anchors.centerIn: parent; width: 160; height: 40; radius: 12
   visible: WorkspaceOverviewState.opened; color: "#8055db"
  }
 }
 property var stripFrames: []
 property var entryFrames: []
 FrameAnimation {
  running: WorkspaceOverviewState.opened
  onRunningChanged: if (running) { qa.entryFrames = []; qa.stripFrames = [] }
  onTriggered: {
   if (elapsedTime > 1.1 || !overview.qaWindow) return
   const frame = []
   walk(overview.qaWindow.contentItem, item => {
    if (item.objectName === 'workspace-face-1' && item.scale > 0 && item.scale < 1) {
     const a = item.mapToItem(null, 0, 0), b = item.mapToItem(null, item.width, item.height)
     qa.stripFrames.push([b.x - a.x, b.y - a.y, a.y])
    }
    if (item.objectName.startsWith('overview-window-') && item.width > 0)
     frame.push([item.address, item.mapToItem(null, 0, 0).x, item.previewing])
   })
   if (frame.length) qa.entryFrames.push(frame)
  }
 }
 ControlCenter { id: center; opened: qa.cc; onClosing: qa.cc = false }
 StageManager {}
 WorkspaceOverview { id: overview }
 ControlGallery { id: gallery }
 property var settings: null
 Component { id: settingsComponent; ReviewSettings {} }
 function walk(item, visit) { if (!item) return; visit(item); for (const child of item.children || []) walk(child, visit) }
 IpcHandler { target: 'qa'
  function setPicture(file: string): void {
   WallpaperSettings.apply("", "desktop", {path: Quickshell.shellDir + "/assets/wallpapers/" + file, video: false})
  }
  function picture(): string { return WallpaperSettings.pictureFor(Quickshell.screens[0].name).split("/").pop() }
  function iconStyle(style: string): void { WidgetState.widgetStyle = style }
  function videoPreview(enabled: bool): void {
   const output = Quickshell.screens[0].name
   const assets = Quickshell.shellDir + "/assets/wallpapers/"
   WallpaperSettings.shareVideo(output, enabled ? assets + "1760340810.mp4" : "")
   WallpaperSettings.frame(output, enabled ? assets + "1760340810.jpg" : "")
  }
  function motion(enabled:bool): void {
   if (enabled) {
    GlassWallpaper.registerVideo(movie.file, videoOut.videoSink)
    movie.play()
   } else {
    GlassWallpaper.unregisterVideo(movie.file, videoOut.videoSink)
    movie.stop()
   }
   WallpaperSettings.shareVideo(Quickshell.screens[0].name, enabled ? movie.file : "")
  }
  function bandStyle(mode: string, tint: real, style: string): void {
   ShellConfig.options.appearance.mode = mode
   ShellConfig.options.appearance.glassElements = {"*": {tintAlpha:tint}}
   ShellConfig.options.performance.glassEnabled = style !== "blur"
   SettingsPreferences.accessibility.reduceTransparency = style === "solid"
   SettingsPreferences.accessibility.increaseContrast = style === "contrast"
   SettingsPreferences.accessibility.reduceMotion = style === "still"
  }
  function appearance(light: bool): void {
   ShellConfig.options.appearance.mode = light ? "light" : "dark"
   SettingsPreferences.accessibility.reduceTransparency = light
   SettingsPreferences.accessibility.reduceMotion = light
  }
  function app(address: string): void { WorkspaceOverviewState.openApp([address]) }
  function assign(name: string, value: string): void { WorkspaceOverviewState.assign(name, value, []) }
  function step(delta: int): void { WorkspaceOverviewState.step(delta) }
  function separate(value: bool): void { SettingsPreferences.stageManager.together = !value }
  function cc(open: bool): void { qa.cc = open }
  function language(code: string): void { ShellConfig.options.general.language = code }
  function gallery(open: bool): void { ControlCatalog.galleryOpen = open }
  function search(text: string): void { walk(gallery.qaWindow.contentItem, item => { if (item.objectName === 'control-gallery-search') item.text = text }) }
  function settings(open: bool): void {
   if (open) { qa.settings = settingsComponent.createObject(null); qa.settings.visible = true }
   else { qa.settings.destroy(); qa.settings = null }
  }
  function glassSidebar(): void { qa.settings.nativeGlassAvailable = true }
  function settingsPage(page: string): void { qa.settings.navigate(page) }
  function lock(value: bool): void { SettingsPreferences.locked = value }
  function state(): string {
   const items = {}, texts = [], captures = [], sizes = {}, planes = {}
   for (const desktop of WorkspaceOverviewState.desktops) for (const client of desktop.windows) sizes[client.address] = client.size
   for (const win of [center.qaWindow, overview.qaWindow, gallery.qaWindow, qa.settings]) walk(win?.visible ? win.contentItem : null, item => {
    const name = item.label === I18n.tr('Workspaces') && item.kind === 'switch' ? 'settings-switch' : item.objectName
    if (/^(control-workspace|control-preview-workspaces|overview-|customize-stage|desktop-browser|settings-switch)/.test(name) && item.visible) {
     const p = item.mapToItem(null, 0, 0)
     const end = item.mapToItem(null, item.width, item.height)
     items[name] = {x: p.x, y: p.y, width: end.x-p.x, height: end.y-p.y, text: item.text || '',
      highlighted: item.highlighted || false, dialog: item.dialogVisible || false, caption: item.caption || '', selected: item.selected || false, checked: item.checked || false}
    }
    if (name.startsWith("workspace-plane-")) planes[name] = item.status === Image.Ready ? item.sourceSize.height : 0
    if (name.startsWith("workspace-plane-") && WorkspaceOverviewState.desktops.some(d => "workspace-plane-" + d.key === name && !d.hasFull && d.windows.length)) captures.push(item.status === Image.Ready)
    if (typeof item.text === 'string' && item.visible) texts.push(item.text)
   })
   return JSON.stringify({stagePrefs: [SettingsPreferences.stageManager.recents, SettingsPreferences.stageManager.desktopItems, SettingsPreferences.stageManager.together], frames: qa.entryFrames, ready: ShellConfig.ready, lang: I18n.lang, cc: qa.cc, opened: WorkspaceOverviewState.opened, label: WorkspaceOverviewState.label,
    stripFrames: qa.stripFrames, shown: overview.presented, sizes: sizes, users: GlassTracker.inventoryUsers, items: items, texts: texts, captures: captures, planes: planes, cached: WorkspaceOverviewState.thumbnails.length,
    layout: ControlCatalog.packedLayout, saved: ShellConfig.options.controlCenter.items})
  }
 }
}'''

# Observe compositor events in the private shell so polling and virtual-keyboard
# startup time do not contribute to the measurement.
STAGE_PROBE = ''' StageManager {}
 property double enabledAt: 0
 property double movedAt: 0
 Connections {
  target: StageManagerState
  function onEnabledChanged() {
   qa.enabledAt = StageManagerState.enabled ? Date.now() : 0
   qa.movedAt = 0
  }
 }
 Connections {
  target: Hyprland
  function onRawEvent(event) {
   if (qa.enabledAt && !qa.movedAt && event.name === 'movewindowv2' && event.data.includes('qistage_'))
    qa.movedAt = Date.now()
  }
 }
 IpcHandler {
  target: 'stageProbe'
  function times(): string { return JSON.stringify([qa.enabledAt, qa.movedAt]) }
  function control(): string {
   let button = null
   qa.walk(center.qaWindow.contentItem, item => { if (item.toggleStage) button = item })
   if (!button) return ''
   const started = Date.now()
   button.toggleStage()
   return String(started)
  }
 }'''

# Settings runs in its own process in production. Exercise the real page and
# switch, including the trip from the Settings process to the shell.
STAGE_SETTINGS = '''import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot {
 ReviewSettings { id: window }
 function findSwitch(item) {
  if (item.text === 'Stage Manager' && item.toggled) return item
  for (const child of item.children || []) {
   const found = findSwitch(child)
   if (found) return found
  }
  return null
 }
 IpcHandler {
  target: 'stageSettings'
  function status(): string {
   const button = findSwitch(window.contentItem)
   return !button ? 'loading' : button.checked ? 'enabled' : 'disabled'
  }
  function cancel(): void {
   const button = findSwitch(window.contentItem)
   button.toggled(true)
   button.toggled(false)
  }
  function disable(): void { findSwitch(window.contentItem).toggled(false) }
  function enable(): string {
   const button = findSwitch(window.contentItem)
   const started = Date.now()
   button.toggled(true)
   return String(started)
  }
 }
}'''


def fixture_windows(colors):
    return 'import QtQuick\nimport Quickshell\nShellRoot {\n' + '\n'.join(
        f" FloatingWindow {{ visible: true; title: '{name}'; implicitWidth: 900; implicitHeight: 600; color: '{color}' }}"
        for name, color in colors.items()) + '\n}'


def wait(predicate, description, timeout=15):
    deadline, last = time.monotonic() + timeout, None
    while time.monotonic() < deadline:
        try:
            last = predicate()
            if last:
                return last
        except (ValueError, KeyError, subprocess.SubprocessError) as error:
            last = repr(error)
        time.sleep(.05)
    raise AssertionError((description, last))


def build_pointer(output):
    """The existing private pointer fixture, with its protocol description."""
    source = (REPO/'tests/test_finder_focus_drop_ui.py').read_text()
    start = source.index("    protocol = args.output/'virtual-pointer.xml'")
    code = source[start:source.index('    reports = []', start)]
    scope = dict(args=argparse.Namespace(output=output), subprocess=subprocess, shlex=shlex, REPO=REPO)
    exec('\n'.join(line[4:] for line in code.splitlines()), scope)
    return scope['pointer_binary']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'bundle', 'weston', 'output']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--tahoe', action='store_true', help='Focused Spaces, full screen and accessibility checks')
    parser.add_argument('--band', action='store_true', help='Compare wallpaper material in the workspaces strip')
    parser.add_argument('--stage-latency', action='store_true', help='Measure all three Stage Manager entry points')
    parser.add_argument('--stress-stage', action='store_true')
    parser.add_argument('--qs', default=os.environ.get('QUICKINTOSH_TEST_QS', 'qs'))
    parser.add_argument('--stage-count', type=int, choices=[5, 12, 30, 60])
    parser.add_argument('--stage-layout', choices=['scrolling', 'dwindle', 'master'], default='scrolling')
    args = parser.parse_args()
    global HEIGHT
    colors = dict(COLORS)
    if args.tahoe or args.band:
        HEIGHT = 1080
    if args.stage_count:
        HEIGHT = 1080
        colors.update({f'App{i}': '#3498db' for i in range(args.stage_count - len(colors))})
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    pointer_binary = build_pointer(out)
    shim = out/'weston-core-v6.so'
    subprocess.run(['cc', '-shared', '-fPIC', '-O2', str(REPO/'tests/fixtures/weston_compositor_v6.c'), '-o', str(shim), '-ldl'], check=True)
    wrapper = (args.bundle/'runtime/bin/quickintosh').read_text()
    imports = {key: ':'.join(re.sub(r'\$\{[^}]+\}', '', value).strip(':')
                             for value in re.findall('export ' + key + r'="([^"\n]+)"', wrapper))
               for key in ['QML_IMPORT_PATH', 'QT_PLUGIN_PATH']}
    processes = []
    # Hyprland's signature consumes most of sockaddr_un's 108-byte budget.
    with tempfile.TemporaryDirectory(prefix='qwo-', dir='/tmp') as temp:
        root = Path(temp)
        runtime, app = root/'r', root/'app'
        palette = root/'.local/state/quickintosh/theming/palette.json'
        palette.parent.mkdir(parents=True, exist_ok=True)
        def set_palette(color):
            palette.write_text(json.dumps({mode: {'primary': color} for mode in ('light', 'dark')}))
        set_palette('#eb54af')
        runtime.mkdir(mode=0o700)
        app.mkdir()
        for item in args.source.iterdir():
            if item.name != 'shell.qml':
                (app/item.name).symlink_to(item)
        harness = SHELL
        if args.tahoe:
            start_dock = harness.index(' PanelWindow {\n  anchors { bottom:')
            harness = 'import qs.ui.dock\nimport qs.rosa.overlays as Rosa\n' + harness[:start_dock] + ' Rosa.Island { demos.demoKind: "clock" }\n Dock {}\n' + harness[harness.index(' property var stripFrames:', start_dock):]
        if args.stage_latency:
            harness = 'import Quickshell.Hyprland\n' + harness.replace(' StageManager {}', STAGE_PROBE)
            (app/'stage-settings.qml').write_text(STAGE_SETTINGS)
        (app/'shell.qml').write_text(harness)

        def expose(name, anchor, handle):
            """Give the test a handle to a lazily created window, in this copy only."""
            path = app/name
            for parent in reversed(path.parents):
                if parent.is_relative_to(app) and parent.is_symlink():
                    original = parent.resolve()
                    parent.unlink()
                    parent.mkdir()
                    for child in original.iterdir():
                        (parent/child.name).symlink_to(child)
            text = path.read_text()
            path.unlink()
            assert text.count(anchor) == 1 and '    id: root\n' in text
            text = text.replace('    id: root\n', '    id: root\n    property var qaWindow: null\n', 1)
            path.write_text(text.replace(anchor, anchor + f' Component.onCompleted: root.qaWindow = {handle}\n', 1))
        expose('workspaceoverview/WorkspaceOverview.qml', '            id: win\n', 'win')
        # Hold one real capture across a move, then block its replacement so even
        # a single stale frame is observable without relying on scheduler timing.
        capture = app/'workspaceoverview/capture'
        native = capture.resolve()
        capture.unlink()
        capture.write_text(f'''#!/bin/sh
set -eu
cd "$XDG_RUNTIME_DIR"
if [ "$1" = 1 ] && [ -e hold ]; then
    if [ ! -e first ]; then
        {shlex.quote(str(native))} "$@" > pending
        touch first
        while [ -e hold ] && [ ! -e release ]; do sleep .02; done
        cat pending
        exit
    fi
    touch second
    while [ -e hold ]; do sleep .02; done
fi
exec {shlex.quote(str(native))} "$@"
''')
        capture.chmod(0o755)
        expose('ui/topbar/statusarea/controlcenter/ControlGallery.qml', '                id: win\n', 'win')
        (app/'ReviewSettings.qml').write_text((args.source/'settings.qml').read_text())
        registry = (app/'qmldir').read_text()
        (app/'qmldir').unlink()
        (app/'qmldir').write_text(registry + '\nReviewSettings ReviewSettings.qml\n')
        expose('ui/topbar/statusarea/controlcenter/ControlCenter.qml', '                id: ccWindow\n', 'ccWindow')

        config = root/'.config/quickintosh'
        config.mkdir(parents=True)
        if args.stage_latency:
            (config/'core').mkdir()
            (config/'core/settings-preferences.json').write_text('{}')
        # The layout of a new installation, plus a control the user added.
        saved = json.loads((REPO/'defaults/shell-config.json').read_text())
        saved['controlCenter']['items'].append({'type': 'extra_clipboard', 'uid': 'extra_clipboard_1'})
        saved['wallpaper'] = {'path': str(args.source/'assets/wallpapers/jonatan.jpg')}
        (config/'shell-config.json').write_text(json.dumps(saved))
        windows = root/'windows'
        windows.mkdir()
        (windows/'shell.qml').write_text(fixture_windows(colors))
        layer_rule = next(line for line in (REPO/'modules/hyprland-lua/hyprland.lua').read_text().splitlines()
                          if line.startswith('hl.layer_rule({name="quickintosh-workspace-overview"'))
        (root/'hyprland.lua').write_text(
            layer_rule + '\n' +
            f'hl.monitor({{output="",mode="{WIDTH}x{HEIGHT}@60",position="auto",scale=1}})\n'
            'hl.config({misc={disable_hyprland_logo=true,disable_splash_rendering=true},animations={enabled=false},xwayland={enabled=false}})\n')

        env = dict(os.environ, **imports, HOME=temp, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=temp+'/.config',
                   XDG_STATE_HOME=temp+'/state', XDG_CACHE_HOME=temp+'/cache', XDG_DATA_HOME=temp+'/data',
                   DBUS_SESSION_BUS_ADDRESS='unix:path='+temp+'/bus', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                   QT_QPA_PLATFORM='wayland', QT_QPA_PLATFORMTHEME='', HYPRLAND_NO_SD_NOTIFY='1', HYPRLAND_NO_RT='1',
                   PATH=str(args.bundle/'runtime/bin')+':'+os.environ['PATH'])
        for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'QT_SCALE_FACTOR', 'QUICKINTOSH_ISOLATED',
                    'LD_PRELOAD', 'LD_LIBRARY_PATH', 'XDG_CURRENT_DESKTOP']:
            env.pop(key, None)

        def start(argv, log, **extra):
            with (out/log).open('w') as stream:
                process = subprocess.Popen(list(map(str, argv)), env=dict(env, **extra), stdout=stream,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            processes.append(process)
            return process

        def ctl(*argv):
            return subprocess.check_output(['hyprctl', *argv], env=env, text=True, timeout=5)

        def lua(code):
            result = ctl('eval', code)
            assert 'error' not in result.lower(), result

        def clients():
            return {client['title']: client for client in json.loads(ctl('-j', 'clients'))}

        def active():
            return json.loads(ctl('-j', 'activeworkspace'))['id']

        def ipc(target, method, *argv):
            return subprocess.check_output([args.qs, '-p', str(app), 'ipc', 'call', target, method, *map(str, argv)],
                                           env=env, text=True, stderr=subprocess.DEVNULL, timeout=5).strip()

        def state():
            return json.loads(ipc('qa', 'state'))

        def shot(name):
            path = out/(name + '.png')
            subprocess.run(['grim', str(path)], env=env, check=True, timeout=10, stderr=subprocess.DEVNULL)
            return Image.open(path).convert('RGB')

        try:
            start(['dbus-daemon', '--session', '--nofork', '--address=' + env['DBUS_SESSION_BUS_ADDRESS']], 'bus.log')
            start([args.weston, '--backend=headless', '--renderer=gl', f'--width={WIDTH}', f'--height={HEIGHT}',
                   '--socket=wayland-outer', '--idle-time=0', '--no-config'], 'weston.log', LD_PRELOAD=str(shim))
            wait(lambda: (runtime/'wayland-outer').is_socket(), 'parent compositor')
            start([args.bundle/'runtime/bin/start-hyprland', '--no-nixgl', '--path', args.bundle/'runtime/bin/Hyprland', '--',
                   '--config', root/'hyprland.lua'], 'hyprland.log', WAYLAND_DISPLAY='wayland-outer')
            env['WAYLAND_DISPLAY'] = wait(lambda: next((path.name for path in runtime.glob('wayland-*')
                if path.is_socket() and path.name != 'wayland-outer'), None), 'private Hyprland')
            env['HYPRLAND_INSTANCE_SIGNATURE'] = wait(lambda: next((path.parent.name for path in runtime.glob('hypr/*/.socket.sock')), None), 'Hyprland IPC')
            time.sleep(.5)
            if not json.loads(ctl('-j', 'monitors')):
                ctl('output', 'create', 'wayland')
            name = wait(lambda: json.loads(ctl('-j', 'monitors')), 'output')[0]['name']
            lua(f'hl.monitor({{output="{name}",mode="{WIDTH}x{HEIGHT}@60",position="0x0",scale=1}})')
            wait(lambda: json.loads(ctl('-j', 'monitors'))[0]['width'] == WIDTH, 'output size')
            assert not ctl('configerrors').strip(), ctl('configerrors')
            ctl('seterror', 'disable')

            # Headless seats lose their keyboard whenever a virtual device exits.
            start(['wtype', '-s', '600000'], 'keyboard.log')
            if args.stage_count:
                lua('hl.config({general={layout="' + args.stage_layout + '"}})')
                assert args.stage_layout in ctl('getoption', 'general:layout')
            start([args.qs, '-p', windows], 'windows.log')
            wait(lambda: set(clients()) >= set(colors), 'fixture windows')
            address = {title: client['address'] for title, client in clients().items()}

            def place(title, workspace):
                lua(f'hl.dispatch(hl.dsp.window.move({{workspace={json.dumps(workspace)},window="address:{address[title]}",follow=false}}))')
            for title, workspace in [('Alpha', 1), ('Beta', 1), ('Gamma', 2), ('Delta', 4), ('Epsilon', 'special:hidden_qimin_1')]:
                place(title, workspace)
            lua('hl.dispatch(hl.dsp.focus({workspace=1}))')

            shell = start([args.qs, '-p', app], 'qml.log')
            wait(lambda: state()['ready'], 'shell')
            time.sleep(1.8)  # The Control Center preloads its panel after startup.

            # Opt-in: neither a new installation nor an update places the button.
            def kinds():
                return [item['type'] for item in state()['saved']]
            original = [item['type'] for item in saved['controlCenter']['items']]
            assert 'workspacesWidget' not in original and kinds() == original, kinds()
            idle_users = state()['users']

            # The number follows the compositor, including an empty workspace.
            for number in [2, 7, 4, 1]:
                lua(f'hl.dispatch(hl.dsp.focus({{workspace={number}}}))')
                wait(lambda: state()['label'] == str(number), f'label {number}', 3)

            pointer = subprocess.Popen([str(pointer_binary)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True)
            processes.append(pointer)

            def send(command):
                pointer.stdin.write(command + '\n')
                pointer.stdin.flush()
                assert pointer.stdout.readline().strip() == 'ok', command

            def at(x, y):
                send(f'at {round(x * 1920 / WIDTH)} {round(y * 1080 / HEIGHT)}')

            def center(name):
                item = state()['items'][name]
                return item['x'] + item['width'] / 2, item['y'] + item['height'] / 2

            def click(name):
                at(*center(name))
                time.sleep(.08)
                send('down')
                send('up')

            def key(*keys):
                subprocess.run(['wtype', *[part for name in keys for part in ('-k', name)]], env=env, check=True, timeout=5)

            def expand():
                at(16, HEIGHT//2)
                time.sleep(.25)
                # The strip answers to a movement, which a slow machine may not have drawn yet: go on like a hand.
                def hovered():
                    at(16, 12)
                    at(18, 12)
                    return state()['items']['overview-header']['height'] > 115
                wait(hovered, 'expanded strip')
                time.sleep(.25)

            def opened():
                current = wait(lambda: (s := state())['opened'] and s['items'].get('overview-workspace-1') and s, 'overview open')
                expand()
                wait(lambda: all(state()['captures']), 'workspace planes loaded')
                time.sleep(.4)
                return current and state()

            def closed():
                wait(lambda: not state()['shown'], 'overview closed')
                assert state()['users'] == idle_users, 'inventory subscription leaked'

            if args.band:
                from PIL import ImageStat
                ipc('workspaces', 'open')
                opened()
                samples = {}
                for picture in ('jonatan.jpg', 'daniel-leone.jpg', 'minecraft.jpg', '1760340810.jpg'):
                    ipc('qa', 'setPicture', picture)
                    wait(lambda: ipc('qa', 'picture').strip() == picture, 'apply picture')
                    time.sleep(.45)
                    for mode in ('light','dark'):
                        for style, tint in [('glass',0), ('glass',.4), ('glass',.9), ('solid',0), ('contrast',0), ('blur',.4), ('still',.4)]:
                            ipc('qa', 'bandStyle', mode, str(tint), style)
                            time.sleep(.35)
                            name = f'{picture[:-4]}-{mode}-{style}-{tint}'
                            image = shot(name)
                            strip = image.crop((50, 10, 580, 110))
                            stats = ImageStat.Stat(strip)
                            samples[name] = [round(v,2) for v in stats.mean + stats.stddev]
                            assert state()['items']['overview-header']['height'] > 115
                            if style in ('solid', 'contrast') or tint == .9:
                                assert max(stats.stddev) < 1, (name, samples[name])
                            if style == 'glass' and tint == 0:
                                assert max(stats.stddev) > 1, (name, samples[name])
                (out/'material.json').write_text(json.dumps(samples, indent=1))
                ipc('workspaces','close')
                closed()
                print('PASS overview strip, 4 wallpapers and 14 material combinations each')
                return

            if args.tahoe:
                gesture_source = (REPO/'modules/hyprland-lua/hyprland.lua').read_text()
                start_gesture = gesture_source.index('if quickSpaces and macShortcuts and hl.gesture')
                lua('local quickSpaces,macShortcuts=true,true; ' + gesture_source[start_gesture:gesture_source.index('\nend',start_gesture)+4])
                assert not ctl('configerrors').strip(), ctl('configerrors')
                ipc('qa', 'appearance', 'true')
                def dock_layer():
                    # (surface, level, surfaces drawn after it in that level)
                    for monitor in json.loads(ctl('-j', 'layers')).values():
                        for level, surfaces in monitor['levels'].items():
                            for index, layer in enumerate(surfaces):
                                if layer['namespace'] == 'quickshell:dock':
                                    return layer['address'], level, [above['namespace'] for above in surfaces[index+1:]]
                resting = wait(dock_layer, 'Dock')
                assert resting[1] == '2', resting
                ipc('qa', 'app', address['Beta'])
                current = opened()
                raised = wait(lambda: (found := dock_layer()) and found[1] == '3' and found, 'Dock above the overview')
                assert raised[0] == resting[0], 'the overview opened the Dock window again'
                assert 'quickintosh:workspace-overview' not in raised[2], raised
                assert [k for k in current['items'] if k.startswith('overview-window-')] == ['overview-window-'+address['Beta']]
                shot('application-light')
                def island_visible():
                    return any(layer['namespace'] == 'qs-island' for monitor in json.loads(ctl('-j', 'layers')).values()
                               for level in monitor['levels'].values() for layer in level)
                assert not island_visible()
                assert current['items']['overview-workspace-1']['y'] == 9
                key('Escape')
                closed()
                wait(island_visible, 'Island restored')
                wait(lambda: dock_layer()[:2] == resting[:2], 'the same Dock window back below')
                ipc('workspaces', 'open')
                opened()
                def reorder(source, destination):
                    x,y = center('overview-workspace-'+str(source))
                    tx,ty = center('overview-workspace-'+str(destination))
                    at(x,y)
                    time.sleep(.06)
                    send('down')
                    at(x+(tx-x)*.4,y)
                    time.sleep(.1)
                    at(tx,ty)
                    time.sleep(.1)
                    send('up')
                    time.sleep(.3)
                reorder(4,2)
                assert center('overview-workspace-4')[0] < center('overview-workspace-2')[0]
                ipc('workspaces', 'close')
                closed()
                ipc('qa','step','1')
                wait(lambda: active() == 4, 'follow reordered spaces')
                ipc('qa','step','-1')
                wait(lambda: active() == 1, 'return to first space')
                ipc('qa', 'appearance', 'false')
                lua('hl.dispatch(hl.dsp.window.fullscreen_state({internal=2,client=2,action="set",layout_aware=false,window="address:' + address['Beta'] + '"}))')
                wait(lambda: clients()['Beta']['fullscreen'] & 2, 'fullscreen client')
                # The hidden Dock changes, and gets no frame in which it could ask to come above the overview.
                pins = config/'dock/dock-state.json'
                pins.parent.mkdir(exist_ok=True)
                pins.write_text(json.dumps(dict(pinnedApps=['org.gnome.Nautilus'])))
                time.sleep(1)
                assert clients()['Beta']['fullscreen'] & 2
                ipc('workspaces','open')
                opened()
                wait(lambda: dock_layer()[1] == '3', 'Dock above the overview of a fullscreen application')
                full = 'overview-workspace-full:' + address['Beta']
                wait(lambda: full in state()['items'], 'fullscreen space')
                time.sleep(.5)
                full_shot = shot('fullscreen-space')
                assert json.loads(ipc('dock','state'))['presented']
                dock_band = full_shot.crop((WIDTH//2-140,HEIGHT-60,WIDTH//2+140,HEIGHT-10))
                assert len(dock_band.getcolors(20000)) > 200, 'missing Dock artwork'
                assert full_shot.getpixel((20,20)) != full_shot.getpixel((WIDTH//2,HEIGHT//2)), 'fullscreen obscured strip'
                tile = state()['items'][full]
                at(tile['x']+5, tile['y']+5)
                time.sleep(.3)
                send('down')
                send('up')
                wait(lambda: not clients()['Beta']['fullscreen'], 'exit full screen')
                ipc('workspaces','close')
                closed()
                for _ in range(3):
                    ipc('workspaces','open')
                    time.sleep(.08)
                    ipc('workspaces','close')
                closed()
                assert active() == 1
                # Exercise real openwindow events using only private test clients.
                app_class = clients()['Beta']['class']
                ipc('qa','assign',app_class,'this')
                prefs = config/'core/settings-preferences.json'
                wait(lambda: prefs.exists() and 1 in json.loads(prefs.read_text()).get('spaceAssignments',{}).values(),
                     'persist app assignment')
                lua('hl.dispatch(hl.dsp.focus({workspace=2}))')
                wait(lambda: active() == 2, 'other workspace')
                def launch_fixture(name):
                    fixture = root/name
                    fixture.mkdir()
                    (fixture/'shell.qml').write_text(fixture_windows({name:'#148f77'}))
                    start([args.qs,'-p',fixture], name+'.log')
                    wait(lambda: name in clients(), 'launch '+name)
                launch_fixture('Assigned')
                wait(lambda: clients()['Assigned']['workspace']['id'] == 1, 'assignment on launch', 5)
                address['Assigned'] = clients()['Assigned']['address']
                place('Assigned',4)
                time.sleep(.5)
                assert clients()['Assigned']['workspace']['id'] == 4
                ipc('qa','assign',app_class,'all')
                launch_fixture('Everywhere')
                wait(lambda: clients()['Everywhere']['pinned'], 'pin future windows', 5)
                ipc('qa','assign',app_class,'none')
                wait(lambda: not json.loads(prefs.read_text()).get('spaceAssignments'), 'forget assignment')
                errors = [line for line in (out/'qml.log').read_text().splitlines() if any(
                    marker in line for marker in ('ReferenceError', 'TypeError', 'Cannot assign', 'Binding loop', 'is not a type'))]
                assert not errors, errors[:10]
                print('PASS gestures registered, app filter, reordering, navigation, fullscreen, Dock, interruptions and assignments')
                return

            lua('hl.bind("SUPER + Tab",hl.dsp.global("quickintosh:stage-manager"))')
            lua('hl.bind("SUPER + SHIFT + Tab",hl.dsp.global("quickintosh:mission-control"))')
            keyboard = out/'workspace-keyboard'
            subprocess.run(['cc', str(REPO/'tests/fixtures/workspace-keyboard.c'), '-o', str(keyboard),
                            '-lwayland-client', '-lxkbcommon'], check=True)
            if args.stage_latency:
                settings = app/'stage-settings.qml'

                def settings_call(method):
                    return subprocess.check_output([args.qs, '-p', str(settings), 'ipc', 'call', 'stageSettings', method],
                                                   env=env, text=True, stderr=subprocess.DEVNULL, timeout=5).strip()

                def parked_clients():
                    return [c for c in clients().values() if c['workspace']['name'] == 'special:qistage_1']

                timings = {}
                for origin in ('shortcut', 'control', 'settings'):
                    if origin == 'control':
                        ipc('qa', 'cc', 'true')
                        time.sleep(.5)
                    if origin == 'settings':
                        ipc('qa', 'cc', 'false')
                        start([args.qs, '-p', settings], 'settings.log', QUICKINTOSH_PAGE='desktop')
                        wait(lambda: settings_call('status') == 'disabled', 'Settings switch')
                        time.sleep(.5)
                    samples = []
                    for _ in range(5):
                        if origin == 'shortcut':
                            subprocess.run([keyboard], env=env, check=True, timeout=5)
                            started = None
                        elif origin == 'control':
                            started = int(ipc('stageProbe', 'control'))
                        else:
                            wait(lambda: settings_call('status') == 'disabled', 'Settings synchronized')
                            started = int(settings_call('enable'))
                        enabled, moved = wait(lambda: (t := json.loads(ipc('stageProbe', 'times')))[1] and t, 'first move', 4)
                        samples.append(moved - (started or enabled))
                        assert parked_clients()
                        if origin == 'settings':
                            wait(lambda: settings_call('status') == 'enabled', 'Settings received enabled state', 3)
                            settings_call('disable')
                        else:
                            ipc('stageManager', 'disable')
                        wait(lambda: not parked_clients() and state()['users'] == idle_users, 'restore windows', 4)
                        time.sleep(.35)
                    timings[origin] = statistics.median(samples)
                    print(origin, samples, 'median ms', timings[origin], flush=True)
                assert max(timings.values()) <= 100, timings
                settings_call('cancel')
                time.sleep(.6)
                assert ipc('stageManager', 'status') == 'disabled' and not parked_clients()
                assert state()['users'] == idle_users, 'canceled startup leaked a subscription'

                # Both screens must settle independently, even with different
                # numbers of visible windows and different capture timings.
                ctl('output', 'create', 'wayland')
                secondary = wait(lambda: next((m for m in json.loads(ctl('-j', 'monitors'))
                                               if m['name'] != name and m['activeWorkspace']['id'] > 0), None),
                                 'second output')
                space = secondary['activeWorkspace']['id']
                for title in ('Gamma', 'Delta'):
                    place(title, space)
                wait(lambda: all(clients()[t]['workspace']['id'] == space for t in ('Gamma', 'Delta')), 'second desk')
                ipc('stageManager', 'enable')
                def both_parked():
                    names = [c['workspace']['name'] for c in clients().values()]
                    return names.count('special:qistage_1') == 2 and names.count(f'special:qistage_{space}') == 1
                wait(both_parked, 'park on both monitors', 4)
                ipc('stageManager', 'disable')
                wait(lambda: not any('qistage_' in c['workspace']['name'] for c in clients().values()), 'restore both desks')
                assert all(clients()[t]['workspace']['id'] == space for t in ('Gamma', 'Delta'))
                print('PASS Stage Manager latency, cancellation and dual monitors')
                return

            if not args.stage_count:
                (runtime/'hold').touch()
                ipc('workspaces', 'open')
                wait(lambda: state()['opened'] and state()['items'].get('overview-header'), 'collapsed')
                time.sleep(.4)
                assert state()['items']['overview-header']['height'] < 80
                shot('overview-compact')
                expand()
                wait(lambda: (runtime/'first').exists(), 'first thumbnail buffered')
                place('Beta', 2)
                wait(lambda: 'overview-window-' + address['Beta'] not in state()['items'], 'Beta left desktop 1')
                (runtime/'release').touch()
                wait(lambda: (runtime/'second').exists(), 'replacement thumbnail requested')
                assert not state()['planes']['workspace-plane-1'], 'late thumbnail still contains Beta'
                (runtime/'hold').unlink()
                wait(lambda: state()['planes']['workspace-plane-1'], 'fresh thumbnail')
                place('Beta', 1)
                wait(lambda: 'overview-window-' + address['Beta'] in state()['items'], 'Beta restored')
                height = wait(lambda: state()['planes']['workspace-plane-1'], 'restored thumbnail')
                assert 0 < height <= 232, height
                ipc('workspaces', 'close')
                closed()

                # Reopening should already show the matching frame while the
                # compositor is still preparing its replacement.
                (runtime/'second').unlink()
                (runtime/'hold').touch()
                ipc('workspaces', 'open')
                time.sleep(.45)
                expand()
                wait(lambda: (runtime/'second').exists(), 'fresh capture held on reopen')
                wait(lambda: state()['planes']['workspace-plane-1'] == height, 'previous frame while the fresh one is held')
                (runtime/'hold').unlink()
                ipc('workspaces', 'close')
                closed()

            # Two tiled windows of the same app must work with fresh defaults.
            if args.stage_count:
                ipc('qa', 'separate', 'true')
                for title in colors:
                    place(title, 1)

                def front():
                    return [k for k, c in clients().items() if c['workspace'].get('id') == 1]

                wait(lambda: len(front()) == len(colors), 'restore fixtures')
                time.sleep(.8)
                if args.stage_layout == 'scrolling':
                    assert any(c['at'][0] >= WIDTH or c['at'][0] + c['size'][0] <= 0 for c in clients().values())
                subprocess.run([keyboard], env=env, check=True, timeout=5)
                wait(lambda: len(front()) == 1, 'stage parking', 8)
                time.sleep(1)
                first = front()[0]
                shot('rail')
                at(70, HEIGHT // 2)
                time.sleep(.3)
                for _ in range(len(colors)):
                    send('wheel 0 60')
                    time.sleep(.025)
                time.sleep(.6)
                shot('bottom')
                rows = len(colors) - 1
                pitch = 116
                at(65, (HEIGHT + min(6, rows) * pitch - pitch) // 2)
                time.sleep(.15)
                send('down')
                send('up')
                wait(lambda: len(front()) == 1 and first not in front(), 'select last card')
                time.sleep(.8)
                assert len(front()) == 1 and first not in front()
                assert len(clients()) == len(colors)
                # Closing the active window should promote another card.
                closed_title = front()[0]
                lua('hl.dispatch(hl.dsp.window.close({window="address:' + address[closed_title] + '"}))')
                wait(lambda: closed_title not in clients() and len(front()) == 1, 'promote after close')
                colors.pop(closed_title)
                ipc('stageManager', 'disable')
                wait(lambda: set(front()) == set(colors), 'restore all windows', 8)
                print('PASS Stage Manager', args.stage_layout, args.stage_count, out, flush=True)
                return
            # A single normal client keeps its rail without a status overlay.
            place('Beta', 2)
            wait(lambda: clients()['Beta']['workspace']['id'] == 2, 'one window')
            def layers():
                return {layer['namespace'] for mon in json.loads(ctl('-j','layers')).values()
                        for level in mon['levels'].values() for layer in level}
            subprocess.run([keyboard],env=env,check=True,timeout=5)
            wait(lambda: 'quickintosh:stage-manager' in layers(), 'single window rail', 3)
            assert 'quickintosh:stage-feedback' not in layers()
            time.sleep(.45)
            wait(lambda: all(abs(a-b)<15 for a,b in zip(shot('stage-single').getpixel((56, HEIGHT//2)), bytes.fromhex(COLORS['Alpha'][1:]))),
                 'single window on the rail', 4)
            subprocess.run([keyboard],env=env,check=True,timeout=5)
            wait(lambda: ipc('stageManager','status') == 'disabled' and 'quickintosh:stage-manager' not in layers(), 'toggle off')
            assert 'quickintosh:stage-feedback' not in layers()
            place('Beta', 1)
            wait(lambda: clients()['Beta']['workspace']['id'] == 1, 'restore pair')
            time.sleep(.5)
            subprocess.run([keyboard],env=env,check=True,timeout=5)
            wait(lambda: ipc('stageManager','status') == 'enabled', 'Super+Tab', 4)
            def parked():
                return [k for k,c in clients().items() if c['workspace']['name'] == 'special:qistage_1']
            wait(lambda: len(parked()) == 1, 'stage parking')
            assert parked()[0] in ('Alpha', 'Beta')
            assert clients()['Epsilon']['workspace']['name'].startswith('special:hidden_')
            def reveal():
                time.sleep(.6)
                at(WIDTH//2, HEIGHT//2)
                time.sleep(.4)
                preview = shot('stage-tilted')
                expected = bytes.fromhex(COLORS[parked()[0]][1:])
                assert all(abs(a-b)<15 for a,b in zip(preview.getpixel((56, HEIGHT//2)), expected)), 'rail hidden away from edge'
                at(68, HEIGHT//2)
                time.sleep(.35)
            reveal()
            preview = shot('stage-manager')
            first = parked()[0]
            expected = bytes.fromhex(COLORS[first][1:])
            assert all(abs(a-b)<15 for a,b in zip(preview.getpixel((70, HEIGHT//2)), expected)), 'missing parked window content'
            send('down')
            send('up')
            wait(lambda: len(parked()) == 1 and first not in parked(), 'select stage', 4)
            reveal()
            send('down')
            at(105, HEIGHT//2)
            time.sleep(.12)
            at(260, HEIGHT//2)
            time.sleep(.12)
            send('up')
            wait(lambda: not parked(), 'group by dragging', 4)
            time.sleep(.45)
            assert not parked()
            ipc('qa', 'separate', 'false')
            time.sleep(.3)
            ipc('qa', 'separate', 'true')
            wait(lambda: len(parked()) == 1, 'split group')

            subprocess.run([keyboard,'shift'],env=env,check=True,timeout=5)
            wait(lambda: state()['opened'], 'Super+Shift+Tab', 4)
            wait(lambda: not parked(), 'overview restores groups')
            ipc('workspaces', 'close')
            wait(lambda: len(parked()) == 1, 'stage resumes')
            ipc('stageManager', 'disable')
            wait(lambda: not parked() and state()['users'] == idle_users, 'stage restores original desktop')
            if args.stress_stage:
                def rss():
                    return int(re.search(r'VmRSS:\s+(\d+)', Path(f'/proc/{shell.pid}/status').read_text())[1])
                def cycle(i):
                    ipc('stageManager','enable')
                    wait(lambda: len(parked()) == 1, 'park during stress', 5)
                    if i % 10 == 0:
                        ipc('workspaces','open')
                        wait(lambda: not parked(), 'overview during stress', 5)
                        ipc('workspaces','close')
                        wait(lambda: len(parked()) == 1, 'resume during stress', 5)
                    # Detect a collapsed texture even when the app badge is visible.
                    sample = out/'stage-sample.png'
                    expected = bytes.fromhex(COLORS[parked()[0]][1:])
                    def valid_frame():
                        subprocess.run(['grim','-g',f'36,{HEIGHT//2-14} 32x28',str(sample)],env=env,check=True,timeout=5)
                        with Image.open(sample) as image:
                            return all(abs(a-b)<15 for a,b in zip(image.convert('RGB').resize((1,1)).getpixel((0,0)),expected))
                    wait(valid_frame, f'window content during cycle {i}', 2)
                    ipc('stageManager','disable')
                    wait(lambda: not parked() and state()['users'] == idle_users, 'restore during stress', 5)
                print('initial RSS KiB',rss(),flush=True)
                for i in range(1,101):
                    cycle(i)
                    if i % 10 == 0:
                        print('cycles',i,'RSS KiB',rss(),flush=True)
                ipc('stageManager','enable')
                lua('hl.dispatch(hl.dsp.window.close({window="address:' + address['Alpha'] + '"}))')
                wait(lambda: 'Alpha' not in clients(), 'close while capturing')
                time.sleep(.45)
                ipc('stageManager','disable')
                wait(lambda: not parked() and state()['users'] == idle_users, 'restore after client closed')
                assert shell.poll() is None
                print('PASS Stage Manager stress and client close',flush=True)
                return
            ipc('qa', 'separate', 'false')

            # Discoverable in Edit Controls, where one click adds it.
            ipc('qa', 'cc', 'true')
            time.sleep(.8)
            assert 'control-workspaces' not in state()['items']
            shot('control-center-default')
            ipc('qa', 'gallery', 'true')
            wait(lambda: state()['texts'], 'gallery')
            time.sleep(.4)
            ipc('qa', 'search', 'Workspaces')
            wait(lambda: 'control-preview-workspacesWidget' in state()['items'], 'gallery entry')
            time.sleep(.4)
            shot('edit-controls')
            click('control-preview-workspacesWidget')
            wait(lambda: kinds() == original + ['workspacesWidget'], 'added by Edit Controls')
            ipc('qa', 'gallery', 'false')
            ipc('qa', 'cc', 'false')
            time.sleep(.6)

            # Real click on the Control Center button.
            ipc('qa', 'cc', 'true')
            wait(lambda: state()['items'].get('control-workspace-number', {}).get('text') == '1', 'button number')
            wait(lambda: '2 windows' in state()['texts'], 'button window count')
            time.sleep(.5)
            shot('control-center')
            ipc('qa', 'setPicture', 'daniel-leone.jpg')
            wait(lambda: ipc('qa', 'picture') == 'daniel-leone.jpg', 'first desktop picture')
            original_layout = clients()
            click('control-workspaces')
            current = opened()
            assert not current['cc'], 'Control Center stays open behind the overview'
            names = [name for name in current['items'] if name.startswith('overview-workspace-')]
            assert names == ['overview-workspace-1', 'overview-workspace-2', 'overview-workspace-4', 'overview-workspace-new'], names
            cards = {name for name in current['items'] if name.startswith('overview-window-')}
            assert cards == {'overview-window-' + address[title] for title in ['Alpha', 'Beta']}, cards
            wait(lambda: all(state()['captures']) and len(state()["captures"]) == 3, 'every preview captured')
            assert state()['sizes'] == {client['address']: client['size'] for title, client in clients().items() if title != 'Epsilon'}
            frames = state()['stripFrames']
            assert frames, 'no intermediate thumbnail frames'
            for w, h, y in frames:
                assert abs(w / h - WIDTH / HEIGHT) < .01 and abs(y - 9) < 1, (w, h, y)
            # Reverse twice before settling in the expanded state.
            at(16, HEIGHT//2)
            time.sleep(.095)
            at(16, 12)
            time.sleep(.075)
            at(16, HEIGHT//2)
            time.sleep(.35)
            compact = state()['items']
            assert compact['overview-header']['height'] == 40
            assert compact['overview-workspace-new']['y'] == 3
            expand()
            actual = clients()
            spatial = sorted(['Alpha', 'Beta'], key=lambda t: actual[t]['at'][0])
            def preview_order():
                return sorted(['Alpha', 'Beta'], key=lambda t: center('overview-window-' + address[t])[0])
            assert preview_order() == spatial
            def check_add_alignment():
                items = state()['items']
                circle, glyph = (items[k] for k in ('overview-workspace-new', 'overview-add-symbol'))
                for axis, length in [('x','width'), ('y','height')]:
                    assert abs(circle[axis] + circle[length]/2 - glyph[axis] - glyph[length]/2) <= .5
                assert abs(circle['y'] + circle['height']/2 - items['overview-header']['height']/2) <= .5
                assert circle['width'] == circle['height'] == 34
                assert WIDTH - circle['x'] - circle['width'] == 20
            check_add_alignment()
            # The previews fit between the header and Dock without changing real bounds.
            items = state()['items']
            assert 'overview-preview-backdrop' in items
            assert .12 <= items['overview-header']['height'] / HEIGHT <= .16
            stage = items['overview-stage']
            assert [stage[k] for k in ('x', 'y', 'width', 'height')] == [0, 0, WIDTH, HEIGHT]
            for title in spatial:
                card = items['overview-window-' + address[title]]
                assert card['y'] >= items['overview-header']['height'], (card, items['overview-header'])
                assert card['y'] + card['height'] <= HEIGHT - 80
                for field in ('at', 'size'):
                    assert actual[title][field] == original_layout[title][field]
                w, h = actual[title]['size']
                assert abs(card['width'] - card['height'] * w / h) < 1
            image = shot('overview')
            at(*center('overview-workspace-new'))
            time.sleep(.22)
            shot('overview-add-hover')
            at(10, HEIGHT//2)
            time.sleep(.22)
            check_add_alignment()

            def color_at(x, y):
                return image.getpixel((round(x), round(y)))

            def assert_color(pixel, title):
                expected = tuple(int(COLORS[title][i:i+2], 16) for i in (1, 3, 5))
                assert max(abs(a - b) for a, b in zip(pixel, expected)) < 12, (title, pixel, expected)
            for title in ['Alpha', 'Beta']:
                assert_color(color_at(*center('overview-window-' + address[title])), title)
            for title in spatial:
                name = 'overview-window-' + address[title]
                close = 'overview-close-' + address[title]
                x, y = center(name)
                at(x, y)
                key('Escape')
                closed()
                lua('hl.dispatch(hl.dsp.focus({window="address:' + address[title] + '"}))')
                wait(lambda: json.loads(ctl('-j', 'activewindow')).get('address') == address[title], 'focus fixture')
                at(x, y)
                ipc('workspaces', 'open')
                initial = opened()['items']
                assert not initial[name]['selected'] and close not in initial
                at(x + 8, y)
                time.sleep(.2)
                hovered = state()['items']
                assert close not in hovered and not hovered[name]['selected']
                assert hovered[name]['y'] >= hovered['overview-header']['height'], hovered[name]
                outline = 'overview-outline-' + address[title]
                assert outline in hovered
                edge = (round(x), round(hovered[name]['y']) - 3)
                def edge_matches(color):
                    pixel = shot('window-hover-' + title).getpixel(edge)
                    return max(abs(a-b) for a,b in zip(pixel, bytes.fromhex(color))) < 10
                if title == spatial[0]:
                    wait(lambda: edge_matches('eb54af'), 'hover outline has faded in', 4)
                    set_palette('#39d7df')
                wait(lambda: edge_matches('39d7df'), 'hover tracks wallpaper palette', 4)
                at(10, HEIGHT//2)
                wait(lambda: outline not in state()['items'], 'leaving clears highlight')
                assert preview_order() == spatial
                frames = state()['frames']
                assert len(frames) >= 2, frames
                for frame in frames:
                    assert all(preview for _, _, preview in frame), frame
                    assert [entry[0] for entry in sorted(frame, key=lambda entry: entry[1])] == [address[t] for t in spatial], frame
            # Workspaces that are not on screen still show their own windows.
            expand()
            for title, number in [('Gamma', 2), ('Delta', 4)]:
                x, y = center(f'overview-workspace-{number}')
                assert_color(color_at(x, y - 14), title)

            # Hover highlights the tile without replacing the current windows.
            at(*center('overview-workspace-2'))
            time.sleep(.4)
            hovered = state()['items']
            assert hovered['overview-workspace-2']['highlighted']
            assert all('overview-window-' + address[name] in hovered for name in ('Alpha', 'Beta'))
            assert 'overview-window-' + address['Gamma'] not in hovered
            shot('overview-hover')
            key('Tab')
            wait(lambda: 'overview-window-' + address['Gamma'] in state()['items'], 'keyboard preview')
            assert active() == 1
            time.sleep(.4)
            hover = shot('overview-keyboard-preview')
            # Opaque clients reach the straight edges with no extra white rim.
            card = state()['items']['overview-window-' + address['Gamma']]
            left, top = round(card['x']), round(card['y'])
            mid_x, mid_y = round(left + card['width']/2), round(top + card['height']/2)
            assert_color(hover.getpixel((mid_x, top)), 'Gamma')
            assert_color(hover.getpixel((left, mid_y)), 'Gamma')
            assert hover.getpixel((left, top)) != hover.getpixel((mid_x, mid_y)), 'square corner'
            click('overview-window-' + address['Gamma'])
            wait(lambda: active() == 2, 'window click switches workspace')
            wait(lambda: json.loads(ctl('-j', 'activewindow')).get('address') == address['Gamma'], 'window click focuses')
            closed()

            ipc('qa', 'setPicture', 'jonatan.jpg')
            wait(lambda: ipc('qa', 'picture') == 'jonatan.jpg', 'second desktop picture')

            # Workspace click, then the empty slot: the lowest unused number.
            ipc('workspaces', 'toggle')
            opened()
            click('overview-workspace-4')
            wait(lambda: active() == 4, 'workspace click')
            closed()
            ipc('workspaces', 'toggle')
            opened()
            click('overview-workspace-new')
            wait(lambda: 'overview-workspace-3' in state()['items'], 'new desktop remains in overview')
            assert active() == 4
            time.sleep(.4)
            click('overview-workspace-3')
            wait(lambda: active() == 3, 'new workspace')
            closed()
            ipc('workspaces', 'toggle')
            current = opened()
            assert 'overview-preview-backdrop' in current['items']
            assert not any(k.startswith('overview-window-') for k in current['items'])
            assert 'overview-workspace-3' in current['items'], 'empty current workspace is listed'
            def background_pixel():
                return shot('overview-empty').getpixel((WIDTH//2, HEIGHT//2))
            first_pixel = background_pixel()
            assert ipc('qa', 'picture') == 'jonatan.jpg'
            ipc("qa", "motion", "true")
            wait(lambda: background_pixel() != first_pixel, 'shared video visible', 5)
            video_pixel = background_pixel()
            wait(lambda: background_pixel() != video_pixel, 'shared video advances', 5)
            ipc("qa", "motion", "false")
            wait(lambda: background_pixel() == first_pixel, 'shared still restored', 5)

            # Keyboard: preview the next workspace, choose a window, go.
            key('Tab')
            wait(lambda: 'overview-window-' + address['Delta'] in state()['items'], 'Tab previews workspace 4')
            assert active() == 3
            key('Right', 'Return')
            wait(lambda: json.loads(ctl('-j', 'activewindow')).get('address') == address['Delta'], 'keyboard activation')
            closed()
            ipc('workspaces', 'toggle')
            opened()
            key('1')
            wait(lambda: active() == 1, 'number key')
            wait(lambda: ipc('qa', 'picture') == 'jonatan.jpg', 'shared picture survives desktop change')
            closed()
            ipc('workspaces', 'toggle')
            opened()
            key('Escape')
            closed()
            assert active() == 1

            # Drag a window onto another workspace; the overview stays open.
            ipc('workspaces', 'toggle')
            opened()
            x, y = center('overview-window-' + address['Beta'])
            tx, ty = center('overview-workspace-4')
            at(x, y)
            send('down')
            for step in range(1, 13):
                at(x + (tx - x) * step / 12, y + (ty - y) * step / 12)
                time.sleep(.02)
            shot('overview-drag')
            send('up')
            wait(lambda: clients()['Beta']['workspace']['id'] == 4, 'drag moves window')
            wait(lambda: 'overview-window-' + address['Beta'] not in state()['items'], 'preview leaves')
            assert state()['opened'] and active() == 1
            # The pointer still rests on workspace 4, but the view must not jump there.
            time.sleep(.4)
            assert 'overview-window-' + address['Alpha'] in state()['items'], state()['items'].keys()

            # The empty desktop created earlier survives. Dropping on + reserves another.
            assert 'overview-workspace-3' in state()['items']
            x, y = center('overview-window-' + address['Alpha'])
            tx, ty = center('overview-workspace-new')
            assert tx > WIDTH * .94
            at(x, y)
            send('down')
            for step in range(1, 13):
                at(x + (tx - x) * step / 12, y + (ty - y) * step / 12)
                time.sleep(.025)
            send('up')
            wait(lambda: clients()['Alpha']['workspace']['id'] == 5, 'drag to plus')
            assert state()['opened'] and active() == 1
            place('Alpha', 1)
            wait(lambda: 'overview-window-' + address['Alpha'] in state()['items'], 'window restored')
            time.sleep(.45)
            assert 'overview-workspace-5' in state()['items']

            # Middle click closes without showing a close control.
            at(*center('overview-window-' + address['Alpha']))
            assert 'overview-close-' + address['Alpha'] not in state()['items']
            send('middledown')
            send('middleup')
            wait(lambda: 'Alpha' not in clients(), 'window closed')
            wait(lambda: not any(k.startswith('overview-window-') for k in state()['items']), 'empty after close')

            # Closing the last window must not carry the user to another workspace.
            key('Escape')
            closed()
            time.sleep(.5)
            assert active() == 1, active()

            # Locking always removes it, and it cannot be opened while locked.
            ipc('workspaces', 'open')
            opened()
            ipc('qa', 'lock', 'true')
            closed()
            assert state()['cached'] == 0
            ipc('workspaces', 'open')
            assert not state()['opened']
            ipc('qa', 'lock', 'false')

            for code, title in [('pt_BR', 'Nova área de trabalho'), ('es', 'Nuevo espacio de trabajo')]:
                ipc('qa', 'language', code)
                wait(lambda: state()['lang'] == code, code)
                ipc('qa', 'cc', 'true')
                wait(lambda: 'control-workspaces' in state()['items'], 'button')
                time.sleep(.6)
                shot('control-center-' + code)
                ipc('qa', 'cc', 'false')
                ipc('workspaces', 'open')
                assert opened()['items']['overview-workspace-new']['caption'] == title
                ipc('workspaces', 'close')
                closed()

            # Remove an occupied desktop without closing its windows.
            ipc('workspaces', 'open')
            opened()
            tile = state()['items']['overview-workspace-4']
            at(tile['x'] + 5, tile['y'] + 5)
            time.sleep(.3)
            send('down')
            send('up')
            wait(lambda: all(clients()[t]['workspace']['id'] == 3 for t in ('Delta', 'Beta')), 'remove desktop', 5)
            ipc('workspaces', 'close')
            closed()

            # Restore the empty desktop so the tiled Settings fixture has its full height.
            for title in ('Delta', 'Beta'):
                place(title, 4)
            wait(lambda: all(clients()[t]['workspace']['id'] == 4 for t in ('Delta', 'Beta')), 'restore fixture')
            lua('hl.dispatch(hl.dsp.focus({workspace=1}))')

            # The same choice in Settings, in both directions.
            ipc('qa', 'language', 'en')
            wait(lambda: state()['lang'] == 'en', 'English')
            before = set(clients())
            ipc('qa', 'settings', 'true')
            title = wait(lambda: next(iter(set(clients()) - before), None), 'Settings window')
            time.sleep(1)  # Its page catalog loads with the window.
            ipc('qa', 'settingsPage', 'desktop')
            wait(lambda: 'customize-stage' in state()['items'], 'desktop options')
            time.sleep(.5)
            shot('desktop-options')
            dock_state = config/'dock/dock-state.json'
            dock_state.parent.mkdir(exist_ok=True)
            pins = [dict(name='Launchpad', cmd='__launchpad__'),
                    dict(name='Finder', cmd='quickintosh-finder', icon='system-file-manager'),
                    dict(name='Terminal', cmd='kitty', icon='kitty'),
                    dict(name='Settings', cmd='__settings-app__')]
            dock_state.write_text(json.dumps(dict(pinnedApps=pins)))
            def open_stage():
                item, origin = state()['items']['customize-stage'], clients()[title]['at']
                at(origin[0]+item['x']+item['width']/2, origin[1]+item['y']+item['height']/2)
                send('down')
                send('up')
                wait(lambda: 'Stage Manager' in clients() and state()['items']['customize-stage']['dialog'], 'stage window')
                time.sleep(.35)
                return clients()['Stage Manager']

            stage = open_stage()
            assert stage['floating'] and stage['size'][0] == 448
            x, y = stage['at']
            sample = (x + stage['size'][0] // 2, y + 72)
            initial_stage = shot('stage-options')
            still = initial_stage.getpixel(sample)
            dock_box = (x+154, y+186, x+294, y+210)
            dock_state.write_text(json.dumps(dict(pinnedApps=list(reversed(pins)))))
            time.sleep(.5)
            reordered = shot('stage-reordered')
            assert initial_stage.crop(dock_box).tobytes() != reordered.crop(dock_box).tobytes(), 'stale Dock'
            rail_box = (x+110, y+84, x+148, y+181)
            assert initial_stage.crop(rail_box).tobytes() != reordered.crop(rail_box).tobytes(), 'stale recent icons'
            dock_state.write_text(json.dumps(dict(pinnedApps=pins)))
            ipc('qa', 'iconStyle', 'light')
            time.sleep(.5)
            light_icons = shot('stage-light-icons')
            ipc('qa', 'iconStyle', 'dark')
            time.sleep(.5)
            dark_icons = shot('stage-dark-icons')
            for box in (dock_box, rail_box):
                assert light_icons.crop(box).tobytes() != dark_icons.crop(box).tobytes(), 'stale icon theme'
            ipc('qa', 'iconStyle', 'auto')
            ipc('qa', 'videoPreview', 'true')
            time.sleep(.45)
            assert shot('stage-video').getpixel(sample) != still, 'video poster missing'
            ipc('qa', 'videoPreview', 'false')
            time.sleep(.35)
            at(x+135, y+26)
            send('down')
            time.sleep(.12)
            at(x+90, y+60)
            time.sleep(.12)
            at(x+35, y+90)
            send('up')
            wait(lambda: clients()['Stage Manager']['at'] != [x,y], 'drag Stage Manager')
            def stage_click(right, bottom):
                window = clients()['Stage Manager']
                at(*(a+b-c for a,b,c in zip(window['at'],window['size'],(right,bottom))))
                send('down')
                send('up')
            prefs = state()['stagePrefs']
            for i, bottom in enumerate((192,144)):
                stage_click(56, bottom)
                wait(lambda: state()['stagePrefs'][i] != prefs[i], 'stage switch')
            stage_click(74, 96)
            time.sleep(.2)
            shot('stage-choose')
            stage_click(74, 96 + (-26 if prefs[2] else 26))
            wait(lambda: state()['stagePrefs'][2] != prefs[2], 'stage choice')
            time.sleep(.3)
            shot('stage-changed')
            stage_click(55, 38)
            wait(lambda: 'Stage Manager' not in clients(), 'stage OK')
            open_stage()
            assert state()['stagePrefs'] == [not v for v in prefs]
            key('Escape')
            wait(lambda: 'Stage Manager' not in clients(), 'stage Escape')
            ipc('qa', 'settingsPage', 'controlcenter')
            wait(lambda: 'settings-switch' in state()['items'], 'Settings switch')
            time.sleep(1)
            for present in [False, True]:
                item, origin = state()['items']['settings-switch'], clients()[title]['at']
                assert item['checked'] is not present, item
                shot('settings-' + ('off' if present else 'on'))
                at(origin[0] + item['x'] + item['width'] - 24, origin[1] + item['y'] + item['height'] / 2)
                time.sleep(.1)
                send('down')
                send('up')
                wait(lambda: ('workspacesWidget' in kinds()) is present, f'Settings switch {present}')
                time.sleep(.4)
            wait(lambda: any(item['type'] == 'workspacesWidget' for item in
                 json.loads((config/'shell-config.json').read_text())['controlCenter']['items']), 'choice persisted')

            # Floating windows retain their original overlap and exact bounds.
            place('Beta', 1)
            selector = json.dumps('address:' + clients()[title]['address'])
            lua('hl.dispatch(hl.dsp.window.float({action="enable",window=' + selector + '}))')
            lua('hl.dispatch(hl.dsp.window.resize({x=920,y=1050,window='+selector+'}));hl.dispatch(hl.dsp.window.move({x=480,y=180,window='+selector+'}))')
            time.sleep(.5)
            before_overview = clients()
            settings_users = state()["users"]
            ipc('workspaces','open')
            opened()
            time.sleep(.5)
            shot('workspace-overlap')
            geometry = clients()
            views = state()['items']
            front = views['overview-window-' + geometry[title]['address']]
            back = views['overview-window-' + geometry['Beta']['address']]
            w, h = before_overview[title]['size']
            assert abs(front['width'] - front['height'] * w / h) <= 1, front
            def separated(a,b):
                return a['x'] + a['width'] <= b['x'] or a['y'] + a['height'] <= b['y']
            assert separated(front,back) or separated(back,front)
            for card, window in ((front, title), (back, 'Beta')):
                assert card['y'] >= views['overview-header']['height'], card
                assert card['y'] + card['height'] <= HEIGHT - 80
                assert geometry[window]['at'] == before_overview[window]['at']
                assert geometry[window]['size'] == before_overview[window]['size']
            ipc('workspaces','close')
            wait(lambda: not state()["shown"] and state()["users"] == settings_users, "restore Settings subscriptions")
            restored = clients()
            for window in (title, 'Beta'):
                for field in ('at', 'size', 'floating', 'workspace'):
                    assert restored[window][field] == before_overview[window][field], (window, field)
            # The headless compositor has no HyprGlass plugin. Request the
            # transparent Settings sidebar and straddle the two colored clients.
            ipc('qa', 'glassSidebar')
            place('Delta', 1)
            lua('hl.dispatch(hl.dsp.window.resize({x=840,y=680,window='+selector+'}));hl.dispatch(hl.dsp.window.move({x=840,y=240,window='+selector+'}))')
            lua('hl.dispatch(hl.dsp.focus({workspace=7}))')
            wait(lambda: active() == 7, 'empty workspace')
            ipc('workspaces', 'open')
            opened()
            at(10, HEIGHT//2)
            time.sleep(.2)
            expand()
            key('Tab')
            wait(lambda: 'overview-window-' + geometry[title]['address'] in state()['items'], 'glass preview')
            time.sleep(.8)
            preview = shot('workspace-glass')
            assert active() == 7
            # Sample the actual scaled preview, which no longer overlaps its neighbors.
            views = state()['items']
            glass = views['overview-window-' + geometry[title]['address']]
            for other in ('Beta','Delta'):
                card = views['overview-window-' + geometry[other]['address']]
                assert separated(glass, card) or separated(card, glass)
            x, y = round(glass['x'] + glass['width']/2), round(glass['y'])
            assert preview.getpixel((x,y-8)) != preview.getpixel((x,y+12))
            ipc('workspaces', 'close')
            wait(lambda: not state()['shown'], 'glass preview closed')
            os.killpg(shell.pid, signal.SIGTERM)
            shell.wait(timeout=8)
            errors = [line for line in (out/'qml.log').read_text().splitlines() if any(text in line for text in
                      ['ReferenceError', 'TypeError', 'Cannot assign', 'is not a type', 'Binding loop', 'workspaceoverview/'])]
            assert not errors, errors[:20]
            print('PASS live number, opt-in through Edit Controls and Settings, previews, hover, switching, new workspace, keyboard, drag, close, lock and languages')
        except BaseException:
            try:
                (out/'failure.json').write_text(json.dumps(dict(state(), workspace=active(), clients=clients()), indent=1))
                shot('failure')
            except Exception as error:
                print('No failure state:', error)
            raise
        finally:
            # Whole groups: start-hyprland can exit and leave its compositor behind.
            for process in reversed(processes):
                for stop in [signal.SIGTERM, signal.SIGKILL]:
                    try:
                        os.killpg(process.pid, stop)
                        process.wait(timeout=8)
                    except (ProcessLookupError, subprocess.TimeoutExpired):
                        pass
                    time.sleep(.1)


if __name__ == '__main__':
    main()
