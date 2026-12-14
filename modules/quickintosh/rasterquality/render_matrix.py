"""Render real icon components in a private headless compositor (no host session).

Requires Pillow, Sway, grim and the bundle's Quickshell. Results include actual
DPR/texture/decode sizes, PNG-alpha bounds and before/after frames. No assets are
created or altered; contact sheets only arrange captured test frames.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import tempfile
import time
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
MODULE = REPO/'modules/quickintosh'
SPEC = importlib.util.spec_from_file_location('rasterquality', MODULE/'icon-raster-quality.py')
raster = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(raster)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'qs', 'sway', 'output']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--candidate', type=Path, help='Integrated shell to compare against source')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = []
    with tempfile.TemporaryDirectory(prefix='qi-rasterquality-') as directory:
        root = Path(directory)
        runtime = root/'runtime'
        runtime.mkdir(mode=0o700)
        env = {k:v for k,v in os.environ.items() if k not in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH', 'QT_QPA_PLATFORM', 'QT_SCALE_FACTOR']}
        env.update(HOME=str(root/'home'), XDG_RUNTIME_DIR=str(runtime),
                   XDG_CONFIG_HOME=str(root/'config'), XDG_DATA_HOME=str(root/'data'),
                   XDG_STATE_HOME=str(root/'state'), XDG_CACHE_HOME=str(root/'cache'),
                   DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                   WLR_BACKENDS='headless', WLR_RENDERER='gles2', WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',
                   WLR_LIBINPUT_NO_DEVICES='1', QT_QPA_PLATFORMTHEME='', QT_QUICK_CONTROLS_STYLE='Basic')
        Path(env['HOME']).mkdir()
        config = root/'sway.conf'
        config.write_text('output * mode 1400x1000\n')
        with (args.output/'compositor.log').open('w') as log:
            compositor = subprocess.Popen([str(args.sway), '-c', str(config)], env=env, stdout=log, stderr=log)
        try:
            for _ in range(100):
                sockets = [p for p in runtime.glob('wayland-*') if p.is_socket()]
                if sockets:
                    break
                assert compositor.poll() is None, (args.output/'compositor.log').read_text()
                time.sleep(.05)
            assert sockets
            env['WAYLAND_DISPLAY'] = sockets[0].name
            for phase in ['before', 'after']:
                app = root/phase
                app.mkdir()
                (app/'assets').symlink_to(args.source/'assets')
                components = app/'components'
                services = app/'services'
                components.mkdir(); services.mkdir()
                for name in ['CFClippingRect.qml', 'CFVI.qml', 'PlayerGlyph.qml']:
                    shutil.copyfile(REPO/'upstream/quickintosh/components'/name, components/name)
                if phase == 'after':
                    raster.apply_shared(app)
                else:
                    # The shipped baseline already includes the early smoothing pass.
                    for name in ['CFClippingRect.qml', 'CFVI.qml']:
                        shutil.copyfile(args.source/'components'/name, components/name)
                shutil.copyfile(MODULE/'tray-colors/TrayIcon.qml' if phase == 'after' else args.source/'components/TrayIcon.qml', components/'TrayIcon.qml')
                shutil.copyfile(MODULE/'settings/SettingsSidebarIcon.qml', components/'SettingsSidebarIcon.qml')
                shutil.copyfile(args.source/'components/bar-tint.frag.qsb', components/'bar-tint.frag.qsb')
                if (args.source/'components/tray-tint.frag.qsb').is_file():
                    shutil.copyfile(args.source/'components/tray-tint.frag.qsb', components/'tray-tint.frag.qsb')
                elif phase=='after':
                    subprocess.run([os.environ.get('QUICKINTOSH_TEST_QSB','qsb'),'-o',str(components/'tray-tint.frag.qsb'),str(MODULE/'tray-colors/tray-tint.frag')],check=True)
                (components/'qmldir').write_text('module qs.components\n'+'\n'.join(n+' '+n+'.qml' for n in ['CFVI','CFClippingRect','TrayIcon','SettingsSidebarIcon']))
                (services/'qmldir').write_text('module qs.services\nsingleton TopBarStyle TopBarStyle.qml\nsingleton Theme Theme.qml\n')
                (services/'TopBarStyle.qml').write_text("pragma Singleton\nimport QtQuick\nQtObject{property bool light:false;function colorFor(screen,side){return light ? '#222222':'#eeeeee'}}")
                (services/'Theme.qml').write_text("pragma Singleton\nimport QtQuick\nimport qs.services\nQtObject{function ink(item,gray){return TopBarStyle.colorFor(null,'right')}}")
                # Isolate the exact shipping menubar Image blocks, including tint.
                source = args.candidate if phase == 'after' and args.candidate else args.source
                status = (source/'ui/topbar/statusarea/StatusArea.qml').read_text()
                images = []
                for name in ['search-menubar.png', 'controlcenter-menubar.png', 'assistant-menubar.png']:
                    pos = status.index(name)
                    a = status.rfind('Image {', 0, pos)
                    mask = raster.qml_mask(status)
                    b = mask.index('{', a)+1; depth = 1
                    while depth:
                        depth += (mask[b] == '{') - (mask[b] == '}'); b += 1
                    image = status[a:b]
                    if phase == 'after' and not args.candidate:
                        image = raster.rasterize_icon_layers(image).removeprefix('import QtQuick.Window\n')
                    images.append(image)
                rows = []
                for index, image in enumerate(images):
                    rows.append('Item{x:'+str(20+index*64)+';y:20;width:16;height:16;'+image.replace('Image {','Image { id:rasterImage'+str(index)+';',1)+'}')
                    rows.append('Item{x:'+str(20.25+index*64)+';y:70.25;width:16;height:16;scale:1.25;'+image.replace('Image {','Image { id:rasterImage'+str(index+3)+';',1)+'}')
                (app/'shell.qml').write_text('''import QtQuick
import QtQuick.Window
import Quickshell
import qs.components
import qs.services
ShellRoot{
 FloatingWindow{id:rasterWindow;visible:true;implicitWidth:420;implicitHeight:280;color:TopBarStyle.light ? '#fafafa':'#18191d'
  Item{id:gallery;width:420;height:280
   Rectangle{anchors.fill:parent;color:TopBarStyle.light ? '#fafafa':'#18191d'}
'''+''.join(rows)+'''
   TrayIcon{id:tray;x:220.25;y:20.25;width:16;height:16;source:'file://'+Quickshell.shellDir+'/assets/icons/settings-png/search-menubar.png'}
   TrayIcon{id:colored;x:280.25;y:20.25;width:23;height:23;source:'file://'+Quickshell.shellDir+'/assets/icons/settings-png/bluetooth.png'}
   SettingsSidebarIcon{x:340.25;y:20.25;width:23;height:23;source:'file://'+Quickshell.shellDir+'/assets/icons/settings-png/bluetooth.png'}
   Repeater{model:['bluetooth/bluetooth.svg','sun-small.svg','sun-huge.svg','music/play.svg','search.svg']
    Item{required property string modelData;required property int index;x:20.25+index*70;y:140.25;width:40;height:40;scale:1.25
     CFClippingRect{anchors.fill:parent;radius:20;color:'transparent'
      CFVI{anchors.centerIn:parent;icon:modelData;size:20}
     }
    }
   }
  }
  function sample(item){return {width:item.width,height:item.height,dpr:item.Screen.devicePixelRatio,decode:[item.sourceSize.width,item.sourceSize.height],texture:[item.layer.textureSize.width,item.layer.textureSize.height],source:String(item.source)}}

  Timer{interval:1000;running:true;onTriggered:{
   if(!tray.monochrome || colored.monochrome){console.log('BAD_TRAY_CLASSIFICATION',tray.monochrome,colored.monochrome);Qt.exit(40);return}
   gallery.grabToImage(result=>{try{result.saveToFile(Quickshell.env('RASTER_CAPTURE'));console.log('RASTER_STATE '+JSON.stringify({dpr:Screen.devicePixelRatio,images:[rasterWindow.sample(rasterImage0),rasterWindow.sample(rasterImage1),rasterWindow.sample(rasterImage2),rasterWindow.sample(rasterImage3),rasterWindow.sample(rasterImage4),rasterWindow.sample(rasterImage5),rasterWindow.sample(tray.children[0].backer),rasterWindow.sample(colored.children[0].backer)]}));Qt.quit()}catch(error){console.log('CAPTURE_ERROR',error);Qt.exit(41)}})
  }}
 }
 Component.onCompleted:TopBarStyle.light=Quickshell.env('RASTER_LIGHT')==='1'
}''')
                (args.output/(phase+'.qml')).write_text((app/'shell.qml').read_text())
                for scale in [1, 1.25, 1.5, 1.75, 2]:
                    for theme in ['dark', 'light']:
                        name = f'{phase}-{scale}-{theme}'
                        output = args.output/(name+'.png')
                        env.update(QT_SCALE_FACTOR=str(scale), RASTER_CAPTURE=str(output), RASTER_LIGHT='1' if theme == 'light' else '0')
                        try:
                            result = subprocess.run([str(args.qs), '-p', str(app)], env=env, capture_output=True, text=True, timeout=8)
                        except subprocess.TimeoutExpired as error:
                            (args.output/(name+'.log')).write_bytes((error.stdout or b'')+(error.stderr or b''))
                            raise
                        log = result.stdout+result.stderr
                        (args.output/(name+'.log')).write_text(log)
                        assert result.returncode == 0 and output.exists(), log
                        for term in ['ReferenceError:', 'TypeError:', 'Binding loop', 'Cannot assign', 'Failed to load', 'BAD_TRAY_CLASSIFICATION', 'Unable to assign']:
                            assert term not in log, log
                        state = json.loads(log.split('RASTER_STATE ', 1)[1].split('\n', 1)[0])
                        assert abs(state['dpr']-scale) < .001, state
                        with Image.open(output) as picture:
                            assert picture.size == (round(420*scale), round(280*scale)), picture.size
                        # Every tint texture must exceed its physical target. Decode
                        # sizes remain in source pixels for the preexisting atlas.
                        if phase == 'after':
                            for im in state['images']:
                                if im['texture'][0] > 0:
                                    assert im['texture'][0] >= im['width']*scale*2, im
                            tray_image = [im for im in state['images'] if 'search-menubar' in im['source'] and im['width'] == 16][-1]
                            # Tray providers already rasterize at the requested size; do not
                            # upscale a small app bitmap only to downsample it again.
                            assert tray_image['decode'][0] == math.ceil(16*scale), tray_image
                        report.append(dict(phase=phase, scale=scale, theme=theme, **state))
        finally:
            compositor.terminate(); compositor.wait(timeout=10)
    (args.output/'result.json').write_text(json.dumps(report, indent=2))
    # A contact sheet only arranges real captures; it does not draw UI artwork.
    sheet = Image.new('RGB', (3360, 5*600), '#888888')
    draw = ImageDraw.Draw(sheet)
    for row, scale in enumerate([1,1.25,1.5,1.75,2]):
        for column, (phase, theme) in enumerate([('before','dark'),('after','dark'),('before','light'),('after','light')]):
            with Image.open(args.output/f'{phase}-{scale}-{theme}.png') as im:
                draw.text((column*840+8,row*600+8), f'{phase} {scale*100:g}% {theme}', fill='white')
                sheet.paste(im, (column*840,row*600+30))
    sheet.save(args.output/'comparison.png')
    print('PASS: 20 real Qt GPU renders, 100/125/150/175/200%, dark/light, tint/decode DPR and tray classification')


if __name__ == '__main__':
    main()
