"""Add Ardia's command-backed menus to Quickintosh without modifying Ardia."""
from pathlib import Path
import shutil
import sys


def integrate(root):
    base = Path(root) / 'ui/topbar/menubar/globalmenu'
    shutil.copyfile(Path(__file__).with_name('ArdiaMenus.qml'), base / 'data/ArdiaMenus.qml')
    directory = base / 'data/qmldir'
    text = directory.read_text()
    if 'singleton ArdiaMenus ArdiaMenus.qml' not in text:
        directory.write_text(text + '\nsingleton ArdiaMenus ArdiaMenus.qml\n')
    service = base / 'GlobalMenuService.qml'
    text = service.read_text()
    if 'case "ardia": return ArdiaMenus.menus' not in text:
        assert 'if (!id) return "fallback"' in text
        assert 'case "browser": return Browser.menus' in text
        text = text.replace('if (!id) return "fallback"', 'if (!id) return "fallback"\n        if (/^(ardia|dev\\.ardia\\.Ardia)$/i.test(id)) return "ardia"', 1)
        text = text.replace('case "browser": return Browser.menus', 'case "ardia": return ArdiaMenus.menus\n        case "browser": return Browser.menus', 1)
        service.write_text(text)


if __name__ == '__main__':
    integrate(sys.argv[1])
