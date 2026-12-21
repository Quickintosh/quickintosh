"""Selectable logo for the menu bar and the startup screen, chosen in Desktop & Dock."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
python, rsvg = sys.argv[2:4]
here = Path(__file__).parent

# A small folder of its own: the startup screen imports only this one.
target = root / "components/logo"
target.mkdir()
for name in ("LogoCatalog.js", "LogoMark.qml", "StartupLogo.qml"):
    shutil.copyfile(here / name, target / name)
(target / "qmldir").write_text("LogoMark LogoMark.qml\nStartupLogo StartupLogo.qml\n")
shutil.copyfile(here / "artwork/quickintosh.png", target / "quickintosh.png")
shutil.copyfile(here / "artwork/mac.png", target / "mac.png")
for image in (here / "artwork").glob("linux-*.png"):
    shutil.copyfile(image, target / image.name)

tool = (here / "logo_import.py").read_text()
assert tool.count('RSVG = "rsvg-convert"') == 1
(root / "tools/logo-import.py").write_text(tool.replace('RSVG = "rsvg-convert"', f'RSVG = "{rsvg}"'))

pages = root / "ui/settings/pages"
(pages / "LogoSettings.qml").write_text((here / "LogoSettings.qml").read_text().replace("@PYTHON@", python))
(pages / "AppIconSettings.qml").write_text((here / "AppIconSettings.qml").read_text().replace("@PYTHON@", python))
with (pages / "qmldir").open("a") as file:
    file.write("\nLogoSettings LogoSettings.qml\nAppIconSettings AppIconSettings.qml\n")


def edit(name, old, new):
    path = pages / name
    text = path.read_text()
    assert text.count(old) == 1, (name, old, text.count(old))
    path.write_text(text.replace(old, new))


# Keep the logo beside desktop controls, before the widgets section.
card = '    SettingsCard{title:I18n.tr("Widgets")'
edit("DockPage.qml", card, "    LogoSettings{}\n" + card)

# The menu bar page keeps what only concerns the bar. Its free image path would
# skip the size check, so choosing the logo itself happens in one place.
page = pages / "TopBarPage.qml"
text = page.read_text()
first = '        SettingsRow{label:I18n.tr("Logo");'
start = text.index(first)
end = text.index("\n", text.index("        ConfigSlider{", start)) + 1
removed = text[start:end]
assert "logoSize" in removed and "logoSource" in removed and "logoColorMode" in removed and "logoVisible" not in removed
text = (text[:start] + "        SettingsRow{label:I18n.tr('Logo');kind:'button';buttonText:'Change…';"
        "onActivated:root.navigate('desktop')}\n" + text[end:])
text, count = re.subn(r"^(ContentPage \{\n    id: root\n)", r"\1    signal navigate(string page)\n", text, flags=re.M)
assert count == 1
page.write_text(text)
