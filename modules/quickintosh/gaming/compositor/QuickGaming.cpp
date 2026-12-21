#include "QuickGaming.hpp"

#include "Compositor.hpp"
#include "desktop/state/FocusState.hpp"
#include "desktop/state/GlobalWindowController.hpp"
#include "desktop/state/WindowState.hpp"
#include "desktop/view/LayerSurface.hpp"
#include "desktop/view/window/Window.hpp"
#include "desktop/view/window/WindowMetadata.hpp"
#include "event/EventBus.hpp"
#include "ipc/s1/S1.hpp"
#include "ipc/s2/S2.hpp"
#include "managers/SessionLockManager.hpp"
#include "managers/SeatManager.hpp"
#include "managers/eventLoop/EventLoopManager.hpp"
#include "managers/input/InputManager.hpp"
#include "output/Monitor.hpp"
#include "protocols/LayerShell.hpp"
#include "render/Renderer.hpp"
#include "state/MonitorState.hpp"
#include "state/WorkspaceState.hpp"

#include <algorithm>
#include <cctype>
#include <format>
#include <fstream>
#include <sstream>
#include <sys/syscall.h>
#include <unistd.h>
#include <unordered_set>
#include <utility>
#include <wayland-server.h>

namespace {
    using namespace Desktop::View;

    struct Game {
        PHLWORKSPACE games;
        bool inPlace = false;
        std::string marker, steam;
        bool tracked = false;
        bool expectApp = false;
        bool media = false;
        std::unordered_set<std::string> apps;
        std::vector<PHLWINDOWREF> allowed;
        std::vector<PHLWINDOWREF> candidates;
        std::vector<std::pair<PHLWINDOWREF, PHLWORKSPACE>> borrowed;
    };

    struct Session : Game {
        std::vector<Game> background;
        unsigned nextWorkspace = 0;
        pid_t peer = 0;
        pid_t shell = 0;
        int watch = -1;
        wl_event_source* source = nullptr;
        PHLMONITORREF output, priorOutput;
        PHLWORKSPACE prior, special, parking;
        std::vector<PHLWINDOWREF> parked;
        PHLWINDOWREF focused;
    } session;

    bool locked() {
        return g_pSessionLockManager && g_pSessionLockManager->isSessionLocked();
    }

    bool contains(const std::vector<PHLWINDOWREF>& entries, const PHLWINDOW& w) {
        return w && std::ranges::any_of(entries, [&w](const auto& item) { return item && item == w; });
    }

