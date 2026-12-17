from pathlib import Path
import shutil,sys
r=Path(sys.argv[1]);h=Path(__file__).parent
out=r/'layered-icons';out.mkdir(exist_ok=True)
for n in ['artwork.py','fast-renderer.py','app_tile.py','IconAliases.js']:shutil.copyfile(h/n,out/n)
s=(h/'LayeredIcons.qml').read_text()
for a,b in zip(['@PYTHON@','@RSVG@'],sys.argv[2:4]):s=s.replace(a,b)
(r/'services/LayeredIcons.qml').write_text(s)
def save(n,s):
 p=r/n;p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=r/'services/qmldir';save('services/qmldir',p.read_text()+'\nsingleton LayeredIcons LayeredIcons.qml\n')
# The previous full-image treatment is removed, never stacked with materials.
for name in ['tahoedock/DockTile.qml','ui/desktop/DesktopIcon.qml','ui/dock/Dock.qml','ui/topbar/statusarea/spotlight/SpotlightResults.qml']:
 p=r/name;s=p.read_text();import re
 s=re.sub(r'layer.enabled:AppearanceState.treatment>0[^\n]*','layer.enabled:false',s)
 if name=='tahoedock/DockTile.qml':
  anchor="readonly property string candidate:root.entry.icon || ''"
  assert s.count(anchor)==1
  s=s.replace(anchor,"readonly property string candidate:root.entry.kind==='app' ? DockIcons.overrideFor(root.entry.key) || (LayeredIcons.appearance==='tinted' ? LayeredIcons.resolve(root.entry.icon || '',root.entry.key || root.entry.name,true) : root.entry.icon || '') : root.entry.icon || ''",1)
 if name=='ui/dock/Dock.qml':s=s.replace('source:          iconItem.appIconPath','source:          LayeredIcons.resolve(iconItem.appIconPath,iconItem.groupKey || iconItem.appName,true)')
 save(name,s)
p=r/'services/IconResolver.qml';s=p.read_text().replace('var value = root.retheme(Quickshell.iconPath(name, true))','var value = root.retheme(Quickshell.iconPath(name, true))');s=s.replace('return root.iconCache[key]','return LayeredIcons.resolve(root.iconCache[key],name)').replace('        return value\n','        return LayeredIcons.resolve(value,name)\n');save('services/IconResolver.qml',s)
p=r/'ui/settings/pages/AppearanceControls.qml';s=p.read_text();s=s.replace("label:'Style intensity'","label:'Layer material intensity'");save('ui/settings/pages/AppearanceControls.qml',s)

# Every surface resolves through the same reactive service, including the
# previously hardcoded Launchpad tile and app grid.
p=r/'tahoedock/DockIcons.qml';s=p.read_text();s=s.replace("return path ? 'file://'+Quickshell.shellDir+'/'+path : IconResolver.byName(name)","return LayeredIcons.resolve(path ? 'file://'+Quickshell.shellDir+'/'+path : IconResolver.byName(name),name)");save('tahoedock/DockIcons.qml',s)
p=r/'ui/dock/Dock.qml';s=p.read_text().replace('return Qt.resolvedUrl("file://" + Quickshell.shellDir + "/assets/pngs/launchpad.png")','return LayeredIcons.resolve("file://" + Quickshell.shellDir + "/assets/pngs/launchpad.png","launchpad")')
# Pinned Settings uses the same reactive PNG bank as running application tiles.
settings_icon='return Qt.resolvedUrl("file://" + Quickshell.shellDir + "/assets/icons_desktop/" + Theme.iconTheme + "/apps/scalable/preferences-system.svg")'
assert s.count(settings_icon)==1
s=s.replace(settings_icon,'return LayeredIcons.resolve("", "preferences-system", true)',1)
save('ui/dock/Dock.qml',s)
# IconResolver's absolute-path branch must be reactive too.
p=r/'services/IconResolver.qml';s=p.read_text().replace('return root.retheme(source)','return LayeredIcons.resolve(root.retheme(source),source)').replace('return root.retheme("file://" + source)','return LayeredIcons.resolve(root.retheme("file://" + source),source)');save('services/IconResolver.qml',s)

p=r/'ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml';s=p.read_text();s=re.sub(r'layer.enabled:AppearanceState.tinted[^\n]*','layer.enabled:false',s);save('ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml',s)

# Desktop files may provide absolute icon paths (including Flatpak overrides).
# iconPath() resolves theme names; file paths must go through resolve().
p=r/'services/IconResolver.qml';s=p.read_text();anchor='        if (!name) return ""'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n        if (name.charAt(0) === "/" || name.indexOf("file://") === 0 || name.indexOf("image://") === 0) return root.resolve(name)',1)
save('services/IconResolver.qml',s)

# Application-only fallback: file previews, folders and toolbar symbols retain
# their own geometry. Every app surface uses this shared resolution path.
p=r/'services/IconResolver.qml';s=p.read_text()
s=s.replace('return entry && entry.icon ? root.byName(entry.icon) : ""',
            'return entry ? LayeredIcons.resolve(entry.icon ? root.byName(entry.icon) : "", entry.desktopId || entry.id || entry.name, true) : ""')
save('services/IconResolver.qml',s)
p=r/'ui/topbar/statusarea/spotlight/SpotlightResults.qml';s=p.read_text()
s=s.replace('if (row.isApp) return IconResolver.byName(row.modelData.icon)',
            'if (row.isApp) return IconResolver.forApp(row.modelData)')
# App artwork, including replacements for SVGs, always comes from IconResolver.
for old,new in [
 ('visible:  !row.modelData.icon ||', 'visible:  row.isApp || !row.modelData.icon ||'),
 ('visible: !!(row.modelData.icon &&', 'visible: !row.isApp && !!(row.modelData.icon &&')]:
 assert s.count(old)==1,old
 s=s.replace(old,new,1)
save('ui/topbar/statusarea/spotlight/SpotlightResults.qml',s)
p=r/'ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml';s=p.read_text()
s=s.replace('return IconResolver.byName(tile.modelData.icon || "image-x-generic")',
            'return root.mode === "apps" ? IconResolver.forApp(tile.modelData) : IconResolver.byName(tile.modelData.icon || "image-x-generic")')
save('ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml',s)

# Preserve desktop identity when Launchpad groups applications by category.
spotlight='ui/topbar/statusarea/spotlight/SpotlightWindow.qml'
s=(r/spotlight).read_text()
anchor='return { name: entry.name, icon: entry.icon, _category: cat'
assert s.count(anchor)==1
save(spotlight,s.replace(anchor,'return { id: entry.id, name: entry.name, icon: entry.icon, _category: cat'))
