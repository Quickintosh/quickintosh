// Forward the state requests that Hyprland 0.57 drops in CWindow::onUpdateState.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowBackend.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <hyprland/src/protocols/core/Compositor.hpp>
#include <unordered_map>
// Hyprland 0.57 exposes the toplevel, but not its protocol sender.
// PLUGIN_INIT checks the exact compositor ABI before we touch it.
#define private public
#include <hyprland/src/protocols/XDGShell.hpp>
#undef private

namespace {
CHyprSignalListener opened, closed;
std::unordered_map<void*, CHyprSignalListener> listeners;

void advertiseMinimize(PHLWINDOW w, bool enabled) {
    if (!w || w->backend().type() != Desktop::View::eBackendType::WINDOW_BACKEND_WAYLAND) return;
    const auto surface = w->backend().surface();
    if (!surface || !surface->m_role || surface->m_role->role() != SURFACE_ROLE_XDG_SHELL) return;
    const auto xdg = static_cast<CXDGSurfaceRole*>(surface->m_role.get())->m_xdgSurface.lock();
    const auto top = xdg ? xdg->m_toplevel.lock() : nullptr;
    if (!top || !top->m_resource || top->m_resource->version() < 5) return;

    // wm_capabilities replaces the entire list. Keep the two native capabilities
    // from XDGShell.cpp and commit this change without resizing the window.
    uint32_t values[] = {XDG_TOPLEVEL_WM_CAPABILITIES_FULLSCREEN, XDG_TOPLEVEL_WM_CAPABILITIES_MAXIMIZE,
                         XDG_TOPLEVEL_WM_CAPABILITIES_MINIMIZE};
    wl_array capabilities{enabled ? sizeof(values) : sizeof(values) - sizeof(values[0]), sizeof(values), values};
    top->m_resource->sendWmCapabilities(&capabilities);
    xdg->scheduleConfigure();
}

void watch(PHLWINDOW w) {
    if (!w || listeners.contains(w.get())) return;
    advertiseMinimize(w, true);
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
    return {"quickintosh-minimize", "Forward native minimize requests", "Quickintosh", "1.1"};
}
APICALL EXPORT void PLUGIN_EXIT() {
    opened.reset();
    closed.reset();
    listeners.clear();
    for (auto& w : Desktop::windowState()->windows())
        if (validMapped(w)) advertiseMinimize(w, false);
}
