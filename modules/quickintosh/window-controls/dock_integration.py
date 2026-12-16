"""Late adapter: run after the existing Dock integration; no shared source edits."""
import json
from pathlib import Path
import re
import shutil


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Window Dock anchor ({text.count(old)}): {old[:100]}')
    return text.replace(old, new, 1)


def integrate_dock(root, python):
    root = Path(root)
    here = Path(__file__).parent
    directory = root / 'window-controls'
    directory.mkdir(exist_ok=True)
    for destination in [directory, root / 'tahoedock']:
        shutil.copyfile(here / 'window_state.py', destination / 'window_state.py')
    path = root / 'ui/dock/Dock.qml'
    text = path.read_text()
    new = 'command: [' + json.dumps(str(python)) + ',Quickshell.shellDir+"/tahoedock/window_state.py","clients"]'
    # Dock and traffic lights may be integrated with different Python closures.
    # Identify the old command by its script/action, not its executable path.
    pattern = (r'command:\s*\[\s*"(?:\\.|[^"\\])*"\s*,\s*'
               r'Quickshell\.shellDir\s*\+\s*"/tahoedock/finder_windows\.py"\s*,\s*"clients"\s*\]')
    text, count = re.subn(pattern, lambda _: new, text)
    if count != 1:
        raise ValueError(f'Window Dock clients command anchor ({count})')
    for function, action in [('unhideWindows', 'restore-hidden'), ('quitWindows', 'close-hidden')]:
        start = text.index('    function ' + function + '() {')
        end = text.index('\n    function ', start + 10)
        section = text[start:end]
        anchor = "            if(inst.address.indexOf('finder-minimized:')===0)"
        addition = "            if(inst.address.indexOf('shell-minimized:')===0)\n" + (
            "                Quickshell.execDetached([" + json.dumps(str(python)) +
            ",Quickshell.shellDir+'/tahoedock/window_state.py','" + action + "',inst.address])\n") + '            else if(inst.address.indexOf(\'finder-minimized:\')===0)'
        section = replace_once(section, anchor, addition)
        text = text[:start] + section + text[end:]
    path.write_text(text)
    path = root / 'tahoedock/backend.py'
    text = path.read_text()
    text = replace_once(text, 'def focus_window(address,candidates=()):\n', '''def focus_window(address,candidates=()):
 if isinstance(address,str) and address.startswith('shell-minimized:'):
  from window_state import restore_hidden
  address=restore_hidden(address)
''')
    path.write_text(text)
