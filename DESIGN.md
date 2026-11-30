# Quickintosh presentation design

The product is the visual content: actual native Quickintosh captures, approved
wallpapers, its official leaf, and real music playback. No fabricated desktop,
web imitation of Liquid Glass, device frames or stock feature graphics.

## Direction

A large centered wordmark and leaf open into a wide animated desktop. The island
then holds the viewport while music, customization and files change with scroll.
The remaining chapters let people select widgets and live activities, explore
files, compare two actual glass appearances, see the lock screen, compare themes
and inspect settings. A searchable library opens the actual capture at large size.

Palette: paper #f5f7f6, ink #152121, muted #586665, sea #056e71, mist #e6eeeb,
line #d3ded9. One self-hosted variable Manrope family; large, tightly spaced
headlines and quiet readable body text. Generous gutters, restrained rounded
media edges, no repetitive card framing around copy.

Motion serves the product. Native scroll remains native. Animate transforms and
opacity; no scroll hijacking, perpetual RAF layout loop, player controls or
competing entrance effects on every section. Offscreen videos pause. Reduced
motion presents all island chapters in normal document flow. Preference changes
revert timelines and pin spacers. Mobile layouts retain all features.

References: getdroppy.app product demonstrations, official GSAP ScrollTrigger
documentation. Code built afresh in site/src; only approved media reused.
