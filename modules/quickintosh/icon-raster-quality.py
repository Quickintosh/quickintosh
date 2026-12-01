"""Keep clipped vector controls crisp on fractional-DPI outputs and zoom."""
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/'components/CFClippingRect.qml'
s=p.read_text().replace('    property alias antialiasing:', '''    property real rasterScale: 1
    readonly property real rasterDpr: Math.max(1, QsWindow.window?.screen?.devicePixelRatio || 1) * rasterScale
    property alias antialiasing:''',1)
# Nearest-neighbour sampling undoes the antialiasing of every vector icon
# inside the offscreen clip, especially while its control animates to 1.25x.
s=s.replace('        layer.enabled: true', '        layer.enabled: true\n        layer.smooth: true\n        antialiasing: true\n        layer.textureSize: Qt.size(Math.max(1,Math.ceil(width*root.rasterDpr)),Math.max(1,Math.ceil(height*root.rasterDpr)))',1)
s=s.replace('            smooth: false', '            smooth: true')
s=s.replace('            sourceItem: contentItemContainer', '''            sourceItem: contentItemContainer
            textureSize: Qt.size(Math.max(1,Math.ceil(contentItemContainer.width*root.rasterDpr)),
                                 Math.max(1,Math.ceil(contentItemContainer.height*root.rasterDpr)))''',1)
p.write_text(s)
p=root/'components/CFVI.qml'
s=p.read_text().replace('Math.ceil(vi.width * 3)', 'Math.ceil(vi.width * Math.max(3, vi.Screen.devicePixelRatio))').replace('Math.ceil(vi.height * 3)', 'Math.ceil(vi.height * Math.max(3, vi.Screen.devicePixelRatio))')
p.write_text(s)
# Canvas glyphs retain their original logical coordinates and size. The clip
# above supplies DPI-aware compositing without scaling the artwork twice.
p=root/'components/PlayerGlyph.qml'
s=p.read_text().replace('    id: g','    id: g\n    smooth: true\n    antialiasing: true',1)
p.write_text(s)

# Lock-only supersampling: preserve glyph outlines through the glass mask and
# round the password silhouette at its animated/fractional display resolution.
p=root/'ui/lockscreen/LockSurface.qml';s=p.read_text()
# Sample only the lock background, including MacNowPlaying's animated artwork.
# Never capture login controls or desktop/application contents into the lock glass.
anchor='        id: lockBackdrop\n'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"        frozenSource: background\n        captureWindows: false\n        showDesktopItems: false\n        showDesktopWidgets: false\n",1)

s=s.replace('    readonly property real layoutScale:', '    readonly property real lockRasterScale:2*Math.max(1,root.screen?.devicePixelRatio || 1)\n    readonly property real layoutScale:',1)
a=s.index('            id: clockRow');b=s.index('        ShaderEffectSource {',a)
clock=s[a:b].replace('layer.smooth: true','layer.smooth: true\n            layer.textureSize:Qt.size(Math.max(1,Math.ceil(width*root.lockRasterScale)),Math.max(1,Math.ceil(height*root.lockRasterScale)))',1).replace('renderType: Text.NativeRendering','renderType: Text.CurveRendering')
s=s[:a]+clock+s[b:]
# The visible numbers are the glass pass, not a second opaque text layer.
anchor='            property variant maskTex: clockRow'
assert anchor in s
s=s.replace(anchor,'            property variant maskTex: clockMask',1)
pos=s.index('        ShaderEffect {\n            id: clockGlass')
s=s[:pos]+"""        ShaderEffectSource {
            id: clockMask
            sourceItem: clockRow
            hideSource: clockGlass.visible
            live: true
            visible: false
            textureSize: Qt.size(Math.max(1,Math.ceil(clockRow.width*root.lockRasterScale)),Math.max(1,Math.ceil(clockRow.height*root.lockRasterScale)))
        }

"""+s[pos:]
s=s.replace('property variant backTex: lockBackdrop.blurSource','property variant backTex: lockBackdrop.glyphSource || lockBackdrop.blurSource',1)
s=s.replace('var p = clockRow.mapToItem(null, 0, 0)','var p = clockRow.mapToItem(background, 0, 0)',1)

s=s.replace('                    id: pill\n','                    id: pill\n                    rasterScale:2\n                    antialiasing:true\n',1)
p.write_text(s)
p=root/'ui/lockscreen/mac/Glass.qml';s=p.read_text().replace('        radius: gg.cornerR','        antialiasing:true\n        radius: gg.cornerR',1);p.write_text(s)
p=root/'ui/lockscreen/mac/liquidglass.frag';s=p.read_text().replace('float cov = clamp(0.5 - sd, 0.0, 1.0);','float aa = max(fwidth(sd), 0.001);\n    float cov = clamp(0.5 - sd / aa, 0.0, 1.0);');p.write_text(s)
p=root/'ui/lockscreen/mac/contourglow.frag';s=p.read_text().replace('float inside = 1.0 - smoothstep(-0.3, 0.6, d);','float aa = max(fwidth(d), 0.001);\n    float inside = 1.0 - smoothstep(-0.5 * aa, 0.5 * aa, d);');p.write_text(s)
