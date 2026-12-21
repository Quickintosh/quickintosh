"""Exercise actual controls after all settings transformations, in the private Sway harness."""
import inspect
import test_shell_locale_menus_ui as base
base.QML=base.QML.replace("  function focusRetention()", """  function showPrefs(name:string):string {
    const card=qa.find(qa.settingsObject.contentItem,name)
    if(!card)return "missing"
    for(let p=card.parent;p;p=p.parent){
     if(p.contentY!==undefined && p.contentItem && p.contentHeight>p.height){
      p.contentY=Math.max(0,Math.min(card.mapToItem(p.contentItem,0,0).y-18,p.contentHeight-p.height))
      break
     }
    }
    return JSON.stringify(card.separators().map(row=>[row.kind,row.label,row.value]))
  }
  function changePrefs():string {
    const card=name=>qa.find(qa.settingsObject.contentItem,name).separators()
    const d=ShellConfig.options.dockAppearance
    card("dock-spacing")[0].committed(19)
    card("dock-spacing")[1].committed(7)
    card("dock-spacing")[2].committed(13)
    card("dock-actions")[0].picked(1)
    card("dock-actions")[1].edited("kitty.desktop, firefox.desktop")
    return JSON.stringify([d.innerPadding,d.iconSpacing,d.edgeDistance,d.clickAction,d.clickOverrides])
  }
  function resetPrefs():string {
    const card=name=>qa.find(qa.settingsObject.contentItem,name).separators()
    const d=ShellConfig.options.dockAppearance
    card("dock-spacing")[3].activated()
    card("dock-actions")[2].picked(6)
    return JSON.stringify([d.innerPadding,d.iconSpacing,d.edgeDistance,d.clickAction,d.clickOverrides])
  }
  function testTerminal():string {
    const rows=qa.find(qa.settingsObject.contentItem,"terminal-chrome").separators()
    const d=ShellConfig.options.terminalChrome
    rows[0].toggled(false);rows[1].committed(44);rows[2].picked(0);rows[3].picked(1);rows[4].committed(64)
    const changed=[d.enabled,d.height,d.titleMode,d.alwaysWhite,d.opacity]
    rows[9].activated()
    return JSON.stringify(changed.concat([d.enabled,d.height,d.titleMode,d.alwaysWhite,d.opacity]))
  }
  function focusRetention()""",1)
src=inspect.getsource(base.main);a=src.index("    for lang,help,clear");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    ipc('language','pt_BR');time.sleep(.4);ipc('settings','general');time.sleep(.95)
    for route,name in [('desktop','dock-spacing'),('desktop','dock-actions'),('compositor','terminal-chrome')]:
     ipc('settings',route);time.sleep(1.3)
     rows=json.loads(ipc('showPrefs',name));assert rows,(route,name)
     info=json.loads(ipc('settingsState'))
     assert info['route']==route and not info['clipped'],info['clipped']
     if name=='dock-spacing':
      v=json.loads(ipc('changePrefs'))
      assert v[:4]==[19,7,13,'toggle'] and len(v[4])==2
     if name=='dock-actions':
      v=json.loads(ipc('resetPrefs'))
      assert v[:4]==[8,3,4,'toggle'] and v[4][0]['action']=='cycle'
     if name=='terminal-chrome':
      v=json.loads(ipc("testTerminal"))
      assert v==[False,44,0,False,64,True,30,1,True,100]
     time.sleep(.75)
     subprocess.run(['grim',str(a.output/f'{name}-{scale}.png')],env=e,check=True,timeout=10)
''' +src[b:]
src=src.replace('languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs','Dock spacing, app overrides, Kitty decoration and resets')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
