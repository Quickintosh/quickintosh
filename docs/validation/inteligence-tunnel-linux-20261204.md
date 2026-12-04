# Portable MCP tunnel validation

Root cause: the integration invoked upstream CLI `tunnel start`, whose `startTunnelService` explicitly rejects non-macOS systems. It also deferred starting the runtime until a user task, leaving no endpoint available for initial connector registration.

The integration now uses the pinned upstream portable tunnel connection, readiness and stop functions. Settings can establish a bounded 15-minute setup connection before registering the ChatGPT connector. The setup path starts no model browser, Codex executor or desktop grant. Task execution reconnects using the same portable path, with scoped cleanup and separate runtime inventory.

Real isolated test using the assistant's existing saved tunnel/key: setup returned `tunnel: ready`, `configured: true`, `active: false`, `job: null`. Cleanup stopped the temporary tunnel; no process remained under its private work directory. This verifies the local/remote tunnel, not successful completion of ChatGPT's rate-limited connector creation step. That final account interaction remains with the user.

Automated tests cover single-flight setup, no task/desktop grant, setup errors, shutdown, and the existing harness/account/permission flows. GUI checks use the complete packaged shell and native Settings inside a private headless compositor.
