# Quickintosh performance audit, December 15

## Installed baseline

Revision `338f771f` ran with video playback, a 1920 × 1080 display at 239.997 Hz and the user's existing preferences. This observation covers the current activation cgroup. Other applications, older activations and compositor work are outside the sample. Builds and private tests ran concurrently. Use a fresh paired run for attribution.

The collector recorded 60 intervals over 606.90 seconds.

| Metric | Median | Range |
|---|---:|---:|
| CPU, percent of one logical core | 68.93 | 63.19–93.75 |
| PSS + SwapPss, MiB | 1233.49 | 1226.12–1362.12 |
| DRM graphics, percent | 12.03 | 6.34–12.47 |
| DRM decoder, percent | 19.53 | 18.35–21.46 |
| Survivor physical reads, KiB/s | 0 | 0–1084.32 |
| Survivor physical writes, KiB/s | 3.56 | 0–332.21 |

CPU comes from cgroup usage. Memory is a point estimate. Short-lived processes can disappear between reading the membership list and opening their counters. Ten distinct PIDs were missed in at least one snapshot. I/O deltas require the same PID and creation time at both endpoints. DRM counters are deduplicated per device, client and engine. Compare each engine separately.

## Reproduction

Run the collector outside the target cgroup. Use a dedicated group for controlled tests. The inventory requires the Qt tools matching the build.

```sh
python3 tools/performance/sample.py "$shell_pid" observation --interval 10 --count 60 > observation.jsonl
python3 tools/performance/inventory.py "$bundle" --qmldom "$qt_bin/qmldom" > inventory.jsonl
```

The bundle with runtime changes through `f1f1ed47` contains 747 QML files including two AI templates copied alongside their instantiated versions. Excluding those templates, Qt enumerated 19,312 objects including grouped properties, 71,934 bindings, 5,442 signal handlers and 3,428 method entries. There were 457 Timer, 337 Process, 25 FrameAnimation and 67 FileView declarations. The settings catalog has 48 pages. The source and deployed trees overlap and should be assessed separately. Python uses the AST. Other scripts and native functions have lexical candidates needing review. The inventory records unmeasured status until runtime attribution is available.

## Focused checks

- The network monitor exited on 20 forced owner exits with a synthetic provider.
- The hidden Spotlight grid changed its row model four times during a simulated resize before the fix and zero times after. Visible grid geometry matched at both sizes.
- A private 60 Hz software compositor completed three search, applications and typing cycles. The median first nontransparent swap was 94 ms and maximum was 99 ms. These observations measure from the QML open request. They exclude the keyboard route and physical presentation. An earlier extended run stopped at cycle 95 with opacity 0.983 after a 700 ms test interval. The extended test records delayed transitions as failures even if the next check succeeds.
- A synthetic cached wallpaper request took 86.6 ms before and 53.2 ms after at the median of five samples per version. Worker PSS medians were 16,255 and 13,796 KiB. This is exploratory evidence.
- The activity expiry check issued 900 unchanged-list notifications over 900 simulated ticks on the baseline and zero on the revised code. It checks simultaneous expiry, an empty list, a missing expiry value and continued clock updates.

These checks cover specific behaviors. The final integrated release still requires paired measurements, visual checks, extended stability and rollback validation.

## Wallpaper cache and thumbnail worker

The media cache changes in `b819aaa1` were compared with the preceding bundle using ten alternating pairs of fresh workers. Each generated eight PNG previews in its own temporary cache. Every JPEG matched byte for byte. Median completion times were 334.5 and 332.2 ms, respectively. Median worker PSS was 27,042 and 27,079.5 KiB. This small difference does not establish a speed improvement.

Run with the packaged Python interpreter that includes Pillow.

```sh
python3 tools/performance/thumbnail_batch.py "$base/shell/tools/wallpaper-library.py" "$candidate/shell/tools/wallpaper-library.py" --pairs 10
```

Exploratory five-pair allocator trials on the same workload showed tradeoffs. Setting `MALLOC_TRIM_THRESHOLD_=131072` reduced median PSS from 27,045 to 17,542 KiB but increased completion time from 333 to 409 ms. Setting `MALLOC_MMAP_THRESHOLD_=524288` gave 18,000 KiB and 380 ms versus 27,039 KiB and 360 ms. Explicit heap trimming after draining a batch recovered less than 1 MiB. The release keeps the normal allocator policy.

The new cleanup threshold is soft. A recognized cache directory over 256 MiB can shed obsolete derivatives when a replacement of the same source and profile exists. Thumbnail checks follow the first personal inventory. Video checks follow conversion, after returning the answer. A daily access timestamp on marked files handles noatime mounts. Eviction requires 31 idle days to allow for daily timestamp updates. Records lacking provenance, active files, conversions, changed inodes, links and unsupported filesystems stay intact. Legacy caches remain untouched. The eviction tests operate on temporary files only.
