"""Verify the assembled shell keeps the gaming registrations and translations."""
from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1])
modules = Path(__file__).resolve().parents[1]/"modules/quickintosh"
expected = {
    'qmldir': ['GamingWindow GamingWindow.qml', 'Gaming Gaming.qml', 'Calibration Calibration.qml'],
    'services/SettingsPreferences.qml': ['controllerNavigation:false','gamingMonitor:""','gamingGuide:true',
                                        'gamingCaptureAudio:false', 'gamingOnline:false', 'gamingSafePercent:100',
                                        'gamingClock12:false', 'gamingKeyLayout:"QWERTY"', 'gamingAutoShift:false'],
    'ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml': ['function navigatePad('],
    'ui/topbar/statusarea/spotlight/SpotlightWindow.qml': ['grid.navigatePad(button)'],
    'ui/topbar/statusarea/spotlight/SpotlightQuery.js': ['ApplicationSearch.isQuickGaming'],
    'ui/topbar/statusarea/spotlight/SpotlightResults.qml': ['Controllers.openQuickGaming()'],
    'services/ResourcesState.qml': ['function watchPanel(', 'root.desktopSampling || root.panelSampling',
                                    'if (!root.desktopSampling) return'],
    'services/PrivacyPresentation.qml': ['!GameMode.quickGaming', 'running:root.observing'],
    'services/ShelfState.qml': ['!Native.GameMode.quickGaming && !IslandBus.locked', 'root.desktopTasks'],
    'services/BrightnessController.qml': ['running:root.viewed && !GameMode.quickGaming'],
    'services/qmldir': ['singleton Controllers Controllers.qml'],
    'services/ControlCatalog.qml': ['id: "controllersWidget"', 'id: "gameModeWidget"'],
    'services/WidgetRegistry.qml': ['file: "ControllerBatteries"'],
    'ui/topbar/statusarea/controlcenter/ControlCenter.qml': [
        'id: controllersWidget', 'id: gameModeWidget', 'PadUI.ControllerQuickPanel', 'root.controllerExpanded=true'],
    'shell.qml': ['function gaming(): void','function gamingOverlay(): void',
                  'function controllers(): void','function gameMode(): void',
                  'Controllers.openQuickGaming()', 'appRoot.interfaceShown && !quickGaming.immersive'],
    'settingsapp/SettingsContent.qml': ["nav('controllers')", "'gaming'"],
    'settings.qml': ['source:SettingsCatalog.source(window.route)', 'openControllerTarget()'],
    'settingsapp/catalog.json': ['"page": "ControllerSettings.qml"'],
    'ControllerDesktop.qml': ['onControllerSettingsRequested(destination)', 'SettingsLauncher.open(destination)'],
    'rosa/overlays/IslandSources.qml': ['PadUI.ControllerEvents'],
    'rosa/overlays/IslandBody.qml': ['PadUI.ControllerActivity'],
    'island-shelf/ActivityData.qml': ['context.controller'],
    'ControllerEvents.qml': ['function onAccessory('],
    'tools/display-manager.py': ['def mode_preview(', "'preview-mode'", 'def watchdog('],
    'tahoedock/game_network.py': ['def join(', '"CheckpointCreate"', '"CheckpointRollback"'],
    'GameSettings.qml': ['GameConnections {', 'GameDisplay {'],
    'GameOpening.qml': ['GameImages.opening(', 'onActivated:scene.navigate(1)'],
}
for filename, fragments in expected.items():
    text = (root/filename).read_text()
    for fragment in fragments:
        assert fragment in text, (filename, fragment)
# Verify every shipped component, including ones only loaded on a rare route.
# A developer may have added a file without listing it in shell/gaming.txt.
unresolved = re.compile(r"@(manager|photos|total|titles|python|gio|toxcore)@")
services = {"GameMode", "ControllerPower", "Controllers", "ControllerPhotos", "ControllerTimer"}
direct = {"ControllerBatteries", "ControllerSettings"}  # Loaded by file name.
labels = set()
gaming = [root/("services" if source.stem in services else ".")/source.name for source in (modules/"gaming").glob("*.qml")]
shared = ("Controller*.qml", "services/Controller*.qml", "ui/widgets/types/Controller*.qml", "Pad*.qml", "*Calibration.qml",
          "AccessoryRing.qml", "GameKeys.qml", "SpatialFocus.qml")
controllers = [target for pattern in shared for target in root.glob(pattern)]
assert len(controllers) >= 36, controllers
for target in {*gaming, *controllers}:
    text = target.read_text()
    assert not unresolved.search(text), target
    if target.stem not in direct:
        module = (target.parent/"qmldir").read_text().splitlines()
        prefix = "singleton " if "pragma Singleton" in text else ""
        assert module.count(f"{prefix}{target.stem} {target.name}") == 1, target
    labels.update(re.findall(r'I18n\.tr\(\s*"([^"\n]+)"\s*[,)]', text))

for source in (modules/"gaming/library").glob("*.py"):
    target = root/"tahoedock"/source.name
    text = target.read_text()
    assert not unresolved.search(text), target
    compile(text, str(target), "exec")

# The performance switch in Control Center is independent of the console.
for file in ("ControllerQuickPanel.qml", "ui/topbar/statusarea/controlcenter/ControlCenter.qml"):
    text = (root/file).read_text()
    assert "openQuickGaming(" not in text and 'Controllers.open("library")' not in text, file

terms = [line.split("|") for line in (modules/"gaming/translations.txt").read_text().splitlines()]
assert len(terms) == len(set(row[0] for row in terms)), "Duplicate translation"
for index, name in enumerate(("en","pt_BR","es")):
    catalog = json.loads((root/f'assets/i18n/{name}.json').read_text())
    for row in terms:
        assert len(row) == 3 and row[index].strip() and catalog.get(row[0]) == row[index], (name,row)
        assert sorted(re.findall(r"%\d+",row[0])) == sorted(re.findall(r"%\d+",row[index])), (name,row)
    assert not (missing := sorted(key for key in labels if not catalog.get(key))), (name,missing)
manager = re.search(r'command: \["([^"]+)"\]',(root/'services/Controllers.qml').read_text()).group(1)
assert Path(manager).is_file()
assert '@python@' not in (root/'Gaming.qml').read_text()
assert '@gio@' not in (root/'tahoedock/games.py').read_text()
print(manager)
