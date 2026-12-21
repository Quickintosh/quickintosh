"""Run the assembled Settings application on an isolated compositor."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

shell = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
qs = os.environ['QUICKINTOSH_TEST_QS']
out = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
assert all(Path(os.environ[k]).resolve().is_relative_to('/tmp') for k in ['HOME', 'XDG_RUNTIME_DIR'])
out.mkdir(exist_ok=True)
methods = """
  function previewWifi(name:string):void { NetworkManager.preview=name }
  function wifiGlyph():string {
   const glyph=visit(loader.item,item=>item.visible && typeof item.icon==="string" && item.icon.indexOf("wifi/nm-signal-")===0)
   return JSON.stringify([NetworkManager.active?.ssid || "",glyph?.icon || "",glyph?.opacity || 0])
  }
  function mockPalette(mode:string):void {
   const prefs=ShellConfig.options
   const base=Quickshell.shellDir+"/assets/wallpapers/"
   prefs.appearance.accentMode=mode==="video" ? "multicolor" : mode
   if (mode==="auto") {
    AppearanceState.palette=({light:{primary:"#153873"},dark:{primary:"#153873"}})
    AppearanceState.syncAccent()
   } else Theme.setAccent(mode==="manual" ? "#b4c9ff":"#007aff")
   prefs.wallpaper.path=base+"daniel-leone.jpg"
   prefs.wallpaper.videoPath=mode==="video" ? base+"1760340810.mp4":""
   prefs.wallpaper.perDisplay=mode==="auto" ? ({[window.screen.name]:{path:base+"1760340810.jpg"}}):({})
  }
  function visit(item, match) {
   if (match(item)) return item
   for (const child of item.children) {
    const result=visit(child,match)
    if (result) return result
   }
   return null
  }
  function checkCards():string {
   const widths=[]
   visit(loader.item,item=>{
    if (item.visible && typeof item.separators==="function") {
     widths.push(item.children.find(child=>child instanceof Rectangle).border.width)
    }
    return false
   })
   return JSON.stringify(widths)
  }
  function style(mode:string,contrast:bool):void {
   ShellConfig.options.general.language="pt_BR"
   Theme.setMode(mode)
   SettingsPreferences.accessibility.increaseContrast=contrast
   SettingsPreferences.accessibility.reduceTransparency=contrast
  }
  function revealReset():void {
   visit(loader.item,item=>item.hasOwnProperty("advanced") && item!==loader.item).advanced=true
   Theme.setBlurParam("passes", 3)
  }
  function testReset():string {
   const button=visit(loader.item,item=>item.text===I18n.tr("Réinitialiser le flou") && typeof item.clicked==="function")
   loader.item.contentItem.contentY=Math.max(0,button.mapToItem(loader.item.contentItem,0,button.height).y-loader.height+24)
   const before=Theme.blurParams.passes
   button.clicked()
   return JSON.stringify([button.visible,button.parent.width-button.x-button.width,before,Object.keys(Theme.blurParams).length])
  }
  function inspectAppearance():string {
   function find(item, name) {
    if (!item || item.objectName === name) return item
    for (const child of item.children) {
     const found = find(child, name)
     if (found) return found
    }
    return null
   }
   const button = find(loader.item, "open-window-effects")
   const sample = find(loader.item, "glass-sample")
   const preview = find(sample, "glass-window")
   const tools = sample.children.find(child=>child instanceof Row)
   const slider = find(loader.item, "glass-tint-preview")
   const styles = ["auto","dark","clear","tinted"].map(key=>{
    const tile = find(loader.item, "widget-style-"+key)
    return [tile.x+tile.width/2,tile.y]
   })
   return JSON.stringify({
    sidebarBorder:sidebarFrame.border.width,
    margins:[sidebarFrame.x,sidebarFrame.y,frameRow.height-sidebarFrame.height-sidebarFrame.y,
     frameRow.children[1].x-sidebarFrame.x-sidebarFrame.width],
    capsule:button.capsule && button.background.children[0].radius === button.height/2,
    fill:String(button.background.children[0].color),ink:String(button.accentInk),
    wallpaper:String(find(sample,"glass-wallpaper").source),
    ready:find(sample,"glass-wallpaper").status===Image.Ready,
    windowVisible:preview.visible,
    bounds:[preview.x,preview.width,tools.x,tools.width],
    track:String(slider.background.children[0].color),
    sample:[sample.width,sample.height], tint:slider.value, saved:Theme.glassValue("*","tintAlpha"),styles:styles
   })
  }
