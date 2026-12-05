# Dock glass lifecycle

The native dock uses a protocol blur region restricted to the plate. In region
mask mode, HyprGlass deliberately draws no glass if the protocol region is
missing or empty. The shell previously treated plugin availability as permanent
after its first successful probe, leaving its fallback disabled through later
configuration changes. Its region also used layout geometry without the slide
translation.

The dock now republishes its region when shown/remapped, moved between outputs,
or notified of a compositor configuration reload. Explicit region geometry
tracks the slide translation and becomes empty while the plate is absent.
Availability is checked again on lifecycle/workspace events, requiring active
layers and ready shaders. Probes are debounced and retries remain bounded; no
continuous polling or compositor rebuild is introduced.

`tools/reviews/intelligence/dock-region-fixture.py` uses the generated production
region block in a private nested compositor. It removes the protocol region to
reproduce lost glass, restores it, checks native glass draw counters, then runs
10 plate visibility cycles and 3 surface remaps. This demonstrates the failure
and recovery mechanism; it does not establish which external event originally
cleared a user's region.
