"""Use browser application icons in compact media and native art in expanded players."""
from pathlib import Path
import json,re,shutil


def integrate(root):
 root=Path(root)
 # The compact island uses Rosa's Media adapter rather than MprisState directly.
 # Share artwork only for the same selected player, never another player's icon.
 compact=root/'rosa/services/Media.qml';media=compact.read_text()
 old='    readonly property string art:    has && player.trackArtUrl ? player.trackArtUrl : ""'
 new='    readonly property string art: has && player===Native.MprisState.activePlayer ? Native.MprisState.compactArtUrl : has ? Native.MprisState.artworkFor(player) : ""'
 if old in media:
  if compact.is_symlink():compact.unlink()
  compact.write_text(media.replace(old,new,1))
 elif new not in media:raise ValueError('Compact media artwork anchor changed')
 path=root/'services/MprisState.qml';text=path.read_text()
 helper=root/'island-shelf/youtube_thumbnail.py'
 helper.parent.mkdir(parents=True,exist_ok=True)
 if helper.is_symlink():helper.unlink()
 elif helper.exists():helper.chmod(helper.stat().st_mode|0o200)
 shutil.copyfile(Path(__file__).with_name('youtube_thumbnail.py'),helper)
 if 'readonly property string nativeArtUrl:' in text:
  # Upgrade staged/previously assembled bundles as well as a fresh build.
  start=text.index('    readonly property string nativeArtUrl:')
  end=text.index('    readonly property string identity:',start)
  text=text[:start]+'    readonly property string artUrl:      root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""\n'+text[end:]
 python=re.search(r"property string pythonExecutable:\s*['\"]([^'\"]+)['\"]",(root/'services/ShelfState.qml').read_text()).group(1)
 anchor='    readonly property string artUrl:      root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""'
 if text.count(anchor)!=1:raise ValueError('MPRIS artwork anchor changed')
 if 'import Quickshell.Io\n' not in text:text=text.replace('import Quickshell\n','import Quickshell\nimport Quickshell.Io\n',1)
 text=text.replace(anchor,r'''    readonly property string nativeArtUrl: root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""
    readonly property string artUrl: expandedArtUrl
    readonly property string compactArtUrl: root.browserPlayer ? root.applicationArtUrl : root.nativeArtUrl || root.applicationArtUrl
    readonly property var playerApplication:root.activePlayer ? AppRegistry.lookup(root.activePlayer.desktopEntry || root.activePlayer.identity || ''):null
    readonly property bool browserPlayer:!!root.activePlayer && (/webbrowser/i.test(String(root.playerApplication?.categories || '')) || /(?:ardia|chromium|chrome|firefox|brave|vivaldi|microsoft.?edge|opera|thorium|helium|librewolf|floorp|waterfox|epiphany|falkon|browser|\bzen\b)/i.test([root.activePlayer.desktopEntry,root.activePlayer.identity,root.activePlayer.dbusName].join(' ')))
    function applicationArtFor(player) {
        if (!player) return ""
        const name=player.desktopEntry || player.identity || ""
        // Missing QIcon image-provider requests can crash Qt's asynchronous
        // pixmap reader. Prefer real files and keep a local PNG as last resort.
        const candidates=[IconResolver.forApp(AppRegistry.lookup(name)),IconResolver.byName(name),IconResolver.byName(String(player.identity || "").toLowerCase())]
        return candidates.find(url=>url && !String(url).startsWith("image://")) || Quickshell.shellPath("assets/control-gallery/music.png")
    }
    function artworkFor(player) {
        if (!player) return ""
        return player===root.activePlayer ? root.expandedArtUrl : player.trackArtUrl || root.applicationArtFor(player)
    }
    readonly property string applicationArtUrl: root.applicationArtFor(root.activePlayer)
    readonly property string expandedFallbackArtUrl: (root.browserPlayer ? root.youtubeThumbnail : "") || root.applicationArtUrl
    readonly property string expandedArtUrl: root.nativeArtUrl || root.expandedFallbackArtUrl
    property string youtubeThumbnail: ""
    readonly property string youtubeKey: root.browserPlayer && !root.nativeArtUrl && root.activePlayer
        ? JSON.stringify([root.activePlayer.dbusName, root.trackTitle, String(root.activePlayer.metadata["xesam:url"] || ""), root.nativeArtUrl, String(root.activePlayer.metadata["mpris:trackid"] || "")]) : ""
    property int youtubeGeneration: 0
    property string youtubeRequest: ""
    onYoutubeKeyChanged: {
        youtubeThumbnail=""
        youtubeGeneration++
        youtubeWorker.running=false
        youtubeDelay.restart()
    }
    Timer {
        id: youtubeDelay; interval: 160
        onTriggered: {
            if (!root.youtubeKey || youtubeWorker.running) return
            const request=JSON.parse(root.youtubeKey)
            request.push(root.youtubeGeneration)
            root.youtubeRequest=JSON.stringify(request)
            youtubeWorker.running=true
        }
    }
    Process {
        id: youtubeWorker
        command: [@PYTHON@, Quickshell.shellPath("island-shelf/youtube_thumbnail.py"), root.youtubeRequest]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const value=JSON.parse(text), request=JSON.parse(value.request)
                    const generation=request.pop()
                    if (generation===root.youtubeGeneration && JSON.stringify(request)===root.youtubeKey)
                        root.youtubeThumbnail=value.art || ""
                } catch (_) {}
            }
        }
        onExited: if (root.youtubeKey && JSON.stringify(JSON.parse(root.youtubeKey).concat([root.youtubeGeneration]))!==root.youtubeRequest) youtubeDelay.restart()
    }
'''.replace('@PYTHON@',json.dumps(python)))
 if path.is_symlink():path.unlink()
 path.write_text(text)

 # Lock media can retain a different selected player during transitions. Resolve
 # its own application, never borrow the foreground player's icon.
 lock=root/'ui/lockscreen/mac/MacNowPlaying.qml'
 if lock.exists():
  data=lock.read_text()
  old='    readonly property string coverUrl: media.pl && media.pl.trackArtUrl ? media.pl.trackArtUrl : ""'
  if old in data:
   data=data.replace(old,'''    property string rejectedCover:""
    readonly property string requestedCover:MprisState.artworkFor(media.pl)
    onRequestedCoverChanged:rejectedCover=""
    readonly property string coverUrl:requestedCover===rejectedCover ? MprisState.applicationArtFor(media.pl):requestedCover
    function coverStatusChanged(image) {
        if(image.status===Image.Error && image.source.toString()===requestedCover)rejectedCover=requestedCover
        coverTry()
    }''',1)
   data=data.replace('onStatusChanged: ls.coverTry()', 'onStatusChanged: ls.coverStatusChanged(this)')
   data=data.replace('if (coverUrl === "" || !ls.isPrimary) return;', 'if(coverUrl===""){coverA.source="";coverB.source="";coverPending=false;return;}\n        if (!ls.isPrimary) return;',1)
   if lock.is_symlink():lock.unlink()
   lock.write_text(data)
