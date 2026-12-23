# ChatGPT Web harness runtime

Upstream: https://github.com/miuuyy/codex-chatgpt-web
Version: 6.2.1; reviewed commit: 7e18e5217b468393b84dbd648fb26def90f468f1.
MIT license. Release runtime and its third-party notices are shipped by
`modules/quickintosh/intelligence/upstream-runtime.nix`, SHA-256 pinned for both supported Linux architectures.
OpenAI tunnel-client v0.0.16 is separately pinned in `modules/quickintosh/intelligence/tunnel-runtime.nix`.

The integration uses a separate CODEX_HOME, browser state, tunnel profile and
Responses model provider. It does not modify the user's Codex installation or
read external browser profiles. Full tool execution requires the user's own
ChatGPT developer connector and tunnel runtime key; neither is provisioned by
Quickintosh. No development driver or simulated tool executor is used in production.
