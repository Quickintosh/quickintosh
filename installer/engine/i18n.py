"""Installer text in Portuguese, English and Spanish. The window (wizard/Strings.js) is generated from this table."""
import json

STRINGS = {
    'cancel': ('Cancelar', 'Cancel', 'Cancelar'),
    'back': ('Voltar', 'Back', 'Atrás'),
    'continue': ('Continuar', 'Continue', 'Continuar'),
    'install': ('Instalar', 'Install', 'Instalar'),
    'language': ('Idioma', 'Language', 'Idioma'),
    'system': ('Sistema', 'System', 'Sistema'),
    'graphics': ('Placa de vídeo', 'Graphics', 'Gráficos'),
    'free_space': ('Espaço livre', 'Free space', 'Espacio libre'),
    'low_space': ('Pouco espaço: o Quickintosh precisa de uns 20 GB livres.', 'Low on space: Quickintosh needs about 20 GB free.',
                  'Poco espacio: Quickintosh necesita unos 20 GB libres.'),
    'welcome_text': ('Este assistente mostra o que vai mudar antes de qualquer mudança. Nada é instalado até você clicar em Instalar, '
                     'e tudo pode ser desfeito depois.',
                     'This assistant shows everything that will change before anything does. Nothing is installed until you '
                     'click Install, and all of it can be undone later.',
                     'Este asistente muestra todo lo que cambiará antes de cambiar nada. No se instala nada hasta que pulses '
                     'Instalar, y todo se puede deshacer después.'),
    'login_text': ('Entrar automaticamente pula a senha ao ligar o computador. O bloqueio de tela continua pedindo a senha.',
                   'Automatic login skips the password when the computer starts. The lock screen still asks for it.',
                   'El inicio automático omite la contraseña al encender. La pantalla de bloqueo la sigue pidiendo.'),
    'step_welcome': ('Bem-vindo', 'Welcome', 'Bienvenida'),
    'step_system': ('Sistema', 'System', 'Sistema'),
    'step_desktop': ('Ambiente', 'Desktop', 'Escritorio'),
    'step_login': ('Login', 'Login', 'Inicio de sesión'),
    'step_apps': ('Apps', 'Apps', 'Apps'),
    'step_summary': ('Resumo', 'Summary', 'Resumen'),
    'title_welcome': ('Instalar o Quickintosh', 'Install Quickintosh', 'Instalar Quickintosh'),
    'title_system': ('Seu computador', 'Your computer', 'Tu ordenador'),
    'title_desktop': ('Ambiente de trabalho', 'Desktop', 'Escritorio'),
    'title_login': ('Login', 'Login', 'Inicio de sesión'),
    'title_apps': ('Apps', 'Apps', 'Apps'),
    'title_summary': ('O que vai acontecer', 'What will happen', 'Qué va a pasar'),
    'recommended': ('recomendado', 'recommended', 'recomendado'),
    'yes': ('Sim', 'Yes', 'Sí'),
    'no': ('Não', 'No', 'No'),
    'none': ('nenhum', 'none', 'ninguno'),
    'found': ('Ambientes encontrados', 'Desktops found', 'Escritorios encontrados'),
    'login_screen': ('Tela de login', 'Login screen', 'Pantalla de inicio de sesión'),
    'no_login_screen': ('nenhuma (login em texto)', 'none (text login)', 'ninguna (inicio en texto)'),
    'q_desktop': ('Como o Quickintosh deve entrar no sistema?', 'How should Quickintosh fit in?', '¿Cómo debe integrarse Quickintosh?'),
    'mode_default': ('Tornar o Quickintosh o ambiente principal', 'Make Quickintosh the main desktop', 'Hacer de Quickintosh el escritorio principal'),
    'mode_default_detail': ('Ele abre ao entrar. Os outros ambientes continuam disponíveis no login.',
                            'It opens when you log in. Your other desktops stay available at login.',
                            'Se abre al iniciar sesión. Los demás escritorios siguen disponibles.'),
    'mode_add': ('Só adicionar, sem mudar o ambiente atual', 'Only add it, keep my current desktop', 'Solo añadirlo, sin cambiar el escritorio actual'),
    'mode_add_detail': ('Escolha Quickintosh na tela de login quando quiser.', 'Pick Quickintosh at the login screen when you want it.',
                        'Elige Quickintosh en la pantalla de inicio cuando quieras.'),
    'mode_replace': ('Substituir: remover os outros ambientes', 'Replace: remove the other desktops', 'Reemplazar: quitar los otros escritorios'),
    'mode_replace_detail': ('Remove os pacotes e as configurações deles. Dá para desfazer desinstalando o Quickintosh.',
                            'Removes their packages and settings. Uninstalling Quickintosh brings them back.',
                            'Quita sus paquetes y ajustes. Desinstalar Quickintosh los recupera.'),
    'q_remove': ('Remover {}?', 'Remove {}?', '¿Quitar {}?'),
    'not_removable': ('{} continua instalado: ele é removido separadamente.', '{} stays installed: it is removed separately.',
                      '{} sigue instalado: se quita por separado.'),
    'omarchy_stays': ('O Omarchy é o sistema operacional aqui: ele continua instalado e o Quickintosh passa a abrir no lugar dele.',
                      'Omarchy is the operating system here: it stays installed, and Quickintosh starts in its place.',
                      'Omarchy es el sistema operativo aquí: sigue instalado y Quickintosh se abre en su lugar.'),
    'q_autologin': ('Entrar automaticamente, sem senha no login?', 'Log in automatically, without a password at login?',
                    '¿Iniciar sesión automáticamente, sin contraseña?'),
    'q_ardia': ('Instalar o Ardia Browser (navegador com botões do macOS)?', 'Install Ardia Browser (macOS-style window buttons)?',
                '¿Instalar Ardia Browser (botones al estilo macOS)?'),
    'q_spotify': ('Instalar o Spotify integrado à ilha?', 'Install Spotify, integrated with the island?', '¿Instalar Spotify integrado con la isla?'),
    'q_discord': ('Instalar o Discord, se ainda não tiver?', 'Install Discord if it is missing?', '¿Instalar Discord si no está?'),
    'q_kdeconnect': ('Instalar o KDE Connect para o celular?', 'Install KDE Connect for your phone?', '¿Instalar KDE Connect para el móvil?'),
    'q_bluetooth': ('Ativar o Bluetooth?', 'Turn on Bluetooth support?', '¿Activar Bluetooth?'),
    'q_install': ('Instalar agora?', 'Install now?', '¿Instalar ahora?'),
    's_title': ('O que vai acontecer', 'What will happen', 'Qué va a pasar'),
    's_packages': ('Instalar os componentes do sistema pelo gerenciador de pacotes do {}',
                   'Install system components with the {} package manager',
                   'Instalar componentes del sistema con el gestor de paquetes de {}'),
    's_switch': ('Trocar a tela de login {0} pela {1} e abrir o Quickintosh nela',
                 'Replace the {0} login screen with {1} and open Quickintosh there',
                 'Cambiar la pantalla de inicio {0} por {1} y abrir Quickintosh en ella'),
    's_add': ('Adicionar Quickintosh à tela de login', 'Add Quickintosh to the login screen', 'Añadir Quickintosh a la pantalla de inicio'),
    's_default': ('Tornar Quickintosh o padrão em: {}', 'Make Quickintosh the default in: {}', 'Hacer de Quickintosh el predeterminado en: {}'),
    's_default_tty': ('Abrir o Quickintosh ao entrar na tela de texto', 'Open Quickintosh when you log in on the text screen',
                      'Abrir Quickintosh al iniciar sesión en la pantalla de texto'),
    's_autologin': ('Entrar automaticamente no Quickintosh', 'Log in to Quickintosh automatically', 'Iniciar sesión en Quickintosh automáticamente'),
    's_remove': ('Remover {} e as configurações dele', 'Remove {} and its settings', 'Quitar {} y sus ajustes'),
    's_apparmor': ('Permitir sandboxes dos apps do Quickintosh (regra do AppArmor)', 'Allow sandboxes for Quickintosh apps (AppArmor rule)',
                   'Permitir sandboxes de las apps de Quickintosh (regla de AppArmor)'),
    's_apps': ('Apps: {}', 'Apps: {}', 'Apps: {}'),
    's_undo': ('Tudo fica registrado. Para desfazer: curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall',
               'Everything is recorded. To undo: curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall',
               'Todo queda registrado. Para deshacer: curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall'),
}
LANGS = ('pt', 'en', 'es')
DESKTOPS = {'gnome': 'GNOME', 'kde': 'KDE Plasma', 'cinnamon': 'Cinnamon', 'xfce': 'Xfce', 'mate': 'MATE', 'budgie': 'Budgie',
            'lxqt': 'LXQt', 'cosmic': 'COSMIC', 'sway': 'Sway', 'hyprland': 'Hyprland', 'niri': 'niri', 'omarchy': 'Omarchy'}
