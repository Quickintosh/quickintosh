// Keep Hyprland's maximize bookkeeping (including its restore rectangle) while
// respecting each monitor's reserved bars and any gaps already in the layout.
#pragma once
#include <hyprland/src/layout/space/Space.hpp>
#include <hyprland/src/output/Monitor.hpp>

namespace WindowedZoom {
using namespace Fullscreen;
using Window = Desktop::View::CWindow;

inline bool applies(const Window& window) {
    const auto& app = window.metadata().appID();
    if (window.backend().parent())
        return false;
    if (app == "org.gnome.Nautilus")
        return !window.metadata().title().starts_with("Finder — ");
    // The bundled App Store shares its app ID with upstream Bazaar.
    if (app == "io.github.kolunmi.Bazaar")
        return window.metadata().initialTitle() == "App Store";
    return app == "org.quickintosh.Calendar" || app == "org.quickintosh.Reminders" ||
           app == "org.quickintosh.Mail" || app == "org.quickintosh.Accounts" ||
           app == "org.quickintosh.Settings" || app == "org.quickintosh.Calculator" ||
           app == "org.quickintosh.ActivityMonitor" || app == "org.quickintosh.Installer";
}

inline CFunctionHook *areaHook = nullptr, *modeHook = nullptr;

inline SBoxExtents reserved(Window* window) {
    auto extents = reinterpret_cast<decltype(&reserved)>(areaHook->m_original)(window);
    if (!applies(*window) || !window->m_workspace ||
        controller()->getFullscreenModes(window->m_self.lock()).internal != FSMODE_MAXIMIZED)
        return extents;

    const auto monitor = window->m_workspace->m_monitor.lock();
    const auto space = window->m_workspace->space();
    if (!monitor || !space)
        return extents;

    auto usable = monitor->logicalBoxMinusReserved();
    auto work = space->workArea(window->isFloating());
    usable.round();
    work.round();
    // All coordinates are logical. Subtract existing layout insets exactly once.
    const auto left = std::max(0., 15. - (work.x - usable.x));
    const auto top = std::max(0., 10. - (work.y - usable.y));
    const auto right = std::max(0., 15. - (usable.x + usable.w - work.x - work.w));
    const auto bottom = std::max(0., 10. - (usable.y + usable.h - work.y - work.h));
    if (work.w > left + right + extents.topLeft.x + extents.bottomRight.x &&
        work.h > top + bottom + extents.topLeft.y + extents.bottomRight.y) {
        extents.topLeft += Vector2D{left, top};
        extents.bottomRight += Vector2D{right, bottom};
    }
    return extents;
}

inline void setMode(CFullscreenController* manager, PHLWINDOW window,
                    std::optional<eFullscreenMode> internal, std::optional<eFullscreenMode> client,
                    std::optional<bool> layoutAware, eFullscreenMutationContext context) {
    if (window && context == FULLSCREEN_MUTATION_NORMAL && applies(*window)) {
        if (window->metadata().appID() == "org.quickintosh.Calculator" &&
            (internal == FSMODE_FULLSCREEN || client == FSMODE_FULLSCREEN ||
             internal == FSMODE_MAXIMIZED || client == FSMODE_MAXIMIZED))
            return;
        if (internal == FSMODE_FULLSCREEN || client == FSMODE_FULLSCREEN) {
            // A fullscreen toggle always asks for FULL when our current mode is MAX.
            // Consume the second toggle as restore before sending anything to GTK/Qt.
            const bool restore = manager->getFullscreenModes(window).internal == FSMODE_MAXIMIZED;
            internal = client = restore ? FSMODE_NONE : FSMODE_MAXIMIZED;
            layoutAware = false;
        } else if (internal == FSMODE_MAXIMIZED && client == FSMODE_NONE &&
                   window->metadata().appID() == "io.github.kolunmi.Bazaar") {
            // Alt+F normally hides the maximized state from clients. The GTK
            // header and F11 need it to restore an already zoomed App Store.
            client = FSMODE_MAXIMIZED;
        }
    }
    reinterpret_cast<decltype(&setMode)>(modeHook->m_original)(manager, window, internal, client, layoutAware, context);
}

inline void install(HANDLE handle) {
    const auto areas = HyprlandAPI::findFunctionsByName(handle, "getFullWindowReservedArea");
    const auto modes = HyprlandAPI::findFunctionsByName(handle, "setFullscreenMode");
    if (areas.size() != 1 || modes.size() != 1)
        throw std::runtime_error("Windowed zoom boundaries unavailable");
    areaHook = HyprlandAPI::createFunctionHook(handle, areas[0].address, reinterpret_cast<void*>(&reserved));
    modeHook = HyprlandAPI::createFunctionHook(handle, modes[0].address, reinterpret_cast<void*>(&setMode));
    if (!areaHook || !modeHook || !areaHook->hook() || !modeHook->hook())
        throw std::runtime_error("Windowed zoom hook failed");
}
}
