# Screen Time

Open **Settings → Screen Time** and turn on **App Activity**. Collection is off
by default and remains local to the signed-in Linux account.

The native Tahoe-style page includes hourly, daily and monthly views; total and
average usage; a searchable app ranking; per-app history; categories; and a
bounded session timeline. Click an app to inspect its history, assign a category
or exclude it. Charts use local dates; stored event timestamps are UTC.

**Activity Options** contains pause, idle timeout, retention (30 days, 90 days or
one year), optional window titles, exclusions, JSON export and history deletion.
Window titles are off by default. Turning title collection off removes saved
titles. Excluding an app removes its recorded history. URLs and browser tabs are
not collected. Locking stops app attribution; Wayland idle status is tracked
separately. Samples are flushed every 10 seconds and on foreground changes;
suspension gaps longer than 30 seconds are discarded rather than counted.

Old Screen Time totals are retained as daily totals, with an explicit notice:
they cannot reconstruct hourly usage or sessions that were never recorded.
New records live in `$XDG_STATE_HOME/quickintosh/settings/activity.sqlite3` (or
`~/.local/state/quickintosh/settings/activity.sqlite3`) with mode `0600`.

## ActivityWatch reference

The implementation was informed by a read-only shallow clone of
[ActivityWatch](https://github.com/ActivityWatch/activitywatch), revision
`fc1ac55e0be7a00fae3d0c93ca76ffd3434b1837`, and its pinned `aw-core`, window and
AFK watchers. In particular, `aw_transform/heartbeats.py` and the watchers show
how matching consecutive events merge and how AFK/lock boundaries avoid counting
inactive time. The model is documented in
[ActivityWatch buckets and events](https://docs.activitywatch.net/en/latest/buckets-and-events.html).

Quickintosh implements its own small SQLite collector in the existing Settings
worker, using Hyprland foreground events and Wayland idle notifications. It does
not embed ActivityWatch's UI or start an HTTP server. No upstream source or asset
was copied. Export uses ActivityWatch's bucket/event JSON structure with
`currentwindow` and `afkstatus` event types. Only the selected date range is
exported; old day-only totals cannot be exported as real sessions. A native
ActivityWatch server/import integration is not required or installed.

## Validation

`python3 -m unittest discover -s tests -p 'test_activity_details.py'` covers
heartbeat merging, overlaps/gaps, inactive time, enable/pause/exclusions, title
redaction, midnight and half-hour timezone boundaries, app filtering/categories,
retention/deletion, legacy totals, bounded timelines and export structure.
The existing Settings backend suite is also run.

Private compositor checks use a separate HOME, runtime and D-Bus context, with
synthetic history. They verify light/dark rendering, day/week/month views,
per-app navigation, compact layouts, options and localization. A separate native
foreground-window fixture verifies actual Hyprland app detection, lock/pause
boundaries and backend writes. None of the synthetic history is put into the
user's profile, and collection is not enabled on the user's behalf.

To reproduce the final visual review, use
`tools/reviews/activity-settings.py --source /nix/store/...-quickintosh-source... --runner /nix/store/.../bin/qs --output /tmp/review`
inside an already isolated compositor with a fresh private `/tmp` HOME and
runtime. The script refuses the user's ordinary runtime and does not overwrite
existing preferences.