    std::string fold(std::string name) {
        std::ranges::transform(name, name.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (name.ends_with(".desktop"))
            name.resize(name.size() - 8);
        return name;
    }

    // A browser, launcher or terminal can inherit the game's environment
    // when it opens a link or prompts for an update. Never promote that
    // process to the game, even when its launch key happens to match.
    bool excluded(const PHLWINDOW& w) {
        if (!w || w->backend().pid() == session.shell)
            return true;
        static const std::unordered_set<std::string> launchers = {
            "steam", "steam.exe", "steamwebhelper", "steamwebhelper.exe", "steamwebhelper.sh", "steam.sh",
            "steam-runtime-launcher-interface", "com.valvesoftware.steam", "heroic", "com.heroicgameslauncher.hgl",
            "lutris", "net.lutris.lutris", "epicgameslauncher", "epicgameslauncher.exe", "epic-games-launcher",
            "com.epicgames.launcher", "faugus-launcher", "io.github.faugus.faugus-launcher", "bottles",
            "com.usebottles.bottles", "explorer.exe", "wineboot.exe", "wineserver", "services.exe",
            "org.quickintosh.quickgaming", "org.quickintosh.settings", "kitty", "alacritty", "foot", "xterm",
            "org.gnome.nautilus", "org.kde.dolphin", "thunar", "org.kde.konsole", "org.wezfurlong.wezterm",
        };
        static const std::unordered_set<std::string> shared = {
            "firefox", "firefox.exe", "org.mozilla.firefox", "org.mozilla.firefoxdeveloperedition",
            "google-chrome", "google-chrome-stable", "chrome.exe", "com.google.chrome", "chromium",
            "chromium-browser", "org.chromium.chromium", "com.brave.browser", "brave-browser", "brave.exe",
            "discord", "discordcanary", "com.discordapp.discord", "msedge", "msedge.exe", "com.microsoft.edge", "vivaldi-stable",
        };
        const auto app = fold(w->metadata().appID());
        return launchers.contains(app) || (!session.media && shared.contains(app));
    }

    // Correlation keys identify the initial window only. Once visible,
    // permit a game dialog from the same process, never a second process
    // with the same app ID, Steam ID or inherited environment.
    bool matches(const PHLWINDOW& w) {
        if (excluded(w))
            return false;
        const auto pid = w->backend().pid();
        const auto app = fold(w->metadata().appID());
        if (!session.allowed.empty()) {
            if (pid <= 1)
                return false;
            const auto parent = w->backend().parent();
            return std::ranges::any_of(session.allowed, [&](const auto& entry) {
                return entry && entry->mapped() && entry->backend().pid() == pid &&
                       (entry == parent || (!app.empty() && app == fold(entry->metadata().appID())));
            });
        }
        if (session.marker.empty() || app.empty())
            return false;
        if (session.expectApp && !session.apps.contains(app))
            return false;
        if (!session.tracked && session.apps.contains(app))
            return true;
        if (pid <= 1 || (!session.tracked && session.steam.empty()))
            return false;
        // Read only the correlation keys. No process environment is copied
        // to the library, IPC stream, log or saved profile.
        std::ifstream stream(std::format("/proc/{}/environ", pid), std::ios::binary);
        if (!stream)
            return false;
        std::string field;
        size_t remaining = 1024 * 1024;
        while (remaining && std::getline(stream, field, '\0') && field.size() < remaining) {
            remaining -= field.size() + 1;
            if (session.tracked && field == "QUICKGAMING_LAUNCH=" + session.marker)
                return true;
            if (!session.steam.empty() && (field == "SteamAppId=" + session.steam || field == "SteamGameId=" + session.steam))
                return true;
        }
        return false;
    }

    void signalWindow(const char* state, const PHLWINDOW& w) {
        IPC::Socket2::sock()->postEvent({"quickgaming",std::format("{},0x{:x}",state,reinterpret_cast<uintptr_t>(w.get()))});
    }

    void refresh() {
        for (const auto& monitor : State::monitorState()->monitors()) {
            monitor->m_solitaryClient.reset();
            g_pHyprRenderer->arrangeLayersForMonitor(monitor->m_id);
            monitor->m_forceFullFrames = 2;
            g_pHyprRenderer->damageMonitor(monitor);
        }
        Desktop::globalWindowController()->updateSuspendedStates();
        if (!locked() && !QuickGaming::surface(Desktop::focusState()->surface()))
            Desktop::focusState()->rawSurfaceFocus(nullptr);
        if (!locked() && !QuickGaming::surface(g_pSeatManager->m_state.pointerFocus.lock()))
            g_pSeatManager->setPointerFocus(nullptr, {});
    }

    // Capture the live values, including asymmetric gaps. Never write the
    // user's config, reload the compositor or assume a default when leaving.
    constexpr const char* START = R"lua(eval do
        if not __quickgaming_restore then
            local changes = {
                animations = { enabled = false },
                general = { border_size = 0, gaps_in = 0, gaps_out = 0, float_gaps = 0 },
                decoration = { rounding = 0, shadow = { enabled = false }, blur = { enabled = false },
                    dim_inactive = false, active_opacity = 1, inactive_opacity = 1, fullscreen_opacity = 1 }
            }
            local function snapshot(keys, prefix)
                local previous = {}
                for key,value in pairs(keys) do
                    if type(value) == "table" then
                        previous[key] = snapshot(value, prefix .. key .. ":")
                    else
                        previous[key] = hl.get_config(prefix .. key)
                    end
                end
                return previous
            end
            local restore = snapshot(changes, "")
            local glass = hl.plugin and hl.plugin.hyprglass
            local glassOptions = { enabled = false, layers = { enabled = false }, windows = { live_resample = false, background_cache = false } }
            local savedGlass = glass and snapshot(glassOptions, "plugin:hyprglass:")
            __quickgaming_restore = function()
                hl.config(restore)
                if savedGlass and hl.plugin and hl.plugin.hyprglass then
                    hl.plugin.hyprglass.config(savedGlass)
                end
            end
            hl.config(changes)
            if glass then glass.config(glassOptions) end
        end
    end)lua";
    constexpr const char* STOP = "eval if __quickgaming_restore then local restore = __quickgaming_restore; __quickgaming_restore = nil; restore() end";

