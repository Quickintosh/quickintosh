"""Keep compact favicons; prefer native/video artwork in expanded browser players."""
from pathlib import Path
import json,re,shutil


def integrate(root):
 root=Path(root)
 # The compact island uses Rosa's Media adapter rather than MprisState directly.
 # Share artwork only for the same selected player, never another player's icon.
 compact=root/'rosa/services/Media.qml';media=compact.read_text()
 old='    readonly property string art:    has && player.trackArtUrl ? player.trackArtUrl : ""'
 new='    readonly property string art: has && player===Native.MprisState.activePlayer ? Native.MprisState.artUrl : has ? (player.trackArtUrl || "") : ""'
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
 if 'property string browserFavicon:' in text:
  if 'property int youtubeGeneration:' in text:return
  # Upgrade staged/previously assembled bundles as well as a fresh build.
  start=text.index('    readonly property string nativeArtUrl:')
  end=text.index('    readonly property string identity:',start)
  text=text[:start]+'    readonly property string artUrl:      root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""\n'+text[end:]
 python=re.search(r"property string pythonExecutable:\s*['\"]([^'\"]+)['\"]",(root/'services/ShelfState.qml').read_text()).group(1)
 anchor='    readonly property string artUrl:      root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""'
 if text.count(anchor)!=1:raise ValueError('MPRIS artwork anchor changed')
 if 'import Quickshell.Io\n' not in text:text=text.replace('import Quickshell\n','import Quickshell\nimport Quickshell.Io\n',1)
 text=text.replace(anchor,r'''    readonly property string nativeArtUrl: root.activePlayer ? (root.activePlayer.trackArtUrl || "") : ""
    readonly property string artUrl: nativeArtUrl || browserFavicon
    readonly property var playerApplication:root.activePlayer ? AppRegistry.lookup(root.activePlayer.desktopEntry || root.activePlayer.identity || ''):null
    readonly property bool browserPlayer:!!root.activePlayer && (/webbrowser/i.test(String(root.playerApplication?.categories || '')) || /(?:ardia|chromium|chrome|firefox|brave|vivaldi|microsoft.?edge|opera|thorium|helium|librewolf|floorp|waterfox|epiphany|falkon|browser|\bzen\b)/i.test([root.activePlayer.desktopEntry,root.activePlayer.identity,root.activePlayer.dbusName].join(' ')))
    readonly property string applicationArtUrl: root.browserPlayer ? (IconResolver.forApp(root.playerApplication) || IconResolver.byName(root.activePlayer.desktopEntry || root.activePlayer.identity.toLowerCase())) : ""
    readonly property string expandedFallbackArtUrl: root.browserPlayer ? root.youtubeThumbnail || root.applicationArtUrl : ""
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
    property string browserFavicon: ""
    readonly property string faviconKey: !nativeArtUrl && root.activePlayer
        ? JSON.stringify([root.activePlayer.dbusName, root.trackTitle, String(root.activePlayer.metadata["xesam:url"] || "")]) : ""
    property string faviconRequest: ""
    onFaviconKeyChanged: { browserFavicon=""; faviconDelay.restart() }
    Timer {
        id: faviconDelay; interval: 200
        onTriggered: {
            if (faviconWorker.running) { faviconWorker.running=false; return }
            if (root.faviconKey) { root.faviconRequest=root.faviconKey; faviconWorker.running=true }
        }
    }
    Process {
        id: faviconWorker
        command: [@PYTHON@, Quickshell.shellPath("island-shelf/browser_favicon.py"), root.faviconRequest]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const value=JSON.parse(text)
                    if (value.request===root.faviconKey) root.browserFavicon=value.art || ""
                } catch (_) {}
            }
        }
        onExited: if (root.faviconKey && root.faviconRequest!==root.faviconKey) faviconDelay.restart()
    }
'''.replace('@PYTHON@',json.dumps(python)))
 if path.is_symlink():path.unlink()
 path.write_text(text)
