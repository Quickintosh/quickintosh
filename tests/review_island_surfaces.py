"""Capture real island pages in an already isolated, matching Hyprland session.
No host display, accounts or input are used. Fixture data are synthetic.
"""
from pathlib import Path
import argparse, json, os, re, signal, subprocess, tempfile, time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--environment',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--overlay-shelf',type=Path,action='append',default=[])
    parser.add_argument('--phase',choices=['before','after'],required=True)
    parser.add_argument('--pages',default='0,6,7,8,3,9,10,11,12,14,1,2,4')
    parser.add_argument('--materials',default='dynamic,glass,black')
    parser.add_argument('--no-tools',action='store_true')
    parser.add_argument('--extra-tools',action='store_true')
    parser.add_argument('--check-shared-scroll',action='store_true')
    parser.add_argument('--check-activities-scroll',action='store_true')
    parser.add_argument('--tools',default='keys,openrouter,aiStats,plane,stocks,sales')
    args=parser.parse_args();env=json.loads(args.environment.read_text())
    assert not Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user')
    source=args.source or Path(env['QUICKINTOSH_TEST_SOURCE']);qs=env['QUICKINTOSH_TEST_QS']
    args.output.mkdir(parents=True,exist_ok=True)
    def ctl(*items):return subprocess.check_output(['hyprctl',*items],env=env,text=True,timeout=10)
    plugins=json.loads(ctl('plugins','list','-j'))
    if not any(p['name']=='hyprglass' for p in plugins):ctl('plugin','load',env['QUICKINTOSH_TEST_GLASS_PLUGIN'])
    mask='contour' if args.phase=='before' else 'alpha';feather=.16 if args.phase=='before' else .004
    material='''hl.plugin.hyprglass.config({enabled=true,layers={enabled=true,force_live_resample=false}});hl.plugin.hyprglass.preset('quickintosh-island',{inherits='pomme',blur_strength=.65,bevel_strength=.18,specular_strength=.22,dark={brightness=1,contrast=1,tint_color=0},light={brightness=1,contrast=1,tint_color=0}});hl.plugin.hyprglass.layer('quickintosh-island-dashboard',{preset='quickintosh-island',mask_mode='%s',mask_threshold=.004,mask_feather=%s,live_resample=true})'''%(mask,feather)
    config=Path(env['QUICKINTOSH_TEST_CONFIG'])
    marker='-- island-review-material-start'
    config.write_text(config.read_text().split(marker)[0]+'\n'+marker+'\n'+material+'\n')
    ctl('reload');assert not ctl('configerrors').strip()
    with tempfile.TemporaryDirectory(prefix='qi-island-capture-') as td:
        root=Path(td)
        for entry in source.iterdir():
            if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
        for relative in ['rosa','rosa/overlays']:
            p=root/relative;original=p.resolve();p.unlink();p.mkdir()
            for entry in original.iterdir():(p/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
        if args.overlay_shelf:
            directory=root/'island-shelf';original=directory.resolve();directory.unlink();directory.mkdir()
            for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
            for overlay in args.overlay_shelf:
                assert overlay.suffix=='.qml',overlay
                target=directory/overlay.name
                if target.is_symlink():target.unlink()
                target.write_bytes(overlay.read_bytes())
        dashboard=root/'rosa/overlays/IslandDashboard.qml';text=dashboard.read_text();dashboard.unlink()
        dashboard.write_text(text.replace('    id: panel','    id: panel\n    readonly property var reviewGeometry:({x:(output.width-width)/2+body.x,y:margins.top+body.y,w:body.width,h:body.height,border:body.border.width,navY:navigation.y,navHeight:navigation.height,windowHeight:height,navBottom:navigation.y+navigation.height,page:page})',1))
        (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtTest
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 TestCase{id:pointer;when:false;name:'PrivateDashboardPointer'}
 function visibleNamed(item,name){if(item.visible===false)return null;if(item.objectName===name)return item;for(const child of item.children || []){const found=visibleNamed(child,name);if(found)return found}return null}
 function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=named(child,name);if(found)return found}return null}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}exclusionMode:ExclusionMode.Ignore;color:'#133844';WlrLayershell.layer:WlrLayer.Background;WlrLayershell.namespace:'qa-island-backdrop'
  Rectangle{anchors.fill:parent;gradient:Gradient{orientation:Gradient.Horizontal;GradientStop{position:0;color:'#f0f0f0'}GradientStop{position:.49;color:'#b9dce2'}GradientStop{position:.5;color:'#11202e'}GradientStop{position:1;color:'#05111b'}}}
 }
 IslandDashboard{id:dashboard;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 IpcHandler{target:'islandReview';function state():string{return JSON.stringify(dashboard.reviewGeometry)}
 function page(index:int):void{dashboard.selectPage(index)}
 function toolState():string{const t=named(dashboard.contentItem,'shelf-dashboard-tool');return JSON.stringify(t ? {tool:t.tool,width:t.width,height:t.height,error:t.error,result:t.result,configuring:t.configuring}: {})}
 function queryTool():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t)t.run('query')}
 function sharedScrollHover(on:bool):void{const bar=visibleNamed(dashboard.contentItem,'shelf-scrollbar');pointer.mouseMove(bar,on ? bar.width/2:-30,on ? bar.height/2:-30)}
 function sharedScrollState():string{const bar=visibleNamed(dashboard.contentItem,'shelf-scrollbar'),thumb=named(bar,'shelf-scroll-thumb'),view=bar.parent;const right=Math.floor((view.width-.01)/view.cellWidth)*view.cellWidth;return JSON.stringify({width:thumb.width,barWidth:bar.width,viewWidth:view.width,contentRight:right,gap:thumb.mapToItem(view,0,0).x-right})}
 function iconSettingsScrollState():string{const view=visibleNamed(dashboard.contentItem,'icon-settings-scroll'),form=named(view,'activity-icon-settings'),bar=named(view,'shelf-scrollbar'),thumb=named(bar,'shelf-scroll-thumb'),reset=named(form,'icon-policy-reset');const r=reset.mapToItem(view,0,0);return JSON.stringify({y:view.contentY,height:view.height,contentHeight:view.contentHeight,gap:thumb.mapToItem(view,0,0).x-form.width,thumb:thumb.width,resetBottom:r.y+reset.height,expanded:form.overridesExpanded})}
 function iconSettingsWheel():void{const view=visibleNamed(dashboard.contentItem,'icon-settings-scroll');pointer.mouseWheel(view,view.width/2,view.height/2,0,-3600)}
 function iconSettingsCustomize():void{const button=named(dashboard.contentItem,'icon-policy-customize');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 function aiFillConfiguration():void{named(dashboard.contentItem,'ai-input-rate').text='2';named(dashboard.contentItem,'ai-output-rate').text='4';named(dashboard.contentItem,'ai-monthly-price').text='20'}
 function saveToolConfiguration():void{const scroll=named(dashboard.contentItem,'dashboard-tool-scroll-view');scroll.contentItem.contentY=Math.max(0,scroll.contentItem.contentHeight-scroll.contentItem.height);Qt.callLater(()=>{const button=named(dashboard.contentItem,'tool-config-save');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)})}
 function openrouterLayout():string{const card=visibleNamed(dashboard.contentItem,'shelf-openrouter-card');const columns=['today','week','month'].map(key=>named(card,'openrouter-period-'+key));const scope=named(card,'openrouter-scope');return JSON.stringify({width:card.width,columns:columns.map(item=>({x:item.mapToItem(card,0,0).x,width:item.width})),scopeRight:scope.mapToItem(card,scope.width,0).x})}
 function aiBarcode():void{const scroll=named(dashboard.contentItem,'dashboard-tool-scroll-view');scroll.contentItem.contentY=Math.max(0,scroll.contentItem.contentHeight-scroll.contentItem.height);Qt.callLater(()=>{const button=named(dashboard.contentItem,'ai-rewards-barcode');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)})}
 function aiChooseDay():void{function find(item){if(item.accessibleLabel==='2026-12-01')return item;for(const child of item.children || []){const value=find(child);if(value)return value}return null}const button=find(named(dashboard.contentItem,'ai-receipt'));pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 function aiRewards():void{const tab=named(dashboard.contentItem,'ai-rewards-tab');pointer.mouseClick(tab,tab.width/2,tab.height/2,Qt.LeftButton)}
 function aiReceiptState():string{const r=named(dashboard.contentItem,'ai-receipt');return JSON.stringify({rewards:r.rewards,rows:r.report.rows.length})}
 function aiFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');t.selectedScope='today';t.result={title:'Local AI Stats',scope:'today',receipt:{inputTokens:250000,outputTokens:100000,activeSeconds:12000},availableDays:['2026-12-01','2026-12-02'],rows:[{title:'Active event time',value:'3h 20m'},{title:'Input tokens',value:'250000'},{title:'Output tokens',value:'100000'},{title:'Your words',value:'1250'},{title:'Assistant words',value:'10000'},{title:'AI co-authored commits',value:'5'},{title:'Sessions scanned',value:'18'},{title:'Longest activity streak',value:'7 days'},{title:'Local git commits',value:'12'},{title:'Prompts',value:'64'},{title:'Tool calls',value:'1200'},{title:'First to last prompt',value:'09:12 – 18:02'},{title:'Most used recorded model',value:'codex-test'},{title:'Busiest local hour',value:'14:00'},{title:'Busiest day',value:'2026-12-02'},{title:'Token estimate at your rates',value:'USD 4.00'},{title:'Your monthly plan price',value:'USD 20.00'}],rewards:[{title:'Time together',tier:'Silver',earnedOn:'2026-12-01',progress:1},{title:'Conversation',tier:'Gold',earnedOn:'2026-12-02',progress:1},{title:'Tokens',tier:'Platinum',earnedOn:'',progress:.1}],note:'Synthetic local receipt. No conversation text is retained.'}}
 function toolConfigurationValues():string{const t=named(dashboard.contentItem,'shelf-dashboard-tool');return JSON.stringify(t.configurationValues())}
 function salesMonitorToggle():void{const toggle=named(dashboard.contentItem,'sales-monitor-toggle');pointer.mouseClick(toggle,toggle.width/2,toggle.height/2,Qt.LeftButton)}
 function configureTool():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t)t.run('configuration')}
 function editLicenseFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t && t.tool==='keys')t.editLicense(t.result.rows[0])}
 function pinTaskFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t)t.run('pinTask',{id:t.result.rows[0].id})}
 function taskDetailsFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t)t.selectedTask=t.result.rows[0]}
 function stockAlertFixture():void{named(dashboard.contentItem,'stock-alert-threshold').text='150';const button=named(dashboard.contentItem,'stock-alert-add');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 function scrollFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');t.result=Object.assign({},t.result,{alerts:Array.from({length:14},(_,i)=>({id:String(i).padStart(32,'0'),symbol:'IBM',mode:'above',threshold:150+i,fired:false}))})}
 function scrollHover(on:bool):void{const bar=named(dashboard.contentItem,'dashboard-tool-scrollbar');pointer.mouseMove(bar,on ? bar.width/2:-30,on ? bar.height/2:-30)}
 function sharingFixture(on:bool):void{MediaCaptureState.detected=on ? [{kind:'screen',app:'Private fixture'}]:[]}
 function salesPrivacyState():string{const t=named(dashboard.contentItem,'shelf-dashboard-tool');return JSON.stringify({hidden:t.salesHidden,display:t.salesRow(t.result.rows[0]).value})}
 function stockProviderPopup(open:bool):void{const choice=named(dashboard.contentItem,'stock-provider');if(open)pointer.mouseClick(choice,choice.width/2,choice.height/2,Qt.LeftButton);else choice.popup.close()}
 function providerPopupState():string{const choice=named(dashboard.contentItem,'stock-provider');return JSON.stringify({visible:choice.popup.visible,menuCount:ShelfState.menuCount,png:!!named(choice.popup.contentItem,'choice-selected-png')})}
 function scrollState():string{const bar=named(dashboard.contentItem,'dashboard-tool-scrollbar'),thumb=named(dashboard.contentItem,'dashboard-tool-scroll-thumb'),scroll=named(dashboard.contentItem,'dashboard-tool-scroll-view'),form=named(dashboard.contentItem,'dashboard-tool-form');return JSON.stringify({width:thumb.width,gap:thumb.mapToItem(scroll,0,0).x-form.mapToItem(scroll,form.width,0).x,barWidth:bar.width})}
 function populateTool():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');if(t){t.error='';t.result={title:t.titles[t.tool],rows:[{id:'00000000000000000000000000000000',title:t.tool==='keys' ? 'Reference editor license':'Reference item',value:t.tool==='keys' ? '••••••••':'123.45',vendor:'Reference vendor',email:'buyer@example.test',url:'https://example.test/product',paid:'25.00',retail:'50.00',currency:'USD',detail:t.tool==='keys' ? 'Reference vendor':'Synthetic display fixture'}],note:'Synthetic display fixture; no account connected.'};if(t.tool==='openrouter'){t.result={title:'OpenRouter Usage',balance:75,used:25,limit:100,periods:{today:2,week:9.27,month:25},updatedAt:'2026-12-06T09:41:00Z',scopes:[{id:'account',title:'All keys'},{id:'reference-key',title:'Studio'}],progress:.25,rows:[{title:'Available credits',value:'USD 75.0000'},{title:'Today',value:'USD 2.0000'}],note:'Synthetic display fixture; no account connected.'}}if(t && t.tool==='stocks'){t.result={title:'Stocks & Crypto',rows:[{id:'IBM',title:'IBM',name:'Reference company',value:'USD 123.45',change:2.1,chart:[0,10,20,50,40,70,90,80],rangeLabel:'Intraday',provider:'Synthetic fixture',marketOpen:true,marketStateKnown:true},{id:'^NSEI',title:'^NSEI',displaySymbol:'NIFTY 50',name:'Reference index',value:'22,250.30',change:-1.63,chart:[90,80,85,60,55,40,20,0],marketOpen:false,marketStateKnown:true,rangeLabel:'Intraday',provider:'Synthetic fixture'},{id:'CRYPTO:BITCOIN',title:'BTC',name:'Reference coin',value:'USD 50000.00',change:1.25,chart:[10,20,15,25,40,70,100],marketOpen:true,marketStateKnown:true,rangeLabel:'24 hours',provider:'Synthetic fixture'}],alerts:[],note:'Synthetic display fixture; no account connected.'}}}}

 function salesFixture():void{const t=named(dashboard.contentItem,'shelf-dashboard-tool');t.result={title:'Sales today',hideWhileSharing:true,rows:[{title:'USD',value:'175.50',detail:'Yesterday at this time: 120.00 · +46.3%'}],providers:[{title:'Stripe',value:'USD 100.00'},{title:'Polar',value:'USD 75.50'}],orders:[{id:'fixture-1',title:'Reference product',value:'USD 50.00',detail:'Stripe · 12:30 UTC'}],goal:{currency:'USD',amount:'175.50',target:'250.00',progress:.702},charts:[{currency:'USD',today:Array.from({length:25},(_,i)=>Math.min(i,12)*14.625),yesterday:Array.from({length:25},(_,i)=>i*10),elapsedHours:12}],note:'Synthetic sales fixture; no provider account connected.'}}
 function activitiesFixture():void{ShelfState.activities=Array.from({length:24},(_,i)=>({id:'qa-activity-'+i,kind:i%2===0 ? 'stocks':'breather',title:'Private activity '+i,subtitle:'Synthetic fixture',expires:Date.now()/1000+600}))}
 function activitiesHover(on:bool):void{const list=visibleNamed(dashboard.contentItem,'shelf-activities-list'),bar=named(list,'shelf-scrollbar');pointer.mouseMove(bar,on ? bar.width/2:-30,on ? bar.height/2:-30)}
 function activitiesScrollState():string{const list=visibleNamed(dashboard.contentItem,'shelf-activities-list'),row=named(list,'activity-row-0'),bar=named(list,'shelf-scrollbar'),thumb=named(bar,'shelf-scroll-thumb');return JSON.stringify({width:thumb.width,gap:thumb.mapToItem(list,0,0).x-(row.x+row.width),icon:named(row,'activity-icon-0').icon,secondIcon:named(list,'activity-icon-1').icon,rows:list.count,page:dashboard.page,detail:dashboard.detailWidget})}
 function activitiesOpen():void{const button=visibleNamed(dashboard.contentItem,'activity-open-0');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 function breakFixture():void{ShelfState.utilityPreferences=Object.assign({},ShelfState.utilityPreferences,{breaksEnabled:true});ShelfState.breakState={day:'2026-12-06',counts:{eyes:5,stretch:2,water:3},goals:{eyes:6,stretch:3,water:4},remaining:{eyes:420,stretch:1800,water:2700},pending:'',blocked:false,pausedUntil:0,streak:5,week:Array.from({length:7},(_,i)=>({day:'2026-12-0'+(i+1),progress:i/6})),lastWeek:{}}}
 function breakConfigure():void{const b=named(dashboard.contentItem,'break-settings');pointer.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
 function breakBounds():string{const r=visibleNamed(dashboard.contentItem,'shelf-breather'),bad=[];function visit(item){if(item.visible===false)return;const p=item.mapToItem(r,0,0);if(item.text && (p.x<-.5 || p.y<-.5 || p.x+item.width>r.width+.5 || p.y+item.height>r.height+.5))bad.push({text:item.text,x:p.x,y:p.y,width:item.width,height:item.height});for(const child of item.children || [])visit(child)}visit(r);return JSON.stringify(bad)}
 function detail(key:string):void{dashboard.detailWidget=key;dashboard.selectPage(13)}
 function material(mode:string):void{IslandConfig.setStyle('shelfMaterial',mode)}
 function shape(mode:string):void{IslandConfig.setStyle('surfaceMode',mode)}
 function populate():void{ShelfState.items=[{name:'Reference document.txt',path:'/tmp/reference-document.txt',size:120}];ShelfState.activities=[{id:'qa-download',kind:'download',title:'Download',progress:.6,expires:Date.now()/1000+600}]}
 }
}''')
        env=dict(env,HOME=td,XDG_CONFIG_HOME=td+'/config',XDG_STATE_HOME=td+'/state',XDG_CACHE_HOME=td+'/cache',XDG_DATA_HOME=td+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
        prefs=root/'.local/state/quickintosh/dashboard-tools/preferences.json';prefs.parent.mkdir(parents=True,exist_ok=True);prefs.write_text(json.dumps({'stocks':{'symbols':['IBM'],'provider':'alpha','intraday':False}}))
        env.pop('LD_PRELOAD',None)
        logfile=args.output/'render.log'
        with logfile.open('w') as log:
            p=subprocess.Popen([qs,'-p',td],env=env,stdout=log,stderr=log,start_new_session=True)
            def ipc(*items):return subprocess.check_output([qs,'-p',td,'ipc','call','islandReview',*items],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
            try:
                deadline=time.monotonic()+30
                while True:
                    if p.poll() is not None:raise RuntimeError(logfile.read_text()[-5000:])
                    try:json.loads(ipc('state'));break
                    except (ValueError,subprocess.SubprocessError):
                        if time.monotonic()>deadline:raise RuntimeError(logfile.read_text()[-5000:])
                        time.sleep(.15)
                records=[]
                for mode in args.materials.split(','):
                    ipc('material',mode);ipc('shape','island')
                    for page in map(int,args.pages.split(',')):
                        ipc('page',str(page));time.sleep(.7)
                        box=json.loads(ipc('state'));assert box['w']>100 and box['h']>50,box
                        assert box['navBottom']<=box['windowHeight']+1,box
                        filename=f'{mode}-page-{page}.png';subprocess.run(['grim',str(args.output/filename)],env=env,check=True,timeout=15)
                        records.append(dict(material=mode,file=filename,geometry=box))
                if args.phase=='after' and not args.no_tools:
                    ipc('material','glass')
                    for key in args.tools.split(','):
                        ipc('detail',key);time.sleep(.5)
                        state=json.loads(ipc('toolState'));assert state.get('tool')==key,state
                        box=json.loads(ipc('state'));assert abs(state['width']-(box['w']-44-2*box['border']))<1,(state,box)
                        ipc('queryTool');time.sleep(.6)
                        state=json.loads(ipc('toolState'));assert state.get('tool')==key,state
                        box=json.loads(ipc('state'));assert abs(state['width']-(box['w']-44-2*box['border']))<1,(state,box)
                        if key=='aiStats':assert not state.get('error') and isinstance(state.get('result',{}).get('receipt'),dict),state
                        filename=f'tool-{key}.png';subprocess.run(['grim',str(args.output/filename)],env=env,check=True,timeout=15)
                        records.append(dict(file=filename,geometry=json.loads(ipc('state')),state=state))
                        ipc('populateTool');time.sleep(.15)
                        if key=='sales':ipc('salesFixture')
                        if key=='aiStats':ipc('aiFixture');time.sleep(.15)
                        subprocess.run(['grim',str(args.output/f'tool-{key}-populated.png')],env=env,check=True,timeout=15)
                        if key=='openrouter':
                            layout=json.loads(ipc('openrouterLayout'));columns=layout['columns'];d1=columns[1]['x']-columns[0]['x'];d2=columns[2]['x']-columns[1]['x']
                            assert d1>100 and abs(d1-d2)<2,layout
                            assert abs(layout['scopeRight']-layout['width'])<2,layout
                            (args.output/'openrouter-layout.json').write_text(json.dumps(layout,indent=2)+'\n')
                        if key=='keys':
                            ipc('editLicenseFixture');time.sleep(.2)
                            subprocess.run(['grim',str(args.output/'tool-keys-edit.png')],env=env,check=True,timeout=15)
                        elif key=='sales':
                            ipc('sharingFixture','true');time.sleep(.2);privacy=json.loads(ipc('salesPrivacyState'));assert privacy['hidden'] and privacy['display']=='••••',privacy
                            subprocess.run(['grim',str(args.output/'tool-sales-sharing-hidden.png')],env=env,check=True,timeout=15)
                            ipc('sharingFixture','false');time.sleep(.1);assert not json.loads(ipc('salesPrivacyState'))['hidden']
                            ipc('configureTool');time.sleep(.4);assert json.loads(ipc('toolState'))['configuring']
                            values=json.loads(ipc('toolConfigurationValues'));assert values['providers']==['stripe'],values
                            before=values['monitor'];ipc('salesMonitorToggle');time.sleep(.1)
                            values=json.loads(ipc('toolConfigurationValues'));assert values['monitor'] is not before,values
                            subprocess.run(['grim',str(args.output/'tool-sales-configure.png')],env=env,check=True,timeout=15)
                        elif key=='stocks':
                            ipc('stockAlertFixture');time.sleep(.5)
                            state=json.loads(ipc('toolState'));assert len(state['result'].get('alerts',[]))==1,state
                            subprocess.run(['grim',str(args.output/'tool-stocks-alert.png')],env=env,check=True,timeout=15)
                            ipc('scrollFixture');time.sleep(.2);ipc('scrollHover','true');time.sleep(.2)
                            scrollbar=json.loads(ipc('scrollState'));assert scrollbar['width']>7 and scrollbar['gap']>=4,scrollbar
                            ipc('scrollHover','false');time.sleep(.2);assert json.loads(ipc('scrollState'))['width']<5
                            ipc('configureTool');time.sleep(.4);assert json.loads(ipc('toolState'))['configuring']
                            subprocess.run(['grim',str(args.output/'tool-stocks-configure.png')],env=env,check=True,timeout=15)
                            ipc('stockProviderPopup','true');time.sleep(.25)
                            popup=json.loads(ipc('providerPopupState'));assert popup['visible'] and popup['png'] and popup['menuCount']>0,popup
                            subprocess.run(['grim',str(args.output/'tool-stocks-provider-popup.png')],env=env,check=True,timeout=15)
                            ipc('stockProviderPopup','false');time.sleep(.1);assert json.loads(ipc('providerPopupState'))['menuCount']==0
                        elif key=='plane':
                            ipc('pinTaskFixture');time.sleep(.4)
                            state=json.loads(ipc('toolState'));assert state['result']['rows'][0]['pinned'],state
                            ipc('taskDetailsFixture');time.sleep(.15)
                            subprocess.run(['grim',str(args.output/'tool-plane-details.png')],env=env,check=True,timeout=15)
                            ipc('configureTool');time.sleep(.4)
                            assert json.loads(ipc('toolState'))['configuring']
                            subprocess.run(['grim',str(args.output/'tool-plane-configure.png')],env=env,check=True,timeout=15)
                        elif key=='aiStats':
                            box=json.loads(ipc('state'));assert box['h']>=600 and box['navBottom']<=box['windowHeight']+1,box
                            ipc('aiChooseDay');deadline=time.monotonic()+8
                            while json.loads(ipc('toolState'))['result'].get('scope')!='2026-12-01':
                                assert time.monotonic()<deadline,json.loads(ipc('toolState'))
                                time.sleep(.1)
                            ipc('aiFixture');time.sleep(.15)
                            ipc('aiRewards');time.sleep(.2);assert json.loads(ipc('aiReceiptState'))['rewards']
                            ipc('aiBarcode');time.sleep(.2);assert not json.loads(ipc('aiReceiptState'))['rewards']
                            ipc('aiBarcode');time.sleep(.2);assert json.loads(ipc('aiReceiptState'))['rewards']
                            subprocess.run(['grim',str(args.output/'tool-aiStats-rewards.png')],env=env,check=True,timeout=15)
                            ipc('configureTool');time.sleep(.4);assert json.loads(ipc('toolState'))['configuring']
                            ipc('aiFillConfiguration');time.sleep(.1)
                            values=json.loads(ipc('toolConfigurationValues'));assert values['inputRate']=='2' and values['outputRate']=='4' and values['monthlyPlan']=='20',values
                            subprocess.run(['grim',str(args.output/'tool-aiStats-configure.png')],env=env,check=True,timeout=15)
                            ipc('saveToolConfiguration');deadline=time.monotonic()+8
                            while True:
                                state=json.loads(ipc('toolState'))
                                if not state['configuring'] and any(row['title']=='Token estimate at your rates' for row in state['result'].get('rows',[])):break
                                assert time.monotonic()<deadline,state
                                time.sleep(.1)

                        elif key not in ('aiStats',):
                            ipc('configureTool');time.sleep(.4)
                            state=json.loads(ipc('toolState'));assert state.get('configuring'),state
                            subprocess.run(['grim',str(args.output/f'tool-{key}-configure.png')],env=env,check=True,timeout=15)
                if args.check_shared_scroll:
                    ipc('page','8');time.sleep(.4);ipc('sharedScrollHover','true');time.sleep(.2)
                    shared=json.loads(ipc('sharedScrollState'));assert shared['width']>7 and shared['gap']>=4,shared
                    subprocess.run(['grim',str(args.output/'shared-scroll-hover.png')],env=env,check=True,timeout=15)
                    ipc('sharedScrollHover','false');time.sleep(.2);assert json.loads(ipc('sharedScrollState'))['width']<5
                    (args.output/'shared-scroll-geometry.json').write_text(json.dumps(shared,indent=2)+'\n')
                if args.check_activities_scroll:
                    ipc('material','glass');ipc('page','11');ipc('activitiesFixture');time.sleep(.3);ipc('activitiesHover','true');time.sleep(.2)
                    values=json.loads(ipc('activitiesScrollState'));assert values['rows']>=24 and values['icon']=='chart' and values['secondIcon']=='coffee' and values['width']>7 and values['gap']>=4,values
                    subprocess.run(['grim',str(args.output/'activities-scroll-hover.png')],env=env,check=True,timeout=15)
                    ipc('activitiesHover','false');time.sleep(.2);assert json.loads(ipc('activitiesScrollState'))['width']<5
                    (args.output/'activities-scroll-geometry.json').write_text(json.dumps(values,indent=2)+'\n')
                    ipc('activitiesOpen');time.sleep(.3);state=json.loads(ipc('toolState'));assert state.get('tool')=='stocks',state
                if args.extra_tools:
                    ipc('material','glass')
                    for key in ['iconSettings','navigation','batteries','translate','calendar','developer','teleprompter','vault','breather','terminal','transcribe','ring','selection','jobs','queue']:
                        ipc('detail',key);time.sleep(.5)
                        box=json.loads(ipc('state'));assert box['w']>100 and box['h']>50 and box['navBottom']<=box['windowHeight']+1,box
                        filename='detail-'+key+'.png';subprocess.run(['grim',str(args.output/filename)],env=env,check=True,timeout=15)
                        records.append(dict(tool=key,file=filename,geometry=box))
                        if key=='iconSettings' and args.phase=='after':
                            metric=json.loads(ipc('iconSettingsScrollState'));assert metric['contentHeight']>metric['height'],metric
                            ipc('sharedScrollHover','true');time.sleep(.25);metric=json.loads(ipc('iconSettingsScrollState'));assert metric['thumb']>7 and metric['gap']>=4,metric
                            ipc('iconSettingsWheel');time.sleep(.5);metric=json.loads(ipc('iconSettingsScrollState'));assert metric['y']>0 and metric['resetBottom']<=metric['height']+.5,metric
                            subprocess.run(['grim',str(args.output/'detail-iconSettings-scrolled.png')],env=env,check=True,timeout=15)
                            ipc('iconSettingsCustomize');time.sleep(.3);expanded=json.loads(ipc('iconSettingsScrollState'));assert expanded['expanded'] and expanded['contentHeight']>metric['contentHeight'],expanded
                            ipc('iconSettingsWheel');time.sleep(.5);metric=json.loads(ipc('iconSettingsScrollState'));assert metric['y']>=metric['contentHeight']-metric['height']-1,metric
                            subprocess.run(['grim',str(args.output/'detail-iconSettings-events-bottom.png')],env=env,check=True,timeout=15)
                            (args.output/'icon-settings-scroll.json').write_text(json.dumps(metric,indent=2)+'\n')
                        if key=='breather' and args.phase=='after':
                            assert not json.loads(ipc('breakBounds')),json.loads(ipc('breakBounds'))
                            ipc('breakConfigure');time.sleep(.2);assert not json.loads(ipc('breakBounds')),json.loads(ipc('breakBounds'))
                            subprocess.run(['grim',str(args.output/'detail-breather-settings.png')],env=env,check=True,timeout=15)
                            ipc('breakConfigure')
                            ipc('breakFixture');time.sleep(.2);assert not json.loads(ipc('breakBounds')),json.loads(ipc('breakBounds'))
                            subprocess.run(['grim',str(args.output/'detail-breather-populated.png')],env=env,check=True,timeout=15)
                (args.output/'geometry.json').write_text(json.dumps(records,indent=2)+'\n')
                assert not any(e in logfile.read_text() for e in ['Failed to load configuration','Binding loop detected','Failed to link shader','Failed to build graphics pipeline','TypeError:','ReferenceError:','Unable to assign [undefined]']),logfile.read_text()[-5000:]
                print('PASS captures:',len(records),'phase:',args.phase)
            finally:
                if p.poll() is None:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)

if __name__=='__main__':main()