    void clearGame(Game& game) {
        game.marker.clear();
        game.steam.clear();
        game.tracked = false;
        game.expectApp = false;
        game.media = false;
        game.apps.clear();
        game.candidates.clear();
        // A launcher or helper can outlive its game. Remove remaining tiled
        // clients from the game workspace before admitting a new title.
        const auto admitted = std::exchange(game.allowed, {});
        const auto borrowed = std::exchange(game.borrowed, {});
        for (const auto& [entry, origin] : borrowed) {
            const auto win = entry.lock();
            if (win && win->mapped() && origin && origin->m_monitor && win->m_workspace == game.games)
                Desktop::globalWindowController()->moveWindowToWorkspace(win, origin);
        }
        if (!game.inPlace && session.prior && session.prior->m_monitor && session.prior != game.games) {
            for (const auto& entry : admitted) {
                const auto win = entry.lock();
                if (win && win->mapped() && win->m_workspace == game.games)
                    Desktop::globalWindowController()->moveWindowToWorkspace(win, session.prior);
            }
        }
    }

    void leave() {
        if (!session.peer)
            return;
        if (session.source)
            wl_event_source_remove(session.source);
        if (session.watch >= 0)
            close(session.watch);
        if (!g_pCompositor || g_pCompositor->m_isShuttingDown) {
            session = {};
            return;
        }
        for (auto& dormant : session.background)
            clearGame(dormant);
        clearGame(session);
        auto previous = std::move(session);
        session = {};
        const auto monitor = previous.output.lock();
        // On an in-place entry the game never changed workspace. Restore only
        // unrelated clients that arrived while the desktop was out of view.
        if (previous.parking && previous.prior && previous.prior->m_monitor) {
            for (const auto& entry : previous.parked) {
                const auto win = entry.lock();
                if (win && win->mapped() && win->m_workspace == previous.parking)
                    Desktop::globalWindowController()->moveWindowToWorkspace(win, previous.prior);
            }
        }
        if (monitor && previous.prior && previous.prior->m_monitor == monitor && monitor->m_activeWorkspace != previous.prior)
            monitor->changeWorkspace(previous.prior, false, true, true);
        // Restoring a remembered game may already have selected the original
        // workspace. Its special workspace was independently hidden on entry.
        if (monitor && previous.special && previous.special->m_monitor == monitor && monitor->m_activeSpecialWorkspace != previous.special)
            monitor->setSpecialWorkspace(previous.special, true);
        if (!locked() && previous.priorOutput)
            Desktop::focusState()->rawMonitorFocus(previous.priorOutput.lock());
        IPC::Socket1::sock()->invoke(STOP);
        refresh();
        if (previous.focused && previous.focused->mapped() && !locked() &&
            previous.focused->m_workspace && previous.focused->m_workspace->visible())
            Desktop::focusState()->fullWindowFocus(previous.focused.lock(), Desktop::FOCUS_REASON_WORKSPACE_CHANGE);
        if (!locked())
            g_pInputManager->simulateMouseMovement();
        IPC::Socket2::sock()->postEvent({"quickgaming","ended"});
    }

