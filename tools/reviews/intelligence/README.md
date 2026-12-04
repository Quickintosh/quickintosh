# Intelligence private UI review

`capture.py` starts headless Sway and the real native assistant against a local
fixture. It never contacts OpenAI or opens a user profile. Images and logs are
written under the printed temporary directory, with a separate HOME and runtime.
Production code is imported directly; only the account/remote transport is fake.

Set `QUICKINTOSH_TEST_SWAY`, `QUICKINTOSH_TEST_PYSIDE` and
`QUICKINTOSH_TEST_WEBENGINE_PROCESS` to installed matching binaries, then run
`python3 tools/reviews/intelligence/capture.py`.

The fixture sends text, captures the result, attempts a deliberately unavailable
voice connection with a fake microphone, returns to text and logs that every
microphone track is ended. Browser GPU disabling and fake audio flags are for
this isolated review only. Chromium's sandbox stays enabled. Set
`QUICKINTOSH_REVIEW_SIGNED_OUT=1` to capture the sign-in state instead.
