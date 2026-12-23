"""Opt-in actual Compact.Island pause persistence test for the private MPRIS harness.

Only the temporary source copy gains read-only object names and a window handle.
"""
import json
import time


def instrument_private_island(app):
    for relative in ['rosa', 'rosa/overlays']:
        folder = app/relative
        original = folder.resolve()
        folder.unlink()
        folder.mkdir()
        for item in original.iterdir():
            (folder/item.name).symlink_to(item, target_is_directory=item.is_dir())
    path = app/'rosa/overlays/Island.qml'
    text = path.read_text()
    assert text.count('    id: root\n') == 1
    assert text.count('        IslandWindow {') == 1
    text = text.replace('    id: root\n', '    id: root\n    property var qaWindow:null\n', 1)
    text = text.replace('        IslandWindow {', '        IslandWindow {\n            Component.onCompleted:root.qaWindow=this', 1)
    path.unlink()
    path.write_text(text)
    path = app/'rosa/overlays/IslandWindow.qml'
    text = path.read_text()
    for anchor, replacement in [
        ('    id: win\n', '    id: win\n    property var qaDismissals:[]\n'),
        ('        id: stage\n', "        id: stage\n        objectName:'qa-transient-stage'\n        readonly property real qaBaseShift:win.shakeX+drift.value*9+magX.value\n"),
        ('            id: surface\n', "            id: surface\n            objectName:'qa-transient-surface'\n"),
        ('            id: goo\n', "            id: goo\n            objectName:'qa-transient-glass'\n"),
        ('                    id: body\n', "                    id: body\n                    objectName:'qa-transient-body'\n"),
    ]:
        assert text.count(anchor) == 1, anchor
        text = text.replace(anchor, replacement, 1)
    path.unlink()
    path.write_text(text)


HOST_QML = '''
 Compact.Island{id:transientHub}
 property string transientScreenshotPath:''
 Process{id:transientScreenshot;command:['grim',qa.transientScreenshotPath]}
 function grabTransient(path){if(!transientScreenshot.running){qa.transientScreenshotPath=path;transientScreenshot.running=true}}
 property bool transientCapturing:false
 property bool transientImages:false
 property var transientFrames:[]
 property var transientBuckets:({})
 function transientState(){
  const w=transientHub.qaWindow,stage=named(w?.contentItem,'qa-transient-stage'),body=named(stage,'qa-transient-body'),surface=named(stage,'qa-transient-surface'),glass=named(stage,'qa-transient-glass'),presentation=named(w?.contentItem,'activity-media-presentation')
  return {ready:!!w && !!stage,playing:MprisState.isPlaying,mediaBig:transientHub.mediaBig,kind:transientHub.kind,pinned:transientHub.pinned,cmd:transientHub.terminal.cmd.line,
   wide:w?.wide,opened:w?.opened,visible:w?.visible,dashboard:w?.dashboardCover,progress:presentation?.progress,hidden:presentation?.hidden,
   stageOpacity:stage?.opacity,stageWidth:stage?.width,stageHeight:stage?.height,shift:stage ? stage.transform[2].x-stage.qaBaseShift:0,
   surfaceOpacity:qa.effectiveOpacity(surface),glassOpacity:qa.effectiveOpacity(glass),bodyOpacity:qa.effectiveOpacity(body),
   metadata:qa.effectiveOpacity(named(body,'player-metadata')),controls:qa.effectiveOpacity(named(body,'player-toggle-playing')),title:String(named(body,'player-title-text')?.text || ''),
   dismissals:w?.qaDismissals || []}
 }
 Timer{interval:16;repeat:true;running:qa.transientCapturing;onTriggered:{
  const frame=Object.assign({time:Date.now()},qa.transientState()),index=qa.transientFrames.length+1
  const bucket=frame.kind==='media' && frame.progress>.98 ? 'open':frame.kind==='media' && frame.progress>.25 && frame.progress<.75 ? 'fade':!frame.mediaBig && !frame.wide && frame.progress>.1 && frame.stageHeight>45 ? 'post-morph':!frame.mediaBig && !frame.wide ? 'collapsed':''
  frame.snapshot=qa.transientImages && bucket && !qa.transientBuckets[bucket] ? bucket:''
  qa.transientFrames=qa.transientFrames.concat([frame])
  if(frame.snapshot){qa.transientBuckets[bucket]=true;qa.grabTransient('@OUTPUT@/transient-'+index+'.png')}
 }}
'''

