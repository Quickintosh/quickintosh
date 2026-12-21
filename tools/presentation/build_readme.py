#!/usr/bin/env python3
"""Generate the repository landing page and its three translated tours."""
from pathlib import Path
from showcase_content import COPY

ROOT = Path(__file__).resolve().parents[2]
RELEASES = 'https://github.com/Quickintosh/quickintosh/releases'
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
    'en': ('Credits and licenses', '''### Apple

Quickintosh is an independent Linux project inspired by Apple’s macOS interface, Liquid Glass design language and Dynamic Island. Apple Inc. is not affiliated with Quickintosh and does not endorse it.

- **Trademarks** — Apple and macOS are [trademarks of Apple Inc.]({trademarks}), registered in the U.S. and other countries and regions.
- **Fonts and artwork** — Apple retains the rights to its San Francisco fonts and App Store icon. The [Quickintosh license]({base}LICENSE) grants no rights to these assets.

### Open-source projects

- [Lickintosh](https://github.com/kelian-4/lickintosh) by Kelian (kelian-4) is the basis of the Quickintosh shell.
- The music widget and graphical installer come from Rickky’s [MacShell](https://github.com/0-ss/MacShell) via Lickintosh.

See [all third-party credits and licenses]({base}THIRD_PARTY.md).'''),
    'pt': ('Créditos e licenças', '''### Apple

O Quickintosh é um projeto independente para Linux inspirado na interface do macOS, na linguagem visual Liquid Glass e na Dynamic Island da Apple. A Apple Inc. não tem vínculo com o projeto nem o endossa.

- **Marcas** — Apple e macOS são [marcas da Apple Inc.]({trademarks}), registradas nos Estados Unidos e em outros países e regiões.
- **Fontes e arte** — A Apple mantém os direitos sobre as fontes San Francisco e o ícone da App Store. A [licença do Quickintosh]({base}LICENSE) não concede direitos sobre esses recursos.

### Projetos de código aberto

- O [Lickintosh](https://github.com/kelian-4/lickintosh), de Kelian (kelian-4), é a base da interface do Quickintosh.
- O widget de música e o instalador gráfico vieram do [MacShell](https://github.com/0-ss/MacShell), de Rickky, por meio do Lickintosh.

Veja [todos os créditos e licenças de terceiros]({base}THIRD_PARTY.md).'''),
    'es': ('Créditos y licencias', '''### Apple

Quickintosh es un proyecto independiente para Linux inspirado en la interfaz de macOS, el lenguaje visual Liquid Glass y la Dynamic Island de Apple. Apple Inc. no tiene vínculos con el proyecto ni lo respalda.

- **Marcas** — Apple y macOS son [marcas de Apple Inc.]({trademarks}), registradas en Estados Unidos y en otros países y regiones.
- **Fuentes y arte** — Apple conserva los derechos sobre las fuentes San Francisco y el icono de la App Store. La [licencia de Quickintosh]({base}LICENSE) no concede derechos sobre estos recursos.

### Proyectos de código abierto

- [Lickintosh](https://github.com/kelian-4/lickintosh), de Kelian (kelian-4), es la base de la interfaz de Quickintosh.
- El widget de música y el instalador gráfico proceden de [MacShell](https://github.com/0-ss/MacShell), de Rickky, a través de Lickintosh.

Consulta [todos los créditos y licencias de terceros]({base}THIRD_PARTY.md).'''),
}


def render(lang, main=False):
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
<p align="center"><a href="{site}">{tour} ↗</a> · <a href="{docs}REPRODUCING.md">NixOS</a> · <a href="{docs}ARCH.md">Arch Linux</a> · <a href="{RELEASES}">{t['releases']}</a> · <a href="#{credits_anchor}">{credits_title}</a></p>
<p align="center"><a href="{media}pt.md">Português</a> · <a href="{media}en.md">English</a> · <a href="{media}es.md">Español</a></p>

[![Quickintosh]({assets}desktop-dark.webp)]({site})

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

## {credits_title}

{credits.format(base=base, trademarks=trademarks)}
'''


for language in TEXT:
    (ROOT/'docs/presentation'/f'{language}.md').write_text(render(language))
(ROOT/'README.md').write_text(render('en', True))
