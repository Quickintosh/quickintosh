"""Index only literal, translatable captions in the assembled Settings sources."""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
catalog = root / 'settingsapp/catalog.json'
pages = json.loads(catalog.read_text())
content = (root / 'settingsapp/SettingsContent.qml').read_text()
body = content.split(' function build(){', 1)[1].split(' function apply(', 1)[0]
sections = re.split(r"^  (?:}else )?if\(pageId==='([\w-]+)'\)\{", body, flags=re.M)
blocks = dict(zip(sections[1::2], sections[2::2]))
blocks['language'], network = blocks['language'].split("}else if(['network','vpn','sharing']", 1)
blocks['network'] = network.split("if(pageId==='sharing')", 1)[0]
blocks['sharing'] = next(line for line in network.splitlines() if "if(pageId==='sharing')" in line)
blocks['vpn'] = next(line for line in network.splitlines() if "if(pageId!=='sharing')" in line and "network-editor" in line)
blocks['games'], inputs = blocks['games'].split("}else if(['keyboard','mouse','trackpad']", 1)
blocks['keyboard'], rest = inputs.split("}else if(pageId==='mouse')", 1)
blocks['mouse'], blocks['trackpad'] = rest.split("   }else{", 1)
special = {'about':'AboutPage','activity':'ActivityPage','accounts':'CloudDrivesPage',
           'weather':'WeatherPage','compositor':'CompositorPage'}
literal = r"""(?:I18n\.tr\()?(['"])([^'"\n\\]{3,80})\1"""
row = re.compile(r"\b(?:pref|choice|input|button|toggle|row|info)\(\s*"+literal)
caption = re.compile(r"\b(?:label|text|title):\s*"+literal)
for page in pages:
    key = page['id']
    if key in special or page.get('legacy'):
        source = (root / 'settingsapp' / (special[key]+'.qml') if key in special else
                  root / 'ui/settings/pages' / (page['legacy']+'.qml'))
        text = source.read_text()
        if key == 'appearance':
            text += (source.parent/'AppearanceControls.qml').read_text()
        if key == 'desktop':
            text += (source.parent/'LogoSettings.qml').read_text()
        labels = caption.findall(text)
    else:
        labels = row.findall(blocks.get(key, ''))
    page['terms'] = list(dict.fromkeys(value for _, value in labels
        if value[0].isalpha() and value not in ('Cancel','OK','Close','Done','Open…','Reset')))
catalog.write_text(json.dumps(pages, ensure_ascii=False, indent=1)+'\n')

messages = {
    'Energy': ('Energia','Energía'),
    'Could not confirm the power profile.': ('Não foi possível confirmar o perfil de energia.', 'No se pudo confirmar el perfil de energía.'),
    'Power profiles are unavailable.': ('Perfis de energia indisponíveis.', 'Perfiles de energía no disponibles.'),
    'Custom schedule': ('Horário personalizado','Horario personalizado'),
    'Display service unavailable. Check the Hyprland session.': ('Serviço de monitores indisponível. Verifique a sessão do Hyprland.', 'Servicio de pantallas no disponible. Comprueba la sesión de Hyprland.'),
    'Dock is hidden': ('Dock oculto','Dock oculto'),
    'Manage system updates, storage, language and startup settings.': ('Gerencie atualizações, armazenamento, idioma e opções de início.', 'Gestiona las actualizaciones, el almacenamiento, el idioma y el inicio.'),
    'Other used space': ('Outros arquivos e sistema', 'Otros archivos y sistema'),
    'Reserved': ('Reservado','Reservado'),
    'Language & Time': ('Idioma e hora','Idioma y hora'),
    'Automatically hide and show the menu bar': ('Ocultar e mostrar a barra de menus automaticamente','Ocultar y mostrar la barra de menús automáticamente'),
    'In Full Screen Only': ('Só em tela cheia', 'Solo en pantalla completa'),
    'On Desktop Only': ('Só na mesa','Solo en el escritorio'),
    'Network information is unavailable. Check NetworkManager.': ('Dados de rede indisponíveis. Verifique o NetworkManager.', 'Datos de red no disponibles. Comprueba NetworkManager.'),
    'Audio devices are unavailable. Check PipeWire.': ('Dispositivos de áudio indisponíveis. Verifique o PipeWire.', 'Dispositivos de audio no disponibles. Comprueba PipeWire.'),
    'Device access information is unavailable. Check the audio and video services.': ('Não foi possível consultar o acesso aos dispositivos. Verifique os serviços de áudio e vídeo.', 'No se pudo consultar el acceso a los dispositivos. Comprueba los servicios de audio y vídeo.'),
    'Input settings are unavailable. Check the Hyprland session.': ('Ajustes de entrada indisponíveis. Verifique a sessão do Hyprland.', 'Ajustes de entrada no disponibles. Comprueba la sesión de Hyprland.'),
    'Shortcuts are unavailable. Check the Hyprland session.': ('Atalhos indisponíveis. Verifique a sessão do Hyprland.', 'Atajos no disponibles. Comprueba la sesión de Hyprland.'),
    'Window settings are unavailable. Check the Hyprland session.': ('Ajustes das janelas indisponíveis. Verifique a sessão do Hyprland.', 'Ajustes de ventanas no disponibles. Comprueba la sesión de Hyprland.'),
    'The Quickintosh session is unavailable.': ('A sessão do Quickintosh está indisponível.', 'La sesión de Quickintosh no está disponible.'),
    'Unable to load these settings. Check the service and try again.': ('Não foi possível carregar estes ajustes. Verifique o serviço e tente novamente.', 'No se pudieron cargar estos ajustes. Comprueba el servicio e inténtalo de nuevo.'),
    'Clear': ('Limpar', 'Borrar'),
    'style::Clear': ('Transparente', 'Transparente'),
    'No settings found': ('Nenhum ajuste encontrado', 'No se encontraron ajustes'),
}
for index, locale in enumerate(('pt_BR', 'es')):
    path = root / 'assets/i18n' / (locale + '.json')
    entries = json.loads(path.read_text())
    entries.update({key: pair[index] for key, pair in messages.items()})
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=1)+'\n')
