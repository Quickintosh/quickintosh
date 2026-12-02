# Lock clock glass calibration

The production integration already adds the glyph shader's mask resolution and screen-axis uniforms. The upstream raw QML does not show those injected fields, so inspecting it alone is insufficient. Those working integration fields are preserved.

The remaining clock material used a 7.5%-of-font bezel radius and 9%-of-font refraction. This made the lens span most of thin digit strokes and produced broad warped/frosted rims. The lock-only calibration now caps the radius at 4 logical pixels and displacement at 6, with a narrower proportional highlight. Existing tint, luminosity, glyph antialiasing, wallpaper source and mask resolution are preserved.

`before.png` and `after.png` are actual baked GlyphGlass shader renders on a controlled gradient in a private Xvfb/OpenGL session with software Mesa. They are material probes, not full lockscreen screenshots. Qt's offscreen software scenegraph did not execute the shader, so that attempted render was rejected. The successful OpenGL comparison asserts that the rendered output changes.

Reproduce with `tests/render_lock_clock_glass.py` in private HOME/runtime/DBus and Xvfb; compile GlyphGlass vertex/fragment QSB to `/tmp/qi-lock-clock-shaders` first using the matching Qt qsb. The assembly test checks that only clock material parameters change. No real session locking or authentication is performed by these tests.
