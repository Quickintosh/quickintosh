from pathlib import Path
import importlib.util,tempfile,unittest,subprocess,os,shutil
spec=importlib.util.spec_from_file_location('repair',Path(__file__).resolve().parents[1]/'tools/repair-env-command.py');repair=importlib.util.module_from_spec(spec);spec.loader.exec_module(repair)
class EnvironmentCommand(unittest.TestCase):
 def test_repaired_command_executes_arguments_and_keeps_sourced_setup(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);path=home/'.local/bin/env';path.parent.mkdir(parents=True)
   setup='#!/bin/sh\n# add binaries to PATH\nexport EXAMPLE_SETTING=preserved\n';path.write_text(setup);path.chmod(0o755)
   profile=home/'.profile';profile.write_text('. "$HOME/.local/bin/env"\n')
   executable=shutil.which('env',path='/usr/bin:/bin') or '/run/current-system/sw/bin/env'
   self.assertTrue(repair.repair(home,executable))
   result=subprocess.check_output([str(path),'LAUNCH_PROBE=works','sh','-c','printf %s "$LAUNCH_PROBE"'],text=True)
   self.assertEqual(result,'works');self.assertEqual((home/'.config/shell/environment.sh').read_text(),setup)
   self.assertEqual(profile.read_text(),'. "$HOME/.config/shell/environment.sh"\n');self.assertFalse(repair.repair(home,executable))
 def test_unknown_executable_is_preserved(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);p=home/'.local/bin/env';p.parent.mkdir(parents=True);p.write_text('#!/bin/sh\nexec /usr/bin/env "$@"\n')
   with self.assertRaises(ValueError):repair.repair(home)
   self.assertFalse(p.is_symlink())
if __name__=='__main__':unittest.main()
