# Voice/task synchronization

The reported screenshot contained a realtime voice explanation about a missing turn token while the actual harness task was running. The task subsequently completed in the user's session and returned active-window metadata from `hyprctl activewindow -j`. It was therefore incorrect to interpret that voice statement as a tool authorization failure.

The frontend now suppresses independent realtime output immediately when a task request is recognized, before debounce/history persistence. Further direct speech during a task steers that task and cannot accidentally unmute the unrelated realtime answer. Assistant transcripts are rejected while a task is active unless explicitly relaying an approval/result. The task result remains the source of completion evidence.

The private native-popup regression injects a fabricated missing-turn-token assistant message during a held task and verifies it is absent from rendered output while audio remains muted. It also exercises greetings, local observation, old history, direct task dispatch and Stop. No production token is put in the model's spoken conversation.
