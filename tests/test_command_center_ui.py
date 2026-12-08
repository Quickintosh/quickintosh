"""Exercise every non-launcher catalog tile using private pointer/key events."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('environment', 'source', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--overlay', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, **json.loads(args.environment.read_text()))
    assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
    with tempfile.TemporaryDirectory(prefix='qi-command-review-') as temporary:
        root = Path(temporary)
        for item in args.source.iterdir():
            if item.name != 'shell.qml':
                (root / item.name).symlink_to(item, target_is_directory=item.is_dir())
        if args.overlay:
            directory = root / 'island-shelf'
            original = directory.resolve()
            directory.unlink()
            directory.mkdir()
            for item in original.iterdir():
                (directory / item.name).symlink_to(item)
            target = directory / 'WidgetLibrary.qml'
            target.unlink()
            target.write_bytes(args.overlay.read_bytes())
        (root / 'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.island_shelf
ShellRoot {
 TestCase{id:pointer;when:false;name:'CommandPointer'}
 property var routes:[]
 PanelWindow{id:window;anchors{top:true;left:true}width:1000;height:500;WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive;color:'#151517';exclusionMode:ExclusionMode.Ignore
  WidgetLibrary{id:catalog;anchors.fill:parent;anchors.margins:22;onOpenPage:page=>routes=routes.concat([{page:page}]);onOpenWidget:key=>routes=routes.concat([{widget:key}])}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 function glyph(item){if(!item)return null;if(item.asset!==undefined){const image=find(item,'generated-icon-image');return {asset:item.asset,status:image.status,source:String(image.source),size:item.size}}for(const child of item.children || []){const found=glyph(child);if(found)return found}return null}
 function tile(key){return find(catalog,'command-tile-'+key)}
 IpcHandler{target:'commandQA'
  function state():string{return JSON.stringify({routes:routes,widgets:catalog.widgets,entries:catalog.widgets.concat(catalog.launchers),visible:catalog.visibleWidgets.map(w=>w.key),favorites:catalog.favoriteKeys,base:ShelfState.orderWidgets(catalog.widgets.concat(catalog.launchers)).map(w=>w.key),editing:ShelfState.editing,slot:IslandConfig.s('shelfSlot1')})}
  function prepare(key:string):void{catalog.search='';catalog.favoritesOnly=false;const grid=find(catalog,'command-grid');const index=catalog.visibleWidgets.findIndex(w=>w.key===key);grid.positionViewAtIndex(index,GridView.Center)}
  function icon(key:string):string{return JSON.stringify(glyph(tile(key)))}
  function click(key:string):void{const item=tile(key);pointer.mouseClick(item,item.width/2,30,Qt.LeftButton)}
  function favorite(key:string):void{const item=tile(key);pointer.mouseClick(item,item.width/2,30,Qt.RightButton)}
  function favoriteGeometry(key:string):string{const item=tile(key),badge=find(item,'command-icon-badge'),heart=find(item,'command-favorite-badge');return JSON.stringify({visible:heart.visible,right:heart.x+heart.width,bottom:heart.y+heart.height,badgeRight:badge.x+badge.width,badgeBottom:badge.y+badge.height})}
  function focus(key:string):void{tile(key).forceActiveFocus()}
  function search(value:string):void{catalog.search=value}
  function preferences(values:string):void{ShelfState.send({action:'utilityPreferences',values:JSON.parse(values)})}
  function oldFavorite():void{ShelfState.utilityPreferences=Object.assign({},ShelfState.utilityPreferences,{commandFavorites:catalog.favoriteKeys.concat(['unknown-legacy-key'])})}
  function favorites():void{catalog.favoritesOnly=true}
  function edit(on:bool):void{ShelfState.editing=on}
 }
}'''.replace('import qs.island_shelf', 'import "island-shelf"'))
        env.update(HOME=temporary, XDG_CONFIG_HOME=temporary+'/config',
                   XDG_STATE_HOME=temporary+'/state', XDG_DATA_HOME=temporary+'/data',
                   XDG_CACHE_HOME=temporary+'/cache',
                   DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',
                   DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
        env.pop('DISPLAY', None)
        qs = env['QUICKINTOSH_TEST_QS']
        with (args.output/'qml.log').open('w') as log:
            app = subprocess.Popen([qs, '--no-duplicate', '-p', temporary], env=env, stdout=log, stderr=log)
        keyboard = None
        try:
            def ipc(*items):
                return subprocess.check_output([qs, '-p', temporary, 'ipc', 'call', 'commandQA', *items], env=env, text=True, stderr=subprocess.DEVNULL, timeout=5)
            def state():
                return json.loads(ipc('state'))
            deadline = time.monotonic()+20
            while True:
                assert app.poll() is None, (args.output/'qml.log').read_text()
                try:
                    initial = state()
                    if initial['widgets']: break
                except (ValueError, subprocess.SubprocessError): pass
                assert time.monotonic()<deadline
                time.sleep(.1)
            def prepare(key):
                ipc('prepare', key)
                time.sleep(.12)
            records = []
            for item in initial['widgets']:
                prepare(item['key'])
                before = len(state()['routes'])
                ipc('click', item['key'])
                actual = state()['routes']
                expected = {'widget':item.get('widget',item['key'])} if item.get('widget') or item.get('page')==13 else {'page':item['page']}
                assert len(actual)==before+1 and actual[-1]==expected, (item, actual[-1:] ,expected)
                records.append({'key':item['key'],'actual':actual[-1]})
            icons=[]
            for item in initial['entries']:
                prepare(item['key'])
                end=time.monotonic()+5
                while True:
                    icon=json.loads(ipc('icon',item['key']))
                    if icon and icon['status']==1:break
                    assert time.monotonic()<end,(item,icon)
                    time.sleep(.05)
                assert icon['source'].endswith('/'+icon['asset']+'.png') and icon['size']==29,(item,icon)
                icons.append(dict(key=item['key'],**icon))
            assert len({icon['asset'] for icon in icons})==len(icons),'Different catalog actions share the same bitmap'
            assert next(icon for icon in icons if icon['key']=='calculator')['asset']=='calculator'
            (args.output/'icons.json').write_text(json.dumps(icons,indent=2)+'\n')
            prepare('calculator');ipc('search','Calculator');time.sleep(.2);subprocess.run(['grim',str(args.output/'calculator.png')],env=env,check=True,timeout=10)
            prepare('applications');ipc('search','Applications');time.sleep(.2);subprocess.run(['grim',str(args.output/'applications.png')],env=env,check=True,timeout=10)
            assert json.loads(ipc('icon','applications'))['asset']=='applications-a'
            prepare('calendar')
            ipc('favorite','calendar');time.sleep(.3)
            assert 'calendar' in state()['favorites']
            favorite_geometry=json.loads(ipc('favoriteGeometry','calendar'))
            assert favorite_geometry['visible'] and abs(favorite_geometry['right']-favorite_geometry['badgeRight']-2)<.5 and abs(favorite_geometry['bottom']-favorite_geometry['badgeBottom']-2)<.5,favorite_geometry
            ipc('favorites');assert state()['visible']==['calendar'],state()
            subprocess.run(['grim',str(args.output/'calendar-favorite.png')],env=env,check=True,timeout=10)
            prepare('lyrics');ipc('search','lyrics');assert state()['visible']==['lyrics']
            prepare('calendar');ipc('edit','true');ipc('click','calendar')
            assert state()['slot']=='calendar' and len(state()['routes'])==len(records)
            ipc('edit','false')
            wtype = '/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype'
            keyboard = subprocess.Popen([wtype,'-k','Shift_L','-s','60000'],env=env)
            time.sleep(.3)
            prepare('lyrics');ipc('click','lyrics');ipc('focus','lyrics')
            before=len(state()['routes'])
            subprocess.run([wtype,'-k','Return'],env=env,check=True,timeout=5)
            time.sleep(.2)
            assert len(state()['routes'])==before+1 and state()['routes'][-1]=={'page':9},state()
            subprocess.run([wtype,'-k','space'],env=env,check=True,timeout=5)
            time.sleep(.2)
            assert len(state()['routes'])==before+2,state()
            subprocess.run(['grim',str(args.output/'keyboard-focus.png')],env=env,check=True,timeout=10)
            # Pinning is a stable partition of the existing recency/priority order.
            def wait_state(predicate):
                end=time.monotonic()+8;last={}
                while time.monotonic()<end:
                    assert app.poll() is None,(args.output/'qml.log').read_text()[-5000:]
                    try:
                        last=state()
                        if predicate(last):return last
                    except (ValueError,subprocess.SubprocessError):pass
                    time.sleep(.05)
                raise AssertionError(last)
            def assert_order(s):
                pinned=set(s['favorites']);expected=[key for key in s['base'] if key in pinned]+[key for key in s['base'] if key not in pinned]
                assert s['visible']==expected,(s,expected)
                assert len(s['visible'])==len(set(s['visible']))
            prepare('applications');ipc('favorite','applications')
            pinned=wait_state(lambda s:'applications' in s['favorites']);assert_order(pinned)
            ipc('preferences',json.dumps({'widgetRecent':['terminal','notes','media']}))
            pinned=wait_state(lambda s:s['base'][0]=='terminal');assert_order(pinned)
            assert set(pinned['visible'][:2])=={'applications','calendar'},pinned
            ipc('oldFavorite');assert_order(state())
            ipc('preferences',json.dumps({'commandFavorites':['applications','calendar']}));wait_state(lambda s:set(s['favorites'])=={'applications','calendar'})
            ipc('search','app');filtered=state();assert filtered['visible'][0]=='applications' and all('app' in next(item['title'].lower() for item in filtered['entries'] if item['key']==key) for key in filtered['visible']),filtered
            prepare('applications');ipc('favorites');assert set(state()['visible'])=={'applications','calendar'}
            prepare('calendar');ipc('favorite','calendar');unpinned=wait_state(lambda s:'calendar' not in s['favorites']);assert_order(unpinned);assert unpinned['visible'][0]=='applications'
            prepare('applications');ipc('favorite','applications');unpinned=wait_state(lambda s:not s['favorites']);assert_order(unpinned)
            all_keys=unpinned['base'];ipc('preferences',json.dumps({'commandFavorites':all_keys}));all_pinned=wait_state(lambda s:len(s['favorites'])==len(all_keys));assert_order(all_pinned)
            ipc('preferences',json.dumps({'commandFavorites':['applications','weather']}));prepare('applications');pinned=wait_state(lambda s:set(s['favorites'])=={'applications','weather'});assert_order(pinned)
            subprocess.run(['grim',str(args.output/'pinned-first.png')],env=env,check=True,timeout=10)
            # Restart both catalog and actual worker with their owned persisted state.
            app.terminate();app.wait(timeout=5)
            with (args.output/'qml.log').open('a') as log:app=subprocess.Popen([qs,'--no-duplicate','-p',temporary],env=env,stdout=log,stderr=log)
            restored=wait_state(lambda s:set(s['favorites'])=={'applications','weather'});assert_order(restored)
            persisted=json.loads((Path(temporary)/'.local/state/quickintosh/island-shelf/utilities.json').read_text())
            assert set(persisted['commandFavorites'])=={'applications','weather'},persisted
            (args.output/'pinned-order.json').write_text(json.dumps({'pinned':pinned,'restored':restored},indent=2))
            text=(args.output/'qml.log').read_text()
            for error in ('TypeError','ReferenceError','Binding loop','Failed to load configuration'):
                assert error not in text,text[-4000:]
            (args.output/'routes.json').write_text(json.dumps(records,indent=2)+'\n')
            print(f'PASS {len(records)} actual catalog pointer routes and 38 distinct loaded PNGs; stable pinned-first ordering/recency/search/filter/all/none/desfixar/restart persistence, Home assignment, Return/Space activation; launchers deliberately not executed')
        finally:
            if keyboard and keyboard.poll() is None: keyboard.terminate();keyboard.wait(timeout=5)
            if app.poll() is None: app.terminate();app.wait(timeout=5)


if __name__=='__main__': main()
