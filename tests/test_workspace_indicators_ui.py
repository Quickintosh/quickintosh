"""Exercise compiled workspace PNGs, geometry, state and pointer targets privately."""
import test_shell_locale_menus_ui as menus

menus.QML=menus.QML.replace('import qs.services','import "island-shelf" as Shelf\nimport qs.components.glass\nimport qs.services',1)
menus.QML=menus.QML.replace(' id:qa',''' id:qa
 property var chosen:[]
 property var workspaceRows:[{id:1,name:'1',count:1},{id:3,name:'3',count:1},{id:9,name:'9',count:1},{id:1000000,name:'gaming',count:1}]
 FloatingWindow{id:workspaceHost;visible:true;implicitWidth:300;implicitHeight:100;color:'#33485a';title:'Workspace indicator QA'
  Shelf.WorkspaceIndicators{id:selector;anchors.centerIn:parent;output:({name:"DP-1"});workspaces:qa.workspaceRows
   Component.onCompleted:consumeWorkspaceEvent("workspacev2","9,9","DP-1")
   function activate(entry){qa.chosen=qa.chosen.concat([entry.target]);consumeWorkspaceEvent("workspacev2",(entry.id || "")+","+entry.name,"DP-1")}
  }
 }
''',1)
menus.QML=menus.QML.replace("  function focusRetention()",'''  function workspaceRace():bool{
   const saved=qa.workspaceRows
   qa.workspaceRows=[{id:1,name:'1',count:1},{id:3,name:'3',count:1},{id:5,name:'5',count:1}]
   for(const id of [2,9,1,2,9,2]){
    selector.consumeWorkspaceEvent('workspacev2',id+','+id,'DP-1')
    GlassTracker.monitorSnapshots=[{name:'DP-1',activeWorkspace:{id:1,name:'1'}}]
    selector.publishInventory()
    const active=selector.entries.filter(row=>row.active)
    if(active.length!==1 || active[0].target!==id)return false
    if(id!==9 && selector.entries.some(row=>row.target===9))return false
   }
   selector.consumeWorkspaceEvent('focusedmon','HDMI-A-1,7','HDMI-A-1')
   if(selector.current.id!==2)return false
   selector.consumeWorkspaceEvent('activespecialv2','-99,special:left,DP-1','DP-1')
   if(selector.current.id!==2)return false
   qa.workspaceRows=saved;selector.consumeWorkspaceEvent('workspacev2','9,9','DP-1')
   return true
  }
  function workspaceState():string{
   const dots=[]
   function collect(item){if(item.objectName==='workspace-dot-png')dots.push({width:item.width,status:item.ready ? 1:0,center:item.centerSize,rim:item.rimSize,source:'layered-png',x:item.mapToItem(workspaceHost.contentItem,0,0).x});for(const c of item.children || [])collect(c)}collect(selector)
   return JSON.stringify({entries:selector.entries,dots:dots,chosen:qa.chosen,opacity:selector.opacity,enabled:selector.enabled,defaultEnabled:Rosa.IslandConfig.s('workspaceIndicators'),oldDesk:Rosa.IslandConfig.on('desk')})
  }
  function workspaceClick(key:string):void{const button=qa.find(selector,'workspace-'+key);pointer.mouseClick(button,button.width/2,button.height/2)}
  function workspaceCompact(value:bool):void{selector.compact=value}
  function workspaceBackground(value:string):void{workspaceHost.color=value}
  function hoverWorkspace(key:string):void{const row=qa.find(selector,'workspace-'+key);pointer.mouseMove(row,row.width/2,row.height/2)}
  function tooltipState(key:string):string{const row=qa.find(selector,'workspace-'+key),tip=row.workspaceTip;return JSON.stringify({opened:tip.opened,text:tip.text,width:tip.width,height:tip.height,popupType:tip.popupType,rowX:row.mapToItem(workspaceHost.contentItem,0,0).x,rowWidth:row.width,tipX:tip.x,parentWidth:tip.parent.width,windowX:workspaceHost.x})}
  function settingExists():bool{return qa.find(qa.settingsObject?.contentItem,'island-workspace-setting')!==null}
  function workspaceSetting(value:bool):void{Rosa.IslandConfig.setStyle('workspaceIndicators',value)}
  function revealSetting():void{const row=qa.find(qa.settingsObject?.contentItem,'island-workspace-setting');let ancestor=row?.parent;while(ancestor){if(ancestor.contentY!==undefined && ancestor.contentItem){const y=row.mapToItem(ancestor.contentItem,0,0).y;ancestor.contentY=Math.max(0,Math.min(ancestor.contentHeight-ancestor.height,y-40));return}ancestor=ancestor.parent}}
  function clickSetting():void{const row=qa.find(qa.settingsObject?.contentItem,'island-workspace-setting');pointer.mouseClick(row,row.width-30,row.height/2)}
  function focusRetention()''',1)

