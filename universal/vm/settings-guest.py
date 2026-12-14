"""Activate real Settings and Polkit controls in a disposable Debian guest."""
import os
from pathlib import Path
import pwd
import sys
import time

if (Path('/run/qi-guest-marker').stat().st_uid != 0
        or Path('/run/qi-guest-marker').read_text().strip() != 'qi-disposable'
        or pwd.getpwuid(os.getuid()).pw_name != 'qiuser'
        or os.getenv('XDG_RUNTIME_DIR') != f'/run/user/{os.getuid()}'):
    raise SystemExit('Requires the disposable desktop guest')

import pyatspi as ui
from gi.repository import Atspi, GLib

# A complete software-rendered frame can exceed the default AT-SPI timeout
# on a TCG guest. Never replay an ambiguous administrative button press.
Atspi.set_timeout(60000, 90000)

def find(root, predicate, depth=0):
    if depth > 40:
        return
    try:
        if predicate(root):
            return root
        for child in root:
            item = find(child, predicate, depth+1)
            if item is not None:
                return item
    except (RuntimeError, AttributeError, LookupError, GLib.Error):
        pass

def polkit_process(pid):
    try:
        return Path(f'/proc/{pid}/exe').resolve(strict=True).name == 'polkit-gnome-authentication-agent-1'
    except OSError:
        return False


def locate(predicate, process=None):
    desktop = ui.Registry.getDesktop(0)
    if process is None:
        return find(desktop, predicate)
    # Avoid walking the compositor and every Settings widget during the
    # limited authorization window. The agent runs in its own process.
    for app in desktop:
        try:
            pid = app.get_process_id()
            if (process == 'polkit' or pid == process) and polkit_process(pid):
                item = find(app, predicate)
                if item is not None:
                    return item
        except (RuntimeError, AttributeError, LookupError, GLib.Error):
            continue
    return None


def wait_for(predicate, description, process=None):
    deadline = time.monotonic()+390
    print('QI_LOOKING_FOR',description,flush=True)
    last_roles = None
    while time.monotonic() < deadline:
        item = locate(predicate, process)
        if item is not None:
            return item
        if process is not None:
            roles = set()
            def collect_roles(control):
                # Never inspect text, labels or values in the authentication dialog.
                roles.add((control.getRoleName(), visible(control)))
                return False
            locate(collect_roles, process)
            if roles != last_roles:
                print('QI_AGENT_ROLES', sorted(roles), flush=True)
                last_roles = roles
        time.sleep(2)
    if description in ('Check Now', 'Update Now'):
        buttons = set()
        def collect(item):
            if item.getRole() == ui.ROLE_PUSH_BUTTON and item.name and len(buttons)<30:
                buttons.add(item.name[:70])
            return False
        find(ui.Registry.getDesktop(0),collect)
        print('QI_AVAILABLE_BUTTONS',sorted(buttons),flush=True)
    raise SystemExit('Missing accessible control '+description)

def button(names, process=None):
    def match(item):
        return (item.getRole() == ui.ROLE_PUSH_BUTTON and item.name in names
                and item.getState().contains(ui.STATE_ENABLED)
                and (process is None or item.get_process_id() == process))
    control = wait_for(match, names[0], process)
    action = control.queryAction()
    for index in range(action.nActions):
        if action.getName(index).lower() in ('press', 'click', 'activate'):
            try:
                if action.doAction(index):
                    return True
            except GLib.Error as error:
                if 'Did not receive a reply' not in str(error):
                    raise
                print('QI_ATSPI_REPLY_TIMEOUT',names[0],flush=True)
                return False
    raise SystemExit('No enabled action for '+names[0])

button(['Check Now', 'Buscar Atualizações', 'Verificar Agora', 'Buscar ahora'])
if button(['Update Now']):
    print('QI_SETTINGS_CLICKED', flush=True)
def agent(item):
    if item.getRole() not in (ui.ROLE_COMBO_BOX, ui.ROLE_PASSWORD_TEXT):
        return False
    return polkit_process(item.get_process_id())


def visible(item):
    state = item.getState()
    return state.contains(ui.STATE_SHOWING) and state.contains(ui.STATE_ENABLED)


def account(item):
    if item.getRole() not in (ui.ROLE_MENU_ITEM, ui.ROLE_LIST_ITEM):
        return False
    return item.name == 'qiuser' or (item.name or '').endswith(' (qiuser)')


field = wait_for(lambda item: agent(item) and visible(item), 'Polkit', 'polkit')
pid = field.get_process_id()
if field.getRole() == ui.ROLE_COMBO_BOX:
    print('QI_SELECTING_GUEST_ADMIN', flush=True)
    menu = find(field, lambda item: item.getRole() in (ui.ROLE_MENU, ui.ROLE_LIST))
    selector = menu if menu is not None else field
    chosen = find(selector, account)
    if chosen is None:
        field.queryAction().doAction(0)
        chosen = wait_for(lambda item: account(item) and item.get_process_id() == pid,
                          'guest administrator', pid)
    if chosen.get_process_id() != pid:
        raise SystemExit('No matching guest administrator entry')
    index = chosen.getIndexInParent()
    if index < 0:
        raise SystemExit('Invalid guest administrator entry')
    combo = field
    selection = combo.querySelection()

    def guest_selected():
        if not polkit_process(pid) or combo.get_process_id() != pid:
            return False
        selected = selection.getSelectedChild(0)
        return (selected is not None and selected.get_process_id() == pid
                and account(selected))

    # GTK menus can highlight an item without changing the combo box.
    # Read back the selection on the combo itself before sending any input.
    if not guest_selected():
        selection.selectChild(index)
        time.sleep(1)
    if not guest_selected():
        print('QI_ACTIVATING_ADMIN_ITEM', flush=True)
        if not chosen.queryAction().doAction(0):
            raise SystemExit('Cannot select guest administrator')
        time.sleep(1)
    if not guest_selected():
        raise SystemExit('Unconfirmed guest administrator')
    print('QI_GUEST_ADMIN_SELECTED', flush=True)
    field = wait_for(lambda item: item.getRole() == ui.ROLE_PASSWORD_TEXT
                     and item.get_process_id() == pid and visible(item), 'Polkit password', pid)
    if not guest_selected():
        raise SystemExit('Guest administrator changed')
if not agent(field) or not visible(field) or field.getRole() != ui.ROLE_PASSWORD_TEXT:
    raise SystemExit('Unexpected authentication dialog')
if not field.queryEditableText().setTextContents(sys.stdin.readline().strip()):
    raise SystemExit('Polkit rejected input')
if button(['Authenticate', '_Authenticate'], pid):
    print('QI_POLKIT_SUBMITTED', flush=True)
