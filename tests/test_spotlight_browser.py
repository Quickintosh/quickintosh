"""Packaged Spotlight, with only synthetic home files and a private compositor."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import unittest

import test_spotlight_reopen as launcher


@unittest.skipUnless(all([launcher.SOURCE, launcher.QS, launcher.RUNTIME, launcher.SOCKET, launcher.SIGNATURE]),
                     'requires private compositor')
class Browser(unittest.TestCase):
    def test_navigation(self):
        for scale in map(float, os.getenv("SPOTLIGHT_SCALES", "1 1.25 1.5 2").split()):
            with self.subTest(scale=scale), launcher.SpotlightReopen().launcher() as (app, env):
                self.exercise(app, env, scale)

    def exercise(self, app, env, scale):
        from PIL import Image
        env['QT_SCALE_FACTOR'] = str(scale)
        (app/'shell.qml').write_text((Path(__file__).parent/'fixtures/spotlight_browser.qml').read_text())
        home = app.parent
        folder = home/'Documents'
        folder.mkdir()
        names = ['Café '+str(i)+'.txt' for i in range(50)]
        for name in names:
            (folder/name).write_text('Quickintosh\n\nPrévia de documento\n'+name)
        for i in range(3):
            shutil.copyfile(app/'assets/icons/finder.png', folder/f'Café {i}.png')
        picture = Image.open(app/'assets/icons/finder.png').convert('RGB')
        picture.save(folder/'Café.pdf',save_all=True,append_images=[picture])
        idx = home/'.cache/quickintosh/spotlight_file_index.txt'
        idx.parent.mkdir(parents=True)
        idx.write_text(''.join(str(folder/name)+'\n' for name in [*names,'Café.pdf','Café 0.png','Café 1.png','Café 2.png']))
        cmd = [launcher.QS,'-p',str(app)]
        log = home/'browser.log'
        out = os.getenv('QUICKINTOSH_CLIPBOARD_REVIEW')
        with log.open('w') as stream:
            proc = subprocess.Popen(cmd,env=env,stdout=stream,stderr=stream)

        def call(*args):
            return subprocess.check_output([*cmd,'ipc','call','testBrowser',*args],env=env,
                                           text=True,timeout=15,stderr=subprocess.DEVNULL)

        def state(**expected):
            data = {}
            for _ in range(42):
                if proc.poll() is not None:
                    break
                try:
                    data = json.loads(call('state'))
                    if data and all(data.get(k) == v for k,v in expected.items()):
                        return data
                except (ValueError,subprocess.CalledProcessError):
                    pass
                time.sleep(.08)
            self.fail(f'{expected} vs {data}\n{log.read_text()[-1200:]}')

        def key(name,ctrl=False):
            call('key',name,str(ctrl).lower())

        def snap(name):
            if not out:
                return
            time.sleep(.32)
            data = state()
            x = round(data['x']*scale)
            y = round(data['y']*scale)
            width = round(data['width']*scale)
            height = round(data['height']*scale)
            if name.startswith('options'):
                height = min(1080-y-12, max(height,round(330*scale)))
            if name == 'bar':
                x = max(12, x-20)
                width = min(1920-x-12, width+round(302*scale))
            region = f'{x-12},{y-12} {width+24}x{height+24}'
            subprocess.run(['grim','-g',region,str(Path(out)/f'{name}-{scale:g}.png')],env=env,check=True)

        try:
            state(visible=True,focus=True,section='')
            snap('initial')
            call('ask')
            state(width=320, height=52)
            snap('ask')
            call('query','Local example')
            state(width=540,focus=True)
            snap('question')
            call('query','')
            state(width=320)
            call('classic')
            state(width=540,section='')

            call('split')
            time.sleep(.45)
            snap('bar')
            key('1',True)
            state(section='applications',grid=True)
            snap('apps')

            def select_rows(value, minimum):
                call('menu')
                state(menu=True)
                for _ in range(4):
                    key('Down')
                key('Return')
                state(menu=True)
                for _ in range(value - minimum + 1):
                    key('Down')
                key('Return')
                state(menu=False, rows=value)

            select_rows(3, 2)
            state(width=680, columns=7, gridColumns=7)
            call('menu')
            state(menu=True)
            for _ in range(5):
                key('Down')
            key('Return')
            state(menu=True)
            for _ in range(9 - 4 + 1):
                key('Down')
            key('Return')
            data = state(menu=False, gridColumns=9, columns=9, width=680 + 2 * 88)
            start = data['index']
            key('Down')
            state(index=min(start + 9, data['count'] - 1))
            if start + 9 < data['count']:
                key('Up')
                state(index=start)
            key('Down')
            key('Menu')
            state(menu=True)
            key('Down')
            key('Down')
            key('Return')
            state(favorites=1,menu=False)
            call('filter','favorites')
            state(count=1)
            snap('favorites')
            call('menu')
            state(menu=True)
            snap('options')
            if scale == 1:
                light = state()['ink']
                for mode in ('dark','glass'):
                    call('theme',mode)
                    self.assertNotEqual(state(theme=mode,menu=True)['ink'],light)
                    snap('options-'+mode)
                call('theme','light')
                state(theme='light',menu=True)
            key('Down')
            key('Down')
            key('Down')
            key('Return')
            state(layout='list',grid=False,count=1)
            select_rows(6, 4)
            key('2',True)
            state(section='files',grid=False)
            snap('files')
            call('query','cafe')
            state(count=40)
            call('filter','.png')
            state(count=3)
            key('Down')
            key('Space')
            state(ready='image',rendered=True)
            snap('image')
            if scale == 1:
                for mode in ('dark','glass','light'):
                    call('theme',mode)
                    state(theme=mode, ready='image', rendered=True)
                    if mode != 'light': snap('image-'+mode)
            key('Right')
            state(index=2)
            key('Escape')
            state(focus=True,index=2,filter='.png',query='cafe')
            call('filter','.pdf')
            state(count=1)
            key('Y',True)
            state(ready='pdf',page=1)
            key('PageDown')
            state(ready='pdf',page=2)
            snap('pdf')
            key('Space')
            state(focus=True)
            call('filter','.txt')
            height = state(count=40)['height']
            # A page is as long as the list, which first grows to its new size.
            while time.sleep(.2) or height != (height := state(count=40)['height']):
                pass
            key('PageDown')
            self.assertGreater(state()['index'],1)
            key('Y',True)
            state(ready='text')
            snap('text')
            key('Escape')
            state(focus=True)
            key('Escape')
            state(section='applications',filter='favorites',count=1)
            key('Escape')
            state(section='')
            call('query','125 * 8')
            state(calc='1.000')
            self.assertGreaterEqual(state()['gap'],8)
            self.assertEqual(state()['label'],'Mostrar Resultados')
            snap('calculator')
            key('Down')
            state(expanded=True)
            call('theme','dark')
            key('3',True)
            state(section='actions')
            snap('actions')
            call('filter','capture')
            self.assertGreater(state()['count'],0)
            call('theme','glass')
            snap('glass')
            call('favorites')
            state(section='applications',filter='favorites',count=1)
            cfg = json.loads((home/'.config/quickintosh/shell-config.json').read_text())
            self.assertEqual(cfg['spotlight']['layoutMode'],'list')
            self.assertEqual(cfg['spotlight']['gridRows'],3)
            self.assertEqual(cfg['spotlight']['gridColumns'],9)
            self.assertEqual(cfg['spotlight']['listRows'],6)
            self.assertEqual(len(cfg['spotlight']['favoriteIds']),1)
            self.assertNotRegex(log.read_text(),r'Spotlight\w+.qml.*(?:ReferenceError|TypeError|Binding loop|Unable to assign)')
        finally:
            proc.terminate()
            proc.wait(timeout=6)
            if out:
                (Path(out)/f'browser-{scale:g}.log').write_text(log.read_text())


if __name__ == '__main__':
    unittest.main()