MANAGERS = {'gdm': 'GDM', 'gdm3': 'GDM', 'sddm': 'SDDM', 'plasmalogin': 'Plasma Login', 'lightdm': 'LightDM', 'greetd': 'greetd',
            'ly': 'ly', 'lxdm': 'LXDM', 'cosmic-greeter': 'COSMIC'}
# Login managers that belong to a desktop: removing the desktop replaces them with REPLACEMENT_MANAGER (desktops.py).
# Fedora: LightDM gives a Wayland session the terminal /dev/tty/N, which pam_selinux refuses (the login fails).
REPLACEMENT_MANAGER = {'arch': 'lightdm', 'debian': 'lightdm', 'fedora': 'sddm'}
OWNED_MANAGER = {'gnome': ['gdm', 'gdm3'], 'kde': ['sddm', 'plasmalogin'], 'cosmic': ['cosmic-greeter']}
APPS = {'ardia': 'Ardia Browser', 'spotify': 'Spotify', 'discord': 'Discord', 'kdeconnect': 'KDE Connect', 'bluetooth': 'Bluetooth'}


class text:
    def __init__(self, lang):
        self.lang = lang if lang in LANGS else 'en'
        self.index = LANGS.index(self.lang)

    def __call__(self, key):
        return STRINGS[key][self.index]


