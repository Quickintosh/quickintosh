Login with ChatGPT SDK, MIT.
https://github.com/opencoredev/login-with-chatgpt
Pinned commit: a1330697f35a1c6429009953acc8ec3e2f9f1f1c
Local package manifests point Node 24 at TypeScript sources.

Local fixes (4 December 2026):
- realtime-app-server.ts rejects pending handshakes on upstream realtime errors
  and classifies usage/auth failures without exposing upstream messages.
- realtime-app-server-routes.ts preserves safe usage/auth codes on start failure.
