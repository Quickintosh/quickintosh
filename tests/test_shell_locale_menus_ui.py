"""Real menu models/actions and translated geometry on a private compositor/bus."""
from pathlib import Path
import argparse,json,os,re,signal,subprocess,tempfile,time

QML='''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.menubar as Menubar
import qs.ui.topbar.menubar.globalmenu as Global
import qs.ui.topbar.menubar.globalmenu.data as Data
import qs.rosa.services as Rosa
ShellRoot{
 id:qa
 property var results:[]
 property int clicked:0
 property bool show:false
 property var settingsObject:null
 Component{id:settingsComponent;ReviewSettings{}}
 property var target:({address:'0xabc',pid:4242})
 TestCase{id:pointer;when:false;name:'PrivateMenuLocalePointer'}
 Connections{target:MenuActions;function onCompleted(token,success,message){qa.results=qa.results.concat([{token:token,success:success,message:message}])}}
 PanelWindow{id:host;anchors{top:true;left:true;right:true}implicitHeight:32;color:'#1d334a'
  Global.GlobalMenuBar{id:header;anchors{left:parent.left;verticalCenter:parent.verticalCenter;leftMargin:20}availableWidth:host.width-40}
 }
 FloatingWindow{id:toolHost;title:'Locale Tool QA';visible:false;implicitWidth:640;implicitHeight:480;color:'#16181c';Loader{id:toolLoader;anchors.fill:parent;anchors.margins:20}}
 Global.PopupMenu{id:menu;opened:qa.show;xPos:20;yPos:40;onCloseRequested:qa.show=false}
 function closeMenus(){qa.show=false}
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 function inspectText(item,out){
  if(item.visible && item.opacity>0 && typeof item.text==='string' && item.text.length && item.font!==undefined){
   if(item.cursorPosition===undefined && (item.truncated || (item.contentWidth!==undefined && item.contentWidth>item.width+1 && item.wrapMode===Text.NoWrap && item.width>0)))out.push({text:item.text,width:item.width,painted:item.contentWidth,truncated:item.truncated || false})
  }
  if(!item.visible)return
  for(const child of item.children || [])inspectText(child,out)
 }
 function labels(item,out){
  if(item.objectName==='menubar-action-label' && item.visible)out.push({text:item.text,width:item.width,implicit:item.implicitWidth,truncated:item.truncated || false})
  for(const child of item.children || [])labels(child,out)
 }
 IpcHandler{target:'localeMenus'
  function focusRetention():bool{Global.GlobalMenuService.acceptWindowSnapshot({address:'0xabc',pid:4242});MenuCoordinator.claim(qa);Global.GlobalMenuService.acceptWindowSnapshot({});const retained=Global.GlobalMenuService.windowSnapshot.address==='0xabc';Global.GlobalMenuService.acceptWindowSnapshot({address:'0xdef',pid:4243});const changed=Global.GlobalMenuService.windowSnapshot.address==='0xdef';MenuCoordinator.release(qa);return retained && changed}
  function tool(name:string):void{qa.show=false;toolHost.visible=true;toolLoader.source=Quickshell.shellPath('island-shelf/'+name+'.qml')}
  function toolState():string{let clipped=[];qa.inspectText(toolHost.contentItem,clipped);return JSON.stringify({ready:toolLoader.status===Loader.Ready,clipped:clipped})}
  function closeTool():void{toolLoader.source='';toolHost.visible=false}
  function settings(page:string):void{qa.show=false;if(!qa.settingsObject)qa.settingsObject=settingsComponent.createObject(null);qa.settingsObject.visible=true;qa.settingsObject.navigate(page)}
  function closeSettings():void{if(qa.settingsObject)qa.settingsObject.visible=false}
  function settingsState():string{let clipped=[],texts=[];function collect(item){if(!item.visible)return;if(typeof item.text==='string' && item.text.length && item.font!==undefined)texts.push(item.text);for(const c of item.children || [])collect(c)}if(qa.settingsObject){qa.inspectText(qa.settingsObject.contentItem,clipped);collect(qa.settingsObject.contentItem)}return JSON.stringify({route:qa.settingsObject?.route || '',clipped:clipped,texts:texts})}
  function language(code:string):void{ShellConfig.options.general.language=code}
  function menuAt(kind:string,index:int):void{
   qa.show=false
   const groups=kind==='finder' ? Data.FinderMenus.menus:Global.GlobalMenuService.menusFor(kind)
   menu.items=groups[index].items;qa.show=true;menu.actionTarget=qa.target
  }
  function catalog(kind:string):string{return JSON.stringify(kind==='finder' ? Data.FinderMenus.menus:Global.GlobalMenuService.menusFor(kind))}
  function trigger(index:int):void{menu.actionTarget=qa.target;menu.trigger(menu.items[index])}
  function choose(label:string):void{
   let matches=[];qa.labels(menu.inspectionWindow.contentItem,matches)
   function lookup(item){if(item.objectName==='menubar-action-label' && item.text===label)return item;for(const child of item.children || []){const found=lookup(child);if(found)return found}return null}
   const item=lookup(menu.inspectionWindow.contentItem);if(item)pointer.mouseClick(item,item.width/2,item.height/2)
  }
  function action(label:string):void{qa.show=false;menu.actionTarget=qa.target;menu.trigger({label:label,mods:'CTRL',key:'C'})}
  function help(kind:string):void{qa.show=false;menu.trigger({helpAction:kind})}
  function fail():void{MenuActions.command(['xdg-open','https://fail.invalid'])}
  function disabled():void{menu.trigger({disabled:true,command:['xdg-open','https://must-not-open.invalid']})}
  function focusMenu():void{const win=menu.inspectionWindow;if(win)win.contentItem.Window.window.requestActivate()}
  function keyboardDown():void{const win=menu.inspectionWindow;if(win){pointer.parent=win.contentItem;pointer.mouseMove(win.contentItem,win.width-5,win.height-5);pointer.keyClick(Qt.Key_Down)}}
  function state():string{
   let rendered=[];if(menu.inspectionWindow)qa.labels(menu.inspectionWindow.contentItem,rendered)
   return JSON.stringify({headerIndex:qa.find(host.contentItem,'global-menubar')?.openIndex,lang:I18n.lang,ready:I18n.ready,rosa:Rosa.I18n.lang,clear:I18n.tr('Clear'),help:I18n.tr('Help'),opened:I18n.tr('Open','state'),actionOpen:I18n.tr('Open','action'),number:I18n.number(1234.5,1),files:[0,1,2].map(n=>I18n.plural('%1 file','%1 files',n).arg(n)),month:I18n.date(new Date(2026,11,10),'MMMM'),focus:String(menu.inspectionWindow?.contentItem.Window.window?.activeFocusItem),windowActive:menu.inspectionWindow?.contentItem.Window.window?.active,show:qa.show,keyboardIndex:menu.keyboardIndex,rendered:rendered,results:qa.results,pending:Object.keys(MenuActions.pending).length})
  }
 }
}'''

