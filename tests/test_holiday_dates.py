"""Run with the calendar's packaged Python interpreter."""
from pathlib import Path
import sys
import unittest
from importlib.util import find_spec

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))


@unittest.skipUnless(find_spec('holidays'), 'requires shelfPython')
class HolidayDates(unittest.TestCase):
    def test_region_and_year(self):
        from holiday_dates import dates
        br=dates('BR','pt_BR',2026)
        self.assertIn('Natal',br['2026-12-25'])
        self.assertIn('2026-04-03',br)
        self.assertIn('2027-01-01',br)
        self.assertNotIn('2026-07-04',br)
        self.assertIn('2026-07-04',dates('US','en',2026))
        self.assertIn('2026-10-12',dates('ES','es',2026))
        self.assertIn('2026-07-04',dates('US','pt_BR',2026))


if __name__=='__main__':
    unittest.main()
