# Device effects

In Settings → Sound → Advanced Sound, select Output or Input and expand Equalizer and effects under a device. Turn on processing, choose a curve or edit the ten bands, set the preamp and click Apply. Changes remain a draft until applied. Apply before changing tabs. To bypass the chain, turn off processing and apply again.

The graphic equalizer uses ten peaking filters with Q 1.414214. A preset changes the graphic bands and preamp. Parametric filters follow them in list order. Use the arrows to move effects. Positive gains can cause clipping. Lower the preamp to leave headroom.

Equalizer APO… accepts pasted Preamp and numbered or unnumbered Filter lines with PK, LS, HS, HP, LP, NO or AP. For example,

```
Preamp: -3 dB
Filter 1: ON PK Fc 440 Hz Gain -3 dB Q 1
```

Import replaces the draft with processing off. Review and enable before applying. This is a subset of the syntax. It cannot execute Include, GraphicEQ, convolution, VSTPlugin or arbitrary configuration commands. Windows system APO objects and vendor editor windows are unsupported.

## Native plugins

Use only trusted mono plugins already available to the PipeWire server. The first audio input and output connect in series, duplicated per channel. For LADSPA enter the library basename and label, for example ZamComp-ladspa and ZamComp. For LV2 enter the URI, for example urn:zamaudio:ZamComp. Keep the initial controls at {} or supply numeric parameters by name. After applying with audio running, the editor displays numeric and switch controls reported by the adapter. Stereo-linked processing, sidechain routing, plugin-specific state and custom editors are outside this implementation.

## Runtime

Requires a writable PipeWire adapter exposing audioconvert.filter-graph.N. The helper checks the device ID and object serial. The profile is stored per media class and node.name under $XDG_CONFIG_HOME/quickintosh/sound-effects. A profile or port change that changes the node name creates a different association. The shell requests restoration at startup and when endpoints change. DSP runs inside the adapter, so closing Settings leaves the processing active. This implementation uses graph orders 740 through 746. Avoid configuring other filters at these orders. A disabled profile removes the orders previously used by Quickintosh.

An idle adapter can defer graph creation until a stream starts. Play audio or open a recording app, then use Refresh to check confirmation. A running device must report the chain markers. A failed live application attempts to restore the previous profile. Verification of markers does not guarantee that a third-party plugin accepts every control value.

## Verification

Run `bash tests/soundfx-private.sh` from the repository. The test starts a private PipeWire and WirePlumber, a synthetic input and a loopback, measures both channels, checks restoration and bypass, rejects stale identities and checks that the endpoints stay the same. To exercise ZamComp as well, expose the installed Zam plugins through LADSPA_PATH and LV2_PATH and set QI_TEST_ZAM=1. Tested with PipeWire 1.6.8 and Zam plugins 4.5. Physical hardware, boot-time restoration and arbitrary third-party plugins still require separate validation.

## Windows stereo VST2

On x86_64 Linux the Nix shell packages a native LADSPA bridge and two Windows workers. Restart PipeWire through the next login after installation to refresh the plugin path. Choose Windows VST2, Add, then Choose… and select a trusted DLL. Add normalized parameters in DLL index order as needed. Applying launches Wine with a separate audio prefix. This does not isolate untrusted code. The manager pins the DLL digest for automatic restoration. After a file change, check the replacement before applying again. Turning processing off and applying stops the associated relay. VST2 support currently requires stereo, 48 kHz, VSTPluginMain and processReplacing. After applying, the generic editor shows reported names, display values and units in groups of eight. Sliders use normalized values. Reset parameters and apply to reload DLL defaults.

## Wine worker development

Run `bash tests/soundfx-wine.sh` with Wine WoW64, both MinGW compilers, Python and Xvfb. This builds a trusted test effect and a separate Windows process in each architecture. The fixture checks two consecutive stereo blocks and an incomplete block. The worker takes a Windows DLL path, sample rate, block size and optional normalized parameters in index order. Its pipes carry interleaved stereo float32 frames. The private Wine prefix isolates test configuration only. It is not a security sandbox for unknown DLLs.

Set QI_TEST_BRIDGE=1 and provide a native C compiler with ladspa.h to include the live adapter test. The test starts the Wine relay in a private runtime, inserts the stereo LADSPA bridge, measures gain on the output, bypasses it, then reuses the relay for the microphone. Under Wine WoW64 11 and PipeWire 1.6.8 the test DLL with gain 0.25 yielded 0.025 on a 0.1 output and 0.25 on a 1.0 input in both architectures. Device identities were unchanged.

The bridge delays the dry signal by eight 256-frame blocks (42.67 ms at 48 kHz) to cover scheduling jitter. Late replies use the dry block. This is a buffering cost, not a measurement of total latency. Each active stereo effect requires a distinct relay slot. Tests use a 48 kHz graph. Automatic rate changes, Windows system APO objects and plugin editor windows remain open. The relay currently checks startup, slot ownership and removal. Recovery after a worker crash still needs validation. Do not use this development path for live monitoring yet.

## Performance verification still required

Measure CPU, resident memory, wakeups, latency and missed deadlines against unchanged playback, both idle and under load. Cover native effects and both Wine architectures, with multiple sample rates, buffer sizes, concurrent inputs and outputs, device changes, plugin errors and relay failure. Verify low-end systems and each supported distribution separately. Document observed limits before recommending defaults.

## Microphone monitoring

Settings → Sound → Advanced Sound → Input → Listen to this microphone. Choose headphones before switching on. This routes the source capture ports directly to the selected output playback ports. The switch is independent of the equalizer. Turn it off before changing the output. Output volume and input gain apply normally. Direct monitoring has no separate gain stage.

The shell requests device effects first and restores saved links after session startup or a device change. The output is pinned by node name. An absent output stays pending, with no fallback to another device. Monitoring is off by default. Mono inputs feed both front channels. Disabling removes only links marked for that input. A conflicting external link is left alone.

Run `bash tests/sound-monitor-private.sh` to restart a private server and session manager with the saved profiles. The test checks the full node inventory, links, stereo levels after both preamps, repeated restore and switch-off. It does not power cycle a physical computer.
