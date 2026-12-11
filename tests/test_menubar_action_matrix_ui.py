"""Real compiled menu item clicks; external side effects confined to test PATH."""
from pathlib import Path
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.SHIM += "\nif name=='xdg-user-dir':\n p=root/args[0];p.mkdir(exist_ok=True);print(p)\n"
src=inspect.getsource(base.main).replace("'rice-file-manager','quickintosh'","'rice-file-manager','quickintosh','xdg-user-dir'")
fixture='''  service=app/'ui/topbar/menubar/globalmenu/GlobalMenuService.qml'
  for parent in reversed(service.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  data=service.read_text();service.unlink();service.write_text(data.replace('readonly property bool desktopMode:DesktopFiles.desktopFocused || !root.currentWindowVisible','readonly property bool desktopMode:false',1))
'''
src=src.replace("  (app/'ReviewSettings.qml').write_text",fixture+"  (app/'ReviewSettings.qml').write_text",1)
a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready'])
    for lang in ['en','pt_BR','es']:
     ipc('language',lang);wait(lambda s:s['lang']==lang)
     for kind in ['finder','terminal']:
      groups=json.loads(ipc('catalog',kind))
      for index,group in enumerate(groups):
       for item in group['items']:
        if item.get('separator') or item.get('disabled'):continue
        # Desktop settings opens a separate settings process; covered by settings UI suite.
        if item.get('finderAction')=='settings':continue
        ipc('menuAt',kind,index);wait(lambda s:s['show'] and s['rendered']);before=len(wait(lambda s:True)['results'])
        ipc('choose',item['label']);state=wait(lambda s:len(s['results'])>before and not s['show'])
        result=state['results'][-1];assert result.get('ok',result.get('success',False)),(kind,lang,item,result)
        report.append(dict(scale=scale,lang=lang,kind=kind,menu=group['label'],item=item['label'],result=result))
    subprocess.run(['grim',str(a.output/f'menus-finished-{scale}.png')],env=e,check=True,timeout=8)
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS Finder/terminal enabled menu action matrix at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
