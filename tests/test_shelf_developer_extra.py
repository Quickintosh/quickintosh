"""Offline tests for the developer shelf, with optional independent QR validation."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from developer_tools import transform


class DeveloperShelfTests(unittest.TestCase):
    def test_encoding_pairs(self):
        value = 'Olá 👋\n"/<>'
        for mode in ('base32','base64url','jsonstring'):
            self.assertEqual(transform(transform(value,mode),'un'+mode),value)
        with self.assertRaises(ValueError):
            transform('null','unjsonstring')

    def test_text_dates_and_hashes(self):
        self.assertEqual(transform('1970-01-01T01:00:00+01:00','iso'),'0')
        self.assertEqual(transform(' x \n y ','trim'),'x\ny')
        self.assertEqual(transform('x\ny','reverse'),'y\nx')
        self.assertEqual(list(json.loads(transform('{"b":1,"a":2}','sortjson'))),['a','b'])
        for name in ('sha3_256','sha3_512','blake2s','blake2b','sha224','sha384'):
            self.assertEqual(transform('abc',name),hashlib.new(name,b'abc').hexdigest())

    def test_qr_boundaries(self):
        for value in ('', 'a'*106, 'é'*53):
            with self.assertRaises(ValueError):
                transform(value,'qr')
        data = transform('a'*105,'qr')
        self.assertTrue(data.startswith('data:image/png;base64,'))
        self.assertTrue(base64.b64decode(data.split(',')[1]).startswith(b'\x89PNG\r\n\x1a\n'))

    @unittest.skipUnless(shutil.which('zbarimg'),'Optional QR reference decoder unavailable')
    def test_qr_roundtrip(self):
        for text in ('a','Olá 🌍','https://example.com','x'*104,'y'*105):
            png = base64.b64decode(transform(text,'qr').split(',')[1])
            output = subprocess.check_output(['zbarimg','--nodbus','--quiet','--raw','-'],input=png,timeout=4)
            self.assertEqual(output,text.encode()+b'\n')


if __name__ == '__main__':
    unittest.main()
