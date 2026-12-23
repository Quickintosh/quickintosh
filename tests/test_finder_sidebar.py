"""Exercise Finder sidebar initialization with a private XDG profile."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

PROFILE = Path(__file__).resolve().parents[1]/'modules/quickintosh/desktop-profile.py'


class FinderSidebar(unittest.TestCase):
    def test_defaults_and_removals(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            config = home/'.config'
            bookmarks = config/'gtk-3.0/bookmarks'
            bookmarks.parent.mkdir(parents=True)
            names = ['Desktop', 'Downloads', 'Documentos', 'Minhas imagens',
                     'Vídeos', 'Músicas', 'Público', 'Modelos']
            keys = 'DESKTOP DOWNLOAD DOCUMENTS PICTURES VIDEOS MUSIC PUBLICSHARE TEMPLATES'.split()
            for name in names:
                (home/name).mkdir()
            (config/'user-dirs.dirs').write_text(''.join(
                f'XDG_{key}_DIR="$HOME/{name}"\n' for key, name in zip(keys, names)))
            original = 'smb://server/share Work\n'+(home/'Downloads').as_uri()+' Custom'
            bookmarks.write_text(original)
            def enter():
                subprocess.run([sys.executable, '-c',
                    "import runpy,sys; runpy.run_path(sys.argv[1])['restore_sidebar'](True)",
                    str(PROFILE), 'noop'], cwd=PROFILE.parent,
                    env=dict(os.environ, HOME=temp, PYTHONPATH=str(PROFILE.parents[2]/'shell/src'), XDG_CONFIG_HOME=str(config)), check=True)
            enter()
            expected = [(home/name).as_uri() for name in names]
            expected[1] += ' Custom'
            expected.append('smb://server/share Work')
            self.assertEqual(bookmarks.read_text().splitlines(), expected)
            bookmarks.write_text(original)
            enter()
            self.assertEqual(bookmarks.read_text(), original)


if __name__ == '__main__':
    unittest.main()
