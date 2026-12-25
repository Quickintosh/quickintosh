"""Desktop widgets keep still behind a fullscreen application, and tell the time all the same."""
from pathlib import Path
import argparse, json, os, subprocess, tempfile, time

SHELL = '''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components.glass
import "ui/widgets" as Widgets
ShellRoot {
 id: qa
 Component.onCompleted: GlassTracker.inventoryUsers++ // As the Dock and the menu bar do for as long as they run.
 component Set: Row {
  property bool desktop
  readonly property var all: [weather, clock, media]
  spacing: 20
  Widgets.WidgetView { id: weather; desktopWidget: parent.desktop; widgetData: ({id: "w", type: "weather", size: "m", weatherBackground: "atmosphere"}) }
  Widgets.WidgetView { id: clock; desktopWidget: parent.desktop; widgetData: ({id: "c", type: "clock", size: "s"}) }
  Widgets.WidgetView { id: media; desktopWidget: parent.desktop; widgetData: ({id: "m", type: "media", size: "m"}) }
 }
 PanelWindow {
  anchors { top: true; left: true; right: true; bottom: true }
  exclusionMode: ExclusionMode.Ignore
  WlrLayershell.layer: WlrLayer.Bottom
  color: "#101014"
  Column { spacing: 20; Set { id: desktop; desktop: true } Set { id: panel; desktop: false } }
 }
 FloatingWindow { title: "Application"; surfaceFormat.opaque: true; color: "#203040"; implicitWidth: 400; implicitHeight: 300 }
 function find(item, matches) {
  if (matches(item)) return item
  for (const child of item.children || []) { const hit = find(child, matches); if (hit) return hit }
  return null
 }
 function marquee(set) { return find(set.all[2], item => item.scrollX !== undefined) }
 function motion(set) {
  return {
   weather: find(set.all[0], item => item.objectName === "weather-atmosphere").shaderTime,
   marquee: marquee(set).scrollX,
   seconds: find(set.all[1], item => item.secs !== undefined).secs
  }
 }
 IpcHandler {
  target: "qa"
  function prepare(): void {
   RenderingState.options.ambientAnimations = true
   SettingsPreferences.accessibility.reduceMotion = false
   WeatherState.available = true
   WeatherState.weatherCode = 63
   for (const set of [desktop, panel]) marquee(set).text = "A song title that is much too long for the place it has, so that it travels for as long as it is seen. ".repeat(3)
  }
  function pausing(value: bool): void { ShellConfig.options.wallpaper.pauseFullscreen = value }
  function state(): string { return JSON.stringify({desktop: qa.motion(desktop), panel: qa.motion(panel), hidden: RenderingState.desktopHidden}) }
 }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'environment', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, **json.loads(args.environment.read_text()))
    assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
    with tempfile.TemporaryDirectory(prefix='qi-behind-') as home:
        app = Path(home)/'app'
        app.mkdir()
        for item in args.source.iterdir():
            if item.name != 'shell.qml':
                (app/item.name).symlink_to(item)
        (app/'shell.qml').write_text(SHELL)
        env.update(HOME=home, XDG_CONFIG_HOME=home+'/.config', XDG_CACHE_HOME=home+'/cache', XDG_STATE_HOME=home+'/state', XDG_DATA_HOME=home+'/data',
                   DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
        env.pop('DISPLAY', None)
        qs, log = env['QUICKINTOSH_TEST_QS'], args.output/'qml.log'

        def ipc(*words):
            return subprocess.check_output([qs, '-p', str(app), 'ipc', 'call', 'qa', *words], env=env, text=True, stderr=subprocess.DEVNULL, timeout=5)

        def hyprctl(*words):
            return subprocess.check_output(['hyprctl', *words], env=env, text=True, timeout=5)

        def wait(predicate, what):
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                assert shell.poll() is None, log.read_text()[-3000:]
                try:
                    if predicate():
                        return
                except (ValueError, subprocess.SubprocessError):
                    pass
                time.sleep(.1)
            raise AssertionError(what)

        def moving(name):
            """What moved on the desktop or in a panel, looked at for longer than the title rests between two rounds."""
            seen = []
            for _ in range(16):
                seen.append(json.loads(ipc('state'))[name])
                time.sleep(.25)
            return {key for key in seen[0] if len({state[key] for state in seen}) > 1}

        def application():
            return next(client for client in json.loads(hyprctl('-j', 'clients')) if client['title'] == 'Application')

        def fullscreen(mode):
            hyprctl('dispatch', f'hl.dsp.focus({{window="address:{application()["address"]}"}})')
            hyprctl('dispatch', f'hl.dsp.window.fullscreen({{mode="{mode}"}})')

        def hidden(value):
            wait(lambda: json.loads(ipc('state'))['hidden'] is value, f'hidden: {value}')
            time.sleep(.3)

        everything = {'weather', 'marquee', 'seconds'}
        with log.open('w') as stream:
            shell = subprocess.Popen([qs, '-p', str(app)], env=env, stdout=stream, stderr=stream)
        try:
            wait(lambda: ipc('state') and application(), 'start')
            ipc('prepare')
            wait(lambda: moving('desktop') == everything, 'motion on a desktop that is seen')
            fullscreen('maximized')
            wait(lambda: application()['fullscreen'] == 1, 'maximized')
            time.sleep(1)
            assert moving('desktop') == everything, 'the desktop shows around a maximized window'
            fullscreen('maximized')
            wait(lambda: application()['fullscreen'] == 0, 'normal again')
            fullscreen('fullscreen')
            hidden(True)
            assert moving('desktop') == {'seconds'}, moving('desktop')
            assert moving('panel') == everything, 'a panel can stand above the application'
            ipc('pausing', 'false')
            hidden(False)
            assert moving('desktop') == everything, 'the setting is the choice of the user'
            ipc('pausing', 'true')
            hidden(True)
            fullscreen('fullscreen')
            hidden(False)
            assert moving('desktop') == everything, 'motion after the application left the screen'
        finally:
            shell.terminate()
            shell.wait(timeout=10)
        text = log.read_text()
        for problem in ('Failed to load configuration', 'ReferenceError', 'TypeError', 'Binding loop'):
            assert problem not in text, text[-3000:]
    print('PASS widgets rest behind a fullscreen application, by the setting, and go on afterwards')


if __name__ == '__main__':
    main()
