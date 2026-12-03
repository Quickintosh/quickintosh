# Cloud drives in File Servers

Open **Settings → General → File Servers → Add a Drive**. Choose a service,
name the drive, and follow its sign-in steps. Browser-based providers open their
own authorization page only when you choose **Open Sign-in Page**. iCloud uses
Apple Account credentials and trusted-device verification; SMS verification is
also available when requested by the provider.

Connected accounts appear in the Settings list and the Finder sidebar, mounted
under `~/Cloud/`. Multiple accounts, including accounts of the same service, are
supported. Closing Settings or restarting Quickintosh does not disconnect them.
A user service restores each saved connection on login and retries failed mounts.
An unavailable network does not remove the saved account. Choose **Reconnect**
in its details, or **Sign In Again…** when authorization needs renewal.

Click an account row to rename it, set **Read Only**, change the local cache,
renew authorization, or disconnect. Renaming does not interrupt the mount.
Disconnecting asks for confirmation, waits for pending uploads and refuses to
unmount files that are still in use. It removes the local connection, not remote
files. Credentials can be renewed while uploads are queued; the cache and drive
identity are retained. The cache is not a full offline synchronization service.

## Services and provider requirements

The initial list includes Google Drive, Microsoft OneDrive, Dropbox, iCloud
Drive, Box, pCloud, Nextcloud, WebDAV, S3, Backblaze B2, SFTP and SMB. **Other
Services…** exposes additional providers from the bundled rclone metadata. Search
filters both lists. Availability and sign-in requirements depend on the provider.

- **Google Drive:** rclone's shared OAuth client is being retired during 2026.
  The connection flow explicitly offers your own OAuth application. Add its client
  ID and secret in **Options…**; see [rclone's instructions](https://rclone.org/drive/#making-your-own-client-id).
  A deployment can supply `QUICKINTOSH_GOOGLE_CLIENT_ID` and
  `QUICKINTOSH_GOOGLE_CLIENT_SECRET` through its private environment. Quickintosh
  does not ship an unregistered Google application or promise that the shared
  fallback will remain available.
- **iCloud:** use your Apple Account password, then approve verification. Enable
  access to iCloud data on the web in Apple Account settings. Apple's account
  restrictions and Advanced Data Protection approval rules still apply. See the
  [rclone iCloud backend](https://rclone.org/iclouddrive/).
- **WebDAV/Nextcloud:** enter the server's WebDAV endpoint, username and password
  (or provider-issued application password). HTTPS is recommended; plain HTTP
  remains available for local servers. Embedded passwords in URLs are rejected.
- **SFTP:** verify the SSH host beforehand in `~/.ssh/known_hosts`, or select an
  existing trusted file in **Options…**. A private-key file is also supported.
  Unknown keys are never automatically trusted.
- **S3/B2/other services:** credentials, endpoints and follow-up choices come from
  rclone's provider schema. Provider-specific advanced instructions may be in the
  provider's original language; the Quickintosh flow is translated into English,
  Brazilian Portuguese, Spanish and French.

## Storage, privacy and lifecycle

Each connection has its own private rclone configuration in
`~/.config/quickintosh/cloud/remotes/` (0600). Public account metadata is in
`accounts.json`; passwords, OAuth tokens and verification codes are excluded.
Private directories are 0700. Passwords are obscured using rclone's format;
**this is not encryption against another process running as your user**. Personal
rclone configurations and remotes are never modified.

Authorization uses a private Unix socket, no public RC listener. Credentials go
through the worker pipe, never command-line arguments. Staging configurations are
removed on cancellation, expiry, worker exit and abrupt worker termination. Only
explicitly saved drives remain mounted. FUSE mounts do not use `allow-other`.

The default VFS disk-cache target is 512 MB per drive (adjustable from 256 MB to
4 GB). Active files and pending uploads can exceed this target, as specified by
rclone; unsent writes are retained. Disk cache lives under
`~/.cache/quickintosh/cloud/`; status and staging files under
`~/.local/state/quickintosh/cloud/`. Logs may contain remote paths or account
information and should be reviewed before sharing.

With systemd, `quickintosh-cloud-<id>.service` runs independently of the shell and
Settings, enabled for the user's `default.target`. The stable launcher follows
Quickintosh package updates. Without a user manager, an XDG autostart entry and
one lightweight blocking supervisor per drive provide restoration/retry. No
periodic account scan is added to the running shell. Settings polls status only
while the File Servers page or an authorization dialog is active; it never stats
an unavailable FUSE mount to build the list.

NixOS enables the FUSE mount helper through `programs.fuse.enable`; the Arch
installer installs `fuse3`. Other hosts need access to `/dev/fuse` and a working
`fusermount3` helper. The interface reports unavailable FUSE instead of adding a
nonfunctional drive.

## Implementation and verification

rclone was cloned and its **v1.75.0** configuration, OAuth, iCloud and VFS code
reviewed. Quickintosh uses its noninteractive continuation protocol instead of
embedding terminal prompts or adopting rclone's web interface. Authentication,
network protocols, token refresh and VFS behavior remain rclone's responsibility.

Sources: [`modules/quickintosh/cloud-drives`](../modules/quickintosh/cloud-drives).
Validation and visual comparisons: [review report](validation/cloud-drives-20261203.md).

```sh
python3 -m unittest discover -s modules/quickintosh/cloud-drives -p 'test*.py'
QUICKINTOSH_TEST_RCLONE=/path/to/rclone python3 tests/test_cloud_drives_live.py
QUICKINTOSH_TEST_RCLONE=/path/to/rclone python3 tests/test_cloud_authorization_live.py
```

The live tests create disposable homes, local WebDAV data and actual FUSE mounts.
They do not sign into personal accounts or install services into your session.
See the review report for the separate GUI capture procedure.
