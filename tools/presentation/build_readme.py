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

DISTRIBUTIONS = {
    'pacman': [('arch', 'Arch Linux'), ('cachyos', 'CachyOS'), ('endeavouros', 'EndeavourOS'),
               ('manjaro', 'Manjaro'), ('omarchy', 'Omarchy')],
    'dnf': [('fedora', 'Fedora')],
    'apt': [('debian', 'Debian'), ('ubuntu', 'Ubuntu'), ('linuxmint', 'Linux Mint'),
            ('pop', 'Pop!_OS'), ('zorin', 'Zorin OS'), ('elementary', 'elementary OS')],
    'nixos-rebuild': [('nixos', 'NixOS')],
}

INSTALL = {
    'en': (
        'Supported distributions', 'Detected by the installer', 'System packages',
        'Full system upgrade', 'Arch guide', 'NixOS guide',
        'Release tests cover installation and removal on **Arch Linux, Fedora, Ubuntu and Linux Mint** in virtual machines. For other derivatives, the installer also checks `ID_LIKE` in `/etc/os-release`.',
        'Install', 'Uninstall', 'Requirements and recovery',
        'You need x86_64, systemd, sudo and several GB for the first download. Run as your regular user, **without sudo**.',
        'Choose **1** to install Nix and open setup (about 300 MB), or press **0** or **Enter** to cancel. Review desktop options and optional apps before confirming. On NixOS, follow the terminal prompts and confirm before preparing the next boot.',
    ),
    'pt': (
        'Distribuições compatíveis', 'Detectadas pelo instalador', 'Pacotes do sistema',
        'Atualização completa do sistema', 'Guia do Arch', 'Guia do NixOS',
        'Os testes de lançamento verificam a instalação e a remoção no **Arch Linux, Fedora, Ubuntu e Linux Mint** em máquinas virtuais. Para outras derivadas, o instalador também consulta `ID_LIKE` em `/etc/os-release`.',
        'Instalar', 'Desinstalar', 'Requisitos e recuperação',
        'Você precisa de x86_64, systemd, sudo e vários GB para o primeiro download. Execute como usuário comum, **sem sudo**.',
        'Escolha **1** para instalar o Nix e abrir a configuração (cerca de 300 MB) ou pressione **0** ou **Enter** para cancelar. Revise as opções de ambiente gráfico e os aplicativos opcionais antes de confirmar. No NixOS, siga as instruções no terminal e confirme antes de preparar a próxima inicialização.',
    ),
    'es': (
        'Distribuciones compatibles', 'Detectadas por el instalador', 'Paquetes del sistema',
        'Actualización completa del sistema', 'Guía de Arch', 'Guía de NixOS',
        'Las pruebas de cada versión verifican la instalación y la desinstalación en **Arch Linux, Fedora, Ubuntu y Linux Mint** en máquinas virtuales. Para otras derivadas, el instalador también consulta `ID_LIKE` en `/etc/os-release`.',
        'Instalar', 'Desinstalar', 'Requisitos y recuperación',
        'Necesitas x86_64, systemd, sudo y varios GB para la primera descarga. Ejecuta el comando como usuario normal, **sin sudo**.',
        'Elige **1** para instalar Nix y abrir la configuración (unos 300 MB) o pulsa **0** o **Enter** para cancelar. Revisa las opciones de escritorio y las aplicaciones opcionales antes de confirmar. En NixOS, sigue las instrucciones de la terminal y confirma antes de preparar el próximo arranque.',
    ),
}


def installation(lang, docs, icons):
    (_, detected, packages, upgrade, arch, nixos, tested, install, uninstall,
     recovery, requirements, setup) = INSTALL[lang]
    rows = [f'| {packages} | {detected} |', '| --- | --- |']
    notes = {
        'pacman': f'<br>[{arch}]({docs}ARCH.md)<br>{upgrade}',
        'nixos-rebuild': f'<br>[{nixos}]({docs}REPRODUCING.md)',
    }
    for manager, systems in DISTRIBUTIONS.items():
        badges = ' '.join(
            f'<kbd><img src="{icons}{key}.png" width="36" height="36" align="absmiddle" alt="">&nbsp;{name.replace(" ", "&nbsp;")}&ensp;</kbd>'
            for key, name in systems
        )
        rows.append(f'| `{manager}`{notes.get(manager, "")} | {badges} |')
    command = 'curl -fsSL https://quickintosh.github.io/install.sh | bash'
    return '\n\n'.join([
        '<a id="distributions"></a>', '\n'.join(rows), tested,
        f'### {install}', requirements, f'```bash\n{command}\n```', setup,
        f'### {uninstall}', f'```bash\n{command} -s -- --uninstall\n```',
        f'[{recovery} · PT / EN / ES]({docs}ONE-COMMAND.md) · [{COPY[lang]["releases"]}]({RELEASES})',
    ])


CREDITS = {
    'en': ('Credits and licenses', '''The desktop takes visual cues from macOS Tahoe, Liquid Glass and Dynamic Island.

Quickintosh is an independent Linux project. Apple Inc. does not develop, sponsor or endorse it. Apple and macOS are [trademarks of Apple Inc.]({trademarks}). The [Quickintosh license]({base}LICENSE) does not grant rights to Apple’s fonts, icons or other artwork.

[Third-party licenses]({base}THIRD_PARTY.md)'''),
    'pt': ('Créditos e licenças', '''O visual do desktop se inspira no macOS Tahoe, no Liquid Glass e na Dynamic Island.

O Quickintosh é um projeto independente para Linux, sem vínculo, patrocínio ou endosso da Apple Inc. Apple e macOS são [marcas da Apple Inc.]({trademarks}). A [licença do Quickintosh]({base}LICENSE) não concede direitos sobre fontes, ícones ou outras obras da Apple.

[Licenças de terceiros]({base}THIRD_PARTY.md)'''),
    'es': ('Créditos y licencias', '''El diseño del escritorio se inspira en macOS Tahoe, Liquid Glass y Dynamic Island.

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
    settings_icons = base + 'shell/src/assets/icons/settings-png/'
    apps = base + 'shell/src/assets/icons/'
    website, license_label, credits_label, bug_label = LINK_LABELS[lang]
    distribution_label = INSTALL[lang][0]
    navigation = centered([
        f'<a href="{href}" title="{escape(tooltip)}"><kbd>&ensp;<strong>{label}</strong>&ensp;</kbd></a>'
        for href, label, tooltip in [
            (site, website, tour),
            ('#distributions', distribution_label, distribution_label),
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

{installation(lang, docs, icons)}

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
        start = body.index('<a id="distributions"></a>')
        end = body.index('\n[Media](', start) + 1
        body = body[:start] + installation(lang, docs, icons) + '\n\n' + body[end:]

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
