"""Exercise compiled event/task forms and SQLite changes in a private calendar."""
from pathlib import Path
import argparse,json,os,sqlite3,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--overlay',type=Path);p.add_argument('--scale',default='1');p.add_argument('--edges-only',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-review-calendar-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  if a.overlay:
   folder=root/'island-shelf';original=folder.resolve();folder.unlink();folder.mkdir()
   for item in original.iterdir():(folder/item.name).symlink_to(item)
   for name in ['ShelfCalendar.qml','calendar_store.py','ShelfIcon.qml']:
    target=folder/name;target.unlink();target.write_bytes((a.overlay/name).read_bytes())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import "island-shelf" as Shelf
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 Shelf.ShelfCalendar {
  id:compactAgenda
  today:new Date(2026,11,8)
  visible:false
 }
 TestCase{id:pointer;when:false;name:'CalendarPointer'}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}WlrLayershell.layer:WlrLayer.Background;color:'#102030';mask:Region{}
 exclusionMode:ExclusionMode.Ignore
 Rectangle{anchors.fill:parent;gradient:Gradient{orientation:Gradient.Horizontal;GradientStop{position:0;color:'#dfedf0'}GradientStop{position:.49;color:'#b9dce2'}GradientStop{position:.5;color:'#11202e'}GradientStop{position:1;color:'#05111b'}}}}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{IslandConfig.setStyle('shelfLowBatteryBlack',false);ShellConfig.options.performance.glassEnabled=true;panel.detailWidget='calendar';panel.selectPage(13)}
 function find(item,test){if(!item)return null;if(test(item))return item;for(const child of item.children || []){const found=find(child,test);if(found)return found}return null}
 function named(name){return find(calendar(),item=>item.objectName===name)}
 function calendar(){return find(panel.contentItem,item=>item.objectName==='shelf-calendar' && item.detailView)}
 function click(item){pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 IpcHandler{target:'calendarQA'
  function state():string{const item=calendar();if(!item)return '{}';const highlight=find(item,child=>child.objectName==='calendar-day-highlight' && child.parent.selected),previous=find(named('calendar-previous-month'),child=>child.objectName==='generated-icon-image');const field=named('calendar-quick-task'),p=field.mapToItem(item,0,0);let clips=[],parent=field.parent;while(parent){if(parent.clip){const q=field.mapToItem(parent,0,0);clips.push({name:parent.objectName,x:q.x,y:q.y,width:parent.width,height:parent.height,remaining:parent.height-q.y-field.height})}parent=parent.parent}return JSON.stringify({glassEnabled:RenderingState.glassEnabled,lowBatteryMaterial:ShelfState.lowBatteryMaterial,material:IslandConfig.s('shelfMaterial'),field:{x:p.x,y:p.y,width:field.width,height:field.height,background:{x:field.background.x,y:field.background.y,width:field.background.width,height:field.background.height,radius:field.background.radius},clips:clips},highlight:highlight ? {width:highlight.width,height:highlight.height,radius:highlight.radius}:null,previousRotation:previous?.rotation,gridHeight:named('calendar-month-grid').height,dayHeight:highlight?.parent.height,detail:item.detailView,editing:item.editing,error:item.error,entries:item.localEntries,lists:item.lists,day:item.isoDay,month:Qt.formatDate(item.monthDate,'yyyy-MM'),listMode:item.listMode,quick:named('calendar-quick-task').text,visible:item.upcoming,height:item.height})}
  function compactDates():string {
   const event={title:'Ongoing',kind:'event',day:'2026-12-07',end_day:'2026-12-09'}
   const task={title:'Overdue',kind:'task',day:'2026-12-06',completed:false}
   compactAgenda.localEntries=[event,task,Object.assign({},event,{title:'Finished',end_day:'2026-12-07'}),Object.assign({},task,{title:'Completed',completed:true})]
   return JSON.stringify(compactAgenda.upcoming.filter(item=>!item.external).map(item=>item.title))
  }
  function edgeCase(material:string,six:bool):void{IslandConfig.setStyle('shelfMaterial',material);calendar().monthDate=new Date(2026,six ? 2:0,1);calendar().selectedDay=calendar().monthDate}
  function fieldPixels(path:string):void{const field=named('calendar-quick-task');field.grabToImage(result=>result.saveToFile(path+'-field.png'));calendar().grabToImage(result=>result.saveToFile(path+'-calendar.png'));panel.contentItem.grabToImage(result=>result.saveToFile(path+'-window.png'))}
  function click(name:string):void{const item=named(name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function deleteLabel():string{return named('calendar-delete').text}
  function fields(title:string,kind:int):void{named('calendar-title').text=title;named('calendar-kind').currentIndex=kind;named('calendar-notes').text='Temporary private calendar review'}
  function editFirst():void{const item=find(calendar(),child=>child.modelData?.id===calendar().localEntries[0]?.id && child.labelColor!==undefined);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function input(name:string,value:string):void{named(name).text=value}
  function completeTask():void{const button=find(calendar(),child=>child.accessibleLabel==='Toggle task completion' && child.visible);pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_SCALE_FACTOR=a.scale);e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  records={}
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','calendarQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if last and predicate(last):return last
     except (KeyError,ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+(a.output/'qml.log').read_text()[-4000:])
   def still():
    # The panel still grows after its content appears.
    last=None;end=time.monotonic()+10
    while (now:=ipc('state'))!=last:
     assert time.monotonic()<end,'The panel never stands still: '+now
     last=now;time.sleep(.15)
   def form():
    # A click on a moving button is lost.
    wait(lambda s:s['editing']);still()
   def capture(name):
    time.sleep(.4);still();records[name]=json.loads(ipc('state'));
    if not records[name]['editing'] and not records[name]['listMode']:
     field=records[name]['field'];assert all(c['remaining']>=-.1 and c['x']>=-.1 and c['x']+field['width']<=c['width']+.1 for c in field['clips']),field
    subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   wait(lambda s:s['detail'] and len(s['lists'])==1 and s['height']);still();state=json.loads(ipc('state'));assert 200<=state['height']<=310,state;assert state['previousRotation']==180 and state['highlight']['width']==state['highlight']['height'] and state['highlight']['radius']==state['highlight']['width']/2,state;day=26+2+4 # The circle, a gap and the dot of a day with events.
   assert state['dayHeight']==day and state['gridHeight']<=16+6*(day+4),state;capture('initial');ipc('fieldPixels',str(a.output/'initial'));time.sleep(.2);(a.output/'initial-geometry.json').write_text(json.dumps(state,indent=2))
   assert json.loads(ipc('compactDates'))==['Ongoing','Overdue']
   if a.edges_only:
    for material in ['black','glass','dynamic']:
     for six in [False,True]:
      ipc('edgeCase',material,str(six).lower());time.sleep(.5);state=wait(lambda s:s['material']==material);assert state['glassEnabled'] and not state['lowBatteryMaterial'],state;capture(material+('-six-weeks' if six else '-five-weeks'));ipc('fieldPixels',str(a.output/(material+('-six-weeks' if six else '-five-weeks'))))
    time.sleep(.3);assert not any(term in (a.output/'qml.log').read_text() for term in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']),(a.output/'qml.log').read_text()[-4000:];(a.output/'states.json').write_text(json.dumps(records,indent=2));print('PASS calendar edge containment, five/six week months, three materials, Qt scale '+a.scale);return
   ipc('click','calendar-add');form();ipc('fields','Design sync','0');capture('event-form');ipc('click','calendar-save');state=wait(lambda s:len(s['entries'])==1 and not s['editing']);assert state['entries'][0]['title']=='Design sync';capture('event-created')
   ipc('editFirst');form();ipc('fields','Design review','0');ipc('click','calendar-save');wait(lambda s:s['entries'][0]['title']=='Design review' and not s['editing']);capture('event-edited')
   ipc('click','calendar-add');form();ipc('fields','Read documentation','1');ipc('click','calendar-save');wait(lambda s:len(s['entries'])==2 and not s['editing']);ipc('completeTask');wait(lambda s:any(item['kind']=='task' and item['completed'] for item in s['entries']));capture('task-completed')
   ipc('editFirst');form();ipc('click','calendar-delete');time.sleep(.15);assert 'Confirm' in ipc('deleteLabel');assert len(json.loads(ipc('state'))['entries'])==2;ipc('click','calendar-delete');wait(lambda s:len(s['entries'])==1 and not s['editing']);capture('event-deleted')
   database=Path(tmp)/'.local/state/quickintosh/island-shelf/calendar.sqlite';connection=sqlite3.connect(database);assert connection.execute('SELECT title,completed FROM entries').fetchall()==[('Read documentation',1)];connection.close()
   ipc('click','calendar-lists');wait(lambda s:s['listMode']);ipc('input','calendar-list-name','Work');ipc('click','calendar-list-add');wait(lambda s:len(s['lists'])==2);capture('lists-created')
   ipc('click','calendar-lists-close');wait(lambda s:not s['listMode']);ipc('input','calendar-quick-task','Read tomorrow @Work');ipc('click','calendar-capture');state=wait(lambda s:len(s['entries'])==2 and not s['quick']);task=next(x for x in state['entries'] if x['title']=='Read');assert task['list_name']=='Work' and state['day']==task['day'];capture('quick-task-created')
   ipc('click','calendar-lists');wait(lambda s:s['listMode']);ipc('click','calendar-list-toggle-Work');wait(lambda s:len(s['entries'])==1 and not next(x for x in s['lists'] if x['name']=='Work')['visible']);capture('list-hidden');ipc('click','calendar-list-toggle-Work');wait(lambda s:len(s['entries'])==2);ipc('click','calendar-lists-close');wait(lambda s:not s['listMode'])
   ipc('input','calendar-quick-task','Read @missing');ipc('click','calendar-capture');state=wait(lambda s:bool(s['error']));assert state['quick']=='Read @missing' and len(state['entries'])==2;capture('quick-task-error')
   ipc('input','calendar-quick-task','Ler hoje @Personal');ipc('click','calendar-capture');state=wait(lambda s:not s['error'] and len(s['entries'])==3 and not s['quick']);assert any(x['title']=='Ler' and x['day']==state['day'] for x in state['entries']);capture('quick-task-recovered')
   original=state['month'];ipc('click','calendar-next-month');wait(lambda s:s['month']!=original);ipc('click','calendar-previous-month');wait(lambda s:s['month']==original);ipc('click','calendar-day-1');wait(lambda s:s['day']==original+'-01');capture('selected-day')
   connection=sqlite3.connect(database);assert connection.execute('SELECT COUNT(*) FROM entries').fetchone()[0]==3;connection.close()
   text=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in text,text[-4000:]
   (a.output/'states.json').write_text(json.dumps(records,indent=2)+'\n');print('PASS real calendar event create/edit/confirmed-delete, task completion and SQLite persistence; actual list creation/visibility, quick capture/error recovery and month/day navigation')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
