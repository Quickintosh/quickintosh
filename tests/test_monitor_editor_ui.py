"""Compiled capture editor full-frame selection, private compositor only."""
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.QML=base.QML.replace('import QtQuick\n','import QtQuick\nimport qs.capture as Capture\n',1)
base.QML=base.QML.replace(' id:qa',' id:qa\n Capture.CaptureWindow{id:editor;visible:CaptureState.opened}\n',1)
base.QML=base.QML.replace('  function focusRetention()', '''  function openEditor():void{CaptureState.mode='monitorEdit';CaptureState.frame={session:'full-monitor-test',monitor:Quickshell.screens[0].name,path:Quickshell.shellDir+'/assets/control-gallery/monitor.png',width:Quickshell.screens[0].width,height:Quickshell.screens[0].height,factor:1,cursorX:0,cursorY:0,windows:[]};CaptureState.opened=true}
  function editorState():string{return JSON.stringify({visible:editor.visible,ready:editor.frameReady,chosen:editor.chosen,selection:editor.selection,width:CaptureState.frame.width,height:CaptureState.frame.height,items:editor.items.length})}
  function cropEditor():void{const c=editor.contentItem;pointer.mousePress(c,editor.width-2,editor.height-2,Qt.LeftButton);pointer.mouseMove(c,editor.width-70,editor.height-70,30);pointer.mouseRelease(c,editor.width-70,editor.height-70,Qt.LeftButton)}
  function closeEditor():void{CaptureState.opened=false}
  function focusRetention()''',1)
src=inspect.getsource(base.main)
src=src.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix';e['QT_NO_XDG_DESKTOP_PORTAL']='1'\n  for key in ['DISPLAY'",1)
a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready']);ipc('openEditor')
    until=time.monotonic()+6
    while time.monotonic()<until:
     state=json.loads(ipc('editorState'))
     if state['ready'] and state['chosen']:break
     time.sleep(.05)
    assert state['visible'] and state['ready'] and state['chosen'],state
    assert state['selection']==dict(x=0,y=0,w=state['width'],h=state['height']),state
    subprocess.run(['grim',str(a.output/f'full-editor-{scale}.png')],env=e,check=True,timeout=8)
    ipc('cropEditor');after=json.loads(ipc('editorState'));assert after['chosen'] and after['selection']!=state['selection'],after
    report.append(dict(scale=scale,initial=state,adjusted=after));ipc('closeEditor')
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS full-monitor editor preselection and crop adjustment at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
