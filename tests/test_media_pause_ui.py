"""Whole-card pause QA shared by the private browser/MPRIS integration test.

Run via test_browser_favicon_ui.py with its staged --source and --environment.
The tested hosts are production ShelfHome and FloatingMusic, not mock cards.
"""
import json
import time
from PIL import Image

HOST_QML = '''
 PanelWindow { id:homeWindow; anchors{bottom:true;left:true} implicitWidth:1100;implicitHeight:290;color:'#142a32'
  Shelf.ShelfHome{id:home;anchors.fill:parent;anchors.margins:16;slots:['media','calendar','none','none'];presentationActive:true}
 }
 Component.onCompleted:{Rosa.IslandConfig.setStyle('shelfWidgetCards',true);Rosa.IslandConfig.setStyle('shelfWeight1',1);Rosa.IslandConfig.setStyle('shelfWeight2',1)}
 function effectiveOpacity(item){if(!item)return 0;let value=1;for(let node=item;node;node=node.parent){if(node.opacity!==undefined)value*=node.opacity;if(node.visible===false)return 0}return value}
 function homeState(){
  const presentation=named(home,'home-media-presentation'),slot=named(home,'home-slot-0'),other=named(home,'home-slot-1'),loader=named(slot,'home-widget-content'),card=loader?.item
  return {playing:MprisState.isPlaying,progress:presentation?.progress,hidden:presentation?.hidden,share:home.mediaShare,width:home.width,
   slot:{visible:slot?.visible,width:slot?.width,opacity:slot?.opacity,x:slot?.mapToItem(home,0,0).x},
   other:{width:other?.width,x:other?.x},
   metadata:effectiveOpacity(named(card,'player-metadata')),controls:effectiveOpacity(named(card,'player-toggle-playing')),
   title:String(named(card,'player-title-text')?.text || ''),background:slot?.children[0]?.opacity,backgroundColor:String(slot?.children[0]?.color || ''),cards:Rosa.IslandConfig.s('shelfWidgetCards'),
   standaloneMetadata:effectiveOpacity(named(media,'player-metadata')),standaloneControls:effectiveOpacity(named(media,'player-toggle-playing'))}
 }
 property bool captureImages:false
 property var capturedBuckets:({})
 Timer{interval:16;repeat:true;running:qa.capturing;onTriggered:{
  const frame=Object.assign({time:Date.now()},qa.homeState()),index=++qa.frameNumber
  // Sparse readbacks keep high-DPI capture from stalling the animation under test.
  const bucket=frame.progress>.98 ? 'start':frame.progress>.25 && frame.progress<.75 ? 'fade':frame.hidden && frame.share>.2 && frame.share<.8 ? 'reflow':frame.hidden && frame.share===0 ? 'end':''
  frame.snapshot=qa.captureImages && bucket && !qa.capturedBuckets[bucket] ? bucket:''
  qa.frames=qa.frames.concat([frame])
  if(frame.snapshot){qa.capturedBuckets[bucket]=true;home.grabToImage(result=>result.saveToFile('@OUTPUT@/pause-'+index+'.png'),Qt.size(Math.round(home.width),Math.round(home.height)))}
 }}
'''

IPC_QML = '''
  function configureHome():void{Rosa.IslandConfig.setStyle('shelfWidgetCards',true);Rosa.IslandConfig.setStyle('shelfWeight1',1);Rosa.IslandConfig.setStyle('shelfWeight2',1)}
  function homeState():string{return JSON.stringify(qa.homeState())}
  function presentHome(value:bool):void{home.presentationActive=value}
  function captureImages(value:bool):void{qa.captureImages=value}
  function resetFrames():void{qa.frames=[];qa.frameNumber=0;qa.capturedBuckets=({})}
  function frames():string{return JSON.stringify(qa.frames)}
  function fullFloatingState():string{
   const presentation=named(floating.contentItem,'floating-media-presentation'),control=named(floating.contentItem,'player-toggle-playing'),metadata=named(floating.contentItem,'player-metadata')
   return JSON.stringify({visible:floating.visible,open:ShelfState.playerOpen,progress:presentation?.progress,hidden:presentation?.hidden,metadata:qa.effectiveOpacity(metadata),controls:qa.effectiveOpacity(control),title:String(named(floating.contentItem,'player-title-text')?.text || '')})
  }
'''


