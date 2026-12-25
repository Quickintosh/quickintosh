# Quick Look

Opening a preview must never hold up the desktop, whatever the file is. Three processes share the work:

| Process | Does | Lives |
| --- | --- | --- |
| Shell (`services/QuickLookState.qml`, `quicklook/QuickLookWindow.qml`) | draws; reads no file by itself except ordinary pictures, fonts and media that Qt loads in the background | always |
| Worker (`quicklook/backend.py`) | copies, moves, trims, thumbnails; passes previews on through `preview_lane.py` | always |
| Preview process (`quicklook/preview_job.py`, `readers.py`) | opens the file | from the first preview until 20 s after Quick Look closed |

## From the key press to the content

1. The window opens at once with the name. When the content needs longer than about 90 ms, the icon of the file is shown.
2. The preview process answers twice: first with name, size and type, then with the content.
3. Every request has a number. A newer one ends the older one: the readers ask for it between small pieces of work, and
   programs they started (`pdftoppm`, `rsvg-convert`, `ffmpeg`, `bsdtar`) are killed. When the process does not react
   within 200 ms, it is killed with its whole process group and a new one started. Late answers are dropped.
4. If the worker or the preview process dies, the kernel ends what they started.

## What is read

| Kind | Read | Limit |
| --- | --- | --- |
| Text, code, data | 64 KB, then more while scrolling | 4 MB; less for files that are one endless line |
| Word, PowerPoint, Excel, OpenDocument, EPUB, RTF | text only, streamed | 1 million characters, 64 MB for each part of the document |
| Pictures | JPEG and up to 25 megapixels by Qt, on a thread; larger ones reduced to the pixels of the window in the preview process | half of the free memory, at most 1.5 GB |
| Camera raw | the largest picture stored inside | |
| SVG | by the shell when small and plain, else by librsvg | 12 s |
| GIF | small ones frame by frame, large ones like a film; still while another window is active | |
| PDF | the visible page; a coarse one first if that takes long; the neighbours afterwards | 20 s for a page |
| Archives | names only, nothing is unpacked to disk | 1000 names; 2 s for tar, 6 s for 7z and RAR |
| Folders | 500 names and the number of all | |
| Anything else | the first 4 KB as numbers, if it is a regular file | |

Code is coloured by `CodeColors` in `Quickintosh.Render`, as its lines are added; a line over 4096 characters stays plain.
There is no web view: HTML is shown as text.

A file that is fine but over a limit shows its icon and the reason, so that *Open With* keeps working.

Reduced pictures, PDF pages and extracted text are kept in `~/.cache/quickintosh/quicklook`, named after path, date, size
and target resolution. The longest unused go first when the folder outgrows its limit (256 MB).

## Computers of different size

`services/HardwareTier.qml` picks a tier from the memory and the number of processor threads. *Settings → Rendering &
Performance → Memory and preparation* overrides it:

| Tier | Automatic when | Differences |
| --- | --- | --- |
| Low memory | under 4.5 GB or at most 2 threads | smaller pieces, no neighbouring PDF pages, 64 MB cache; panels, Launchpad and the minimize effect are not kept ready; what never stops moving by itself stays still |
| Balanced | under 9 GB or at most 4 threads | the limits above |
| High | everything else | larger pictures kept, 512 MB cache |

When applications need nearly all of the memory, every tier but High gives back what is only kept ready, until enough is
free again. Blur, glass, shadows and transitions are the same in every tier: they follow only the profiles described in
[RENDERING.md](RENDERING.md), which the user picks. `qs ipc call tier status` shows the choice.

## Video

`arch/launcher.py` and, on NixOS, `modules/packages/shell.nix` set the order in which Qt tries the hardware decoders: VA-API (integrated graphics and AMD), then CUDA
(NVIDIA), then VDPAU; without any of them the processor decodes. A value of `QT_FFMPEG_DECODING_HW_DEVICE_TYPES` in the
environment wins.

## Tests

`tests/test_quicklook_preview.py` covers the readers, damaged and hostile files, hanging and dying preview processes, and
that no process, descriptor or thread stays behind. `tests/test_quicklook_content_ui.py` opens the window with its worker.
