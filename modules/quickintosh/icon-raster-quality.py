"""Preserve icon detail across PNG decoding, tint layers and fractional DPI.

The normal invocation retains the existing early build pass. Run ROOT --late
once PNG/status integrations have finished; that pass is idempotent and never
changes artwork, control geometry, colors, actions or glass shaders.
"""
from pathlib import Path
import sys

def apply_shared(root):
    p=root/'components/CFClippingRect.qml'
    s=p.read_text().replace('import QtQuick\n', 'import QtQuick\nimport QtQuick.Window\n',1).replace('    property alias antialiasing:', '''    property real rasterScale: 1
        readonly property real rasterDpr: Math.max(1, root.Screen.devicePixelRatio) * Math.max(2, rasterScale)
        property alias antialiasing:''',1)
    # Nearest-neighbour sampling undoes the antialiasing of every vector icon
    # inside the offscreen clip, especially while its control animates to 1.25x.
    s=s.replace('        layer.enabled: true', '        layer.enabled: true\n        layer.smooth: true\n        antialiasing: true\n        layer.textureSize: Qt.size(Math.max(1,Math.ceil(width*root.rasterDpr)),Math.max(1,Math.ceil(height*root.rasterDpr)))',1)
    s=s.replace('            smooth: false', '            smooth: true').replace('            mipmap: false', '            mipmap: true')
    s=s.replace('            sourceItem: contentItemContainer', '''            sourceItem: contentItemContainer
                textureSize: Qt.size(Math.max(1,Math.ceil(contentItemContainer.width*root.rasterDpr)),
                                     Math.max(1,Math.ceil(contentItemContainer.height*root.rasterDpr)))''',1)
    p.write_text(s)
    p=root/'components/CFVI.qml'
    s=p.read_text().replace('Math.ceil(vi.width * 3)', 'Math.ceil(vi.width * 3 * Math.max(1, vi.Screen.devicePixelRatio))').replace('Math.ceil(vi.height * 3)', 'Math.ceil(vi.height * 3 * Math.max(1, vi.Screen.devicePixelRatio))')
    p.write_text(s)
    # Canvas glyphs retain their original logical coordinates and size. The clip
    # above supplies DPI-aware compositing without scaling the artwork twice.
    p=root/'components/PlayerGlyph.qml'
    s=p.read_text().replace('    id: g','    id: g\n    smooth: true\n    antialiasing: true',1)
    p.write_text(s)



def apply_early(root):
    apply_shared(root)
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
    # The password material samples the full background, not the animated content frame.
    s=s.replace('src: lockBackdrop.blurSource\n                        frame: content','src: lockBackdrop.blurSource\n                        frame: background\n                        protectTextContrast: true',1)

    # The visible numbers are the glass pass, not a second opaque text layer.
    anchor='            property variant maskTex: clockRow'
    assert anchor in s
    s=s.replace(anchor,'            property variant maskTex: clockMask\n            property vector2d maskSize: Qt.vector2d(Math.max(1,clockMask.textureSize.width),Math.max(1,clockMask.textureSize.height))',1)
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
    s=s.replace('property vector2d screenOrigin: Qt.vector2d(0, 0)','property vector2d screenOrigin: Qt.vector2d(0, 0)\n            property vector2d sceneAxisX: Qt.vector2d(clockRow.width, 0)\n            property vector2d sceneAxisY: Qt.vector2d(0, clockRow.height)',1)
    s=s.replace('var p = clockRow.mapToItem(background, 0, 0)',"""var p = clockRow.mapToItem(background, 0, 0)
                    const rx=clockRow.mapToItem(background,clockRow.width,0),ry=clockRow.mapToItem(background,0,clockRow.height)
                    const ax=Qt.vector2d(rx.x-p.x,rx.y-p.y),ay=Qt.vector2d(ry.x-p.x,ry.y-p.y)
                    if(ax.x!==sceneAxisX.x || ax.y!==sceneAxisX.y)sceneAxisX=ax
                    if(ay.x!==sceneAxisY.x || ay.y!==sceneAxisY.y)sceneAxisY=ay""",1)


    s=s.replace('                    id: pill\n','                    id: pill\n                    rasterScale:2\n                    antialiasing:true\n',1)
    p.write_text(s)
    p=root/'ui/lockscreen/mac/Glass.qml';s=p.read_text().replace('        radius: gg.cornerR','        antialiasing:true\n        radius: gg.cornerR',1);p.write_text(s)
    p=root/'ui/lockscreen/mac/liquidglass.frag';s=p.read_text().replace('float cov = clamp(0.5 - sd, 0.0, 1.0);','float aa = max(fwidth(sd), 0.001);\n    float cov = clamp(0.5 - sd / aa, 0.0, 1.0);');p.write_text(s)
    p=root/'ui/lockscreen/mac/contourglow.frag';s=p.read_text().replace('float inside = 1.0 - smoothstep(-0.3, 0.6, d);','float aa = max(fwidth(d), 0.001);\n    float inside = 1.0 - smoothstep(-0.5 * aa, 0.5 * aa, d);');p.write_text(s)


