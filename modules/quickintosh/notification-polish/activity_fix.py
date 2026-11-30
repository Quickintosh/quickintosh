"""Keep rich activity notifications inside rounded rectangular host geometry."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent.parent/"island-shelf"
for name in ['ActivitySurface.qml','ActivityData.qml','ActivityNotification.qml','NotificationContent.js']:
 p=root/'island-shelf'/name
 if p.is_symlink():p.unlink()
 elif p.exists():p.chmod(p.stat().st_mode|0o200)
 shutil.copyfile(here/name,p)
p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text().replace('pill.newEvent ? surface.height/2:Math.min(IslandConfig.s("radius"), surface.height / 2)','pill.newEvent ? (win.wide && win.wideKind==="notif" ? 16:surface.height/2):Math.min(IslandConfig.s("radius"), surface.height / 2)')
s=s.replace('win.wideKind==="notif" ? 24:surface.height/2','win.wideKind==="notif" ? 16:surface.height/2')
s=s.replace('(win.wideKind === "media" ? wideSpan.target:parent.width)', '(["media","notif"].includes(win.wideKind) ? wideSpan.target:parent.width)')
if p.is_symlink():p.unlink()
else:p.chmod(p.stat().st_mode|0o200)
s=s.replace('win.wideKind==="notif" ? 16:surface.height/2','win.wideKind==="notif" ? Math.min(32,surface.height/2):surface.height/2')
p.write_text(s)

p=root/'island-shelf/qmldir';s=p.read_text()
if 'ActivityNotification ActivityNotification.qml' not in s:
 s+='\nActivityNotification ActivityNotification.qml\n'
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(s)
for rel in ['rosa/overlays/IslandBody.qml','rosa/overlays/IslandWindow.qml']:
 p=root/rel;s=p.read_text().replace('notification:({title:body.notifSummary,body:','notification:({title:body.notifSummary,appName:body.notifApp,body:').replace('activityNotification:({title:win.hub.notifSummary,body:','activityNotification:({title:win.hub.notifSummary,appName:win.hub.notifApp,body:')
 if p.is_symlink():p.unlink()
 else:p.chmod(p.stat().st_mode|0o200)
 p.write_text(s)
# Normalize before the history store strips line breaks from markup.
p=root/'rosa/services/NotifHistory.qml';s=p.read_text()
if 'NotificationContent.js' not in s:s='import "../../island-shelf/NotificationContent.js" as Notice\n'+s
s=s.replace('(SettingsPreferences.canPreview() ? n.body || "":"").replace(/<[^>]*>/g, "").trim()', 'Notice.plain(SettingsPreferences.canPreview() ? n.body || "":"")')
if p.is_symlink():p.unlink()
else:p.chmod(p.stat().st_mode|0o200)
p.write_text(s)

# Keep grouped message content and count in both activity hosts.
for rel in ['rosa/overlays/IslandBody.qml','rosa/overlays/IslandWindow.qml']:
 p=root/rel;s=p.read_text()
 s=s.replace('icon:body.notifIcon,canReply:', 'icon:body.notifIcon,count:body.notifCount,messages:body.notifMsgs,canReply:')
 s=s.replace('icon:win.hub.notifIconUrl})','icon:win.hub.notifIconUrl,count:win.hub.notifCount,messages:win.hub.notifMsgs})')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
