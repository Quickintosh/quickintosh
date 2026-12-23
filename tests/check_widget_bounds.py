"""Exercise the built desktop in a private 1440x1000 compositor (see check_desktop_spacing)."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

QML = """import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.ui.widgets
ShellRoot {
    PanelWindow {
        anchors { top:true; bottom:true; left:true; right:true }
        color:"#347975"
        WidgetView {
            id: card
            property var bounds: WidgetState.desktopSize(widgetData)
            width:bounds.w
            height:bounds.h
            x:WidgetState.widgetX(widgetData.x,width)
            y:WidgetState.widgetY(widgetData.y,height)
            desktopWidget:true
            widgetData:WidgetState.desktop[0] || ({type:"musicsticker",size:"l",x:0,y:0})
        }
    }
    IpcHandler {
        target:"bounds"
        function init():void {
            ShellConfig.options.general.language="pt_BR"
            WidgetState.areaWidth=1440
            WidgetState.areaHeight=1000
            WidgetState.avoidDesktopIcons=false
        }
        function catalog():string {
            const result=[]
            for (const model of WidgetRegistry.types) {
                for (const v of WidgetRegistry.tilesOf(model.type)) {
                    const entry={type:v.type || model.type,variant:v.variant || "",size:v.size}
                    const limits=WidgetState.resizeLimits(entry)
                    const sizes=WidgetRegistry.sizesOf(entry.type,entry.variant).map(s=>WidgetState.sizeOf(s))
                    result.push({entry,limits,sizes})
                }
            }
            return JSON.stringify(result)
        }
        function load(data:string):void { WidgetState.desktop=JSON.parse(data).items }
        function resize(w:int,h:int,free:bool):string {
            return JSON.stringify(WidgetState.resizeWidgetTo("sample",w,h,free,16,16))
        }
        function pair():void {
            WidgetState.desktop=[{id:"sample",type:"musicsticker",size:"l",x:16,y:16},
                                 {id:"neighbor",type:"musicsticker",size:"l",x:360,y:16}]
        }
        function screen(w:int,h:int):void { WidgetState.areaWidth=w; WidgetState.areaHeight=h }
        function inspect():string {
            const item=card.children.find(c=>c.item && c.item.hasOwnProperty("size"))?.item
            const boxes=[]
            if (item && item.hasOwnProperty("showCover")) {
                const column=item.children.find(c=>c instanceof ColumnLayout)
                for (const c of column.children) {
                    if(!c.visible) continue
                    const p=c.mapToItem(card,0,0)
                    boxes.push([p.x,p.y,c.width,c.height])
                }
            }
            return JSON.stringify({x:card.x,y:card.y,w:card.width,h:card.height,
                loaded:!!item,entry:card.widgetData,boxes})
        }
    }
}
"""


def main():
    src = Path(os.environ['QUICKINTOSH_TEST_SOURCE']).resolve()
    out = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
    runtime = Path(os.environ['XDG_RUNTIME_DIR']).resolve()
    assert Path.home().resolve().is_relative_to('/tmp') and runtime.is_relative_to('/tmp')
    display = (runtime / os.environ["WAYLAND_DISPLAY"]).resolve()
    assert display.is_relative_to(runtime) and display.is_socket()
    with tempfile.TemporaryDirectory() as folder, (out/'bounds.log').open('w') as log:
        app = Path(folder)
        for f in src.iterdir():
            if f.name != 'shell.qml':
                (app/f.name).symlink_to(f)
        (app/'shell.qml').write_text(QML)
        cmd = [os.environ["QUICKINTOSH_TEST_QS"], "-p", str(app)]

        def call(*args):
            return sp.check_output(cmd+['ipc','call','bounds',*map(str,args)],
                                   stderr=log,text=True,timeout=6).strip()

        def start():
            proc = sp.Popen(cmd,stdout=log,stderr=log)
            time.sleep(1.6)
            assert proc.poll() is None, (out/'bounds.log').read_text()[-750:]
            call('init')
            time.sleep(.35)
            call('init')
            return proc

        def state():
            return json.loads(call('inspect'))

        def load(entry, w, h, **options):
            data = dict(entry,id='sample',x=16,y=16,theme='dark',customWidth=w,customHeight=h)
            data.update(options)
            call('load',json.dumps({'items':[data]}))
            time.sleep(.085)
            until = time.monotonic()+3
            while not data.items() <= (result := state())['entry'].items():
                assert time.monotonic()<until, ('not loaded',data,result)
                time.sleep(.02)
            assert result['loaded'], (entry,result)
            return result

        def capture(name, w, h):
            time.sleep(.25)
            sp.run(['grim','-g',f'0,0 {w+32}x{h+32}',str(out/(name+'.png'))],check=True)

        music = dict(type='musicsticker',variant='card',size='l')
        proc = start()
        try:
            catalog = json.loads(call('catalog'))
            assert len(catalog)>35
            if os.getenv('QI_SCALE','1') in ('1','1.0'):
                for row in catalog:
                    entry, limits, sizes = row['entry'], row['limits'], row['sizes']
                    for axis in ('w','h'):
                        assert limits['max'+axis.upper()] == int(1.5*max(s[axis] for s in sizes)), row
                    for w,h in [(1,1),(257,225),(5000,5000),(5000,1),(1,5000)]:
                        result = load(entry,w,h)
                        for k,v in [('w',w),('h',h)]:
                            assert result[k]==max(limits['min'+k.upper()],min(v,limits['max'+k.upper()])), (row,result)
                print('PASS catalog',len(catalog),len({r['entry']['type'] for r in catalog}),flush=True)
            for variant,theme in [('card','dark'),('disc','light'),('card','color'),('disc','glass')]:
                for w,h in [(162,72),(280,250),(9999,9999),(730,180),(180,730)]:
                    custom = w!=162
                    result=load(music,w,h,variant=variant,theme=theme,musicFontSize=56 if custom else 0,
                                musicTitle='Música muito longa '*9 if custom else '',
                                musicDescription='Descrição '*30,musicShowCover=h!=250)
                    assert (result['w'],result['h'])==(max(180,min(w,730)),max(180,min(h,730))),result
                    assert len(result['boxes'])>=3, result
                    previous=0
                    for x,y,width,height in result['boxes']:
                        assert x>=0 and y>=previous-.5 and x+width<=result['w']+.5 and y+height<=result['h']+.5, result
                        previous=y+height
                    if w==162 or (theme=='dark' and w in (280,9999)):
                        capture(f'{theme}-{w}',result['w'],result['h'])
            for x in (-1000,9999):
                for y in (-1000,9999):
                    r=load(music,162,72,x=x,y=y)
                    assert 7<=r['x']<=1260 and 0<=r['y']<=820, r
            load(music,1000,1000)
            call('screen',460,300)
            assert (state()['w'],state()['h'])==(453,300)
            call('screen',1440,1000)
            assert (state()['w'],state()['h'])==(730,730)
            time.sleep(.35)  # Let the previous FileView write and reload settle.
            call('pair')
            time.sleep(.35)
            assert state()['entry'].get('customWidth') is None
            assert call('resize',600,400,'false')=='false'
            assert call('resize',900,900,'true')=='true'
            assert state()['entry']['customHeight']==730
            time.sleep(.35)
            load(music,162,72,musicTitle='Preservar')
            assert call('resize',1,1,'false')=='true'
            time.sleep(.6)
            proc.terminate()
            proc.wait(timeout=6)
            proc=start()
            restored=state()['entry']
            assert (restored['customWidth'],restored['customHeight'],restored['musicTitle'])==(180,180,'Preservar'), restored
            errors=[line for line in (out/'bounds.log').read_text().splitlines()
                    if any(t in line for t in ('Binding loop','TypeError:', 'ReferenceError:', 'Cannot assign'))]
            assert not errors, errors[:4]
            print('PASS music, themes, edges, screen change, collision, Ctrl, restart',flush=True)
        finally:
            proc.terminate()
            proc.wait(timeout=6)


if __name__=='__main__':
    main()
