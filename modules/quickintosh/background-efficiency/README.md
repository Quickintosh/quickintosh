# Rejected query-process experiment

`integrate.py` is an experiment, **not invoked by `modules/rice.nix`**.
It replaces six read-only media commands in ControlCenter with `exec`, avoiding
one shell child per query. Intervals, bindings, actions and parsers remain
byte-for-byte unchanged.

The output/fallback checks and five RGBA comparisons passed. However, repeated
software-rendered opening measurements were noisy and did not establish the
user's required absence of latency regression. Therefore this transformation
must not be enabled by default or silently added to the assembly pipeline.

The tests retain the experiment as a reproducible comparison. The separate
worker optimizations in `layered-icons/fast-renderer.py` and
`island-shelf/spotify_bridge.py` do not invoke it.
