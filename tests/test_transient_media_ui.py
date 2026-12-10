"""Opt-in actual Compact.Island pause smoke test for the private MPRIS harness.

Only the temporary source copy gains read-only object names, a window handle and
an observation immediately before the production collapseActivity() call.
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
        ('onDismissed:win.collapseActivity()', 'onDismissed:{win.qaDismissals=win.qaDismissals.concat([{progress:mediaPresentation.progress,shift:stage.transform[2].x-stage.qaBaseShift,kind:win.hub.kind,wide:win.wide,mediaBig:win.hub.mediaBig}]);win.collapseActivity()}'),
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
  return {ready:!!w && !!stage && !!presentation,playing:MprisState.isPlaying,mediaBig:transientHub.mediaBig,kind:transientHub.kind,pinned:transientHub.pinned,cmd:transientHub.cmd.line,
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
  function transientOpen():void{transientHub.demoKind='';transientHub.demoWide=false;transientHub.pinned=false;transientHub.mediaBig=true}
  function transientCapture(active:bool,images:bool):void{qa.transientCapturing=active;qa.transientImages=images;if(active){qa.transientFrames=[];qa.transientBuckets=({})}}
  function transientFrames():string{return JSON.stringify(qa.transientFrames)}
  function transientSnapshot(path:string):void{qa.grabTransient(path)}
  function transientOther():void{transientHub.cmd={ok:true,code:0,secs:12,line:'Other activity must remain visible',win:'',big:true};transientHub.mediaBig=false;transientHub.demoKind='cmd';transientHub.demoWide=true;transientHub.pinned=true}
  function transientCleanup():void{transientHub.demoKind='';transientHub.demoWide=false;transientHub.pinned=false;transientHub.qaWindow.collapseActivity();Rosa.IslandConfig.setStyle('enabled',false);win.visible=true;homeWindow.visible=true}
'''


def run_transient_qa(ipc, output):
    def state():
        return json.loads(ipc('transientState'))

    def wait(predicate):
        end = time.monotonic()+15
        last = None
        while time.monotonic()<end:
            last = state()
            if predicate(last):
                return last
            time.sleep(.025)
        raise AssertionError(last)

    def full(s):
        return s['ready'] and s['mediaBig'] and s['kind']=='media' and s['wide'] and s['opened'] and s['progress']==1 and s['metadata']>.99 and s['controls']>.99 and s['title']

    ipc('configureTransient')
    wait(lambda s:s['ready'] and s['playing'])
    ipc('transientOpen')
    initial = wait(full)
    # Give the production morph/birth springs time to settle before measuring
    # the separate pause translation and opacity of the complete stage.
    time.sleep(.6)
    initial = state()
    ipc('transientSnapshot',str(output/'transient-open.png'))
    time.sleep(.1)
    ipc('transientCapture','true','false')
    ipc('toggle')
    closed = wait(lambda s:not s['playing'] and not s['mediaBig'] and not s['wide'] and not s['opened'] and len(s['dismissals'])>len(initial['dismissals']))
    time.sleep(.7)
    ipc('transientCapture','false','false')
    frames=json.loads(ipc('transientFrames'))
    (output/'transient-timeline.json').write_text(json.dumps(frames,indent=1))
    middle=[f for f in frames if f['kind']=='media' and .02<f['progress']<.98]
    assert len(middle)>=3,frames
    for frame in middle:
        assert frame['mediaBig'] and frame['wide'] and frame['opened'],frame
        assert abs(frame['stageOpacity']/initial['stageOpacity']-frame['progress'])<.025,frame
        assert abs(frame['surfaceOpacity']/initial['surfaceOpacity']-frame['progress'])<.025,frame
        assert abs(frame['glassOpacity']/initial['glassOpacity']-frame['progress'])<.025,frame
        assert abs(frame['metadata']/initial['metadata']-frame['progress'])<.025,frame
        assert abs(frame['controls']/initial['controls']-frame['progress'])<.025,frame
        assert abs(frame['shift']-(1-frame['progress'])*48)<.01,frame
    dismissed=closed['dismissals'][-1]
    assert dismissed['progress']==0 and abs(dismissed['shift']-48)<.1 and dismissed['wide'] and dismissed['mediaBig'],dismissed
    assert dismissed['kind']=='media',dismissed
    post=[f for f in frames if not f['mediaBig'] and not f['wide'] and f['kind']=='clock']
    assert len(post)>=3,frames
    assert all(f['metadata']==0 and f['controls']==0 for f in post),post
    returning_during_morph=[f for f in post if f['stageOpacity']>.01 and f['stageHeight']>45]
    (output/'transient-postcollapse.json').write_text(json.dumps(dict(frames=post,compactRevealsDuringMorph=bool(returning_during_morph)),indent=1))

    ipc('transientOpen')
    reopened=wait(lambda s:not s['playing'] and full(s))
    assert reopened['title']==initial['title'] and abs(reopened['shift'])<.01,reopened
    ipc('transientSnapshot',str(output/'transient-paused-reopened.png'))
    ipc('toggle');wait(lambda s:s['playing'] and full(s))
    ipc('toggle');wait(lambda s:not s['playing'] and .1<s['progress']<.9)
    ipc('toggle');resumed=wait(lambda s:s['playing'] and full(s))
    assert len(resumed['dismissals'])==len(closed['dismissals']) and abs(resumed['shift'])<.01,resumed

    # Switch to another real activity while the media exit is in flight. Its
    # visibility/pin/data must survive both that exit and later playback events.
    ipc('toggle');wait(lambda s:not s['playing'] and .1<s['progress']<.9)
    ipc('transientOther')
    other=wait(lambda s:s['kind']=='cmd' and s['pinned'] and s['wide'] and s['opened'] and s['progress']==1 and s['stageOpacity']>.95)
    time.sleep(.4)
    for _ in range(2):
        ipc('toggle');time.sleep(.35)
        current=state()
        assert current['kind']=='cmd' and current['pinned'] and current['wide'] and current['opened'],current
        assert current['cmd']=='Other activity must remain visible' and current['progress']==1 and abs(current['shift'])<.01,current
        assert len(current['dismissals'])==len(other['dismissals']),current
    ipc('transientSnapshot',str(output/'transient-other-preserved.png'))
    if not state()['playing']:
        ipc('toggle');wait(lambda s:s['playing'])

    # Readbacks are isolated from the timing assertions above.
    ipc('transientOpen');wait(full);time.sleep(.3)
    ipc('transientCapture','true','true');ipc('toggle')
    wait(lambda s:not s['playing'] and not s['mediaBig'] and not s['wide'])
    time.sleep(.7)
    ipc('transientCapture','false','false')
    evidence=json.loads(ipc('transientFrames'))
    (output/'transient-capture-timeline.json').write_text(json.dumps(evidence,indent=1))
    assert any(f['snapshot']=='fade' for f in evidence),evidence
    ipc('toggle');wait(lambda s:s['playing'])
    ipc('transientCleanup')
    result=dict(actualCompactIsland=True,wholeStageFade=True,stageShift48=True,collapseAfterFade=True,
                pausedManualReopen=True,rapidResumeReset=True,otherActivityPreserved=True,postCollapseControlsStayHidden=True,compactRevealsDuringMorph=bool(returning_during_morph),
                motionFrames=len(frames),middleFrames=len(middle))
    (output/'transient-result.json').write_text(json.dumps(result,indent=2))
    return result
