"""Compare the complete translated keyboard-menu catalog on private Wayland."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
from private_screen import PrivateScreen, QS

LANGUAGES = ('en', 'pt_BR', 'es')
CATEGORIES = ('browser', 'chat', 'design', 'fallback', 'ide', 'imageviewer', 'mail',
              'media', 'office', 'pdf', 'texteditor', 'vscode', 'zathura')

SCENARIO = """
import QtQuick
import Quickshell
import qs.services
import qs.ui.topbar.menubar.globalmenu

ShellRoot {
    property int index: 0
    readonly property var languages: LANGUAGES
    Timer {
        interval: 180
        repeat: true
        running: true
        onTriggered: {
            if (index > 0) {
                if (!I18n.ready || I18n.lang !== languages[index - 1]) return
                const kinds = CATEGORIES
                const start = Date.now()
                for (const kind of kinds) {
                    const entries = GlobalMenuService.menusFor(kind)
                    console.log("MENU_FIXTURE", I18n.lang, kind, JSON.stringify(entries))
                }
                const warm = Date.now()
                let count = 0
                for (let repeat = 0; repeat < 1000; repeat++)
                    for (const kind of kinds) count += GlobalMenuService.menusFor(kind).length
                console.log("MENU_TIMING", I18n.lang, warm - start, Date.now() - warm, count)
            }
            if (index === languages.length) Qt.quit()
            else ShellConfig.options.general.language = languages[index++]
        }
    }
}
"""


def run_scene(source, scenario):
    with tempfile.TemporaryDirectory(prefix='qi-menu-catalog-') as tmp:
        home = Path(tmp)
        app = home / 'app'
        app.mkdir()
        for item in source.resolve().iterdir():
            if item.name != 'shell.qml':
                (app / item.name).symlink_to(item)
        (app / 'shell.qml').write_text(scenario)
        with PrivateScreen(home, '1200x1200') as screen:
            result = subprocess.run([QS, '-p', str(app)], env=screen.env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=15)
    if result.returncode or any(error in result.stdout for error in ('TypeError', 'ReferenceError', 'Binding loop')):
        raise RuntimeError(result.stdout[-1800:])
    return result.stdout


def snapshot(source):
    scenario = SCENARIO.replace('LANGUAGES', json.dumps(LANGUAGES)).replace('CATEGORIES', json.dumps(CATEGORIES))
    records = {}
    for line in run_scene(source, scenario).splitlines():
        if 'MENU_TIMING ' in line:
            print('Language, initial catalog and logging (ms), 13000 lookups (ms), groups returned',
                  line.split('MENU_TIMING ', 1)[1])
        if 'MENU_FIXTURE ' in line:
            lang, kind, record = line.split('MENU_FIXTURE ', 1)[1].split(' ', 2)
            records[f'{lang}/{kind}'] = json.loads(record)
    expected = {f'{lang}/{kind}' for lang in LANGUAGES for kind in CATEGORIES}
    if records.keys() != expected or not all(records.values()):
        raise RuntimeError(f'Incomplete catalog, missing {expected - records.keys()}')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    records = snapshot(args.source)
    with args.output.open('x') as out:
        json.dump(records, out, ensure_ascii=False, indent=2, sort_keys=True)
    if args.reference:
        reference = json.loads(args.reference.read_text())
        if records != reference:
            changed = [key for key in records.keys() | reference.keys() if records.get(key) != reference.get(key)]
            sys.exit(f'Changed menu groups: {sorted(changed)}')
        print(f'{len(records)} matching application catalogs')


if __name__ == '__main__':
    main()
