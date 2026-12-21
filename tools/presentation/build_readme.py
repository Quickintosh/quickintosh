#!/usr/bin/env python3
"""Generate the repository landing page and its three translated tours."""
import argparse
import re
from html import escape
from pathlib import Path
from showcase_content import COPY
from update_contributors import START, END, split_gallery

ROOT = Path(__file__).resolve().parents[2]
RELEASES = 'https://github.com/Quickintosh/quickintosh/releases'
REPORT_BUG = 'https://github.com/Quickintosh/quickintosh/issues/new'
LINK_LABELS = {
    'en': ('Website', 'License', 'Credits', 'Report a bug'),
    'pt': ('Site', 'Licença', 'Créditos', 'Reportar bug'),
    'es': ('Sitio web', 'Licencia', 'Créditos', 'Reportar error'),
}
TEXT = {
    'en': (
        'The BEST Linux desktop inspired by macOS.',
        'Check a download, change tracks or open your files from the Dynamic Island. Liquid Glass picks up the colors of your wallpaper across the desktop.',
        'Where does your time go?', 'Switch between daily, weekly and monthly app usage. Open Settings to choose which controls stay in the menu bar.',
        'Your files, local and remote', 'Keep files in the tray while you switch apps. Connect Google Drive, Dropbox or iCloud Drive from File Servers.',
        'Watch the desktop tour', 'App activity', 'Settings', 'Cloud drives', 'File tray',
    ),
    'pt': (
        'O MELHOR desktop Linux inspirado no macOS.',
        'Acompanhe downloads, troque de faixa ou abra arquivos na Dynamic Island. O Liquid Glass reflete as cores do seu wallpaper nos painéis da mesa.',
        'Onde você passa mais tempo?', 'Compare o uso dos apps por dia, semana ou mês. Nos ajustes, escolha quais controles ficam na barra de menus.',
        'Arquivos na mesa e na nuvem', 'Deixe arquivos na bandeja enquanto troca de app. Conecte o Google Drive, Dropbox ou iCloud Drive em Servidores de Arquivos.',
        'Ver o tour do desktop', 'Uso de apps', 'Ajustes', 'Drives em nuvem', 'Bandeja de arquivos',
    ),
    'es': (
        'El MEJOR escritorio Linux inspirado en macOS.',
        'Consulta descargas, cambia de canción o abre archivos desde Dynamic Island. Liquid Glass refleja los colores del fondo en los paneles del escritorio.',
        '¿Dónde pasas más tiempo?', 'Compara el uso de apps por día, semana o mes. En Ajustes, elige los controles de la barra de menús.',
        'Archivos locales y en la nube', 'Deja archivos en la bandeja mientras cambias de app. Conecta Google Drive, Dropbox o iCloud Drive desde Servidores de archivos.',
        'Ver el recorrido', 'Uso de apps', 'Ajustes', 'Discos en la nube', 'Bandeja de archivos',
    ),
}

CREDITS = {
    'en': ('Credits and licenses', '''### Design inspiration

Apple’s macOS Tahoe inspired the layout of Quickintosh, from the translucent menu bar to the way the Dock responds to the pointer. Liquid Glass and Dynamic Island informed how we present controls and live activity on Linux.

### Legal notice

Quickintosh is an independent Linux project. Apple Inc. does not develop, sponsor or endorse it. Apple and macOS are [trademarks of Apple Inc.]({trademarks}). The [Quickintosh license]({base}LICENSE) does not grant rights to Apple’s fonts, icons or other artwork.

[Third-party licenses]({base}THIRD_PARTY.md)'''),
    'pt': ('Créditos e licenças', '''### Inspiração visual

O macOS Tahoe da Apple inspirou a organização do Quickintosh, da barra de menus translúcida à resposta do Dock ao movimento do ponteiro. O Liquid Glass e a Dynamic Island orientaram a apresentação dos controles e das atividades em tempo real no Linux.

### Aviso legal

O Quickintosh é um projeto independente para Linux, sem vínculo, patrocínio ou endosso da Apple Inc. Apple e macOS são [marcas da Apple Inc.]({trademarks}). A [licença do Quickintosh]({base}LICENSE) não concede direitos sobre fontes, ícones ou outras obras da Apple.

[Licenças de terceiros]({base}THIRD_PARTY.md)'''),
    'es': ('Créditos y licencias', '''### Inspiración visual

macOS Tahoe de Apple inspiró la organización de Quickintosh, desde la barra de menús translúcida hasta la respuesta del Dock al movimiento del puntero. Liquid Glass y Dynamic Island guiaron la presentación de los controles y las actividades en tiempo real en Linux.

### Aviso legal

Quickintosh es un proyecto independiente para Linux, sin afiliación, patrocinio ni respaldo de Apple Inc. Apple y macOS son [marcas de Apple Inc.]({trademarks}). La [licencia de Quickintosh]({base}LICENSE) no concede derechos sobre fuentes, iconos ni otras obras de Apple.

[Licencias de terceros]({base}THIRD_PARTY.md)'''),
}


