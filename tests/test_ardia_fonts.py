"""Ardia must see the user's fonts, not the shell's private widget fonts.

The sandbox test needs a built package:
  QUICKINTOSH_ARDIA_TEST_PACKAGE=$(nix build --no-link --print-out-paths .#ardia) \
    python3 -m unittest tests.test_ardia_fonts
"""
import os,re,shutil,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/'nix/ardia/default.nix').read_text()
PACKAGE=os.environ.get('QUICKINTOSH_ARDIA_TEST_PACKAGE')
WIDGET_FONTS=ROOT/'modules/quickintosh/widget-review/fonts'

class ArdiaFontSource(unittest.TestCase):
    def test_sandbox_replaces_the_inherited_font_configuration(self):
        self.assertRegex(SOURCE,r'export FONTCONFIG_FILE=\$\{fontsConf\}')
    def test_host_fonts_are_mounted_read_only(self):
        for path in ('/usr/share/fonts','/usr/local/share/fonts'):
            self.assertRegex(SOURCE,r'--ro-bind-try '+re.escape(path)+' ')

@unittest.skipUnless(PACKAGE and shutil.which('fc-match'),'needs a built Ardia package and fc-match')
class ArdiaFontSandbox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=tempfile.TemporaryDirectory(dir=Path.home()/'.cache');root=Path(cls.directory.name)
        # What the shell exports: only its widget fonts.
        leaked=root/'leaked.conf'
        leaked.write_text(f'<?xml version="1.0"?><fontconfig><dir>{WIDGET_FONTS}</dir><cachedir>{root}/cache</cachedir></fontconfig>')
        fc_match=os.environ.get('QUICKINTOSH_FC_MATCH') or os.path.realpath(shutil.which('fc-match'))
        probe=root/'probe.sh'
        probe.write_text('. /etc/profile\nfor f in "$@";do '+fc_match+' -f "%{family[0]}\\n" "$f";done\n')
        # Same bubblewrap command as the browser, running the probe instead.
        script=(Path(PACKAGE)/'bin/ardia-browser').resolve().read_text()
        script,count=re.subn(r'/nix/store/\S+-container-init(?: \S+-init)?|/nix/store/\S+-container-init',f'/bin/sh {probe}',script)
        assert count,'container init not found'
        wrapper=root/'wrapper';wrapper.write_text(script);wrapper.chmod(0o755)
        cls.wrapper=wrapper;cls.env=dict(os.environ,FONTCONFIG_FILE=str(leaked))
    @classmethod
    def tearDownClass(cls):cls.directory.cleanup()
    def match(self,*names):
        result=subprocess.run([self.wrapper,*names],env=self.env,text=True,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stderr)
        return dict(zip(names,result.stdout.splitlines()[-len(names):]))
    def test_web_fonts_never_fall_back_to_widget_fonts(self):
        widget={'DM Serif Display','Oswald','Anton','Bungee','Marck Script','Poiret One','Baloo 2','Sora','Space Mono','DM Sans'}
        names=['Helvetica','Arial','Segoe UI','sans-serif','serif','monospace','system-ui','sans-serif:bold']
        found=self.match(*names)
        self.assertEqual(len(found),len(names),found)
        for name,family in found.items():self.assertNotIn(family,widget,name)
        self.assertNotEqual(found['sans-serif'],found['monospace'],found)
    def test_generic_emoji_uses_apple_color_emoji(self):
        self.assertEqual(self.match('emoji')['emoji'],'Apple Color Emoji')
    @unittest.skipUnless(list(Path('/usr/share/fonts').rglob('NotoSans-Regular.ttf')) if Path('/usr/share/fonts').is_dir() else [],'host has no Noto Sans')
    def test_host_fonts_are_visible(self):
        self.assertEqual(self.match('Noto Sans')['Noto Sans'],'Noto Sans')
if __name__=='__main__':unittest.main()
