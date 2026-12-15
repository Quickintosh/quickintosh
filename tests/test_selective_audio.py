"""Run under an isolated PipeWire server with two senders and two captures."""
import json
import os
import subprocess
import sys
import unittest


@unittest.skipUnless(os.getenv('QI_PRIVATE_SOUND')=='1' and os.getenv('XDG_RUNTIME_DIR','').startswith('/tmp/'), 'private PipeWire required')
class Audio(unittest.TestCase):
    def test_selective_links(self):
        with subprocess.Popen([sys.executable,os.environ['QI_SEND_SCRIPT']],
                              text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            def read():
                return json.loads(proc.stdout.readline())
            try:
                apps={x['name']:x['key'] for x in read()['apps']}
                def configure(level):
                    config=dict(target=apps['Call'],levels={apps['Music']:level,apps['Video']:.3})
                    proc.stdin.write(json.dumps(config)+'\n')
                    proc.stdin.flush()
                    for _ in range(6):
                        if len(read()['active'])==2:
                            return
                    self.fail('Missing active routes')
                configure(.4)
                configure(.1)
                links=subprocess.check_output(['pw-link','-l'],text=True)
                for name in ('Music','Video'):
                    self.assertIn(name+':output_FL',links)
                for name in ('Call','Private'):
                    inputs=links.split('\n'+name+':input_FL\n',1)[1].split('\n')
                    peers=[]
                    for line in inputs:
                        if not line.startswith(' '):break
                        peers.append(line)
                    self.assertTrue(any('qa:monitor' in line for line in peers))
                    self.assertEqual(sum('qi-send-' in line for line in peers),2 if name=='Call' else 0)
                # A slider update and deselection can arrive in a single read.
                proc.stdin.write(json.dumps(dict(target=apps['Call'],levels={apps['Music']:.2}))+'\n{}\n')
                proc.stdin.flush()
                for _ in range(6):
                    if not read()['active']:
                        break
                else:
                    self.fail('Deselect did not stop the mix')
                self.assertNotIn('qi-send-',subprocess.check_output(['pw-link','-l'],text=True))
            finally:
                proc.stdin.close()
                proc.wait(timeout=5)
            self.assertNotIn('qi-send-',subprocess.check_output(['pw-link','-l'],text=True))


if __name__=='__main__':
    unittest.main()
