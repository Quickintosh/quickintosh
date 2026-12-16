#pragma once
// Only automatic layer-focus restoration is gated. Explicit user focus actions
// must keep their normal ability to open a workspace.
constexpr bool shouldRefocusPointer(bool monitor, bool exclusiveLayer, bool window,
                                   bool workspace, bool visibleWorkspace) {
    return monitor && !exclusiveLayer && window && workspace && !visibleWorkspace;
}

// With click-to-focus, moving the pointer across the desktop must not take the
// keyboard from the active window: nothing would give it back. A press still does.
struct LayerKeyboardRequest {
    bool clickToFocus, belowWindows, onDemand, visibleWindow, pressed;
};
constexpr bool keepsWindowKeyboard(const LayerKeyboardRequest& request) {
    return request.clickToFocus && request.belowWindows && request.onDemand && request.visibleWindow && !request.pressed;
}
