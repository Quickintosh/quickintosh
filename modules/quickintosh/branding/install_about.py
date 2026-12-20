"""Install the real About toplevel and its menu icon without rebranding other files."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
assets=root/'assets/branding';assets.mkdir(parents=True,exist_ok=True)
shutil.copyfile(here/'assets/quickintosh.png',assets/'quickintosh.png')
shutil.copyfile(here/'assets/computer.png',assets/'computer.png')
p=root/'components/AboutCard.qml'
if p.is_symlink():p.unlink()
elif p.exists():p.chmod(p.stat().st_mode|0o200)
shutil.copyfile(here/'AboutCard.qml',p)
p=root/'components/qmldir';text=p.read_text();p.chmod(p.stat().st_mode|0o200);p.write_text(text+'\nAboutCard AboutCard.qml\n' if 'AboutCard AboutCard.qml' not in text else text)
p=root/'ui/topbar/menubar/applemenu/AboutWindow.qml'
if p.is_symlink():p.unlink()
else:p.chmod(p.stat().st_mode|0o200)
shutil.copyfile(here/'AboutWindow.qml',p)
p=root/'ui/topbar/menubar/applemenu/AppleMenu.qml';s=p.read_text()
s=s.replace('icon: "dropdown/mac.svg"','icon: "branding/about-laptop.png"')
s=s.replace('I18n.tr("About this PC")',"qsTr('About Quickintosh')")
s=s.replace('colorizationColor: _mr._hovered ? "#000000" : "#FFFFFF"','colorizationColor: _mr._hovered ? root.hoverTextColor : root.textColor')
s=s.replace('VectorImage {\n            id: _icon','Image {\n            id: _icon').replace('            preferredRendererType: VectorImage.CurveRenderer\n            layer.enabled: true','            fillMode:Image.PreserveAspectFit\n            sourceSize:Qt.size(32,32)\n            layer.enabled: true',1)
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
iconDir=root/'assets/icons/branding';iconDir.mkdir(parents=True,exist_ok=True)
shutil.copyfile(here/'assets/about-laptop.png',iconDir/'about-laptop.png')
