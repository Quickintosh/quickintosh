# Settings visual acceptance contract

User references: original 37 screenshots, followed by the five screenshots on
2026-11-29. Keep this contract when changing shared Settings components.

- Preserve every setting action, stored value, shortcut and profile boundary.
- Shared row minimum: 48 logical px, 64 with supporting description; controls
  32 px. Card horizontal inset 16 px; vertical inset 12 px; inter-item gap
  12 px. Divider thickness 1 px, at row.bottom + 5 px, leaving 5 px above and
  6 px below. No divider at a card's outer boundary or across a heading.
- Dividers apply to full control rows/composite editors, not section headings,
  helper labels, Repeaters or short standalone content. Never cross chips.
- Recent-app exclusion buttons must have separated hit regions. A 48 px row
  containing a centered 32 px button plus a 12 px gap gives 28 px between
  button bounds. The exclusion heading must not be underlined by a divider.
- Pill and notch choice cards both show a plain black silhouette. No purple
  circle, equalizer, or other asymmetric ornament in either preview.
- Hot Corners has a visible section title, intrinsic height and standard page
  spacing (no extra gap after Widgets). Its dialog shares the Settings page
  background and groups switches/sliders in SettingsCard surfaces.
- Hot Corners is a full-width rounded card containing a PNG leading icon,
  a label, and navigation affordance. Preserve the central monitor artwork.
- Energy initial-empty loading text only; retain rows on refresh, reserve
  84 px for the three rows, use a temporary 16 px heading spinner.
- Dock preview: four actual pinned-app images, centered glass capsule;
  no settings changes from the preview.
- Theme-neutral closed/open dropdowns, consistent UI font, readable placeholders.
- Spotlight helper paragraphs outside cards, consistent alias rows and chip
  spacing; screenshot/recording paths and privacy color rows have separators.
- Shelf and automatic-lock navigation rows; weather title/description with
  right-aligned Configure action; restore defaults compact footer card.
- Lock preview wallpaper also supplies its mini-player thumbnail; remove the
  selected-font caption, preserve font choices and real lock behavior.
- About header compact. Advanced display controls always visible, no toggle.

Visual review must inspect the assembled Nix source and running Settings:
earlier integration passes can rewrite dimensions. Build success alone is not
visual acceptance. Save screenshots outside Git; never commit personal settings.

## Page spacing correction

Keep 18 logical px between peer sections and 24 px from the final content to
its scrollable boundary. Compute contentHeight from the content item's actual
y plus implicitHeight plus the footer inset; do not stack it with a Loader
bottom margin or empty 20 px spacer Items. Page titles and controls retain
their own existing insets. Spotlight's alias and system-action explanations
are removed, rather than relocated. Hot Corners follows Widgets directly.
Validate geometry in an isolated/offscreen session; never navigate the live
user's Settings window for testing.