def centered(items):
    return '<p align="center">\n  ' + '\n  '.join(items) + '\n</p>'


def image_link(href, src, label, size, compact=None):
    label = escape(label)
    image = f'<img src="{src}" {size} alt="{label}">'
    if compact:
        image = f'<picture><source media="(max-width: 400px)" srcset="{compact}">{image}</picture>'
    return f'<a href="{href}" title="{label}">{image}</a>'


def render(lang, main=False, existing=None, rebuild=False):
    t = COPY[lang]
    credits_title, credits = CREDITS[lang]
    credits_anchor = credits_title.lower().replace(' ', '-')
    trademarks = 'https://www.apple.com/legal/intellectual-property/trademark/appletmlist.html'
    title, intro, usage, detail, files, drives, tour, activity, settings, cloud, tray = TEXT[lang]
    base = '' if main else '../../'
    docs = 'docs/' if main else '../'
    media = 'docs/presentation/' if main else ''
    site = f'https://quickintosh.github.io/{lang}.html'
    assets = base + 'website/assets/'
    icons = media + 'icons/'
    settings_icons = base + 'modules/quickintosh/settings-icons/assets/'
    apps = base + 'modules/quickintosh/apps-icon/'
    website, license_label, credits_label, bug_label = LINK_LABELS[lang]
    navigation = centered([
        f'<a href="{href}" title="{escape(tooltip)}"><kbd>&ensp;<strong>{label}</strong>&ensp;</kbd></a>'
        for href, label, tooltip in [
            (site, website, tour),
            (docs + 'REPRODUCING.md', 'NixOS', 'NixOS'),
            (docs + 'ARCH.md', 'Arch Linux', 'Arch Linux'),
        ]
    ])

    # Localized Shields PNGs stay available without external image requests.
    def badge(href, name, label, compact=None):
        return image_link(href, f'{media}badges/{name}.png', label, 'height="20"', compact)

    license_badge = {'en': 'license', 'pt': 'licenca', 'es': 'licencia'}[lang]
    badges = centered([
        badge(RELEASES, 'versiones' if lang == 'es' else 'releases', t['releases']),
        badge(base + 'LICENSE', license_badge, license_label + ' GPL-3.0', media + 'badges/gpl.png'),
        badge('#' + credits_anchor, 'credits' if lang == 'en' else 'creditos', credits_label),
        badge(REPORT_BUG, 'bug-' + lang, bug_label),
    ])
    languages = centered([
        image_link(media + code + '.md', icons + code + '.png', label, 'width="36"')
        for code, label in [('pt', 'Português'), ('en', 'English'), ('es', 'Español')]
    ])
    lock = t['lock'].replace('\n', ' ')
    headings = {
        'Dynamic Island': settings_icons + 'dark/island.png',
        usage: settings_icons + 'activity.png',
        files: apps + 'finder.png',
        lock: settings_icons + 'lock.png',
        'App Store': apps + 'app-store.png',
        t['install']: settings_icons + 'updates.png',
        credits_title: settings_icons + 'about.png',
    }
    discord, spotify = {
        'en': ('Discord calls', 'Spotify queue'),
        'pt': ('Chamadas do Discord', 'Fila do Spotify'),
        'es': ('Llamadas de Discord', 'Cola de Spotify'),
    }[lang]
    headings[discord] = icons + 'discord.png'
    headings[spotify] = icons + 'spotify.png'

    def decorate(match):
        level, label = match.groups()
        if label not in headings:
            return match.group(0)
        # GitHub adds a leading hyphen to heading slugs after a decorative image.
        # Preserve links to sections that originally had plain text headings.
        anchor = ''
        if label in (discord, spotify, t['install'], credits_title):
            slug = label.lower().replace('&', '').replace(' ', '-')
            anchor = f' id="{slug}"'
        return f'{level} <img{anchor} src="{headings[label]}" width="36" align="absmiddle" alt=""> {label}'

    def pair(a, b, anchor):
        def cell(item):
            label, file = item
            return f'<td width="50%"><a href="{site}#{anchor}"><img src="{assets}{file}" alt="{label}" width="100%"></a><br><strong>{label}</strong></td>'
        return f'<table><tr>{cell(a)}{cell(b)}</tr></table>'

    header = f'''<p align="center"><a href="{site}"><img src="{assets}leaf.webp" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>{title}</strong></p>'''

    body = f'''[![Quickintosh]({assets}desktop-dark.webp)]({site})

{intro}

## Dynamic Island

{t['islandText']}

[![Dynamic Island]({assets}widget-editor.gif)]({site}#widgets)

## {usage}

{detail}

{pair((activity,'usage.gif'),(settings,'preferences.gif'),'workspace')}

## {files}

{drives}

{pair((tray,'file-tray.webp'),(cloud,'drives.webp'),'files')}

[Cloud drives]({docs}CLOUD-DRIVES.md) · [Quick Look]({site}#files) · [Liquid Glass]({site}#glass) · [Spotlight]({site}#desktop)

## {lock}

[![{lock}]({assets}lock-screen.webp)]({site}#lock)

## {t['install']}

{t['installText']}

- [NixOS]({docs}REPRODUCING.md)
- [Arch Linux]({docs}ARCH.md)
- [{t['releases']}]({RELEASES})

{t['capture']}

[Media]({media}MEDIA.md) · [Validation]({media}VALIDATION.md) · [Capture sources]({media}PRODUCTION.md) · [Keyboard shortcuts]({media}SHORTCUTS.md)'''

    gallery = '\n\n'
    if existing is not None and (START in existing or END in existing):
        before, gallery, after = split_gallery(existing)
        existing = before.rstrip() + after

    if existing is not None and not rebuild:
        # Keep the versioned logo, media and hand-maintained application and install guides.
        top, _, content = existing.partition('\n\n')
        prefix, tagline, _ = top.partition('</strong></p>')
        body, _, footer = content.rpartition('\n\n## ')
        if not tagline or not body.startswith('[![Quickintosh]') or not re.fullmatch(
                r'(?:<img [^>]+> )?' + re.escape(credits_title), footer.partition('\n')[0]):
            raise ValueError(f'Expected a tagline, tour and final credits section ({lang})')
        header = prefix + tagline

    page = f'''{header}
{navigation}
{badges}
{languages}

{body}

{START}{gallery}{END}

## {credits_title}

{credits.format(base=base, trademarks=trademarks)}
'''
    return re.sub(r'^(###?) (?:<img [^>]+> )?(.+)$', decorate, page, flags=re.MULTILINE)


def update(path, language, main, rebuild):
    existing = path.read_text() if path.exists() else None
    path.write_text(render(language, main, existing, rebuild))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild-tour', action='store_true',
                        help='Replace manually maintained tour content with the initial template')
    args = parser.parse_args()
    for language in TEXT:
        update(ROOT / 'docs/presentation' / f'{language}.md', language, False, args.rebuild_tour)
    update(ROOT / 'README.md', 'en', True, args.rebuild_tour)
