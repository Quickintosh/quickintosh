"""Offscreen generated MPRIS service: native priority, fallbacks and stale work."""
from pathlib import Path
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('browser_art_integration',ROOT/'modules/quickintosh/island-shelf/browser_favicon_integrate.py')
integration=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(integration)
QS=os.environ.get('QUICKINTOSH_TEST_QS')


class Assembly(unittest.TestCase):
    def setup_bundle(self,root):
        (root/'services').mkdir();(root/'rosa/services').mkdir(parents=True)
        (root/'rosa/services/Media.qml').write_text('    readonly property string art:    has && player.trackArtUrl ? player.trackArtUrl : ""')
        source=(ROOT/'upstream/quickintosh/services/MprisState.qml').read_text()
        source=source.replace('readonly property var players: Mpris.players.values','property var players: []').replace('readonly property MprisPlayer activePlayer:', 'readonly property var activePlayer:')
        (root/'services/MprisState.qml').write_text(source)
        (root/'services/ShelfState.qml').write_text("property string pythonExecutable: '"+shutil.which('python3')+"'")
        integration.integrate(root)

    def test_upgrade_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.setup_bundle(root)
            path=root/'services/MprisState.qml';before=path.read_text()
            integration.integrate(root);self.assertEqual(path.read_text(),before)
            self.assertEqual(before.count('import Quickshell.Io'),1)
            self.assertIn('root.nativeArtUrl || root.expandedFallbackArtUrl',before)
            self.assertIn('root.browserPlayer && !root.nativeArtUrl',before)
            self.assertNotIn('expandedNativeArtwork',before)
            self.assertIn('generation===root.youtubeGeneration',before)
            # Previously shipped browser/favicon-only service can be upgraded in place.
            old=before.replace('readonly property string artUrl: expandedArtUrl','readonly property string artUrl: nativeArtUrl').replace('readonly property string compactArtUrl: root.browserPlayer ? root.applicationArtUrl : root.nativeArtUrl || root.applicationArtUrl','readonly property string compactArtUrl: root.browserPlayer ? root.applicationArtUrl : root.nativeArtUrl')
            path.write_text(old);integration.integrate(root)
            self.assertIn('property int youtubeGeneration:',path.read_text())
            self.assertTrue((root/'island-shelf/youtube_thumbnail.py').is_file())

    @unittest.skipUnless(QS,'Set QUICKINTOSH_TEST_QS')
    def test_service_priorities_and_track_switch(self):
        with tempfile.TemporaryDirectory(prefix='qi-artwork-service-') as tmp:
            root=Path(tmp);self.setup_bundle(root)
            (root/'runtime').mkdir(mode=0o700)
            (root/'services/qmldir').write_text('module qs.services\nsingleton MprisState MprisState.qml\nsingleton AppRegistry AppRegistry.qml\nsingleton IconResolver IconResolver.qml\n')
            (root/'services/AppRegistry.qml').write_text("pragma Singleton\nimport QtQuick\nQtObject{function lookup(name){return {categories:name==='qa-audio' ? []:['WebBrowser']}}}")
            (root/'services/IconResolver.qml').write_text("pragma Singleton\nimport QtQuick\nQtObject{property bool missing:false;function forApp(app){return missing ? 'image://icon/missing':'file:///browser.png'}function byName(name){return missing ? 'image://icon/missing':'file:///browser.png'}}")
            (root/'island-shelf/youtube_thumbnail.py').write_text("import json,sys,time\nr=sys.argv[1];v=json.loads(r);time.sleep(.12);print(json.dumps({'request':r,'art':'file:///'+v[1]+'.png'}))\n")
            # Stub only the network/profile workers; execute the real generated QML.
            (root/'island-shelf/browser_favicon.py').write_text("import sys,json\nprint(json.dumps({'request':sys.argv[1],'art':'file:///favicon.png'}))\n")
            (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import qs.services
Scope{
 id:test
 property int stage:0
 property int ticks:0
 function track(title,art,browser){MprisState.players=[{position:0,length:180,canGoNext:false,canGoPrevious:false,canTogglePlaying:true,canSeek:false,positionSupported:false,canControl:true,shuffleSupported:false,shuffle:false,loopSupported:false,loopState:0,isPlaying:true,dbusName:'org.mpris.MediaPlayer2.test',desktopEntry:browser ? 'chromium':'qa-audio',identity:browser ? 'Chromium':'Audio',trackTitle:title,trackArtUrl:art,metadata:{'xesam:url':'https://youtube.com/watch?v=dQw4w9WgXcQ','mpris:trackid':title}}]}
 function fail(message){console.log('ARTWORK_FAIL',stage,message,MprisState.expandedArtUrl);Qt.exit(42)}
 Component.onCompleted:track('native','file:///cover.png',true)
 Timer{interval:100;running:true;repeat:true;onTriggered:{
  test.ticks++;if(test.ticks>70){fail('timeout');return}
  if(stage===0){
   if(MprisState.expandedArtUrl!=='file:///cover.png' || MprisState.artUrl!=='file:///cover.png' || MprisState.youtubeKey!==''){fail('native priority');return}
   track('video','',true);stage=1
  }else if(stage===1 && MprisState.youtubeThumbnail){
   if(MprisState.expandedArtUrl!=='file:///video.png' || MprisState.expandedFallbackArtUrl!=='file:///video.png' || MprisState.applicationArtUrl!=='file:///browser.png'){fail('video priority');return}
   if(MprisState.artUrl!=='file:///video.png' || MprisState.compactArtUrl!=='file:///browser.png'){fail('shared artwork');return}
   track('stale','',true);stage=2
  }else if(stage===2){track('current','',true);stage=3
  }else if(stage===3 && MprisState.youtubeThumbnail){
   if(MprisState.youtubeThumbnail!=='file:///current.png'){fail('stale result');return}
   track('audio','file:///album.png',false);stage=4
  }else if(stage===4){
   if(MprisState.expandedArtUrl!=='file:///album.png' || MprisState.youtubeThumbnail || MprisState.expandedFallbackArtUrl!=='file:///browser.png'){fail('native audio');return}
   track('audio-no-cover','',false);stage=5
  }else if(stage===5){
   if(MprisState.artUrl!=='file:///browser.png' || MprisState.compactArtUrl!=='file:///browser.png' || MprisState.artworkFor(MprisState.activePlayer)!=='file:///browser.png'){fail('nonbrowser fallback');return}
   IconResolver.missing=true;track('unknown','',false);stage=6
  }else if(stage===6){
   if(!MprisState.applicationArtUrl.endsWith('/assets/control-gallery/music.png') || MprisState.applicationArtUrl.startsWith('image://')){fail('safe missing-icon fallback');return}
   MprisState.players=[];stage=7
  }else if(stage===7){
   if(MprisState.expandedArtUrl || MprisState.youtubeThumbnail || MprisState.artUrl){fail('clear on disappearance');return}
   console.log('YOUTUBE_ARTWORK_NATIVE_VIDEO_ICON_COMPACT_STALE_CLEAR_OK');Qt.quit()
  }
 }}
}''')
            env={k:v for k,v in os.environ.items() if k not in ['DISPLAY','WAYLAND_DISPLAY','QT_PLUGIN_PATH','QML_IMPORT_PATH','QML2_IMPORT_PATH']}
            env.update(QT_QPA_PLATFORM='offscreen',HOME=tmp,XDG_RUNTIME_DIR=tmp+'/runtime',XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
            result=subprocess.run([QS,'-p',tmp],env=env,capture_output=True,text=True,timeout=12)
            output=result.stdout+result.stderr
            self.assertEqual(result.returncode,0,output)
            self.assertIn('YOUTUBE_ARTWORK_NATIVE_VIDEO_ICON_COMPACT_STALE_CLEAR_OK',output)
            for issue in ['ReferenceError:','TypeError:','Binding loop','Cannot assign','Unable to assign']:
                self.assertNotIn(issue,output)


if __name__=='__main__':unittest.main()
