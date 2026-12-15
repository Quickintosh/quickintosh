# Circular profile photographs

`components/CircularPortrait.qml` keeps the image crop centered and circular. Its
mask and image layer render at twice the screen's physical pixel resolution.
The mask preserves fractional alpha coverage instead of thresholding the edge;
image filtering and mipmaps stay enabled. Only the mask changes: the source
photograph, diameter, layout and account-photo selection remain unchanged.

Consumers reviewed and corrected:

- Settings sidebar (36px) and Account page (72px) share `AccountAvatar`. It displays `default-avatar.png` over a theme-dependent matte until the profile photo is ready. Custom images retain their original alpha.
- Dashboard profile photograph (`ProfilePhotoModule`).
- Lock-screen account photograph, including its initial fallback.
- Compact and expanded notification avatars in the island.
- Legacy Account page for routes still using that component.

The Discord call avatar already has a supersampled, alpha-preserving mask. It
was checked alongside the new component and retained. Unrelated glass masks,
text masks and rectangular media-art styling are outside this circular-avatar
change.

`tests/test_profile_avatar_ui.py` renders the compiled components on a private
headless compositor with a separate HOME/runtime. It checks 36/38/40/72/88px
portraits at 100/125/150/175/200%, clear corners, circular pixel coverage, diameter,
missing-image transparency and recovery. It also instantiates the real Settings
window, dashboard profile, both notification presentations and an extracted
copy of the compiled lock-screen avatar block. It never activates the user's
session lock or tests PAM authentication.

At 100%, the former Settings mask had no fractional edge pixels. The new 38px
crop has 140, and its mean alpha error against a subpixel circle reference drops
from 11.61 to 1.47 (0–255 scale). The call avatar remains unchanged. Local visual
captures use the user's photo only when an explicit `--photo` path is supplied;
no user photographs or profile settings are stored in this repository.
