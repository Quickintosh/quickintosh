"""Installer engine entry point.

  apply.py detect                      host facts as JSON (as the user)
  apply.py ask PLAN                    terminal settings when no window can open (as the user)
  apply.py answers ANSWERS PLAN        unattended: answers file to plan (as the user)
  apply.py system PLAN                 host packages, services, cache, sandboxes (root)
  apply.py register PLAN               session, PAM, default login (root)
  apply.py remove-desktops PLAN        remove the desktops chosen in the plan (root)
  apply.py uninstall                   revert everything in the receipt (root)
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import detect  # noqa: E402
import i18n  # noqa: E402

CACHE_URL = 'https://quickintosh.cachix.org'
CACHE_KEY = 'quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A='


def load(path):
    plan = json.loads(Path(path).read_text())
    if plan.get('schema') != 1 or not isinstance(plan.get('user'), str):
        raise ValueError('Invalid installation plan')
    return plan


def default_plan(host, user, lang):
    """What the wizard preselects: Quickintosh becomes the default login, nothing is removed."""
    return {
        'schema': 1, 'user': user, 'lang': lang,
        'desktop': 'default',          # add | default | replace
        'remove': [],                  # desktops to remove when desktop == replace
        'autologin': False,
        'apps': {'ardia': False, 'spotify': True, 'discord': True, 'kdeconnect': False, 'bluetooth': True},
        'host': host,
    }


def engine(plan, log=None):
    import system
    return system.System(plan, detect.host(), log=log)


def ask(plan_path):
    """Plain terminal fallback (SSH, TTY, or a window that cannot open). Same choices as the window."""
    t = i18n.text(os.environ.get('QUICKINTOSH_INSTALL_LANG', 'en'))
    host = detect.host()
    plan = default_plan(host, os.environ.get('USER') or os.getlogin(), t.lang)
    tty_in, tty = open('/dev/tty'), open('/dev/tty', 'w')

    def say(line=''):
        tty.write(line+'\n')
        tty.flush()

    def choose(question, options, default):
        say()
        say('  '+question)
        for index, (key, label) in enumerate(options, 1):
            say(f'   {index}  {label}' + ('  ·  '+t('recommended') if key == default else ''))
        while True:
            tty.write(f'  › [{[k for k, _ in options].index(default)+1}] ')
            tty.flush()
            answer = tty_in.readline().strip()
            if not answer:
                return default
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return options[int(answer)-1][0]

    def yes(question, default):
        return choose(question, [(True, t('yes')), (False, t('no'))], default)

    others = sorted(name for name in host['desktops'] if name != 'quickintosh')
    removable = host.get('removable', [])
    say()
    say('  '+t('found')+': '+(', '.join(i18n.desktop_name(n) for n in others) or t('none')))
    say('  '+t('login_screen')+': '+i18n.manager_name(host['display_manager'], t))
    options = [('default', t('mode_default')), ('add', t('mode_add'))]
    if removable:
        options.append(('replace', t('mode_replace')))
    plan['desktop'] = choose(t('q_desktop'), options, 'default')
    if plan['desktop'] == 'replace':
        plan['remove'] = [name for name in removable if yes(t('q_remove').format(i18n.desktop_name(name)), True)]
        for name in sorted(set(others) - set(removable)):
            say('  '+t('not_removable').format(i18n.desktop_name(name)))
        if not plan['remove']:
            plan['desktop'] = 'default'
    if plan['desktop'] != 'add':
        plan['autologin'] = yes(t('q_autologin'), False)
    for app in ('ardia', 'spotify', 'discord', 'kdeconnect', 'bluetooth'):
        plan['apps'][app] = yes(t('q_'+app), plan['apps'][app])
    say()
    for line in summary(plan, t):
        say('  '+line)
    if not yes(t('q_install'), True):
        return 20
    Path(plan_path).write_text(json.dumps(plan, indent=1))
    return 0


def summary(plan, t):
    """Plain-language list of every change, shown before Install in both front ends."""
    host = plan['host']
    lines = [t('s_title'), '']
    lines.append('• '+t('s_packages').format(host['name']))
    if plan['desktop'] == 'add':
        lines.append('• '+t('s_add'))
    elif i18n.switches_manager(plan):
        lines.append('• '+t('s_switch').format(i18n.manager_name(host['display_manager'], t),
                                               i18n.replacement_name(host.get('family'))))
    elif host['display_manager'] == 'none':
        lines.append('• '+t('s_default_tty'))
    else:
        lines.append('• '+t('s_default').format(i18n.manager_name(host['display_manager'], t)))
    if plan.get('autologin'):
        lines.append('• '+t('s_autologin'))
    if 'omarchy' in host.get('desktops', {}) and plan['desktop'] != 'add':
        lines.append('• '+t('omarchy_stays'))
    for name in plan.get('remove', []):
        lines.append('• '+t('s_remove').format(i18n.desktop_name(name)))
    if host.get('userns_restricted'):
        lines.append('• '+t('s_apparmor'))
    apps = [i18n.APPS[a] for a, on in plan['apps'].items() if on and a in i18n.APPS]
    if apps:
        lines.append('• '+t('s_apps').format(', '.join(apps)))
    lines += ['', t('s_undo')]
    return lines


def pam_policies():
    sys.path.insert(0, str(HERE.parent/'arch') if (HERE.parent/'arch').is_dir() else str(HERE))
    import pam_setup
    policies = pam_setup.build_policies(Path('/etc/pam.d'))
    marker = '# Quickintosh Arch host policy\n'
    return {name: text if text.startswith(marker) else marker+text for name, text in policies.items()}


def main(argv):
    command = argv[0] if argv else ''
    if command == 'detect':
        print(json.dumps(detect.host(), indent=1))
        return 0
    if command == 'ask':
        return ask(argv[1])
    if command == 'answers':
        # Unattended: --config answers.json holds any subset of the window's choices.
        given = json.loads(Path(argv[1]).read_text())
        plan = default_plan(detect.host(), os.environ.get('USER') or os.getlogin(), given.get('lang', 'en'))
        for key in ('desktop', 'remove', 'autologin'):
            if key in given:
                plan[key] = given[key]
        plan['apps'].update({k: bool(v) for k, v in given.get('apps', {}).items() if k in plan['apps']})
        if plan['desktop'] not in ('add', 'default', 'replace'):
            raise SystemExit('desktop must be add, default or replace')
        unknown = set(plan.get('remove', [])) - set(plan['host'].get('removable', []))
        if unknown:
            raise SystemExit('cannot remove: '+', '.join(sorted(unknown)))
        Path(argv[2]).write_text(json.dumps(plan, indent=1))
        return 0
    if command == 'summary':
        plan = load(argv[1])
        print('\n'.join(summary(plan, i18n.text(plan.get('lang', 'en')))))
        return 0
    if os.geteuid() != 0:
        raise SystemExit('This step needs administrator rights')
    log = open(os.environ['QUICKINTOSH_LOG'], 'a') if os.environ.get('QUICKINTOSH_LOG') else None
    if command == 'system':
        e = engine(load(argv[1]), log)
        e.install_packages()
        e.services()
        e.binary_cache(CACHE_URL, CACHE_KEY)
        e.apparmor()
        e.selinux()
        return 0
    if command == 'register':
        plan = load(argv[1])
        e = engine(plan, log)
        e.register_session(pam_policies())
        e.default_session()
        return 0
    if command == 'remove-desktops':
        import desktops
        desktops.remove(engine(load(argv[1]), log))
        return 0
    if command == 'uninstall':
        user = argv[1] if len(argv) > 1 else os.environ.get('SUDO_USER', 'root')
        notes = engine({'schema': 1, 'user': user}, log).uninstall()
        print(json.dumps({'notes': notes}, indent=1))
        return 0 if not [n for n in notes if not n.startswith('kept')] else 1
    raise SystemExit(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
