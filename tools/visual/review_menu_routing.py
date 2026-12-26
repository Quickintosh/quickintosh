"""Compare app identification and shortcut text against an earlier packaged shell."""
import argparse
import json
from pathlib import Path
import re

from review_application_menus import run_scene


def cases(source):
    # Build the corpus once from the reference. Replay that same corpus even if
    # the candidate has dropped an application or changed its storage format.
    legacy = source / 'ui/topbar/menubar/globalmenu/data/Categories.qml'
    ids = {'', 'unknown', '__proto__', 'constructor', 'toString', 'ardia', 'dev.ardia.Ardia',
           'org.quickintosh.Installer', 'org.quickintosh.settings', 'io.github.kolunmi.Bazaar'}
    for alternatives in re.findall(r'pattern: "\^\((.*?)\)\$"', legacy.read_text()):
        for name in alternatives.split('|'):
            app = name.replace(r'\\.', '.').removesuffix('.*').removesuffix('?')
            ids.add(app)
            if name.endswith('2?'):
                ids.add(app[:-1])
    if len(ids) < 400:
        raise ValueError('Use the legacy reference package to create the corpus')
    return sorted({v for app in ids for v in (app, app.upper(), app + '-nightly', 'x.' + app,
                                               app.replace('.', '_'))})


SCENE = """
import QtQuick
import Quickshell
import qs.ui.topbar.menubar.globalmenu

ShellRoot {
    Timer {
        running: true; interval: 200
        onTriggered: {
            const ids = IDS
            const start = Date.now()
            const result = ids.map(name => GlobalMenuService.classify(name))
            console.log("ROUTING_MS", Date.now() - start)
            for (let n = 0; n < result.length; n += 100)
                console.log("ROUTE", JSON.stringify(result.slice(n, n + 100)))
            const keys = ["plus","minus","Left","Right","Up","Down","Delete","Return","Tab",
                          "space","grave","slash","bar","Page_Down","Page_Up","F1","comma","K","constructor"]
            for (let bits = 0; bits < 16; bits++) {
                const mods = ["CTRL","ALT","SHIFT","SUPER"].filter((_, i) => bits & (1 << i)).join(" ")
                const strokes = keys.map(key => ({key, mods}))
                console.log("LEGENDS", JSON.stringify(ShortcutSymbols.formatChord(strokes)))
            }
            Qt.quit()
        }
    }
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text()) if args.reference else None
    names = reference['ids'] if reference else cases(args.source)
    values = dict(ids=names, categories=[], shortcuts=[])
    for line in run_scene(args.source, SCENE.replace('IDS', json.dumps(names))).splitlines():
        if 'ROUTE ' in line:
            values['categories'].extend(json.loads(line.split('ROUTE ', 1)[1]))
        elif 'LEGENDS ' in line:
            values['shortcuts'].append(json.loads(line.split('LEGENDS ', 1)[1]))
        elif 'ROUTING_MS ' in line:
            print('Classification time (ms)', line.split('ROUTING_MS ', 1)[1])
    if len(values['categories']) != len(names) or len(set(values['shortcuts'])) != 16:
        raise RuntimeError('Incomplete menu routing results')
    with args.output.open('x') as out:
        json.dump(values, out, ensure_ascii=False, indent=2)
    if reference and values != reference:
        changed = [name for name, old, new in zip(names, reference['categories'], values['categories']) if old != new]
        raise ValueError(f'Routing or shortcut differences, changed IDs {changed[:10]}')
    print(len(names), 'application IDs and 16 shortcut combinations')


if __name__ == '__main__':
    main()
