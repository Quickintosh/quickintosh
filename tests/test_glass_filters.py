"""Check the packaged appearance filters with real Qt text metrics and mouse input."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

SOURCE = os.getenv('QUICKINTOSH_TEST_SOURCE')
RUNNER = shutil.which('qmltestrunner') or '/usr/lib/qt6/bin/qmltestrunner'


@unittest.skipUnless(SOURCE and Path(RUNNER).is_file(), 'requires built shell and Qt Quick Test')
class GlassFilters(unittest.TestCase):
    def test_locales_and_wrapping(self):
        source = Path(SOURCE)
        pages = source/'ui/settings/pages'
        self.assertIn('GlassFilters GlassFilters.qml', (pages/'qmldir').read_text().splitlines())
        for page in ['AppearancePage.qml', 'LegacyAppearancePage.qml']:
            self.assertIn('onPicked: target => root.glassTarget = target', (pages/page).read_text())
        catalogs = {}
        for lang, hide in [('pt_BR','Ocultar configurações avançadas'), ('en','Hide advanced settings'),
                           ('es','Ocultar configuración avanzada')]:
            table = json.loads((source/'assets/i18n'/f'{lang}.json').read_text())
            self.assertEqual(table['Hide advanced settings'], hide)
            self.assertIn(table['Finder'], ('Filer', 'Finder'))
            self.assertIn(table['Finder'], table['Finder & GTK'])
            catalogs[lang] = table
        self.assertEqual(catalogs['pt_BR']['Notification banners'], 'Faixas de notificação')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            services = root/'qs/services'
            services.mkdir(parents=True)
            (services/'qmldir').write_text('module qs.services\nsingleton Theme Theme.qml\nsingleton I18n I18n.qml\n')
            theme = (source/'services/Theme.qml').read_text()
            model = re.search(r'readonly property var glassElements: \[.*?\n    \]', theme, re.S)[0]
            (services/'Theme.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
 property color accent:"#bdc5ff"
 property color fillControl:"#424242"
 property color textPrimary:"white"
 readonly property color onAccent: Qt.rgba(0,0,0,1)
 ''' + model + '\n}')
            i18n = (source/'services/I18n.qml').read_text()
            (services/'I18n.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
 property string lang:"pt_BR"
 property var tables: (''' + json.dumps(catalogs) + ''')
 property var catalog:tables[lang]
 ''' + i18n[i18n.index(' function tr('):i18n.index(' function date(')] + '}')
            # CFText is a native-rendered Text with shell-specific color animation.
            components = root/'qs/components'
            components.mkdir()
            (components/'qmldir').write_text('module qs.components\nCFText CFText.qml\n')
            (components/'CFText.qml').write_text('import QtQuick\nText {renderType:Text.NativeRendering}')
            shutil.copy(pages/'GlassFilters.qml',root)
            controls = (pages/'AppearanceControls.qml').read_text()
            button = next(line for line in controls.splitlines() if 'Hide advanced settings' in line)
            # Exercise the exact page binding with the standard Qt button in isolation.
            button = re.sub(r'TahoeButton\s*\{\s*(?:settingsAction:true;)?', 'Button{id:advancedButton;', button)
            program = QML.replace('/* advanced */', button)
            (root/'tst_filters.qml').write_text(program)
            env = dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp, QT_QPA_PLATFORM='offscreen',
                       QT_QUICK_BACKEND='software', QML_IMPORT_PATH=tmp)
            for key in ['DISPLAY','WAYLAND_DISPLAY','DBUS_SESSION_BUS_ADDRESS']:
                env.pop(key,None)
            result = subprocess.run(['dbus-run-session','--',RUNNER,'-input',tmp,'-import',tmp],
                                    env=env, text=True, capture_output=True, timeout=25)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertNotIn('Binding loop',result.stderr)


QML = '''import QtQuick
import QtTest
import QtQuick.Controls.Basic
import qs.services
Rectangle {
    id: root
    property bool advanced:false
    width: 510; height: 210; color:"#29292b"
    /* advanced */
    GlassFilters {
        id: filters
        x: 16; y: 54; width:454
        selected: "*"
        onPicked: target => selected = target
    }
    TestCase {
        name: "GlassFilters"
        when: windowShown
        function test_filters() {
            const names = {
                pt_BR: "Todos|Dock|Spotlight|Central de Controle|Notificações|Faixas|OSD e alertas|Assistente de IA|Menus|Energia",
                en: "All|Dock|Spotlight|Control Center|Notifications|Banners|OSD and alerts|AI Assistant|Menus|Power",
                es: "Todo|Dock|Spotlight|Centro de control|Notificaciones|Avisos|OSD y alertas|Asistente de IA|Menús|Energía"
            }
            for (const lang of Object.keys(names)) {
                I18n.lang = lang
                compare(advancedButton.text, I18n.tr("Rendering and widgets"))
                mouseClick(advancedButton)
                compare(advancedButton.text, I18n.tr("Hide advanced settings"))
                verify(root.advanced)
                mouseClick(advancedButton)
                verify(!root.advanced)
                for (const w of [454, 520, 340, 454]) {
                    filters.width = w
                    wait(40)
                    const labels = names[lang].split("|")
                    let last = 0
                    for (let i=0;i<10;i++) {
                        const id = Theme.glassElements[i].id
                        compare(id,["*","dock","spotlight","cc","notifcenter","notifpopup","osd","ai","menus","power"][i])
                        const chip = findChild(filters,"glass-filter-"+id)
                        verify(chip !== null)
                        const label = chip.children[0]
                        compare(label.text, labels[i])
                        compare(chip.width, label.implicitWidth+20)
                        verify(!label.truncated && chip.x+chip.width<=w && chip.y+28<=filters.height)
                        if (w>=454) compare(chip.y,i<5 ? 0 : 36,lang+" "+label.text+" "+w)
                        last=chip.y
                        mouseClick(chip)
                        compare(filters.selected,id)
                        verify(chip.chosen)
                    }
                    compare(last,w===340 ? 72 : 36)
                }
            }
        }
    }
}
'''

if __name__ == '__main__':
    unittest.main()
