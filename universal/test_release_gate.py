import json
from pathlib import Path
import unittest
from release_gate import check_guest, check, IMAGES


class PromotionGuard(unittest.TestCase):
    def test_partial_runs_never_qualify(self):
        for name, spec in IMAGES.items():
            image = spec.get('sha512') or spec['sha256']
            record = (f'QI_TARGET={name}\nQI_IMAGE={image}\nQI_CANDIDATE_SHA256=hash\n'
                      'QI_VERSION=version\nQI_BUNDLE=bundle\nQI_STORE=absent\n'
                      'QI_TRANSACTION_SUCCESS\nQI_GUEST_SUCCESS\nQI_GUEST_EXIT=0\n')
            with self.assertRaises(ValueError):
                check_guest(name, record, 'hash', 'version', 'bundle')
            with self.assertRaisesRegex(ValueError, 'CANDIDATE_SHA256'):
                check_guest(name, record, 'other', 'version', 'bundle')

    def test_review_and_source_must_match(self):
        data = json.dumps(dict(commit='a'*40, components=[dict(name='package', tree='hash')])).encode()
        for commit, error in [('a'*40, 'license'), ('b'*40, 'source')]:
            with self.assertRaisesRegex(ValueError, error):
                check(data, [], Path('.'), commit)

    def test_promotion_requires_main_and_immutability(self):
        from unittest.mock import patch
        from promote import freshness, promote
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaises(ValueError):
                promote(None, None)
        for head, immutable, releases in [('old', True, []), ('ok', False, []),
                                           ('ok', True, [{'tag_name':'2026.12.13.23'}])]:
            with patch('promote.api', side_effect=[{'sha':head},{'enabled':immutable}]):
                with self.assertRaises(ValueError):
                    freshness('ok','2026.12.13.22',releases)

    def test_pack_must_match_all_signed_ranges(self):
        from tempfile import TemporaryDirectory
        from promote import verify_packs
        import hashlib
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory/'runtime-0001.pack'
            items = [dict(pack=path.name, offset=0, size=2, sha256=hashlib.sha256(b'ok').hexdigest())]
            path.write_bytes(b'ok')
            verify_packs(directory, items)
            for bad in (b'o', b'no', b'okextra'):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    verify_packs(directory, items)