def desktop_name(name):
    return DESKTOPS.get(name, name)


def manager_name(name, t):
    return t('no_login_screen') if name == 'none' else MANAGERS.get(name, name)


def replacement_name(family):
    return MANAGERS[REPLACEMENT_MANAGER.get(family, 'lightdm')]


def switches_manager(plan):
    """True when a desktop being removed owns the login manager."""
    manager = plan['host']['display_manager']
    return plan.get('desktop') == 'replace' and any(manager in OWNED_MANAGER.get(d, []) for d in plan.get('remove', []))


def lang_from_env(value):
    value = (value or '').lower()
    return 'pt' if value.startswith('pt') else 'es' if value.startswith('es') else 'en'


def javascript():
    """Strings.js for the QML window, so both front ends always say the same thing."""
    table = {key: dict(zip(LANGS, values)) for key, values in STRINGS.items()}
    return ('.pragma library\n// Generated from installer/engine/i18n.py. Do not edit.\n'
            f'var strings = {json.dumps(table, ensure_ascii=False, indent=1)};\n'
            f'var owned = {json.dumps(OWNED_MANAGER)};\nvar replacement = {json.dumps(REPLACEMENT_MANAGER)};\n'
            f'var desktops = {json.dumps(DESKTOPS)};\nvar managers = {json.dumps(MANAGERS)};\nvar apps = {json.dumps(APPS)};\n'
            'function tr(lang, key) { var s = strings[key]; return s ? (s[lang] || s.en) : key; }\n')


if __name__ == '__main__':
    print(javascript(), end='')