    std::string enter(pid_t pid, std::istringstream& args, bool attach) {
        pid_t shell = 0;
        std::string output;
        if (session.peer || locked() || pid <= 1 || !(args >> shell >> output) || shell <= 1)
            return "unavailable";
        // A helper can only keep a session for its own parent. A pidfd covers
        // an unexpected exit even if the entire shell process group dies.
        std::ifstream stat(std::format("/proc/{}/stat", pid));
        std::string line;
        if (!std::getline(stat, line) || line.rfind(')') == std::string::npos)
            return "unavailable";
        pid_t parent = 0;
        char state = 0;
        std::istringstream fields(line.substr(line.rfind(')') + 1));
        if (!(fields >> state >> parent) || parent != shell)
            return "invalid owner";
        const auto prior = Desktop::focusState()->monitor();
        const auto monitor = output == "-" ? prior : State::monitorState()->query().name(output).run();
        if (!monitor || !monitor->m_activeWorkspace || monitor->isMirror())
            return "no display";
        // Validate again on the compositor thread. The user may have changed
        // focus (or the process may have exited) while the library resolved
        // the application. Never fall back to a desktop entry on mismatch.
        const auto focused = Desktop::focusState()->window();
        std::string address, extra;
        pid_t client = 0;
        if (attach && (!(args >> address >> client) || client <= 1 || !focused || !focused->mapped() || focused->isHidden() ||
                       focused->m_monitor != monitor || focused->m_workspace != monitor->m_activeWorkspace ||
                       monitor->m_activeSpecialWorkspace || focused->backend().pid() != client ||
                       address != std::format("0x{:x}", reinterpret_cast<uintptr_t>(focused.get()))))
            return "game changed";
        if (args >> extra)
            return "invalid";
        const int fd = static_cast<int>(syscall(SYS_pidfd_open, pid, 0));
        if (fd < 0)
            return "no watchdog";
        const auto games = attach ? monitor->m_activeWorkspace : State::Workspace::state()->createNamed(std::format("quickgaming-{}", pid), monitor, "QuickGaming");
        if (!games || games->m_monitor != monitor) {
            close(fd);
            return "no workspace";
        }
        auto watcher = wl_event_loop_add_fd(g_pCompositor->m_wlEventLoop, fd, WL_EVENT_READABLE,
            [](int, uint32_t, void*) -> int { leave(); return 0; }, nullptr);
        if (!watcher) {
            close(fd);
            return "no watchdog";
        }
        session.peer = pid;
        session.shell = shell;
        session.watch = fd;
        session.source = watcher;
        session.priorOutput = prior;
        session.output = monitor;
        session.prior = monitor->m_activeWorkspace;
        session.special = monitor->m_activeSpecialWorkspace;
        session.focused = focused;
        session.games = games;
        session.inPlace = attach;
        if (attach)
            session.allowed.emplace_back(focused);
        if (IPC::Socket1::sock()->invoke(START) != "ok") {
            leave();
            return "performance profile failed";
        }
        static auto reload = Event::bus()->m_events.config.reloaded.listen([] {
            g_pEventLoopManager->doLater([] {
                if (session.peer && IPC::Socket1::sock()->invoke(START) != "ok")
                    leave();
            });
        });
        if (attach) {
            // Keep fullscreen, grabs, pointer constraints and keyboard focus.
            // No workspace switch or intermediate frame of the library.
            refresh();
            return "ok";
        }
        if (monitor->m_activeSpecialWorkspace)
            monitor->setSpecialWorkspace(nullptr, true);
        if (g_pSeatManager->m_seatGrab)
            g_pSeatManager->setGrab(nullptr);
        Desktop::focusState()->rawMonitorFocus(monitor);
        monitor->changeWorkspace(games, false, true, true);
        refresh();
        return "ok";
    }

    bool ownsAddress(const Game& game, const std::string& address) {
        return std::ranges::any_of(game.allowed, [&address](const auto& w) {
            return w && w->mapped() && address == std::format("0x{:x}", reinterpret_cast<uintptr_t>(w.get()));
        });
    }

    // Rejoin a window observed in a previous lease. Register it in the
    // background without moving it, changing focus or displaying a frame.
    bool rememberGame(const std::string& address, pid_t client) {
        const auto monitor = session.output.lock();
        if (!monitor || client <= 1 || session.background.size() >= 32 || ownsAddress(session, address) ||
            std::ranges::any_of(session.background, [&](const Game& g) { return ownsAddress(g, address); }))
            return false;
        for (const auto& w : Desktop::windowState()->windows()) {
            if (!w || !w->mapped() || w->isHidden() || w->m_monitor != monitor || !w->m_workspace ||
                w->onSpecialWorkspace() || w->backend().pid() != client ||
                address != std::format("0x{:x}", reinterpret_cast<uintptr_t>(w.get())) || excluded(w))
                continue;
            auto& game = session.background.emplace_back();
            game.games = w->m_workspace;
            game.inPlace = true;
            game.allowed.emplace_back(w);
            return true;
        }
        return false;
    }

