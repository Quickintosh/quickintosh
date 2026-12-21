#!/usr/bin/env python3
"""Generate the repository landing page and its three translated tours."""
import argparse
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

KDE = 'https://github.com/lestercorderomurillo/macos-golden-gate-liquid-kde'
CREDITS = {
    'en': ('Credits and licenses', '''### Design inspiration

Apple’s macOS Tahoe inspired the layout of Quickintosh, from the translucent menu bar to the way the Dock responds to the pointer. Liquid Glass and Dynamic Island informed how we present controls and live activity on Linux.

### Open-source contributions

Thank you to Lester Cordero Murillo and the contributors to [macOS Golden Gate Liquid KDE]({kde}). The glass effects in the Dock and Spotlight incorporate shader work from the earlier MacTahoe Liquid KDE project.

### Legal notice

Quickintosh is an independent Linux project. Apple Inc. does not develop, sponsor or endorse it. Apple and macOS are [trademarks of Apple Inc.]({trademarks}). The [Quickintosh license]({base}LICENSE) does not grant rights to Apple’s fonts, icons or other artwork.

[Software origins, acknowledgments and third-party licenses]({base}THIRD_PARTY.md)'''),
    'pt': ('Créditos e licenças', '''### Inspiração visual

O macOS Tahoe da Apple inspirou a organização do Quickintosh, da barra de menus translúcida à resposta do Dock ao movimento do ponteiro. O Liquid Glass e a Dynamic Island orientaram a apresentação dos controles e das atividades em tempo real no Linux.

### Contribuições de código aberto

Agradecemos a Lester Cordero Murillo e aos colaboradores do [macOS Golden Gate Liquid KDE]({kde}). Os efeitos de vidro do Dock e do Spotlight incorporam adaptações de shaders do projeto anterior, MacTahoe Liquid KDE.

### Aviso legal

O Quickintosh é um projeto independente para Linux, sem vínculo, patrocínio ou endosso da Apple Inc. Apple e macOS são [marcas da Apple Inc.]({trademarks}). A [licença do Quickintosh]({base}LICENSE) não concede direitos sobre fontes, ícones ou outras obras da Apple.

[Origem do software, agradecimentos e licenças de terceiros]({base}THIRD_PARTY.md)'''),
    'es': ('Créditos y licencias', '''### Inspiración visual

macOS Tahoe de Apple inspiró la organización de Quickintosh, desde la barra de menús translúcida hasta la respuesta del Dock al movimiento del puntero. Liquid Glass y Dynamic Island guiaron la presentación de los controles y las actividades en tiempo real en Linux.

### Contribuciones de código abierto

Agradecemos a Lester Cordero Murillo y a quienes colaboran en [macOS Golden Gate Liquid KDE]({kde}). Los efectos de vidrio del Dock y Spotlight incorporan adaptaciones de los shaders del proyecto anterior, MacTahoe Liquid KDE.

### Aviso legal

Quickintosh es un proyecto independiente para Linux, sin afiliación, patrocinio ni respaldo de Apple Inc. Apple y macOS son [marcas de Apple Inc.]({trademarks}). La [licencia de Quickintosh]({base}LICENSE) no concede derechos sobre fuentes, iconos ni otras obras de Apple.

[Origen del software, agradecimientos y licencias de terceros]({base}THIRD_PARTY.md)'''),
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

{credits.format(base=base, trademarks=trademarks, kde=KDE)}
'''


def update(path, language, main, rebuild):
    rendered = render(language, main)
    if path.exists() and not rebuild:
        # The installation and application guides are maintained in the tours.
        # Avoid replacing those edits with the shorter initial template.
        marker = f"\n## {CREDITS[language][0]}\n"
        body, found, previous = path.read_text().partition(marker)
        if not found or "\n## " in previous:
            raise ValueError(f"Expected a final credits section in {path}")
        rendered = body + marker + rendered.partition(marker)[2]
    path.write_text(rendered)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild-tour', action='store_true',
                        help='Replace manually maintained tour content with the initial template')
    args = parser.parse_args()
    for language in TEXT:
        update(ROOT / 'docs/presentation' / f'{language}.md', language, False, args.rebuild_tour)
    update(ROOT / 'README.md', 'en', True, args.rebuild_tour)