def run_pause_qa(ipc, output):
    def state():
        return json.loads(ipc('homeState'))

    def wait(predicate, method='homeState'):
        end = time.monotonic()+10
        last = None
        while time.monotonic()<end:
            last = json.loads(ipc(method))
            if predicate(last):
                return last
            time.sleep(.025)
        raise AssertionError(last)

    ipc('configureHome')
    initial = wait(lambda s:s['cards'] and s['playing'] and s['progress']==1 and s['controls']==1 and s['title'])
    ipc('resetFrames')
    ipc('capture','true')
    ipc('toggle')
    paused = wait(lambda s:not s['playing'] and s['hidden'] and s['share']==0 and not s['slot']['visible'] and abs(s['other']['width']-s['width'])<1 and s['other']['x']<1)
    ipc('capture','false')
    frames = json.loads(ipc('frames'))
    (output/'pause-timeline.json').write_text(json.dumps(frames,indent=1))
    middle = [s for s in frames if .02<s['progress']<.98]
    assert len(middle)>=3, frames
    fading=[f for f in frames if 0<f['progress']<1]
    assert all(f['share']==1 and abs(f['slot']['width']-initial['slot']['width'])<1.5 for f in fading),fading
    for frame in middle:
        assert frame['share']==1 and abs(frame['slot']['width']-initial['slot']['width'])<1.5, frame
        assert abs(frame['other']['width']-initial['other']['width'])<1.5, frame
        assert abs(frame['slot']['opacity']-frame['progress'])<.001, frame
        assert abs(frame['metadata']-frame['progress'])<.001, frame
        assert abs(frame['controls']-frame['progress'])<.001, frame
        assert frame['background']==1 and frame['backgroundColor']=='#151518', frame  # Background inherits the slot fade.
        assert frame['standaloneMetadata']==frame['standaloneControls']==1, frame
    assert all(a['progress']>=b['progress'] for a,b in zip(frames,frames[1:])),frames
    assert middle[-1]['slot']['x']>middle[0]['slot']['x'], middle
    reflow=[f for f in frames if f['hidden'] and 0<f['share']<1]
    assert len(reflow)>=2,frames
    assert all(f['progress']==0 and f['slot']['opacity']==0 for f in reflow),reflow
    assert reflow[-1]['other']['width']>reflow[0]['other']['width'],reflow
    assert abs(paused['other']['width']-paused['width'])<2,paused
    assert paused['other']['x']<1, paused
    assert paused['standaloneMetadata']==paused['standaloneControls']==1, paused
    # Readbacks stall high-DPI renderers, so capture evidence in a separate
    # playback cycle after checking timing and geometry without any readbacks.
    ipc('presentHome','false');ipc('presentHome','true')
    wait(lambda s:s['share']==1 and s['progress']==1 and s['controls']==1)
    ipc('toggle');wait(lambda s:s['playing'] and s['progress']==1)
    ipc('resetFrames');ipc('captureImages','true');ipc('capture','true');ipc('toggle')
    wait(lambda s:not s['playing'] and s['hidden'] and s['share']==0 and not s['slot']['visible'] and abs(s['other']['width']-s['width'])<1 and s['other']['x']<1)
    ipc('capture','false');ipc('captureImages','false')
    capture_frames=json.loads(ipc('frames'))
    (output/'pause-capture-timeline.json').write_text(json.dumps(capture_frames,indent=1))
    # Background and opaque controls must share the same native pixel alpha.
    pixel_checks=0
    for index,frame in enumerate(capture_frames,1):
        if frame.get('snapshot')!='fade':
            continue
        left=round(frame['slot']['x']+16)
        right=left+64
        if right-left<60:
            continue
        image_path=output/f'pause-{index}.png'
        until=time.monotonic()+2
        while not image_path.exists() and time.monotonic()<until:
            time.sleep(.02)
        with Image.open(image_path) as image:
            rgba=image.convert('RGBA')
            background_alpha=rgba.getpixel((left+24,110))[3]
            maximum=rgba.crop((left,16,right,180)).getchannel('A').getextrema()[1]
        assert 0<background_alpha<255,(index,background_alpha,frame)
        assert abs(maximum-background_alpha)<6,(index,maximum,background_alpha,frame)
        pixel_checks+=1
    assert pixel_checks>=1,capture_frames
    (output/'pause-timeline.json').write_text(json.dumps(frames,indent=1))

    # Reopening while paused restores the entire card and its original layout.
    ipc('presentHome','false');ipc('presentHome','true')
    reopened = wait(lambda s:not s['playing'] and s['progress']==1 and s['share']==1 and s['controls']==1 and not s['hidden'] and abs(s['slot']['width']-initial['slot']['width'])<2)
    assert reopened['title']==initial['title'],reopened
    assert abs(reopened['slot']['width']-initial['slot']['width'])<2,reopened
    ipc('toggle');wait(lambda s:s['playing'] and s['progress']==1)
    ipc('toggle')
    wait(lambda s:not s['playing'] and .05<s['progress']<.95)
    ipc('toggle')
    wait(lambda s:s['playing'] and s['progress']==1 and s['controls']==1 and not s['hidden'])

    # FloatingMusic fades all controls with its actual surface, then closes.
    ipc('floatPlayer','true')
    wait(lambda s:s['visible'] and s['progress']==1 and s['controls']==1,'fullFloatingState')
    ipc('toggle')
    float_mid = wait(lambda s:s['visible'] and .05<s['progress']<.95,'fullFloatingState')
    assert abs(float_mid['metadata']-float_mid['progress'])<.001,float_mid
    assert abs(float_mid['controls']-float_mid['progress'])<.001,float_mid
    wait(lambda s:not s['visible'] and not s['open'],'fullFloatingState')
    ipc('floatPlayer','true')
    float_reopened = wait(lambda s:s['visible'] and s['progress']==1 and s['controls']==1,'fullFloatingState')
    assert float_reopened['title']==initial['title'],float_reopened
    ipc('floatPlayer','false')
    ipc('toggle');wait(lambda s:s['playing'] and s['progress']==1)

    ipc('reduce');ipc('toggle')
    wait(lambda s:not s['playing'] and s['progress']==0 and s['hidden'])
    ipc('toggle');wait(lambda s:s['playing'] and s['progress']==1 and not s['hidden'])
    return dict(pauseMotionFrames=len(frames),nativeAlphaFrames=pixel_checks,wholeHomeFade=True,controlsAndBackgroundFade=True,
                homeDismissalAndReflow=True,constantWidthDuringFade=True,reflowAfterInvisible=True,manualPausedReopen=True,rapidReversal=True,
                floatingWholeSurface=True,floatingDismissal=True,floatingPausedReopen=True,reducedMotion=True)