IPC_QML = '''
  function transientState():string{return JSON.stringify(qa.transientState())}
  function configureTransient():void{
   SettingsPreferences.accessibility.reduceMotion=false
   Rosa.IslandConfig.setStyle('where','all');Rosa.IslandConfig.setStyle('enabled',true)
   Rosa.IslandConfig.setStyle('idleAutoHide',false);Rosa.IslandConfig.setStyle('sfx',false);Rosa.IslandConfig.setStyle('privacy',false)
   win.visible=false;homeWindow.visible=false;ShelfState.playerOpen=false
  }
  function transientOpen():void{transientHub.demos.demoKind='';transientHub.demos.demoWide=false;transientHub.pinned=false;transientHub.mediaBig=true}
  function transientCapture(active:bool,images:bool):void{qa.transientCapturing=active;qa.transientImages=images;if(active){qa.transientFrames=[];qa.transientBuckets=({})}}
  function transientFrames():string{return JSON.stringify(qa.transientFrames)}
  function transientSnapshot(path:string):void{qa.grabTransient(path)}
  function transientOther():void{transientHub.terminal.cmd={ok:true,code:0,secs:12,line:'Other activity must remain visible',win:'',big:true};transientHub.mediaBig=false;transientHub.demos.demoKind='cmd';transientHub.demos.demoWide=true;transientHub.pinned=true}
  function transientCleanup():void{transientHub.demos.demoKind='';transientHub.demos.demoWide=false;transientHub.pinned=false;transientHub.qaWindow.collapseActivity();Rosa.IslandConfig.setStyle('enabled',false);win.visible=true;homeWindow.visible=true}
'''


def run_transient_qa(ipc, output):
    def state():return json.loads(ipc('transientState'))
    def wait(predicate):
        end=time.monotonic()+15
        while time.monotonic()<end:
            last=state()
            if predicate(last):return last
            time.sleep(.03)
        raise AssertionError(last)
    ipc('configureTransient');ipc('transientOpen')
    initial=wait(lambda s:s['ready'] and s['wide'] and s['mediaBig'] and s['metadata']>.99 and s['controls']>.99 and s['title'])
    time.sleep(.5)
    initial=state();ipc('toggle');wait(lambda s:not s['playing'])
    frames=[];end=time.monotonic()+1.3
    while time.monotonic()<end:
        value=state();frames.append(value)
        assert value['mediaBig'] and value['wide'] and value['metadata']>.99 and value['controls']>.99,value
        assert value['title']==initial['title'] and abs(value['stageWidth']-initial['stageWidth'])<2,value
        time.sleep(.025)
    (output/'transient-pause-timeline.json').write_text(json.dumps(frames,indent=1))
    ipc('transientSnapshot',str(output/'transient-paused.png'))
    ipc('toggle');wait(lambda s:s['playing'] and s['metadata']>.99 and s['controls']>.99)
    ipc('transientOther');wait(lambda s:s['kind']=='cmd' and s['wide'])
    ipc('toggle');time.sleep(.4);assert state()['kind']=='cmd'
    ipc('toggle');wait(lambda s:s['playing'])
    ipc('transientCleanup')
    result=dict(pausedExpandedCardRetained=True,pausedMetadataRetained=True,pausedControlsRetained=True,otherActivityPreserved=True)
    (output/'transient-result.json').write_text(json.dumps(result,indent=2))
    return result
