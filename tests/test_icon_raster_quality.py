"""Sampling pass regressions: balanced QML, no geometry/art/glass changes."""
from pathlib import Path
import importlib.util
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('rasterquality', ROOT/'modules/quickintosh/icon-raster-quality.py')
raster = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(raster)


class RasterQuality(unittest.TestCase):
    def test_inline_properties_nested_expressions_and_idempotence(self):
        source = '''import QtQuick
Image {
 width:16;height:16;source: '/assets/icons/settings-png/search-menubar.png'
 sourceSize:Qt.size(256,256);smooth:true;mipmap:true
 layer.enabled:true;layer.smooth:true;layer.textureSize:Qt.size(64,64)
 layer.effect:ShaderEffect{property var source;property color tint:'#fff'}
}'''
        result = raster.rasterize_icon_layers(source)
        self.assertEqual(result, raster.rasterize_icon_layers(result))
        self.assertIn('width:16;height:16', result)
        self.assertIn('sourceSize:Qt.size(256,256)', result)
        self.assertIn("property color tint:'#fff'", result)
        self.assertIn('width*Screen.devicePixelRatio*3', result)
        self.assertEqual(result.count('layer.textureSize:'), 1)
        self.assertIn('layer.mipmap: false', result)

    def test_crop_keeps_source_coordinate_space(self):
        source = "Image{source:'/icons/settings-png/wifiWidget.png';sourceSize:Qt.size(128,128);sourceClipRect:{const b=[39,48,61,48];return Qt.rect(...b)};smooth:false}"
        result = raster.rasterize_icon_layers(source)
        self.assertIn('sourceSize:Qt.size(128,128)', result)
        self.assertIn('sourceClipRect:{const b=[39,48,61,48];return Qt.rect(...b)}', result)
        self.assertIn('smooth: true', result)
        self.assertEqual(result.count('sourceSize:'), 1)

    def test_backgrounds_and_nonimage_layers_are_untouched(self):
        for source in ["Image{source:'/wallpaper.jpg';smooth:false;layer.enabled:true}",
                       "Item{layer.enabled:true;layer.textureSize:Qt.size(80,80)}",
                       "ShaderEffect{property var source;property color tint:'white'}"]:
            self.assertEqual(source, raster.rasterize_icon_layers(source))

    def test_comments_and_braces_inside_urls(self):
        source = '''Image{source:'file:///icons/{x}.png'; // } fake close
 layer.enabled:true
 layer.effect:ShaderEffect{property string x:'{'}
}'''
        result = raster.rasterize_icon_layers(source)
        self.assertIn("source:'file:///icons/{x}.png'", result)
        self.assertEqual(result, raster.rasterize_icon_layers(result))

    def test_late_allowlist_and_symlink_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root/'original.qml'
            source = "Image{source:'/icons/a.png';smooth:false;layer.enabled:true}"
            original.write_text(source)
            status = root/'ui/topbar/statusarea'
            status.mkdir(parents=True)
            (status/'StatusArea.qml').symlink_to(original)
            for path in ['island-shelf/ShelfIcon.qml', 'finder/Finder.qml',
                         'ui/topbar/statusarea/spotlight/SpotlightWindow.qml']:
                p = root/path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(source)
            self.assertEqual(raster.apply_late(root), ['ui/topbar/statusarea/StatusArea.qml'])
            self.assertEqual(original.read_text(), source)
            self.assertEqual(raster.apply_late(root), [])
            self.assertEqual((root/'finder/Finder.qml').read_text(), source)
            self.assertEqual((status/'spotlight/SpotlightWindow.qml').read_text(), source)


if __name__ == '__main__':
    unittest.main()