"""
with tempfile.TemporaryDirectory() as tmp:
    app = Path(tmp)
    for entry in shell.iterdir():
        if entry.name != 'settings.qml':
            (app/entry.name).symlink_to(entry)
    marker = "  target:'settingsWindow'"
    source = (shell/'settings.qml').read_text()
    assert source.count(marker) == 1
    target = app/'settings.qml'
    target.write_text(source.replace(marker, marker+"\n"+methods))
    log = out/'settings.log'
    with log.open('w') as trace:
        process = subprocess.Popen([qs, '-p', target], stdout=trace, stderr=trace)

        def call(*args):
            return subprocess.check_output([qs, '-p', target, 'ipc', 'call', 'settingsWindow', *args],
                                           stderr=subprocess.DEVNULL, timeout=6, text=True).strip()

        try:
            for _ in range(90):
                assert process.poll() is None, log.read_text()[-1200:]
                try:
                    pages = json.loads(call('state'))['pages']
                    if pages:
                        break
                except subprocess.CalledProcessError:
                    pass
                time.sleep(.1)
            else:
                raise RuntimeError('Settings failed to initialize')
            call('style','dark','false')
            cards = 0
            for page in pages:
                call('navigate', page)
                for _ in range(50):
                    time.sleep(.1)
                    state = json.loads(call('state'))
                    assert not state['loadError'], state
                    if state['loaded'] and state['page'] == page:
                        break
                else:
                    raise AssertionError(state)
                widths = json.loads(call('checkCards'))
                assert all(w == 0 for w in widths), (page, widths)
                cards += len(widths)
                if page == 'wifi':
                    for network, level in [('idle',100),('Casa_5G',100),('Casa_2.4G',66),('Visitantes',33),('off',100)]:
                        call('previewWifi',network)
                        time.sleep(.35)
                        ssid, icon, opacity = json.loads(call('wifiGlyph'))
                        connected = network not in ('idle','off')
                        assert ssid == (network if connected else ''), (network,ssid)
                        if network == "off":
                            assert not icon and opacity == 0
                        else:
                            assert f'nm-signal-{level}-' in icon and abs(opacity-(1 if connected else .28))<.01, (icon,opacity)
                        subprocess.run(['grim',str(out/('wifi-'+network+'.png'))],check=True,timeout=6)
                    call('previewWifi','idle')
                if page == 'appearance':
                    data = json.loads(call('inspectAppearance'))
                    assert data['bounds'] == [7,186,7,186], data
                    assert data['capsule'] and data['sample'] == [200, 104], data
                    assert all(abs(v-5) < 1 for v in data['margins']), data
                    assert abs(data['tint']-data['saved']) < .01, data
                    centers = data['styles']
                    assert len({y for x,y in centers}) == 1, centers
                    gaps = [b[0]-a[0] for a,b in zip(centers, centers[1:])]
                    assert min(gaps)>0 and max(gaps)-min(gaps)<=1, gaps
                    print(data)
                    for mode,accent,ink in [('manual','#b4c9ff','#000000'),('auto','#153873','#ffffff'),
                                            ('multicolor','#007aff','#000000'),('video','#007aff','#000000')]:
                        call('mockPalette',mode)
                        for _ in range(40):
                            time.sleep(.12)
                            current=json.loads(call('inspectAppearance'))
                            if current['ready'] and current['track']==accent:
                                break
                        assert current['fill']==current['track']==accent and current['ink']==ink,current
                        assert current['windowVisible'] and current['ready'],current
                        if mode=='video':
                            assert current['wallpaper'].endswith('.jpg') and not current['wallpaper'].endswith('daniel-leone.jpg'),current
                        if mode!='video':
                            assert current['wallpaper'].endswith('1760340810.jpg' if mode=='auto' else 'daniel-leone.jpg'),current
                        print(mode,current['fill'],current['ink'],current['wallpaper'].split('/')[-1])
                        subprocess.run(['grim',str(out/(mode+'.png'))],check=True,timeout=6)
                    call('revealReset')
                    time.sleep(.5)
                    reset = json.loads(call('testReset'))
                    assert reset == [True,0,3,0], reset
                    time.sleep(.35)
                    subprocess.run(['grim',str(out/'reset.png')],check=True,timeout=6)
            assert cards > 0
            print('PASS', cards, 'visible cards')
            for mode, contrast in [('dark',False),('light',False),('glass',False),('dark',True),('light',True)]:
                call('style',mode,str(contrast).lower())
                for page in ['sound','appearance']:
                    call('navigate',page)
                    time.sleep(.5)
                    if page == 'sound':
                        widths = json.loads(call('checkCards'))
                        assert widths and set(widths)=={2 if contrast else 0}, widths
                    else:
                        data = json.loads(call('inspectAppearance'))
                        assert data['sidebarBorder'] == (2 if contrast else 0), data
                    name=f'{page}-{mode}-{"contrast" if contrast else "normal"}.png'
                    subprocess.run(['grim',str(out/name)],check=True,timeout=6)
            errors = [line for line in log.read_text().splitlines()
                      if any(term in line for term in ('Cannot open:', 'ReferenceError:', 'TypeError:',
                                                        'Binding loop', 'Cannot assign'))]
            assert not errors, errors[:6]
            print('PASS', len(pages), 'settings pages')
        finally:
            process.terminate()
            process.wait(timeout=6)
