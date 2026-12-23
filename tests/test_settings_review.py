"""The regrouped Settings pages keep their sections and choices."""
from pathlib import Path
import unittest

PAGES = Path(__file__).resolve().parents[1] / 'shell/src/ui/settings/pages'


class SettingsReview(unittest.TestCase):
    def test_dock_sections(self):
        page = (PAGES / 'DockPage.qml').read_text()
        for name in ['Size & Magnification', 'Folders & Trash', 'Recent Applications']:
            self.assertIn(name, page)

    def test_lock_preview_comes_first(self):
        page = (PAGES / 'LockScreenPage.qml').read_text()
        self.assertLess(page.index('title: I18n.tr("Aperçu")'),
                        page.index('title: I18n.tr("Apparence de l'))

    def test_capture_paths(self):
        self.assertEqual((PAGES / 'CapturePage.qml').read_text().count('SettingsPathRow{'), 2)

    def test_enum_dimming_has_three_choices(self):
        page = (PAGES / 'WidgetsPage.qml').read_text()
        self.assertIn("['auto','always','never'][index]", page)
        self.assertNotIn('checked:WidgetState.dimWidgets', page)


if __name__ == '__main__':
    unittest.main()
