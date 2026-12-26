"""A click on the Dynamic Island always opens something, with a real pointer in a private Hyprland.

Clicks that were lost: while the dashboard still closed, on a notification that had folded
again, with a hand that is not quite still or not quick, and on the small activities beside
the Island. A swipe still dismisses a notification without opening it.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

assert all(Path(os.environ[k]).resolve().is_relative_to('/tmp') for k in ('HOME', 'XDG_RUNTIME_DIR'))
SHELL = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
QS = os.environ['QUICKINTOSH_TEST_QS']
OUT = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
OUT.mkdir(parents=True, exist_ok=True)
FIXTURE = """import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.overlays
import qs.rosa.services
ShellRoot {
    Island { id: hub; demos.demoKind: 'clock' }
    Component.onCompleted: {
        for (const [name, value] of Object.entries({autoWide: true, dashboardEnabled: true, voiceJoin: false, hideFull: false, leftSlot: true}))
            IslandConfig.setStyle(name, value)
    }
    IpcHandler {
        target: 'qa'
        function state(): string { return JSON.stringify(hub.qaWindow ? hub.qaWindow.qaState() : {}) }
        function rest(): void {
            const win = hub.qaWindow
            win.dashboardRequested = false; win.collapseActivity(); hub.downloadPhase = ''; hub.flashKind = ''
            hub.notices.dropNotif(); hub.demos.demoKind = 'clock'
        }
        // It stays until the test ends it, as with the pointer resting on it.
        function notice(): void {
            hub.demos.demoKind = ''; hub.hold('qa', true)
            hub.notices.pushNotif({summary: 'Fixture', body: 'Private notification', app: 'Fixture', image: '', icon: '', critical: false})
            hub.flash('notif', '', hub.notices.notifSummary, -1, true)
        }
        function download(): void { hub.downloadPhase = 'busy' }
    }
}
"""


def island(source):
    """The Island window with its state and places readable from outside."""
    def replace(text, old, new):
        assert text.count(old) >= 1, old
        return text.replace(old, new, 1)
    text = replace(source, '    id: win\n', """    id: win
    property var qaDashboard: null
    function qaPlace(item) {
        const p = item.mapToItem(win.contentItem, item.width / 2, item.height / 2)
        return {x: p.x, y: p.y + (win.atTop ? 0 : win.screen.height - win.height), width: item.width, height: item.height}
    }
    function qaState() { return {kind: hub.kind, notices: hub.notices.notifTotal, dashboard: dashboardRequested, cover: dashboardCover,
        wide: wide, opened: opened, morph: morph.value, ready: visible && presentationWanted && presentationProgress > .99,
        island: qaPlace(surface), beside: task.visible && task.opacity > .9 ? qaPlace(task) : null,
        panel: qaDashboard ? {top: qaDashboard.margins.top, shown: qaDashboard.visible} : null} }