    bool storeGame(const std::string& address) {
        if (!ownsAddress(session, address))
            return false;
        // The old game stays on its own workspace. It does not receive
        // compositor focus, frame callbacks or permission to cover another
        // title. Do not signal-stop a game or interfere with its networking.
        session.candidates.clear();
        session.background.push_back(std::exchange(static_cast<Game&>(session), Game{}));
        refresh();
        return true;
    }

    bool restoreGame(const std::string& address) {
        const auto monitor = session.output.lock();
        if (!monitor || (session.allowed.empty() && !session.marker.empty()))
            return false;
        const auto it = std::ranges::find_if(session.background, [&address](const Game& other) {
            return ownsAddress(other, address);
        });
        if (it == session.background.end() || !it->games || it->games->m_monitor != monitor)
            return false;
        // Validate the destination before revoking access from the current
        // game. A late close must not leave a blank workspace.
        session.candidates.clear();
        if (session.allowed.empty()) {
            static_cast<Game&>(session) = std::move(*it);
            session.background.erase(it);
        } else
            std::swap(static_cast<Game&>(session), *it);
        if (monitor->m_activeWorkspace != session.games)
            monitor->changeWorkspace(session.games, false, true, true);
        for (const auto& entry : session.allowed) {
            if (entry && entry->mapped()) {
                entry->setSuspended(false);
                signalWindow("shown", entry.lock());
            }
        }
        refresh();
        return true;
    }

    bool adopt(const PHLWINDOW& w) {
        if (!w || !w->mapped() || !w->m_workspace || !session.games || !session.games->m_monitor || locked())
            return false;
        if (w->m_workspace != session.games) {
            session.borrowed.emplace_back(w, w->m_workspace);
            Desktop::globalWindowController()->moveWindowToWorkspace(w, session.games);
        }
        session.candidates.clear();
        if (!contains(session.allowed, w))
            session.allowed.push_back(w);
        w->setSuspended(false);
        Desktop::focusState()->fullWindowFocus(w, Desktop::FOCUS_REASON_NEW_WINDOW);
        signalWindow("shown", w);
        refresh();
        return true;
    }
}

bool QuickGaming::active() {
    return session.peer != 0;
}

bool QuickGaming::window(const PHLWINDOW& w) {
    return !active() || contains(session.allowed, w);
}

bool QuickGaming::layer(const PHLLS& ls) {
    return !active() || (ls && ls->m_namespace == "quickintosh:gaming" && ls->getPID() == session.shell);
}

bool QuickGaming::surface(const SP<CWLSurfaceResource>& s) {
    if (!active() || !s || locked())
        return true;
    const auto wl = CWLSurface::fromResource(s);
    const auto view = wl ? wl->view() : nullptr;
    return view && view->focusAvailable();
}

PHLWORKSPACE QuickGaming::destination(const PHLWINDOW& w) {
    if (!active())
        return {};
    if (session.games && matches(w)) {
        session.candidates.clear();
        session.allowed.push_back(w);
        signalWindow("shown", w);
        return session.games;
    }
    if (session.allowed.empty() && !session.marker.empty() && session.candidates.size() < 128 && !excluded(w)) {
        session.candidates.push_back(w);
        signalWindow("pending", w);
    }
    if (session.games == session.prior || std::ranges::any_of(session.background, [](const auto& game) { return game.games == session.prior; })) {
        // Never tile an incoming desktop app beside the live game, even
        // invisibly. Park it until the lease is released.
        if (!session.parking)
            session.parking = State::Workspace::state()->createNamed(std::format("quickgaming-park-{}", session.peer), session.output.lock(), "QuickGaming");
        if (session.parking && session.parking->m_monitor) {
            session.parked.emplace_back(w);
            return session.parking;
        }
    }
    return session.prior;
}

void QuickGaming::rematch(const PHLWINDOW& w) {
    if (!active() || window(w) || !contains(session.candidates, w))
        return;
    if (excluded(w)) {
        std::erase_if(session.candidates, [&w](const auto& entry) { return !entry || entry == w; });
        signalWindow("closed", w);
    } else if (matches(w))
        adopt(w);
}

