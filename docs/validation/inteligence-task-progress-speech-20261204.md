# Speech before overall task completion

The latest owner report confirmed local file counting worked but described slow screen tasks, no spoken answer until Stop, and a persistent generic Working label. A live status inspection found an earlier task already contained its answer while its overall state was still running. Upstream diagnostics included a response-stalled-60s checkpoint. Subsequent task status reported a connector availability failure; this is retained as an external/integration error, not attributed to user networking without evidence.

Changes: native completed agent-message items now publish bounded deduplicated progress updates and phases. The popup renders and relays each new completed message to realtime speech while the task remains active, instead of waiting for the overall turn and cleanup. The final result is not spoken twice; reopening does not replay earlier updates. Task phases distinguish connecting, executing, observing and answering. Completion is still based on the actual turn event, not guessed from a timeout or partial sentence.

Validation: 61 JavaScript tests passed including speech-progress-before-completion and no replay. The real native popup with local WebRTC/fake microphone received an agent update during a held task and emitted the speech relay before Stop. Existing greeting, observation, history, suppression and Stop checks passed. Tests run only in private compositor environments.

Connectivity samples returned HTTP 200 from ChatGPT and GitHub in roughly 0.4 seconds; this is not a network stability diagnosis. No claim of eliminating ChatGPT website model latency or its 60-second response wait is made.
