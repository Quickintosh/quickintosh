# Calendar, Reminders and Mail

Run `quickintosh-calendar`, `quickintosh-reminders`, `quickintosh-mail` or `quickintosh-accounts`. The Qt interfaces currently use Brazilian Portuguese. Settings → Internet Accounts opens account management. Existing Dock pins remain unchanged.

Calendar and Reminders use the Island SQLite store. Double-click a date or item to edit it. Local repeats create up to 100 independent items at daily, weekly or fortnightly intervals. ICS exchange handles non-recurring events. Export includes visible local events. Imported events go into Personal. The original Rosa JSON is untouched.

CalDAV expects an HTTPS collection URL. Each new pair has a private vdirsyncer configuration under `~/.local/state/quickintosh/dav`. Its password comes from Secret Service. Use Synchronize in Calendar or Reminders to exchange changes. Disconnecting retains files and removes the secret. Existing vdirsyncer pairs remain available.

Mail uses IMAP over TLS (993) and SMTP over TLS (465 or STARTTLS on 587). Enter a host or host:port. For Google login, configure `QUICKINTOSH_GOOGLE_OAUTH_FILE` with the local path of a registered desktop OAuth client. Never add client configuration or tokens to Git. Public distribution depends on Google verification. Secret Service must be available and unlocked.

The newest 100 inbox messages per account, including attachments, and local drafts without attachments are cached in a private SQLite database under `~/.local/state/quickintosh/organizer`. This database relies on filesystem protection. Account removal clears its local rows. The reader blocks external resources. Archive and trash require IMAP MOVE and advertised special-use folders. Thread actions apply to the latest displayed message.

The shell runs a background worker. It checks calendar alerts every 30 seconds and mail every five minutes. The initial mail download establishes a baseline. Timed items notify at their start, all-day items at 09:00, with a 30-minute catch-up window.

Run `python tests/test_organizer.py` with PySide6 and icalendar for isolated smoke tests. Authentication, synchronization against a live server and sending require separate provider validation.
