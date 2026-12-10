"""Keep real Home/FloatingMusic surfaces intact throughout playback pauses."""
import json
import time

HOST_QML = '''
 PanelWindow { id:homeWindow; anchors{bottom:true;left:true} implicitWidth:1100;implicitHeight:290;color:'#142a32'
  Shelf.ShelfHome{id:home;anchors.fill:parent;anchors.margins:16;slots:['media','calendar','none','none']}
 }
 Component.onCompleted:{Rosa.IslandConfig.setStyle('shelfWidgetCards',true);Rosa.IslandConfig.setStyle('shelfWeight1',1);Rosa.IslandConfig.setStyle('shelfWeight2',1)}
 function effectiveOpacity(item){if(!item)return 0;let value=1;for(let node=item;node;node=node.parent){if(node.opacity!==undefined)value*=node.opacity;if(node.visible===false)return 0}return value}
 function homeState(){
  const slot=named(home,'home-slot-0'),other=named(home,'home-slot-1'),card=named(slot,'home-widget-content')?.item
  return {playing:MprisState.isPlaying,slot:{visible:slot?.visible,width:slot?.width,x:slot?.x,opacity:slot?.opacity},other:{width:other?.width,x:other?.x},
   metadata:effectiveOpacity(named(card,'player-metadata')),controls:effectiveOpacity(named(card,'player-toggle-playing')),title:String(named(card,'player-title-text')?.text || ''),cards:Rosa.IslandConfig.s('shelfWidgetCards')}
 }
 Timer{interval:16;repeat:true;running:qa.capturing;onTriggered:qa.frames=qa.frames.concat([qa.homeState()])}
'''
IPC_QML = '''
  function configureHome():void{Rosa.IslandConfig.setStyle('shelfWidgetCards',true);Rosa.IslandConfig.setStyle('shelfWeight1',1);Rosa.IslandConfig.setStyle('shelfWeight2',1)}
  function homeState():string{return JSON.stringify(qa.homeState())}
  function resetFrames():void{qa.frames=[]}
  function frames():string{return JSON.stringify(qa.frames)}
  function grabHome(path:string):void{home.grabToImage(result=>result.saveToFile(path))}
  function fullFloatingState():string{return JSON.stringify({visible:floating.visible,open:ShelfState.playerOpen,metadata:qa.effectiveOpacity(named(floating.contentItem,'player-metadata')),controls:qa.effectiveOpacity(named(floating.contentItem,'player-toggle-playing')),title:String(named(floating.contentItem,'player-title-text')?.text || '')})}
'''

def run_pause_qa(ipc, output):
    def wait(predicate, method='homeState'):
        end=time.monotonic()+10
        while time.monotonic()<end:
            last=json.loads(ipc(method))
            if predicate(last):return last
            time.sleep(.03)
        raise AssertionError(last)
    ipc('configureHome')
    initial=wait(lambda s:s['playing'] and s['controls']==s['metadata']==1 and s['title'])
    ipc('grabHome',str(output/'playing.png'))
    ipc('resetFrames');ipc('capture','true');ipc('toggle')
    wait(lambda s:not s['playing'])
    time.sleep(1.3)
    ipc('capture','false')
    frames=json.loads(ipc('frames'));assert len(frames)>10,frames
    for frame in frames:
        assert frame['slot']['visible'] and frame['slot']['opacity']==frame['metadata']==frame['controls']==1,frame
        assert frame['title']==initial['title'],frame
        for group in ['slot','other']:
            for key in ['width','x']:assert abs(frame[group][key]-initial[group][key])<1,(initial,frame)
    (output/'pause-timeline.json').write_text(json.dumps(frames,indent=1))
    ipc('grabHome',str(output/'paused.png'))
    ipc('floatPlayer','true')
    wait(lambda s:s['visible'] and s['open'] and s['metadata']==s['controls']==1,'fullFloatingState')
    time.sleep(1.2)
    floating=json.loads(ipc('fullFloatingState'))
    assert floating['visible'] and floating['open'] and floating['metadata']==floating['controls']==1,floating
    assert floating['title']==initial['title'],floating
    ipc('toggle');wait(lambda s:s['playing'])
    ipc('toggle');wait(lambda s:not s['playing'])
    ipc('toggle');wait(lambda s:s['playing'] and s['metadata']==s['controls']==1)
    ipc('floatPlayer','false');wait(lambda s:not s['visible'] and not s['open'],'fullFloatingState')
    ipc('reduce');ipc('toggle');wait(lambda s:not s['playing'] and s['metadata']==s['controls']==1)
    time.sleep(.4);assert json.loads(ipc('homeState'))['slot']['visible']
    ipc('toggle');wait(lambda s:s['playing'])
    return dict(pausedHomeRetained=True,layoutUnchangedOnPause=True,floatingRetainedOnPause=True,resumeRetainsMetadata=True,manualCloseWorks=True,reducedMotionPauseRetained=True,pauseFrames=len(frames))
