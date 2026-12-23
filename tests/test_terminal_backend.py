import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/island-shelf'))
from terminal_backend import run


class DirectoryTests(unittest.TestCase):
    def test_directory_survives_a_nonzero_exit_without_mixing_with_output(self):
        with tempfile.TemporaryDirectory() as home:
            subdir = Path(home, 'São Paulo\n').resolve()
            subdir.mkdir()
            events = []
            code = run(dict(cwd=home, command="cd 'São Paulo\n' && printf '/fake'; exit 7"), events.append)
            self.assertEqual(code, 7)
            self.assertEqual(events[-1], dict(type='exit', code=7, cwd=str(subdir)))
            self.assertEqual(''.join(e.get('text','') for e in events), '/fake')
            for cwd in [events[-1]['cwd'], home]:
                events.clear()
                run(dict(cwd=cwd, command='pwd -P'), events.append)
                self.assertEqual(''.join(e.get('text','') for e in events), str(Path(cwd).resolve())+'\n')

    def test_no_silent_fallback_after_directory_disappears(self):
        with tempfile.TemporaryDirectory() as home:
            pass
        for cwd in [home, 'relative', 42]:
            with self.assertRaises(ValueError):
                run(dict(cwd=cwd, command='pwd'), self.fail)

    def test_exec_without_exit_trap_keeps_previous_directory(self):
        with tempfile.TemporaryDirectory() as home:
            events = []
            run(dict(cwd=home, command='exec true'), events.append)
            self.assertEqual(events[-1]['cwd'], home)


if __name__=='__main__':
    unittest.main()
