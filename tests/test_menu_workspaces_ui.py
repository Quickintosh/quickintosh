"""Test the compiled menu strip using the private Sway/DBus menu harness."""
import inspect
import test_shell_locale_menus_ui as menus

menus.QML = menus.QML.replace("import QtTest", '''import QtTest
import "island-shelf" as Shelf''').replace(" id:qa", """ id:qa
 FloatingWindow {
  id:demo
  implicitWidth:460;implicitHeight:128;color:"#304054";visible:true
  Shelf.MenuWorkspaces {id:strip;anchors.centerIn:parent;preview:true}
 }
""", 1).replace("  function focusRetention()", """  function enableBar(provider:string, notch:bool, enabled:bool):bool{
   ShellConfig.options.topbar.islandProvider=provider
   ShellConfig.options.topbar.notchVisible=notch
   Rosa.IslandConfig.setStyle("enabled",enabled)
   ShellConfig.options.topbar.showWorkspaceManager=true
   return MenuBarMetrics.showWorkspaceManager
  }
  function configureBar(mode:int, custom:string):void{
   const panel=qa.settingsObject.contentItem
   qa.find(panel,"menu-workspace-color-mode").picked(mode)
   qa.find(panel,"menu-workspace-custom-color").picked(custom)
  }
  function islandSwitch(enable:bool):void{
   qa.find(qa.settingsObject.contentItem,"menu-island-setting").toggled(enable)
  }
  function barState():string{
   const buttons=[1,2,3,4].map(i=>qa.find(strip,'menu-workspace-'+i))
   const setting=qa.find(qa.settingsObject?.contentItem,'menu-workspace-setting')
   const preview=qa.find(qa.settingsObject?.contentItem,'menu-workspace-preview')
   const picker=qa.find(qa.settingsObject?.contentItem,'menu-workspace-custom-color')
   const island=qa.find(qa.settingsObject?.contentItem,'menu-island-setting')
   return JSON.stringify({ink:String(preview?.ink),stripInk:String(strip.ink),picker:picker?.visible,
     grouped:island?.parent===qa.find(qa.settingsObject?.contentItem,'menubar-volume-visibility')?.parent,
     island:island?.checked,provider:ShellConfig.options.topbar.islandProvider,
     mode:strip.colorMode,selected:strip.previewIndex,widths:buttons.map(b=>b.width),labels:strip.numbered,
     shown:MenuBarMetrics.showWorkspaceManager,allowed:setting?.enabled,label:setting?.text,checked:setting?.checked})
  }
  function barClick(i:int):void{
   const b=qa.find(strip,'menu-workspace-'+i)
   pointer.mouseClick(b,b.width/2,b.height/2)
  }
  function barHover(i:int):void{
   strip.numbered=false
   const b=qa.find(strip,'menu-workspace-'+i)
   pointer.mouseMove(b,b.width/2,b.height/2)
  }
  function focusRetention()""",1)

source=inspect.getsource(menus.main)
anchor="    # Real PopupMenu -> singleton -> Python subprocess -> addressed command."
assert anchor in source
checks="""    ipc('language','pt_BR');time.sleep(.2)
    ipc('settings','general');time.sleep(.6);ipc('settings','menubar');time.sleep(.6)
    def bar():return json.loads(ipc('barState'))
    settings=json.loads(ipc('settingsState'))
    assert settings['route']=='menubar' and not settings['clipped'],settings['clipped']
    subprocess.run(['grim',str(a.output/f'initial-{scale}.png')],env=e,check=True,timeout=8)
    for provider in ['classic','rosa']:
     ipc('enableBar',provider,'true','true');time.sleep(.2)
     state=bar()
     assert state['allowed'] is False and not state['shown'] and not state['checked'],state
     assert state['island'] and state['grouped'],state
     ipc('islandSwitch','false');time.sleep(.2)
     assert not bar()['island'] and bar()['provider']==provider and bar()['shown'],bar()
     ipc('islandSwitch','true');time.sleep(.2)
     assert bar()['island'] and not bar()['shown'],bar()
     ipc('islandSwitch','false');time.sleep(.2)
     state=bar()
     assert state['allowed'] and state['checked'] and state['shown'],state
    assert state['widths'][1]>state['widths'][0] and state['labels'],state
    subprocess.run(['grim',str(a.output/f'bar-setting-{scale}.png')],env=e,check=True,timeout=8)
    for index,(mode,expected) in enumerate([('bar',None),('light','#fafafa'),('dark','#17171a'),('custom','#bc3726')]):
     ipc('configureBar',index,'#bc3726');time.sleep(.22)
     state=bar()
     assert state['mode']==mode and state['picker']==(index==3),state
     assert state['ink']==state['stripInk'] and (not expected or state['ink']==expected),state
     subprocess.run(['grim',str(a.output/f'bar-{mode}-{scale}.png')],env=e,check=True,timeout=8)
    for lang in ['es','en','pt_BR']:
     ipc('language',lang);time.sleep(.3)
     settings=json.loads(ipc('settingsState'))
     assert settings['route']=='menubar' and not settings['clipped'],(lang,settings['clipped'])
    for index in (3,1,3,4):
     ipc('barClick',index)
    time.sleep(.35)
    state=bar()
    assert state['selected']==3 and state['widths'][3]>state['widths'][0],state
    ipc('barHover',2);time.sleep(.3);ipc('barHover',2);time.sleep(.6)
    state=bar()
    assert not state['labels'] and min(state['widths'])>12,state
    subprocess.run(['grim',str(a.output/f'bar-hover-{scale}.png')],env=e,check=True,timeout=8)
    (a.output/f'bar-{scale}.json').write_text(json.dumps(state))
"""
# The compiled settings window and synthetic input stay in the harness HOME.
# Only reuse the isolated runner. Unrelated menu command tests run separately.
start=source.index("    for lang,help,clear")
end=source.index("    os.killpg(proc.pid",start)
source=source[:start]+checks+source[end:]
source=source.replace("languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs", "menu workspaces and Dynamic Island exclusion")
exec(source,menus.__dict__)
if __name__=='__main__':menus.main()
