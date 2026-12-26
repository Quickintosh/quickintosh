"""Local, deterministic inputs for the notch. No timers or system actions."""
from pathlib import Path

STATES = {
    'TasksState': '''property var pending: []
        property var done: [{id: 22, text: "Arquivado"}]
        property int toggled: -1
        function toggleTask(id) { toggled = id }''',
    'CalendarState': '''property var events: []
        property bool available: false''',
    'PomodoroState': '''property int cyclesBeforeLongBreak: 4
        property int cyclesCompleted: 0
        property string phase: "work"
        property int remainingMs: 1500000
        property bool running: false
        property string last: ""
        function reset() { last = "reset" }
        function start() { last = "start" }
        function pause() { last = "pause" }
        function skip() { last = "skip" }''',
    'StopwatchState': '''property bool running: false
        property int elapsedMs: 64000
        function formatElapsed(ms) { return "01:04" }''',
    'TimerState': '''property bool running: false
        property int remainingMs: 80000
        function formatRemaining(ms) { return "01:20" }''',
    'MediaCaptureState': '''property bool cameraActive: false
        property bool micActive: false''',
    'GameMode': '''property bool enabled: false
        function disable() { enabled = false }''',
    'NotifService': 'property bool dndEnabled: false',
}


def prepare(source: Path, app: Path):
    (app.parent / '.icons').symlink_to(source / 'assets/icons_desktop')
    services = app / 'services'
    services.mkdir()
    for original in (source / 'services').iterdir():
        if original.stem not in STATES and original.name != 'qmldir':
            (services / original.name).symlink_to(original)
    definitions = (source / 'services/qmldir').read_text()
    for name, body in STATES.items():
        if f'singleton {name} ' not in definitions:
            definitions += f'\nsingleton {name} {name}.qml\n'
        (services / f'{name}.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { ' + body + ' }')
    (services / 'qmldir').write_text(definitions)
    dashboard = app / 'dashboard'
    dashboard.mkdir()
    for original in (source / 'ui/topbar/notch/dashboard').iterdir():
        if original.name == 'CalendarModule.qml':
            text = original.read_text().replace('new Date()', 'new Date(2026, 0, 31, 12)')
        elif original.name == 'AmbientBadges.qml':
            text = original.read_text().replace('import qs.ui.topbar.statusarea.notifcenter', '')
        else:
            (dashboard / original.name).symlink_to(original)
            continue
        (dashboard / original.name).write_text(text)
