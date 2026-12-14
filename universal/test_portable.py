import hashlib
import os
import json
from pathlib import Path
import tempfile
import unittest

from pack import pack
from portable import archive, relocate


class RuntimeTests(unittest.TestCase):
    def test_relocation_and_reproducible_ranges(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / 'source'
            source.mkdir()
            (source / 'bin').write_bytes(b'x' * (2**20 - 3) + b'/nix/store/lib\0')
            (source / 'link').symlink_to('/nix/store/library')
            components = []
            for name in ('a', 'b'):
                dest = base / name
                relocate(source, dest)
                self.assertEqual(os.readlink(dest / 'link'), '/opt/qi-rt/library')
                self.assertEqual((dest / 'bin').read_bytes(), b'x' * (2**20 - 3) + b'/opt/qi-rt/lib\0')
                item = archive(dest, base)
                self.assertEqual(item, archive(dest, base))
                components.append(item)
            (base / 'components.json').write_text(json.dumps(components))
            for item in pack(base, base / 'result'):
                with (base / 'result' / item['pack']).open('rb') as stream:
                    stream.seek(item['offset'])
                    self.assertEqual(hashlib.sha256(stream.read(item['size'])).hexdigest(), item['sha256'])


class LicenseReviewTests(unittest.TestCase):
    def test_reviews_follow_exact_contents(self):
        from audit import inventory
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/'fonts').mkdir()
            (base/'fonts/LICENSE').touch()
            (base/'fonts/Lucide-LICENSE.txt').touch()
            (base/'fonts/THIRD_PARTY_LICENSES').touch()
            (base/'fonts/test.svg').touch()
            (base/'fonts/voice.ogg').touch()
            (base/'fonts/SF-Pro-Test.otf').touch()
            components = [dict(name='fonts', tree='first')]
            reviews = {'first': dict(component='fonts', license='test', evidence='fixture',
                                     reviewer='unit test', redistribution=True)}
            result, = inventory(base, components, reviews)
            self.assertFalse(result['review_required'])
            self.assertEqual(result['notices'], ['fonts/LICENSE','fonts/Lucide-LICENSE.txt','fonts/THIRD_PARTY_LICENSES'])
            self.assertEqual(result['assets'],dict(fonts=1,images=1,media=1))
            self.assertEqual(result['review']['evidence'],'fixture')
            self.assertEqual(result['flagged_assets'], ['fonts/SF-Pro-Test.otf'])
            components[0]['tree'] = 'modified'
            result, = inventory(base, components, reviews)
            self.assertTrue(result['review_required'])


class ReuseTests(unittest.TestCase):
    def test_exact_cache_and_corruption(self):
        from portable import reuse
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            component = root/'desktop'
            component.mkdir()
            path = component/'config'
            path.write_text('original')
            old, output = root/'old', root/'output'
            old.mkdir()
            output.mkdir()
            record = archive(component, old)
            previous = {component.name:record}
            self.assertEqual(reuse(component, output, old, previous), record)
            filename = record['sha256']+'.tar.gz'
            self.assertTrue((old/filename).samefile(output/filename))
            (output/filename).unlink()
            path.write_text('modified')
            self.assertIsNone(reuse(component, output, old, previous))
            path.write_text('original')
            (old/filename).write_bytes(b'0'*record['size'])
            self.assertIsNone(reuse(component, output, old, previous))

    def test_build_checkpoint(self):
        from portable import checkpoint, resume_component
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            component = root/('a'*32+'-desktop')
            component.mkdir()
            contents = component/'config'
            contents.write_text('original')
            records = root/'.progress'
            records.mkdir()
            record = archive(component, root)
            self.assertIsNone(resume_component(component, root, records))
            checkpoint(records, record)
            self.assertEqual(resume_component(component, root, records), record)
            contents.write_text('damaged')
            self.assertIsNone(resume_component(component, root, records))
            contents.write_text('original')
            (root/(record['sha256']+'.tar.gz')).write_bytes(b'0'*record['size'])
            self.assertIsNone(resume_component(component, root, records))