void QuickGaming::forget(const PHLWINDOW& w) {
    if (!active())
        return;
    for (auto& game : session.background) {
        if (!contains(game.allowed, w))
            continue;
        signalWindow("backgroundClosed", w);
        std::erase_if(game.allowed, [&w](auto& entry) { return !entry || entry == w; });
    }
    std::erase_if(session.background, [](const auto& game) { return game.allowed.empty(); });
    if (contains(session.allowed, w) || contains(session.candidates, w))
        signalWindow("closed", w);
    for (auto* list : {&session.allowed, &session.candidates, &session.parked})
        std::erase_if(*list, [&w](auto& entry) { return !entry || entry == w; });
}

void QuickGaming::disconnected(const PHLMONITOR& monitor) {
    if (active() && session.output == monitor)
        leave();
}

bool QuickGaming::allowWorkspace(const PHLMONITOR& monitor, const PHLWORKSPACE& workspace) {
    return !active() || session.output != monitor || !workspace || workspace == session.games;
}

bool QuickGaming::allowMonitor(const PHLMONITOR& monitor) {
    return !active() || !monitor || session.output == monitor;
}

std::string QuickGaming::request(pid_t pid, const std::string& message) {
    std::istringstream args(message);
    std::string name, command;
    args >> name >> command;
    if (name != "quickgaming" || pid <= 1 || message.size() > 4096)
        return "invalid";
    if (command == "enter" || command == "attach")
        return enter(pid, args, command == "attach");
    if (command == "status")
        return active() ? "active" : "idle";
    if (pid != session.peer)
        return "not owner";
    if (command == "leave") {
        leave();
        return "ok";
    }
    if (command == "reset") {
        clearGame(session);
        refresh();
        return "ok";
    }
    if (locked())
        return "locked";
    if (command == "close" || command == "focus") {
        std::string address, extra;
        if (!(args >> address) || (args >> extra) || !ownsAddress(session, address))
            return "invalid";
        // A normal window close lets the game show its own save prompt.
        // Never force-terminate a game, launcher, or process group.
        for (const auto& entry : session.allowed) {
            if (entry && entry->mapped() && address == std::format("0x{:x}", reinterpret_cast<uintptr_t>(entry.get()))) {
                if (command == "focus")
                    Desktop::focusState()->fullWindowFocus(entry.lock(), Desktop::FOCUS_REASON_WORKSPACE_CHANGE);
                else
                    entry->sendClose();
                return "ok";
            }
        }
        return "unavailable";
    }
    if (command == "remember") {
        std::string address, extra;
        pid_t client = 0;
        if (!(args >> address >> client) || (args >> extra))
            return "invalid";
        return rememberGame(address, client) ? "ok" : "unavailable";
    }
    if (command == "store" || command == "restore") {
        std::string address, extra;
        if (!(args >> address) || (args >> extra))
            return "invalid";
        const bool success = command == "store" ? storeGame(address) : restoreGame(address);
        return success ? "ok" : "unavailable";
    }
    if (command == "launch") {
        if (!session.allowed.empty())
            return "busy";
        std::string token, steam, identity;
        if (!(args >> token >> steam) || token.size() != 32 || !session.marker.empty())
            return "invalid";
        // A subsequent game gets the usual dedicated workspace. A prior
        // in-place game may have shared the user's tiled desktop.
        if (!session.games || session.inPlace || session.games == session.prior) {
            const auto monitor = session.output.lock();
            if (!monitor || !session.allowed.empty())
                return "busy";
            const auto games = State::Workspace::state()->createNamed(std::format("quickgaming-{}-{}", pid, ++session.nextWorkspace), monitor, "QuickGaming");
            if (!games || games->m_monitor != monitor)
                return "no workspace";
            session.games = games;
            session.inPlace = false;
            monitor->changeWorkspace(games, false, true, true);
        }
        session.marker = token;
        session.steam = steam == "-" ? "" : steam;
        while (args >> identity) {
            if (identity == "--tracked")
                session.tracked = true;
            else if (identity == "--expect")
                session.expectApp = true;
            else if (identity == "--media")
                session.media = true;
            else
                session.apps.emplace(fold(identity));
        }
        return "ok";
    }
    if (command == "select" && !session.marker.empty() && session.allowed.empty()) {
        std::string address;
        args >> address;
        for (const auto& entry : session.candidates) {
            if (entry && !excluded(entry.lock()) && address == std::format("0x{:x}", reinterpret_cast<uintptr_t>(entry.get())))
                return adopt(entry.lock()) ? "ok" : "unavailable";
        }
    }
    return "invalid";
}
