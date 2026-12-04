# Realtime conversation and explicit computer actions

The tool enable flag incorrectly selected project execution for every typed message and user speech transcript, muted normal realtime audio, and hid ordinary assistant captions. Consequently a greeting started the expensive web harness and inherited project-model capacity errors. Historical user message snapshots could also reach the same dispatcher.

Conversation now defaults to the existing realtime connection even when tools are enabled. A shared local request router selects explicit screen/computer/project actions; account/mode/approval commands continue through the existing explicit intent handler. Only direct live speech transcripts can initiate spoken actions. Conversation snapshots cannot initiate tasks or change access modes. Reopening a completed failed task does not replay its error or retry its prompt. Explicit active tasks still survive closing the popup, as previously requested.

The local routing rules are not a general semantic function-calling API. ChatGPT website realtime currently rejects arbitrary application tool IDs; this change does not claim to remove that server constraint. Explicit requests use the configured web executor and its normal account/model availability. No automatic model substitution, native Codex quota fallback, continuous screen capture or idle executor has been added.

Validation: automated greeting/question/action cases in Portuguese, English and Spanish, previous-error reopening regression, and existing account/harness/media tests. The actual native popup, SDK, local WebRTC peer and fake microphone ran in a private compositor with tools enabled. Typed greeting and spoken greeting started zero tasks with realtime output unmuted; replaying a historical deletion request started zero tasks; a direct spoken screen request started exactly one held fixture task, and after Stop a typed action started once. The fixture never executed host input or used a real account. The initial fixture teardown used an unavailable method; it was corrected and rerun successfully.

A cloud capacity rejection cannot be eliminated by the local UI. It now affects an explicitly requested tool task rather than every casual conversation.

Final packaged regressions also passed: complete production shell loading and the approval flow (Allow, Decline, Stop, spoken request, voice acceptance, typed full-control mode and spoken manual mode).
