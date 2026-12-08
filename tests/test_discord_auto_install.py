"""Install the repair service in a temporary home without touching systemd."""
from pathlib import Path
import os,subprocess,tempfile,unittest

class AutoInstall(unittest.TestCase):
 def test_complete_companion_payload_and_repeatable_service_install(self):
  repo=Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory(prefix='qi-discord-install-') as tmp:
   home=Path(tmp);bin=home/'test-bin';bin.mkdir();calls=home/'systemctl-calls'
   systemctl=bin/'systemctl';systemctl.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/systemctl-calls"\n');systemctl.chmod(0o755)
   manual=home/'.local/bin/quickintosh-discord-install';manual.parent.mkdir(parents=True);manual.write_text('existing managed Arch launcher');manual.chmod(0o755)
   env=dict(os.environ,HOME=tmp,PATH=str(bin)+':'+os.environ['PATH'])
   script=repo/'tools/install-discord-auto-repair.sh'
   for _ in range(2):subprocess.run(['bash',str(script)],env=env,check=True,capture_output=True)
   payload=home/'.local/share/quickintosh/discord-repair'
   for name in ['guard.py','install-clients.py','main-hook.cjs','electron-menu.cjs','discord-bridge.js']:
    self.assertEqual((payload/name).read_bytes(),(repo/'modules/quickintosh/voice'/name).read_bytes())
   commands=calls.read_text().splitlines()
   self.assertEqual(commands.count('--user enable --now quickintosh-discord-watch.service'),2)
   self.assertEqual(commands.count('--user start quickintosh-discord-repair.service'),2)
   self.assertTrue((home/'.local/bin/quickintosh-discord-watch').stat().st_mode & 0o100)
   self.assertIn('QI_DISCORD_WATCH_OWNER=1',(home/'.local/bin/quickintosh-discord-watch').read_text())
   self.assertEqual(len(list((home/'.config/systemd/user').glob('*watch.service'))),1)
   self.assertEqual(manual.read_text(),'existing managed Arch launcher')
   self.assertTrue((home/'.local/bin/quickintosh-discord-repair').is_file())
   self.assertIn('ExecStart=%h/.local/bin/quickintosh-discord-repair',(home/'.config/systemd/user/quickintosh-discord-repair.service').read_text())

if __name__=='__main__':unittest.main()
