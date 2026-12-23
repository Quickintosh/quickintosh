Protocol reference: https://github.com/dyhhhhhh/chatgpt-web-voice
Reviewed commit: 9eb61526118d272beeb20ed18c0df071274d73e8 (MIT).

Quickintosh implements its own single-account transport and caption reducer in
web-voice.mjs and web-captions.js based on the documented /realtime/wm protocol,
voice alias mappings and chat_message_delta structures. WebRTC uses the already
vendored login-with-chatgpt SDK. No account pooling, failover, TLS impersonation,
proxy rotation or disabled certificate validation from this project is used.