# The test supplies actual process return values and records all side effects.
# Production sources never know this shim exists; only this private PATH uses it.
SHIM='''#!/usr/bin/python3
import json,os,sys
from pathlib import Path
name=Path(sys.argv[0]).name;args=sys.argv[1:];root=Path(os.environ['HOME']);log=root/'actions.jsonl'
with log.open('a') as f:f.write(json.dumps([name,args])+'\\n')
if name=='hyprctl':
 if 'clients' in args:print('[{"address":"0xabc","pid":4242,"class":"kitty"}]')
 elif 'activewindow' in args:print('{"address":"0xabc","pid":4242,"class":"kitty"}')
 elif 'monitors' in args:print('[]')
 elif 'eval' in args:print('ok')
 else:print('[]')
elif name=='xdg-open' and any('fail.invalid' in x for x in args):sys.exit(1)
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['source','bundle','output']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--strict-fit',action='store_true');p.add_argument('--menu-categories',nargs='+',default=['finder','terminal']);p.add_argument('--pages',nargs='+');p.add_argument('--full-header',action='store_true');p.add_argument('--tools',action='store_true');p.add_argument('--wtype',default=os.environ.get('QI_TEST_WTYPE','wtype'));p.add_argument('--all-settings',action='store_true');p.add_argument('--settings',action='store_true');p.add_argument('--scales',nargs='+',type=float,default=[1,1.25,1.5,2]);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 wrapper=(a.bundle/'runtime/bin/quickintosh').read_text();imports={}
 for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH']:
  imports[key]=':'.join(re.sub(r'\$\{[^}]+\}','',v).strip(':') for v in re.findall(r'export '+key+r'="([^"\n]+)"',wrapper))
 qs='/nix/store/84llqjz63a7x3mb44hd5d289i42zayhc-quickshell-wrapped-0.3.1/bin/qs'
 with tempfile.TemporaryDirectory(prefix='qi-menu-locale-') as temp:
  root=Path(temp);runtime=root/'r';runtime.mkdir(mode=0o700);app=root/'app';app.mkdir();bin=root/'bin';bin.mkdir()
  for item in a.source.iterdir():
   if item.name!='shell.qml':(app/item.name).symlink_to(item)
  # Expose the real lazy popup to QA without changing production state/API.
  popup=app/'ui/topbar/menubar/globalmenu/PopupMenu.qml'
  for parent in reversed(popup.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  popup.unlink();text=(a.source/'ui/topbar/menubar/globalmenu/PopupMenu.qml').read_text()
  text=text.replace('    id: root','    id: root\n    property var inspectionWindow:null',1)
  text=text.replace('Component.onCompleted: panel.entered = true','Component.onCompleted:{panel.entered=true;root.inspectionWindow=panel}',1)
  popup.write_text(text)
  if a.full_header:
   bar=app/'ui/topbar/menubar/globalmenu/GlobalMenuBar.qml';content=bar.read_text();bar.unlink()
   if 'objectName:"global-menubar"' not in content:content=content.replace('    id: root','    id: root\n    objectName:"global-menubar"',1)
   if 'objectName:"global-menu-title"' not in content:content=content.replace('            id: menuLabel','            id: menuLabel\n            objectName:"global-menu-title"',1)
   if 'objectName:"global-menu-overflow"' not in content:content=content.replace('        id: overflowBtn','        id: overflowBtn\n        objectName:"global-menu-overflow"',1)
   bar.write_text(content)
  (app/'ReviewSettings.qml').write_text((a.source/'settings.qml').read_text())
  q=app/'qmldir';original=q.read_text();q.unlink();q.write_text(original+'\nReviewSettings ReviewSettings.qml\n')
  qml=QML
  if a.full_header:
   qml=qml.replace("Global.GlobalMenuBar{id:header;anchors{left:parent.left;verticalCenter:parent.verticalCenter;leftMargin:20}availableWidth:host.width-40}","Item{id:headerSlot;width:Math.min(fullHeader.implicitWidth,host.width*.42);height:32;clip:true;Menubar.MenuBar{id:fullHeader;anchors.fill:parent;Component.onCompleted:{ShellConfig.options.topbar.logoType='apple';ShellConfig.options.topbar.logoSize=28;if('availableWidth' in fullHeader)fullHeader.availableWidth=Qt.binding(()=>host.width*.42)}}}")
   qml=qml.replace("function state():string{", """function headerState():string{
   const bar=qa.find(host.contentItem,'global-menubar')
   const apple=qa.find(fullHeader,'menubar-apple-slot')
   const logo=qa.find(fullHeader,'menubar-apple-logo')
   function geometry(item){
    const p=item.mapToItem(headerSlot,0,0)
    return {x:p.x,y:p.y,width:item.width,height:item.height,bottom:p.y+item.height}
   }
   function highlight(item){
    return geometry(item.children.find(child=>child.active!==undefined && child.radius!==undefined))
   }
   let titles=[]
   for(const item of bar.children){
    if(item.visible && ['global-menu-title','global-menu-overflow'].includes(item.objectName))
     titles.push(Object.assign(geometry(item),{text:item.text,ink:item.contentWidth,background:highlight(item)}))
   }
   return JSON.stringify({width:bar.width,slot:headerSlot.width,slotHeight:headerSlot.height,
    headerHeight:fullHeader.height,apple:geometry(apple),capsule:highlight(apple),logo:geometry(logo),titles:titles})
  }
  function clickHeader(idx:int):void{
   const bar=qa.find(host.contentItem,'global-menubar')
   const title=bar.children.find(c=>c.visible && c.objectName==='global-menu-title' && c.index===idx)
   pointer.mouseClick(title,title.width/2,title.height/2)
  }
  function state():string{""")
  (app/'shell.qml').write_text(qml)
  for name in ['hyprctl','xdg-open','notify-send','gapplication','rice-file-manager','quickintosh']:
   f=bin/name;f.write_text(SHIM);f.chmod(0o755)
  e=dict(os.environ,**imports,HOME=temp,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=temp+'/config',XDG_CACHE_HOME=temp+'/cache',XDG_STATE_HOME=temp+'/state',XDG_DATA_HOME=temp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path='+temp+'/bus',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland',QT_QPA_PLATFORMTHEME='',HYPRLAND_INSTANCE_SIGNATURE='private-menu-test',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1',PATH=str(bin)+':'+os.environ['PATH'])
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','QT_SCALE_FACTOR']:e.pop(key,None)
  (root/'sway.conf').write_text('output * mode 1600x1000\nfor_window [title="^(Settings|Configurações|Configuración|Locale Tool QA)$"] floating enable\n');processes=[];report=[]
  try:
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address='+e['DBUS_SESSION_BUS_ADDRESS']],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);processes.append(bus);e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()
   with (a.output/'compositor.log').open('w') as f:sw=subprocess.Popen(['/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway','-c',str(root/'sway.conf')],env=e,stdout=f,stderr=f);processes.append(sw)
   for _ in range(100):
    sockets=[s for s in runtime.glob('wayland-*') if s.is_socket()]
    if sockets:break
    assert sw.poll() is None;time.sleep(.1)
   assert sockets;e['WAYLAND_DISPLAY']=sockets[0].name
   # Keep the private seat's keyboard capability present across synthetic key
   # bursts. Otherwise a headless seat drops focus as each virtual device exits.
   keeper=subprocess.Popen([a.wtype,'-s','600000'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);processes.append(keeper);time.sleep(.2)
   for scale in a.scales:
    e['QT_SCALE_FACTOR']=str(scale);log=a.output/f'qml-{scale}.log'
    with log.open('w') as f:proc=subprocess.Popen([qs,'-p',str(app)],env=e,stdout=f,stderr=f,start_new_session=True);processes.append(proc)
    def ipc(method,*args):return subprocess.check_output([qs,'-p',str(app),'ipc','call','localeMenus',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5).strip()
    def wait(predicate):
     until=time.monotonic()+15;last={}
     while time.monotonic()<until:
      assert proc.poll() is None,log.read_text()[-5000:]
      try:
       last=json.loads(ipc('state'))
       if predicate(last):return last
      except (ValueError,subprocess.SubprocessError):pass
      time.sleep(.08)
     raise AssertionError(last)
    wait(lambda s:s['ready']);assert ipc('focusRetention')=='true'
    for lang,help,clear in [('en','Help','Clear'),('pt_BR','Ajuda','Limpar'),('es','Ayuda','Limpiar')]:
     ipc('language',lang);s=wait(lambda s:s['lang']==lang and s['rosa']==lang);assert (s['help'],s['clear'])==(help,clear),s
     if a.full_header:
      h=json.loads(ipc('headerState'));assert h['width']>20 and h['slot']>h['width'] and len(h['titles'])>0,h
      assert h['slotHeight']==h['headerHeight']==32,h
      assert h['apple']['y']>=0 and h['apple']['bottom']<=32,h
      assert h['logo']['y']>=0 and h['logo']['bottom']<=32,h
      assert h['logo']['height']==28,h
      assert h['capsule']['width']==46 and h['logo']['y']==2,h
      for bg in [h['capsule']]+[t['background'] for t in h['titles']]:
       assert bg['y']==4 and bg['bottom']==28,bg
      for title in h['titles']:
       bg=title['background']
       assert bg['width']==title['width'] and bg['x']==title['x'],title
       assert bg['width']>=title['ink']+15,title
      assert all(t['y']>=0 and t['bottom']<=32 and t['height']==32 for t in h['titles']),h
      subprocess.run(['grim',str(a.output/f'{lang}-{scale}-full-header.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      for idx,t in enumerate(h['titles']):
       if idx and t['text'] not in ('Visualizar','Janela'):continue
       ipc('clickHeader',idx)
       wait(lambda s:s['headerIndex']==idx)
       time.sleep(.25)
       subprocess.run(['grim',str(a.output/f'{lang}-{scale}-full-header-open-{idx}.png')],env=e,check=True,timeout=8)
       subprocess.run([a.wtype,'-s','100','-k','Escape'],env=e,check=True,timeout=5)
       wait(lambda s:s['headerIndex']==-1)
     assert s['files']=={'en':['0 files','1 file','2 files'],'pt_BR':['0 arquivos','1 arquivo','2 arquivos'],'es':['0 archivos','1 archivo','2 archivos']}[lang],s
     assert s['month']=={'en':'December','pt_BR':'dezembro','es':'diciembre'}[lang],s
     assert s['number']=={'en':'1,234.5','pt_BR':'1.234,5','es':'1234,5'}[lang],s
     for kind in a.menu_categories:
      catalog=json.loads(ipc('catalog',kind))
      for i,group in enumerate(catalog):
       ipc('menuAt',kind,i);time.sleep(.18);s=wait(lambda s:s['show'] and s['rendered']);s.update(scale=scale,kind=kind,index=i,lang=lang);report.append(s)
       if any(not item.get('separator') and not item.get('disabled') for item in group['items']):
        ipc('focusMenu');time.sleep(.12);subprocess.run([a.wtype,'-s','150','-k','Down','-s','100'],env=e,check=True,timeout=5);s=wait(lambda s:s['keyboardIndex']>=0)
       for label in s['rendered']:
        assert not label['truncated'] and label['implicit']<=label['width']+.5,(lang,scale,kind,i,label)
       if i in [1,len(catalog)-1]:subprocess.run(['grim',str(a.output/f'{lang}-{scale}-{kind}-{i}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
     helpGroup=json.loads(ipc('catalog','finder'))[-1];ipc('menuAt','finder',5);time.sleep(.12)
     before=len(wait(lambda s:True)['results']);ipc('choose',helpGroup['items'][-1]['label']);wait(lambda s:len(s['results'])>before and not s['show'])
     if a.tools:
      for name in ['ShelfCalendar','TranslateShelf','TerminalShelf','NavigationSettings','IconSettings','ClipboardShelf']:
       ipc('tool',name);time.sleep(.3);tool=json.loads(ipc('toolState'));assert tool['ready'],(name,tool);report.append(dict(tool,route=name,lang=lang,scale=scale,kind='tool'))
       if name in ['TranslateShelf','TerminalShelf']:subprocess.run(['grim',str(a.output/f'{lang}-{scale}-tool-{name}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      ipc('closeTool');time.sleep(.1)
     if a.settings or a.all_settings:
      pages=a.pages or ([row['id'] for row in json.loads((a.source/'settingsapp/catalog.json').read_text())] if a.all_settings else ['general','appearance','desktop','displays','widgets','spotlight','ai','language','account','datetime','updates','sharing','focus','shortcuts','keyboard','accessibility'])
      for page in pages:
       ipc('settings',page);time.sleep(.45)
       settings=json.loads(ipc('settingsState'))
       forbidden={'pt_BR':['Local Account','Not checked','Not available'],'es':['Profile','Microphone','Increase Contrast','Automatic Time','Preferred Language','Keyboard','Show Dock','From','Repeat','Not available','Not checked','Moniteurs','Général']}
       assert not [t for t in settings.get('texts',[]) if t in forbidden.get(lang,[])],(lang,page,settings.get('texts'))
       report.append(dict(settings,lang=lang,scale=scale,kind='settings'));(a.output/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
       if page in ['general','appearance','desktop']:subprocess.run(['grim',str(a.output/f'{lang}-{scale}-settings-{page}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      ipc('closeSettings');time.sleep(.15)
    # Real PopupMenu -> singleton -> Python subprocess -> addressed command.
    start=len(wait(lambda s:True)['results']);ipc('action','copy');s=wait(lambda s:len(s['results'])>start);assert s['results'][-1]['success'],s
    start=len(s['results']);ipc('fail');s=wait(lambda s:len(s['results'])>start);assert not s['results'][-1]['success'],s
    start=len(wait(lambda s:True)['results']);ipc('help','quickintosh');wait(lambda s:len(s['results'])>start)
    before=len((root/'actions.jsonl').read_text().splitlines());ipc('disabled');time.sleep(.15)
    actions=[json.loads(l) for l in (root/'actions.jsonl').read_text().splitlines()]
    assert not any('must-not-open.invalid' in str(x) for x in actions)
    assert any(x[0]=='hyprctl' and 'send_shortcut' in str(x[1]) for x in actions)
    urls=[x[1][0] for x in actions if x[0]=='xdg-open' and x[1]]
    assert all('help:' not in u for u in urls)
    assert 'https://github.com/Quickintosh/quickintosh/tree/main/modules/quickintosh/finder' in urls,urls
    assert 'https://github.com/Quickintosh/quickintosh' in urls,urls
    os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=8);processes.remove(proc)
    errors=[l for l in log.read_text().splitlines() if any(x in l for x in ['ReferenceError','TypeError','Cannot assign','is not a type','Binding loop'])];assert not errors,errors[:20]
   (a.output/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
   if a.strict_fit:assert not [(r.get('lang'),r.get('scale'),r.get('route'),r['clipped']) for r in report if r.get('clipped')]
   print('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales',a.scales)
  finally:
   for proc in reversed(processes):
    if proc.poll() is None:
     if proc.args and str(proc.args[0])==qs:os.killpg(proc.pid,signal.SIGTERM)
     else:proc.terminate()
     try:proc.wait(timeout=8)
     except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
