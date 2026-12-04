# Live website speech dispatch

The conversation screenshot is model-generated text, not an authentication diagnostic. The previous statement attributing the failure to capacity/quota was not sufficient: live execution diagnostics showed browser UI failures, and the voice request itself could fail to reach the harness.

Website realtime supplies user speech both via `user_transcription_text` and via `chat_message_delta` user messages. The frontend previously allowed only the former to invoke local actions, so the latter was rendered as conversation without invoking the machine. Fresh user message snapshots now enter the shared request router when their server creation timestamp is at or after connection startup. Old history, messages without time evidence and assistant messages cannot invoke actions.

Transport remains the authenticated ChatGPT website realtime endpoint for conversation, and `chatgpt-web/*` through the upstream website bridge for tasks. Native Codex app-server is a local tool executor; use of that process does not imply using the native Codex model quota. No native model fallback has been enabled.

Validation: 58 JavaScript tests passed. The real native popup with synthetic WebRTC confirmed that a newly created website user message asking for desktop count reaches the local observation worker and its spoken result. An older deletion snapshot remained inert; greetings stayed realtime and direct tool requests executed once in the fixture. This does not establish successful remote project execution or a cloud quota diagnosis.
