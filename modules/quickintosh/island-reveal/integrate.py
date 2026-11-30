"""Stage hidden automatic expansions without polling or duplicate surfaces."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'rosa/overlays/HiddenEventReveal.qml'
if p.is_symlink():p.unlink()
elif p.exists():p.chmod(p.stat().st_mode|0o200)
shutil.copyfile(here/'HiddenEventReveal.qml',p)
p=root/'rosa/overlays/qmldir';s=p.read_text()
if 'HiddenEventReveal HiddenEventReveal.qml' not in s:
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(s+'\nHiddenEventReveal HiddenEventReveal.qml\n')
p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text()
if 'id:hiddenEventReveal' not in s:
 s=s.replace('    property bool opened: false', '''    property bool opened: false
    HiddenEventReveal {
        id:hiddenEventReveal
        requested:win.wide
        hidden:idleVisibility.hideRequested || !win.visible
        visibilityProgress:Math.min(idleVisibility.progress,win.presentationProgress)
        collapseProgress:morph.value
        reducedMotion:NativeSettings.SettingsPreferences.accessibility.reduceMotion
        permitted:!IslandBus.locked && IslandConfig.s("enabled") && !win.blocked
        onFinished:restoreHidden=>{if(restoreHidden && idleVisibility.autoHide)idleVisibility.expired=true}
    }
    Connections{target:hiddenEventReveal;function onAllowExpansionChanged(){
        if(hiddenEventReveal.allowExpansion && win.wide){windupHold.stop();windup.target=0;win.opened=true}
    }}''',1)
 s=s.replace('idle:win.idleEligible && !IslandBus.locked','idle:win.idleEligible && !hiddenEventReveal.active && !IslandBus.locked',1)
 s=s.replace('if (win.wide) {\n                if (IslandConfig.s("anticipate")', 'if (win.wide) {\n                if(!hiddenEventReveal.allowExpansion){win.opened=false;return}\n                if (IslandConfig.s("anticipate")',1)
 # Order-independent guard: onWideChanged may run before requested propagates.
 s=s.replace('if(!hiddenEventReveal.allowExpansion){win.opened=false;return}', 'if(!hiddenEventReveal.allowExpansion || idleVisibility.progress<.985 || win.presentationProgress<.985){win.opened=false;return}')
 s=s.replace('win.opened = win.wide;', 'win.opened = win.wide && hiddenEventReveal.allowExpansion;')
 s=s.replace('visible: win.hub.kind!=="shot" && opacity', 'visible: !hiddenEventReveal.blank && win.hub.kind!=="shot" && opacity',1)
 s=s.replace('readonly property bool sideActivitiesVisible:win.mine', 'readonly property bool sideActivitiesVisible:!hiddenEventReveal.active && win.mine',1)
 s=s.replace('duration:NativeSettings.SettingsPreferences.accessibility.reduceMotion ? 0:560', 'duration:NativeSettings.SettingsPreferences.accessibility.reduceMotion ? 0:hiddenEventReveal.active ? 240:560',1)
 s=s.replace('response: win.hub.kind === "osd" ? 0.18 : win.bigMotion ? 0.32 : Motion.isleOpenResponse', 'response: hiddenEventReveal.active ? 0.28:win.hub.kind === "osd" ? 0.18 : win.bigMotion ? 0.32 : Motion.isleOpenResponse',1)
 s=s.replace('target: pill.newEvent || win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth', 'target: hiddenEventReveal.blank ? IslandConfig.s("pillMin"):pill.newEvent || win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth',1)
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(s)

# Fail the source integration if upstream changes invalidate a choreography hook.
for marker in [
 'id:hiddenEventReveal',
 'idle:win.idleEligible && !hiddenEventReveal.active',
 '!hiddenEventReveal.allowExpansion || idleVisibility.progress<.985',
 'visible: !hiddenEventReveal.blank',
 'sideActivitiesVisible:!hiddenEventReveal.active',
 'target: hiddenEventReveal.blank ? IslandConfig.s("pillMin")',
 'hiddenEventReveal.active ? 240:560',
 'response: hiddenEventReveal.active ? 0.28',
]:
 if marker not in s:
  raise RuntimeError('Hidden-event integration hook missing: '+marker)
