// Forward the state requests that Hyprland 0.57 drops in CWindow::onUpdateState.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowBackend.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <unordered_map>

namespace {
CHyprSignalListener opened, closed;
std::unordered_map<void*, CHyprSignalListener> listeners;
void watch(PHLWINDOW w) {
    if (!w || listeners.contains(w.get())) return;
    listeners.emplace(w.get(), w->backend().m_events.stateRequest.listen([weak = PHLWINDOWREF(w)](const auto& request) {
        auto live = weak.lock();
        if (validMapped(live) && request.minimized.has_value())
            Event::bus()->m_events.window.minimize.emit(live, *request.minimized);
    }));
}
}
APICALL EXPORT std::string PLUGIN_API_VERSION() { return HYPRLAND_API_VERSION; }
APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE) {
    if (std::string(__hyprland_api_get_hash()) != __hyprland_api_get_client_hash())
        throw std::runtime_error("Minimize plugin ABI mismatch");
    opened = Event::bus()->m_events.window.open.listen([](PHLWINDOW w) { watch(w); });
    closed = Event::bus()->m_events.window.close.listen([](PHLWINDOW w) { listeners.erase(w.get()); });
    for (auto& w : Desktop::windowState()->windows()) if (validMapped(w)) watch(w);
    return {"quickintosh-minimize", "Forward native minimize requests", "Quickintosh", "1.0"};
}
APICALL EXPORT void PLUGIN_EXIT() { opened.reset(); closed.reset(); listeners.clear(); }
