"""Normalize existing app artwork to the dock's rounded tile, without redrawing logos."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def tile(image, dark=False, finish=True, return_logo=False):
    size = image.width
    inset = round(size * .055)
    extent = size - 2 * inset
    original = image.convert('RGBA')
    data = np.asarray(original, dtype=np.float32) / 255
    alpha = data[:, :, 3]
    opaque = float(np.mean(alpha > .95)) > .85
    if opaque and not return_logo:
        # Square artwork already has a branded background. Keep its full logo;
        # only the outer corners and background lighting are changed.
        content = original.resize((extent, extent), Image.Resampling.LANCZOS)
        pixels = np.asarray(content, dtype=np.float32) / 255
        edges = np.concatenate((pixels[:4, :, :3].reshape(-1, 3), pixels[-4:, :, :3].reshape(-1, 3),
                                pixels[:, :4, :3].reshape(-1, 3), pixels[:, -4:, :3].reshape(-1, 3)))
        background = np.median(edges, axis=0)
        distance = np.sqrt(np.sum((pixels[:, :, :3] - background) ** 2, axis=2))
        background_weight = np.clip(1 - distance / .16, 0, 1)
        y = np.linspace(0, 1, extent)[:, None]
        lighting = (1.04 - .12 * y) if not dark else (.76 - .14 * y)
        pixels[:, :, :3] *= 1 + (lighting - 1)[:, :, None] * background_weight[:, :, None]
        content = Image.fromarray(np.uint8(np.clip(pixels, 0, 1) * 255))
    else:
        # Transparent symbols get a neutral container; preserve the entire
        # nontransparent logo and its aspect ratio within a consistent margin.
        top, bottom = ((69, 70, 76), (35, 36, 41)) if dark else ((250, 250, 252), (215, 218, 226))
        ramp = np.linspace(top, bottom, extent)[:, None, :]
        rgb = np.broadcast_to(ramp, (extent, extent, 3)).astype('uint8')
        content = Image.fromarray(rgb).convert('RGBA')
        alpha_channel = original.getchannel('A')
        # Ignore faint resampling halos when fitting a small logo.
        bounds = (alpha_channel.point(lambda a: 255 if a > 32 else 0) if return_logo else alpha_channel).getbbox()
        logo = original.crop(bounds) if bounds else original
        if return_logo:
            scale = extent * .72 / max(logo.size)
            logo = logo.resize(tuple(max(1, round(n * scale)) for n in logo.size), Image.Resampling.LANCZOS)
            plane = Image.new('RGBA', original.size)
            plane.alpha_composite(logo, (inset + (extent - logo.width) // 2, inset + (extent - logo.height) // 2))
        else:
            logo.thumbnail((round(extent * .72), round(extent * .72)), Image.Resampling.LANCZOS)
        content.alpha_composite(logo, ((extent - logo.width) // 2, (extent - logo.height) // 2))
    scale = 3
    mask = Image.new('L', (extent * scale, extent * scale))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, extent * scale - 1, extent * scale - 1),
                                          radius=round(extent * .225 * scale), fill=255)
    mask = mask.resize((extent, extent), Image.Resampling.LANCZOS)
    body = Image.new('RGBA', (size, size))
    body.paste(content, (inset, inset), mask)
    # A narrow edge highlight and a restrained shadow match the theme's relief.
    inner = mask.filter(ImageFilter.MinFilter(3))
    rim = np.asarray(mask, dtype=np.float32) - np.asarray(inner, dtype=np.float32)
    rim *= np.linspace(.34 if dark else .55, .08, extent)[:, None]
    edge = Image.new('RGBA', (extent, extent), 'white')
    edge.putalpha(Image.fromarray(np.uint8(np.clip(rim, 0, 255))))
    if finish:
        body.alpha_composite(edge, (inset, inset))
    shadow = Image.new('RGBA', (size, size))
    shadow_alpha = body.getchannel('A').filter(ImageFilter.GaussianBlur(size * .013))
    shadow.putalpha(shadow_alpha.point(lambda value: round(value * .24)))
    result = Image.new('RGBA', (size, size))
    result.alpha_composite(shadow, (0, round(size * .012)))
    result.alpha_composite(body)
    return (result, plane) if return_logo else result