""")
    return replace(text, '        IslandDashboard {\n', '        IslandDashboard {\n            Component.onCompleted: win.qaDashboard = this\n')


def main():
    with tempfile.TemporaryDirectory() as tmp, (OUT / 'shell.log').open('w') as log:
        app = Path(tmp)
        for entry in SHELL.iterdir():
            if entry.name not in ('shell.qml', 'rosa'):
                (app / entry.name).symlink_to(entry)
        overlays = app / 'rosa/overlays'
        overlays.mkdir(parents=True)
        for folder in ('rosa', 'rosa/overlays'):
            for entry in (SHELL / folder).iterdir():
                if entry.name not in ('overlays', 'Island.qml', 'IslandWindow.qml'):
                    (app / folder / entry.name).symlink_to(entry)
        (overlays / 'IslandWindow.qml').write_text(island((SHELL / 'rosa/overlays/IslandWindow.qml').read_text()))
        text = (SHELL / 'rosa/overlays/Island.qml').read_text()
        for old, new in (('    id: root', '    id: root\n    property var qaWindow: null'),
                         ('        IslandWindow {', '        IslandWindow {\n            Component.onCompleted: root.qaWindow = this')):
            assert old in text, old
            text = text.replace(old, new, 1)
        (overlays / 'Island.qml').write_text(text)
        (app / 'shell.qml').write_text(FIXTURE)

        shell = subprocess.Popen([QS, '-p', app], stdout=log, stderr=log)
        mouse = subprocess.Popen([os.environ['QUICKINTOSH_TEST_PRIVATE_POINTER']], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

        def pointer(*lines):
            for line in lines:
                mouse.stdin.write(line + '\n')
                mouse.stdin.flush()
                assert mouse.stdout.readline() == 'ok\n', line
                time.sleep(.02)

        def qa(name):
            return subprocess.run([QS, '-p', app, 'ipc', 'call', 'qa', name], capture_output=True, text=True, timeout=8)

        def state():
            result = qa('state')
            return json.loads(result.stdout) if result.returncode == 0 and result.stdout.strip() else {}

        def until(check, timeout=8):
            end = time.monotonic() + timeout
            while True:
                now = state()
                if now and check(now):
                    return now
                if time.monotonic() > end:
                    return None
                time.sleep(.03)

        def wait(check, label):
            now = until(check)
            assert now, (label, state())
            return now

        def at(place, dy=0):
            return f"at {round(place['x'])} {round(place['y'] + dy)}"

        def rest():
            """The Island at rest with the clock, and the pointer away from it."""
            pointer('at 960 900')
            qa('rest')
            return wait(lambda s: s['ready'] and not s['cover'] and not s['wide'] and s['kind'] == 'clock' and s['morph'] < .01, 'at rest')

        def folded():
            """A notification that opened by itself and folded when the pointer had passed over it."""
            rest()
            qa('notice')
            now = wait(lambda s: s['kind'] == 'notif' and s['opened'] and s['morph'] > .98, 'opens by itself')
            pointer(at(now['island']))
            time.sleep(.1)
            pointer('at 960 900')
            return wait(lambda s: s['kind'] == 'notif' and not s['opened'] and s['morph'] < .01, 'folds again')

        lost = []

        def expect(label, check):
            if not until(check, 1.5):
                lost.append((label, state()))

        try:
            until(lambda s: s['ready'], 40)
            # Closed with the secondary button and clicked again, during the closing animation and after it.
            # Not at its very end: for a frame the compositor has taken one window away and not yet
            # given the pointer to the other.
            for button, delay in [('', d) for d in (0, .06, .12, .18, .4, .5)] + [('right', .1), ('right', .4)]:
                now = rest()
                pointer(at(now['island']), 'down', 'up')
                now = wait(lambda s: s['dashboard'] and s['cover'], 'the dashboard opens')
                time.sleep(.3)
                # On the open dashboard, where the resting Island is.
                pointer('rightdown', 'rightup')
                time.sleep(delay)
                pointer(button + 'down', button + 'up')
                time.sleep(.6)
                expect(f'{button or "left"} click {delay} s after closing', lambda s: s['dashboard'] and s['cover'] and s['panel']['shown'])

            for label, moves, hold in (('still', [], 0), ('slow', [], 1), ('unsteady', ['move 0 5'], 0), ('unsteady upwards', ['move 0 -3'], 0),
                                       ('sideways', ['move 12 0'], 0)):
                now = folded()
                pointer(at(now['island']), 'down', *moves)
                time.sleep(hold)
                pointer('up')
                expect(f'{label} click on a folded notification', lambda s: s['opened'] and s['morph'] > .5)
            # The same card closes with a click, and a swipe dismisses it.
            if state().get('opened'):
                time.sleep(.5)
                pointer('down', 'up')
                expect('click on an open notification', lambda s: not s['opened'])
            now = folded()
            pointer(at(now['island'], 6), 'down', *['move 0 -4'] * 5, 'up')
            expect('swipe', lambda s: s['notices'] == 0 and not s['opened'] and not s['dashboard'])

            # An activity beside the Island without a command of its own opens what the Island opens.
            rest()
            qa('download')
            now = wait(lambda s: s['beside'] and s['morph'] < .01, 'activity beside the Island')
            time.sleep(.5)
            now = state()
            pointer(at(now['beside']), 'down', 'up')
            expect('activity beside the Island', lambda s: s['dashboard'])
            assert not lost, '\n'.join(f'{label}: {now}' for label, now in lost)
        finally:
            shell.terminate()
            mouse.stdin.close()
            shell.wait(timeout=10)
    text = (OUT / 'shell.log').read_text()
    for term in ('TypeError', 'ReferenceError', 'Binding loop', 'Failed to load configuration', 'Cannot assign'):
        assert term not in text, text[-4000:]
    print('PASS clicks on the Island')


main()