# Keep all existing real menu/locale checks; add pointer + PNG/fade checks before
# the final integration assertions inside that same isolated compositor.
from pathlib import Path
import inspect
source=inspect.getsource(menus.main)
anchor='    # Real PopupMenu -> singleton -> Python subprocess -> addressed command.'
checks='''    # A page asked for before the preferences have loaded is dropped for the last one.
    until=time.monotonic()+15
    while True:
     ipc('settings','island');time.sleep(.5)
     if ipc('settingExists')=='true':break
     assert time.monotonic()<until,ipc('settingsState')[:1500]
    ipc('revealSetting');time.sleep(.15)
    subprocess.run(['grim',str(a.output/f'workspace-setting-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    assert ipc('workspaceRace')=='true';time.sleep(.3)
    ws=json.loads(ipc('workspaceState'));assert not ws['defaultEnabled'] and not ws['oldDesk'],ws
    assert [x['target'] for x in ws['entries']]==['name:gaming',1,3,9],ws
    assert len(ws['dots'])==4 and all(x['status']==1 and x['rim']-x['center']==2 for x in ws['dots']),ws
    assert [round(x['width']) for x in ws['dots']]==[7,7,7,8],ws
    ipc('workspaceClick','9');ipc('workspaceClick','gaming');time.sleep(.25)
    ws=json.loads(ipc('workspaceState'));assert ws['chosen']==[9,'name:gaming'],ws
    assert [round(x['width']) for x in ws['dots']]==[8,7,7,7],ws
    ipc('closeSettings');time.sleep(.2)
    subprocess.run(['grim',str(a.output/f'workspace-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    for color,name in [('#efefef','light'),('#101010','dark')]:
     ipc('workspaceBackground',color);time.sleep(.12)
     subprocess.run(['grim',str(a.output/f'workspace-{scale}-{name}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    ipc('workspaceBackground','#33485a')
    ipc('hoverWorkspace','3');time.sleep(.7)
    tip=json.loads(ipc('tooltipState','3'));assert tip['opened'] and tip['text']=='3' and tip['width']>=30 and tip['height']==24 and abs(tip['tipX']-(tip['rowWidth']-tip['width'])/2)<=1,tip
    (a.output/f'tooltip-{scale}.json').write_text(json.dumps(tip,indent=1))
    subprocess.run(['grim',str(a.output/f'workspace-number-tooltip-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    ipc('workspaceCompact','false');time.sleep(.3);ws=json.loads(ipc('workspaceState'));assert ws['opacity']<.005 and not ws['enabled'],ws
    assert not json.loads(ipc('tooltipState','3'))['opened']
    ipc('workspaceCompact','true');time.sleep(.3);assert json.loads(ipc('workspaceState'))['opacity']>.995
    ipc('settings','island');time.sleep(.4);ipc('revealSetting');time.sleep(.15)
    ipc('clickSetting');time.sleep(.6)
    saved=json.loads((root/'.config/quickintosh/rosa/island.json').read_text());assert saved['style']['workspaceIndicators'] is True,saved
    ipc('workspaceSetting','false');time.sleep(.6)
    (a.output/f'workspace-{scale}.json').write_text(json.dumps(ws,indent=1))
'''
assert anchor in source
fixture="""  folder=app/'island-shelf';original=folder.resolve();folder.unlink();folder.mkdir()
  for child in original.iterdir():(folder/child.name).symlink_to(child)
  widget=folder/'WorkspaceIndicators.qml';content=widget.read_text();widget.unlink()
  widget.write_text(content.replace('readonly property var current:', 'property var current:').replace('readonly property var workspaces:', 'property var workspaces:'))
"""
source=source.replace("  (app/'shell.qml').write_text(qml)",fixture+"  (app/'shell.qml').write_text(qml)")
source=source.replace("if page in ['general','appearance','desktop']:","if page in ['general','appearance','desktop','island']:")
exec(source.replace(anchor,checks+anchor),menus.__dict__)
if __name__=='__main__':menus.main()
