# Automatic application icon fallback

Authored theme artwork keeps priority. Applications without a theme match are
normalized using their original installed artwork, including Flatpak and absolute
PNG/SVG paths. The fallback preserves logos, adds a rounded container with
consistent inset, light/dark background lighting, edge relief and restrained
shadow, and participates in the existing tinted/clear material renderer.

The fallback is opt-in for application surfaces: dock tiles, application search
results and the application grid. Folder artwork, file previews and toolbar
symbols keep their own geometry. Processing runs in the persistent background
worker, is keyed by source content and mode, and uses the existing bounded
material preparation cache. No network download or AI call is involved.

`scripts/preview-app-icons.py` forces the fallback for a supplied original icon,
without replacing an authored theme match in the live desktop. Use an environment
with Pillow/NumPy and supply rsvg-convert for SVG artwork.

Validation: 11 renderer tests passed; JavaScript flow checks cover all four
appearance modes, cached results, authored-artwork priority, folders and symbols.
The packaged worker rendered the original GeForce NOW icon through its real
stdin/stdout protocol in an isolated HOME/cache. The generated comparison was
visually inspected. The GeForce NOW process remained open with its original PID.
