# Device effects

In Settings → Sound → Advanced Sound, select Output or Input and expand Equalizer under a device. Turn on processing, choose a curve or edit the ten bands, set the preamp and click Apply. Changes remain a draft until applied. Apply before changing tabs. To bypass the chain, turn off processing and apply again.

The graphic equalizer uses ten peaking filters with Q 1.414214. A preset changes the graphic bands and preamp. Parametric filters follow them in list order. Use the arrows to move effects. Positive gains can cause clipping. Lower the preamp to leave headroom.

Equalizer APO… accepts pasted Preamp and numbered or unnumbered Filter lines with PK, LS, HS, HP, LP, NO or AP. For example,

```
Preamp: -3 dB
Filter 1: ON PK Fc 440 Hz Gain -3 dB Q 1
```

Import replaces the draft with processing off. Review and enable before applying. This is a subset of the syntax. It cannot execute Include, GraphicEQ, convolution, VSTPlugin or arbitrary configuration commands. Windows APO, Wine VST hosting and vendor editor windows are unsupported.

## Native plugins

Use only trusted mono plugins already available to the PipeWire server. The first audio input and output connect in series, duplicated per channel. For LADSPA enter the library basename and label, for example ZamComp-ladspa and ZamComp. For LV2 enter the URI, for example urn:zamaudio:ZamComp. Keep the initial controls at {} or supply numeric parameters by name. After applying with audio running, the editor displays numeric and switch controls reported by the adapter. Stereo-linked processing, sidechain routing, plugin-specific state and custom editors are outside this implementation.

## Runtime

Requires a writable PipeWire adapter exposing audioconvert.filter-graph.N. The helper checks the device ID and object serial. The profile is stored per media class and node.name under $XDG_CONFIG_HOME/quickintosh/sound-effects. A profile or port change that changes the node name creates a different association. The shell requests restoration at startup and when endpoints change. DSP runs inside the adapter, so closing Settings leaves the processing active. This implementation uses graph orders 740 through 746. Avoid configuring other filters at these orders. A disabled profile removes the orders previously used by Quickintosh.

An idle adapter can defer graph creation until a stream starts. Play audio or open a recording app, then use Refresh to check confirmation. A running device must report the chain markers. A failed live application attempts to restore the previous profile. Verification of markers does not guarantee that a third-party plugin accepts every control value.

## Verification

Run `bash tests/soundfx-private.sh` from the repository. The test starts a private PipeWire and WirePlumber, a synthetic input and a loopback, measures both channels, checks restoration and bypass, rejects stale identities and checks that the endpoints stay the same. To exercise ZamComp as well, expose the installed Zam plugins through LADSPA_PATH and LV2_PATH and set QI_TEST_ZAM=1. Tested with PipeWire 1.6.8 and Zam plugins 4.5. Physical hardware, boot-time restoration and arbitrary third-party plugins still require separate validation.

## Wine worker development

Run `bash tests/soundfx-wine.sh` with Wine WoW64, both MinGW compilers, Python and Xvfb. This builds a trusted test effect and a separate Windows process in each architecture. The fixture checks two consecutive stereo blocks and an incomplete block. The worker takes a Windows DLL path, sample rate, block size and optional normalized parameters in index order. Its pipes carry interleaved stereo float32 frames. The private Wine prefix isolates test configuration only. It is not a security sandbox for unknown DLLs.

This is an offline VST2 test path. The device editor and PipeWire adapter do not load these binaries yet. This test covers neither Windows system APO objects nor third-party plugin editor windows.
