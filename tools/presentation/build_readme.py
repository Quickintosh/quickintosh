#!/usr/bin/env python3
"""Generate the repository landing page and its three translated tours."""
from pathlib import Path
from showcase_content import COPY

ROOT = Path(__file__).resolve().parents[2]
RELEASES = 'https://github.com/Quickintosh/quickintosh/releases'
TEXT = {
    'en': (
        'A Linux desktop built on Hyprland, inspired by macOS Tahoe.',
        'Check a download, change tracks or open your files from the Dynamic Island. Liquid Glass picks up the colors of your wallpaper across the desktop.',
        'Where does your time go?', 'Switch between daily, weekly and monthly app usage. Open Settings to choose which controls stay in the menu bar.',
        'Your files, local and remote', 'Keep files in the tray while you switch apps. Connect Google Drive, Dropbox or iCloud Drive from File Servers.',
        'Watch the desktop tour', 'App activity', 'Settings', 'Cloud drives', 'File tray',
    ),
    'pt': (
        'Um desktop Linux com Hyprland, inspirado no macOS Tahoe.',
        'Acompanhe downloads, troque de faixa ou abra arquivos na Dynamic Island. O Liquid Glass reflete as cores do seu wallpaper nos painéis da mesa.',
        'Onde você passa mais tempo?', 'Compare o uso dos apps por dia, semana ou mês. Nos ajustes, escolha quais controles ficam na barra de menus.',
        'Arquivos na mesa e na nuvem', 'Deixe arquivos na bandeja enquanto troca de app. Conecte o Google Drive, Dropbox ou iCloud Drive em Servidores de Arquivos.',
        'Ver o tour do desktop', 'Uso de apps', 'Ajustes', 'Drives em nuvem', 'Bandeja de arquivos',
    ),
    'es': (
        'Un escritorio Linux con Hyprland, inspirado en macOS Tahoe.',
        'Consulta descargas, cambia de canción o abre archivos desde Dynamic Island. Liquid Glass refleja los colores del fondo en los paneles del escritorio.',
        '¿Dónde pasas más tiempo?', 'Compara el uso de apps por día, semana o mes. En Ajustes, elige los controles de la barra de menús.',
        'Archivos locales y en la nube', 'Deja archivos en la bandeja mientras cambias de app. Conecta Google Drive, Dropbox o iCloud Drive desde Servidores de archivos.',
        'Ver el recorrido', 'Uso de apps', 'Ajustes', 'Discos en la nube', 'Bandeja de archivos',
    ),
}


def render(lang, main=False):
    t = COPY[lang]
    title, intro, usage, detail, files, drives, tour, activity, settings, cloud, tray = TEXT[lang]
    base = '' if main else '../../'
    docs = 'docs/' if main else '../'
    media = 'docs/presentation/' if main else ''
    site = f'https://quickintosh.github.io/{lang}.html'
    assets = base + 'website/assets/'
    icons = base + 'upstream/quickintosh/assets/icons/settings/'

    def heading(icon, label):
        return f'## <img src="{icons}{icon}.svg" width="26" alt=""> {label}'

    def pair(a, b, anchor):
        def cell(item):
            label, file = item
            return f'<td width="50%"><a href="{site}#{anchor}"><img src="{assets}{file}" alt="{label}" width="100%"></a><br><strong>{label}</strong></td>'
        return f'<table><tr>{cell(a)}{cell(b)}</tr></table>'

    return f'''<p align="center"><a href="{site}"><img src="{assets}leaf.webp" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>{title}</strong></p>
<p align="center"><a href="{site}">{tour} ↗</a> · <a href="{docs}REPRODUCING.md">NixOS</a> · <a href="{docs}ARCH.md">Arch Linux</a> · <a href="{RELEASES}">{t['releases']}</a></p>
<p align="center"><a href="{media}pt.md">Português</a> · <a href="{media}en.md">English</a> · <a href="{media}es.md">Español</a></p>

[![Quickintosh]({assets}desktop-light.webp)]({site})

{intro}

{heading('widgets','Dynamic Island')}

{t['islandText']}

[![Dynamic Island]({assets}widget-editor.gif)]({site}#widgets)

{heading('appearance',usage)}

{detail}

{pair((activity,'usage.gif'),(settings,'preferences.gif'),'workspace')}

{heading('dock',files)}

{drives}

{pair((tray,'file-tray.webp'),(cloud,'drives.webp'),'files')}

[Cloud drives]({docs}CLOUD-DRIVES.md) · [Quick Look]({site}#files) · [Liquid Glass]({site}#glass) · [Spotlight]({site}#desktop)

{heading('lockscreen',t['lock'].replace(chr(10),' '))}

[![{t['lock'].replace(chr(10),' ')}]({assets}lock-screen.webp)]({site}#lock)

## {t['install']}

{t['installText']}

- [NixOS]({docs}REPRODUCING.md)
- [Arch Linux]({docs}ARCH.md)
- [{t['releases']}]({RELEASES})

{t['capture']}

[Media]({media}MEDIA.md) · [Validation]({media}VALIDATION.md) · [Capture sources]({media}PRODUCTION.md) · [Keyboard shortcuts]({media}SHORTCUTS.md)
'''


for language in TEXT:
    (ROOT/'docs/presentation'/f'{language}.md').write_text(render(language))
(ROOT/'README.md').write_text(render('en', True))
