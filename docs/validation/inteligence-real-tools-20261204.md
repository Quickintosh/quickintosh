# Real ChatGPT website tool execution

The repeated voice claims about missing authorization were not technical evidence. Real bridge tracing showed that the request failed before model submission: the pinned adapter required family/version information in the effort announcement, while the current website rendered family in a checked model radio row and only `Instant, 1 of 3.` in the effort status.

The pinned compatibility patch preserves the upstream exact checked-family and numeric effort checks. It accepts the new effort-only status only when its mode, ordinal and total agree with the actual slider. It does not skip model verification, infer authorization from assistant output or change account credentials.

Real isolated execution with the existing ChatGPT website account and existing MCP connector completed successfully through `chatgpt-web/gpt-6.2-sol-instant`: two local Responses exchanges, two command-execution lifecycle events, no bridge error, final answer matching the three regular fixture files. The test disabled desktop/input/audio capabilities and restricted its request to a temporary project. No user files were changed. This proves that the tunnel/token/tool path worked in that run; it does not promise perfect responses or unlimited service availability.

Earlier messages attributing failures to quota were insufficient. The capacity-looking native error was a translation of website UI failures. Native Codex app-server remains only the local executor; the configured model provider is the ChatGPT website bridge, not native Codex quota.

Regression tests cover checked-family, ordinal, count, effort mismatch and unknown announcement rejection. The first test extraction retained Python string escapes; the test parser was corrected and rerun. No production check was weakened to make that test pass.

The user's saved model/effort was tested too. Its first test terminated with `Agent process stopped` before completion. A repeated test with process-exit diagnostics completed correctly: two Responses exchanges, command-execution events and the correct fixture count, with no upstream error. Both Instant and the saved-model run therefore have actual successful execution evidence; the failed first run remains recorded. The full regression rerun passed 60 JavaScript tests and 9 Python tests.

Final Nix package was tested again with the saved model and actual website account: completed, two command lifecycle events, correct count 3, two successful bridge exchanges, no errors. Complete packaged shell and popup routing passed. The popup fixture initially queried an uncreated WebEngine document; null-before-document-ready is now skipped, and the same test passed on repeat. Production logic was not changed for that fixture race.
