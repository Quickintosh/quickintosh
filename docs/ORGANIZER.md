# Calendar, Reminders and Mail

Run `quickintosh-calendar`, `quickintosh-reminders`, `quickintosh-mail` or `quickintosh-accounts`. The Qt interfaces currently use Brazilian Portuguese. Settings → Internet Accounts opens account management. Existing Dock pins remain unchanged. Ctrl+Shift+S toggles the sidebar. Ctrl+F opens search. The sidebar button and toolbar actions use PNG assets. The window controls follow the inactive and hover preferences from Settings → Appearance. The compositor only adds a title bar to compatible windows. The main switch includes the terminal and leaves built-in controls intact.

The Dock resolves older Quickintosh launcher commands and desktop IDs to the same application. Personal icon overrides take precedence. Calendar uses an undated image. Test both paths with `node tests/test_dock_app_identity.cjs` and `node tests/test_icon_aliases.cjs`.

## Calendar and Reminders

Both apps use the Island SQLite store. Double-click a date or item to edit it. Drag to move an entry or Shift-drag to change an event's end. The input time zone converts to local wall time when saving. Local repeats create up to 100 independent items at daily, weekly or fortnightly intervals. Subsequent repeats keep the local time even across changes in the source time zone.

ICS exchange handles non-recurring events, including location and URL. Export includes visible local events. Imports create new events in Personal. Importing the same file again creates duplicates.

Local reminders support sections, columns, tags, flags and one level of subtasks. Drag to reorder simple lists outside Today with search and columns off. A list containing synced entries or subtasks disables reordering. The shell imports Rosa reminders once. It keeps the original JSON and saves a copy of that file and the previous calendar database under `~/.local/state/quickintosh/island-shelf/rosa-before-import` before importing. The original file stops receiving updates.

CalDAV expects an HTTPS collection URL. Each pair has a private vdirsyncer configuration under `~/.local/state/quickintosh/dav`. Its password comes from Secret Service. Use Synchronize in Calendar or Reminders to exchange changes. Disconnecting retains files and removes the secret. Existing vdirsyncer pairs remain available.

## Mail

Add an account directly from the welcome screen or the sidebar. Choose Google or another email provider. Expand the server options to override the suggested hosts. The message list starts without a selection and only allows resizing when it contains messages.

Mail uses IMAP over TLS (993) and SMTP over TLS (465 or STARTTLS on 587). Enter a host or host:port. For Google login, configure `QUICKINTOSH_GOOGLE_OAUTH_FILE` with the local path of a registered desktop OAuth client. Never add client configuration or tokens to Git. Public distribution depends on Google verification. Secret Service must be available and unlocked.

Internet Accounts → Adjust Mail lets you pause synchronization or set a signature for insertion in the composer. The latest 100 messages per fetched folder, including attachments, and local drafts without attachments are cached in a private SQLite database under `~/.local/state/quickintosh/organizer`. This database relies on filesystem protection. Account removal clears its local rows. The reader and composer block external resources. Sent, archive, junk and trash folders require advertised IMAP special-use flags. Moving also requires IMAP MOVE. Thread actions apply to the latest displayed message. Reading and flagging are explicit actions. The Dock count covers unread messages in the cached inboxes of active accounts.

## Session and verification

The shell checks calendar alerts every 15 seconds and inboxes every five minutes. The initial mail download establishes a baseline. By default, timed items notify at their start and all-day items at 09:00, with a 30-minute catch-up window. Local events also support earlier alerts or no alert. When Rosa is visible and reminders are enabled, she handles local task alerts. The session uses desktop notifications otherwise.

Run `python tests/test_organizer.py` with PySide6 and icalendar for isolated tests using temporary storage. Authentication, synchronization against a live server and actual delivery require separate provider validation.
