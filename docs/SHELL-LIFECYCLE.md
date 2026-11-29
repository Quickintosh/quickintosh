# Shell lifecycle and launched applications

Super+H runs `rice-shell browser`, which reads the configured XDG default browser and launches its desktop entry without supplying a URL. It does not select a particular browser.

A user-created `quickintosh-session.service` must use `KillMode=process`. The shell launches independent GUI applications, and systemd's default `control-group` would also terminate those applications when the shell is toggled off. Install the supplied override for this optional service:

```sh
mkdir -p ~/.config/systemd/user/quickintosh-session.service.d
cp modules/rice/systemd/preserve-apps.conf ~/.config/systemd/user/quickintosh-session.service.d/
systemctl --user daemon-reload
```

This applies without restarting the service. Confirm with `systemctl --user show quickintosh-session.service -p KillMode`. Shell subprocesses must still handle their owner exiting; the override intentionally preserves independently launched applications.
