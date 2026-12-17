"""Present Bazaar as App Store, keeping its credits, donation links and license.

Runs on the unpacked source. Any upstream change that moves an edited line stops
the build, so a Bazaar update cannot silently lose part of the integration.
"""
from pathlib import Path
import re
import sys

NAME = 'App Store'
STRING = r'"(?:[^"\\]|\\.)*"'
MESSAGE = re.compile(r'(?<!\w)(_ ?\(|C_ ?\(\s*' + STRING + r'\s*,)((?:\s*' + STRING + r')+)\s*\)')
# These refer to the upstream project itself.
UPSTREAM = re.compile(r'Donate|donating|new version of|Contributors|Bazaar Release')
SOURCES = ['bz-window.blp', 'shortcuts-dialog.blp', 'bz-bundle-install-dialog.blp',
           'bz-window.c', 'bz-preferences-dialog.c', 'bz-application.c']


def joined(literals):
    return ''.join(part[1:-1] for part in re.findall(STRING, literals))


def rename(text):
    changed = set()

    def replace(match):
        message = joined(match[2])
        if 'Bazaar' not in message or UPSTREAM.search(message):
            return match[0]
        changed.add(message)
        return match[0].replace('Bazaar', NAME)
    return MESSAGE.sub(replace, text), changed


def translate(po, changed):
    renamed = {message.replace('Bazaar', NAME) for message in changed}
    blocks = []
    for block in po.split('\n\n'):
        match = re.search(r'(?m)^msgid ((?:' + STRING + r'\s*)+)', block)
        message = joined(match[1]) if match else None
        # Upstream's generic "App Store" would collide with the product name, which stays untranslated.
        if message in renamed and 'msgctxt' not in block:
            continue
        if message in changed:
            block = '\n'.join(line if line.startswith('#') else re.sub(r'Bazaar\w*', NAME, line)
                              for line in block.split('\n'))
        blocks.append(block)
    return '\n\n'.join(blocks)


def once(text, old, new, name):
    if text.count(old) != 1:
        raise SystemExit(f'{name}: expected one {old!r}. Review the App Store integration for this Bazaar version.')
    return text.replace(old, new)


def main(root):
    source = root/'src'
    changed = set()
    for name in SOURCES:
        path = source/name
        text, found = rename(path.read_text())
        if not found:
            raise SystemExit(f'{name}: no product name found. Review the App Store integration.')
        changed |= found
        if name == 'bz-window.blp':
            text = once(text, 'template $BzWindow: Adw.ApplicationWindow {\n',
                        'template $BzWindow: Adw.ApplicationWindow {\n  styles ["quickintosh-app-store"]\n\n', name)
        if name == 'bz-application.c':
            text = once(text, '"application-name", "Bazaar",',
                        f'"application-name", "{NAME}",\n      "comments", "Based on Bazaar, modified for Quickintosh.",', name)
            startup = 'G_APPLICATION_CLASS (bz_application_parent_class)->startup (app);'
            text = once(text, startup, startup + """
  g_autofree char *icon_dir = g_build_filename (g_get_home_dir (), ".config", "quickintosh", "logo", NULL);
  gtk_icon_theme_add_search_path (gtk_icon_theme_get_for_display (gdk_display_get_default ()), icon_dir);
  gtk_window_set_default_icon_name (g_getenv ("QUICKINTOSH_STORE_ICON") ?: "app-store");""", name)
            text = once(text, '"application-icon", "io.github.kolunmi.Bazaar",',
                        '"application-icon", g_getenv ("QUICKINTOSH_STORE_ICON") ?: "app-store",', name)
        path.write_text(text)
    # With Flathub in both installations, prefer the one that needs no administrator.
    entry = source/'bz-entry.c'
    entry.write_text(once(entry.read_text(), '"FLATPAK-SYSTEM::") ? 1 : 0', '"FLATPAK-USER::") ? 1 : 0', entry.name))
    for path in (root/'po').glob('*.po'):
        path.write_text(translate(path.read_text(), changed))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