def qml_mask(text):
    """Mask comments/strings while preserving offsets for balanced QML blocks."""
    import re
    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`',
                  lambda m: ''.join('\n' if c == '\n' else ' ' for c in m[0]), text)


def rasterize_icon_layers(text):
    """Only change sampling on existing icon images, never a glass/container layer."""
    import re
    mask = qml_mask(text)
    edits = []
    for match in re.finditer(r'\b(Image|VectorImage)\s*\{', mask):
        start = match.end()
        depth, end = 1, start
        while depth and end < len(mask):
            depth += (mask[end] == '{') - (mask[end] == '}')
            end += 1
        if depth:
            raise ValueError('Unbalanced icon QML')
        body = text[start:end-1]
        # These are existing icon assets, not album artwork/background images.
        if not re.search(r'(?:/icons/|/pngs/|iconSource|resolvedSource|networkIcon|volumeIconName)', body):
            continue
        direct = list(mask[start:end-1])
        depth = 0
        for i, char in enumerate(direct):
            if char == '{':
                depth += 1
            if depth:
                direct[i] = ' '
            if char == '}':
                depth -= 1
        direct = ''.join(direct)
        additions = []

        def set_property(name, value):
            nonlocal body
            prop = re.search(r'(?<![\w.])'+re.escape(name)+r'\s*:', direct)
            if not prop:
                additions.append(name+': '+value)
                return
            a, b, level = prop.end(), prop.end(), 0
            # Existing Qt.size()/expressions can span lines and nest parentheses.
            while b < len(direct):
                c = direct[b]
                if c in '([':
                    level += 1
                elif c in ')]':
                    level -= 1
                if level == 0 and c in ';\n':
                    break
                b += 1
            edits.append((start+a, start+b, ' '+value))

        # Keep sourceClipRect's source-pixel coordinate space intact. The existing
        # PNG sourceSize (128/256) already exceeds the physical icon dimensions.
        if match[1] == 'Image':
            set_property('smooth', 'true')
            set_property('mipmap', 'true')
            if not re.search(r'\bsourceSize\s*[:.]|\bsourceClipRect\s*:', direct):
                set_property('sourceSize', 'Qt.size(Math.max(1,Math.ceil(width*Screen.devicePixelRatio*2)), Math.max(1,Math.ceil(height*Screen.devicePixelRatio*2)))')
        if re.search(r'\blayer\.enabled\s*:', direct):
            set_property('layer.smooth', 'true')
            set_property('layer.mipmap', 'false')
            set_property('layer.textureSize', 'Qt.size(Math.max(64,Math.ceil(width*Screen.devicePixelRatio*3)), Math.max(64,Math.ceil(height*Screen.devicePixelRatio*3)))')
        if additions:
            edits.append((start, start, '\n        // Keep icon textures above physical resolution without reducing the existing 64px budget.\n        '+'\n        '.join(additions)+'\n'))
    for a, b, value in sorted(edits, reverse=True):
        text = text[:a]+value+text[b:]
    if edits and 'import QtQuick.Window\n' not in text:
        text = 'import QtQuick.Window\n'+text
    return text


def apply_late(root):
    # Explicitly excludes Finder, shelf, menu-actions and large Spotlight images.
    paths = [root/'components/BarLogo.qml',
             root/'ui/topbar/notch/dashboard/TintedIcon.qml']
    status = root/'ui/topbar/statusarea'
    if status.exists():
        paths += [p for p in status.rglob('*.qml') if 'spotlight' not in p.relative_to(status).parts]
    changed = []
    for path in paths:
        if not path.exists():
            continue
        old = path.read_text()
        new = rasterize_icon_layers(old)
        if old != new:
            # Never follow a symlink into the original/private baseline bundle.
            if path.is_symlink():
                path.unlink()
            else:
                path.chmod(path.stat().st_mode | 0o200)
            path.write_text(new)
            changed.append(str(path.relative_to(root)))
    return changed


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--late', action='store_true', help='Run after PNG/status integrations; safe to repeat')
    args = parser.parse_args()
    if args.late:
        for name in apply_late(args.root):
            print(name)
    else:
        apply_early(args.root)
