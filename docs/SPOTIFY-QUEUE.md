# Spotify Playing Next

The official Spotify desktop client does not implement the MPRIS TrackList
interface. Quickintosh reads its real upcoming queue through a small Spicetify
companion instead of repeatedly requesting that missing interface.

For the official Linux Flatpak (`com.spotify.Client`), the shell prepares a
per-user companion automatically after Spotify has been opened once. It preserves
the installed Flatpak, account/profile and original desktop entry in a backup.
Only Spotify's executable, V8 snapshot and web assets are copied; CEF, locales and other large
runtime files remain shared with the original sandbox. The pinned Spicetify 2.46.7 release includes the API extractor required by
Spotify 1.2.95. Its executable and helper assets are verified together by SHA-256.
No root access or Spotify API credentials are required. The stock visual theme is retained.

Open Spotify again after the initial setup to load the companion. Setup never
restarts music automatically. The desktop launcher checks the Flatpak deployment
and extension version on each launch and rebuilds only when necessary. Updating
assets is deferred while that copy is running. If setup becomes incompatible
with a future Spotify release, the launcher opens the original client and records
the setup failure rather than preventing Spotify from opening.

Manual repair: `quickintosh spotify-queue --register /path/to/quickintosh`.
The setup log is `~/.local/state/quickintosh/spotify-queue-setup.log`.
The private copy is in `~/.var/app/com.spotify.Client/data/quickintosh-queue/`.
To revert, restore `spotify-flatpak-before-queue.desktop` from
`~/.local/state/quickintosh/island-shelf/` into the user applications directory.

The extension publishes the next tracks in the order Spotify exposes, including
manually queued tracks, upcoming playlist/album/context tracks and duplicates.
It follows song changes and refreshes every three seconds for queue edits,
shuffle and context changes. It publishes up to 200 upcoming entries; it does not
invent an entire playlist when Spotify exposes only a playback window. Snapshots
are authenticated over loopback, contain only music metadata and expire after
15 seconds. Identical heartbeats do not cause list rebuilds. Other MPRIS players
continue to use their own TrackList implementation.

Validation: `python3 -m unittest tests/test_spotify_flatpak.py
 tests/test_spotify_bridge.py tests/test_media_queue_states.py` and
`node --test modules/quickintosh/island-shelf/test-spotify-queue.cjs`.

## Reordering

Drag the three-line handle beside a track to move it in Spotify's playback
queue. The preview follows the pointer and scrolls near the list edges. On
release, the companion calls Spotify's native `reorderQueue` with the track's
unique UID and its destination neighbor, or a unique URI when Spotify reuses
a context UID. Duplicate songs with unique UIDs remain distinct. Ambiguous
entries hide the drag handle and cannot dispatch an unsafe move.
The current playback context and remaining queue are retained by Spotify.

The shell validates the queue revision both before sending and immediately
before executing a move. If a track change or an external queue edit invalidates
the drag, the list refreshes instead of moving another track. The native player
must publish the expected order before the move is confirmed; failures/timeouts
restore the last confirmed list. Only a capable, connected companion enables
the handle. Reordering uses the existing authenticated heartbeat connection,
without adding an idle polling loop or blocking the shelf's request handler.
