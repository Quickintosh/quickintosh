# Wet-glass raster animation

`rain-keyframes.png` is an original 4×4 atlas generated with the built-in imagegen tool from the existing rainy-glass photograph. No Noctalia-current particles or runtime procedural rain are used. The generated asset is sampled as an optical relief map; its pale matte is not rendered over the card.

Brief: preserve the original cool blue wet-glass look; sixteen consecutive frames with consistent water beads descending at different speeds, restrained broad ripple contours, no typography or UI. The reference supplied by the user calls for recognizable imagery through soft refraction.

Frames are extracted without the 2px cell gutters and motion-interpolated offline to 30 FPS. `rain-loop.webp` contains the baked frames; the runtime only decodes/plays them and uses their optical relief for bounded background refraction. Text and weather PNGs are composited above it. The source backdrop is unchanged.

Regenerate encoding (ffmpeg, after extracting 19 cells with the first three repeated):
```sh
ffmpeg -framerate 8 -i %03d.png -vf 'minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1' -frames:v 60 -c:v libwebp_anim -lossless 1 -loop 0 rain-loop.webp
```
