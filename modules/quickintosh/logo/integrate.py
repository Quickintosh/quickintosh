"""Selectable logo for the menu bar and the startup screen, chosen in Appearance."""
from pathlib import Path
import re
import shutil
import json
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent

# A small folder of its own: the startup screen imports only this one.
target = root / "components/logo"
target.mkdir()
for name in ("LogoCatalog.js", "LogoMark.qml", "StartupLogo.qml"):
    shutil.copyfile(here / name, target / name)
(target / "qmldir").write_text("LogoMark LogoMark.qml\nStartupLogo StartupLogo.qml\n")
for name in ("text-t.png", "linux-preview.png"):
    shutil.copyfile(here / "artwork" / name, target / name)
path = root / "assets/i18n/fr.json"
if path.exists():
    table = json.loads(path.read_text())
    table["Text"] = "Texte"
    path.write_text(json.dumps(table, ensure_ascii=False, indent=1) + '\n')

pages = root / "ui/settings/pages"
shutil.copyfile(here / "LogoSettings.qml", pages / "LogoSettings.qml")
with (pages / "qmldir").open("a") as file:
    file.write("\nLogoSettings LogoSettings.qml\n")


def edit(name, old, new):
    path = pages / name
    text = path.read_text()
    assert text.count(old) == 1, (name, old, text.count(old))
    path.write_text(text.replace(old, new))


card = " SettingsCard{title:I18n.tr('Finder & GTK')"
edit("AppearanceControls.qml", card, " LogoSettings{}\n" + card)

# The menu bar page keeps what only concerns the bar. Its free image path would
# skip the size check, so choosing the logo itself happens in one place.
page = pages / "TopBarPage.qml"
text = page.read_text()
first = '        SettingsRow{label:I18n.tr("Logo");'
start = text.index(first)
end = text.index("        ConfigSlider{", start)
removed = text[start:end]
assert "logoSource" in removed and "logoColorMode" in removed and "logoVisible" not in removed
text = (text[:start] + "        SettingsRow{label:I18n.tr('Logo');kind:'button';buttonText:'Change…';"
        "onActivated:root.navigate('appearance')}\n" + text[end:])
text, count = re.subn(r"^(ContentPage \{\n    id: root\n)", r"\1    signal navigate(string page)\n", text, flags=re.M)
assert count == 1
page.write_text(text)
