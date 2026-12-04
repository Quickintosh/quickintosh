# Authenticated model discovery

The previous UI probe launched a fresh headless Chromium page. ChatGPT returned HTTP 403 for that page, even though the same saved ChatGPT account was authenticated. Signing out and back in could not fix that transport mismatch.

Discovery now requests the website's authenticated `/backend-api/models` catalog using only the assistant's own encrypted account token, passed to a short-lived helper through stdin. No user browser profile, native Codex credential, model generation or Codex quota request is used. Offered account categories and plan eligibility gate the pinned upstream model routes; unsupported families, paid routes on free accounts, and unavailable Pro efforts are excluded. Context limits and effort definitions continue to come from the pinned upstream code. Secrets and account responses are never logged.

Saving a login starts discovery on the server immediately. The UI reads its single-flight result, selects a supported default if necessary and retains a valid user choice. Cache lifetime remains 24 hours per account, with explicit Refresh. No idle browser or repeated discovery polling survives a completed request.

Removed the requested voice-command hint, background-task explanation and inline catalog error paragraph from Settings.

Real-account verification: authenticated website catalog returned HTTP 200; the helper resolved six compatible web routes with Plus capabilities and Medium/High reasoning. This verifies discovery, not execution of a full project through the tunnel. Automated tests cover Plus/Free/Pro category filtering, locked categories and discovery starting at account connection without Refresh.
