from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'modules/quickintosh/settings'))
import printing


class Devices(unittest.TestCase):
    def test_status_never_activates_idle_cups(self):
        with patch.object(printing, 'command', return_value=CompletedProcess([],0,'LoadState=loaded\nActiveState=inactive\n')) as command:
            self.assertFalse(printing.info()['available'])
            command.assert_called_once_with(['systemctl','show','cups.service','-p','LoadState','-p','ActiveState'])

    @patch.object(printing, 'service', return_value=('private',True))
    def test_private_queues_and_jobs(self, _):
        with patch.object(printing,'cups',side_effect=[
                CompletedProcess([],0,'printer Desk is idle\nsystem default destination: Desk\n'),
                CompletedProcess([],0,'Desk-42 test\n')]):
            result=printing.info()
            self.assertEqual(result['default'],'Desk')
            self.assertEqual(result['printers'][0]['name'],'Desk')
            self.assertEqual(len(result['jobs']),1)
        with patch.object(printing,'info',return_value=result),self.assertRaises(RuntimeError):
            printing.action('printer-stop',{},None)

    @patch.object(printing,'info',return_value=dict(available=True,mode='private',printers=[]))
    def test_driverless_only(self,_):
        with patch.object(printing,'cups',return_value=CompletedProcess([],0)) as cups:
            for address in ('file:///tmp/output','ipp://user:secret@printer.local','http://printer'):
                with self.assertRaises(ValueError):
                    printing.action('printer-add',dict(name='Office',uri=address),None)
            cups.assert_not_called()
            printing.action('printer-add',dict(name='Office',uri='ipps://printer.local/ipp/print'),None)
            cups.assert_called_once_with('lpadmin','private','-p','Office','-E','-v','ipps://printer.local/ipp/print','-m','everywhere')

    def test_scan_does_not_start_printing(self):
        with patch.object(printing,'command',return_value=CompletedProcess([],0,'USB scanner\n')) as cmd:
            self.assertEqual(printing.action('scanner-search',{},None),['USB scanner'])
            self.assertEqual(cmd.call_count,1)
            self.assertEqual(cmd.call_args.args[0][0],'scanimage')


if __name__=='__main__':
    unittest.main()
