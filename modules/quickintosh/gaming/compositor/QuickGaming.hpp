#pragma once
#include "desktop/DesktopTypes.hpp"
#include <string>
#include <sys/types.h>

class CWLSurfaceResource;

// Presentation and input policy for a local QuickGaming session, not a
// security boundary. Socket1 requests are tied to the lifetime of one peer.
namespace QuickGaming {
    bool active();
    bool window(const PHLWINDOW& window);
    bool layer(const PHLLS& layer);
    bool surface(const SP<CWLSurfaceResource>& surface);
    PHLWORKSPACE destination(const PHLWINDOW& window);
    void rematch(const PHLWINDOW& window);
    void forget(const PHLWINDOW& window);
    void disconnected(const PHLMONITOR& monitor);
    bool allowWorkspace(const PHLMONITOR& monitor, const PHLWORKSPACE& workspace);
    bool allowMonitor(const PHLMONITOR& monitor);
    std::string request(pid_t pid, const std::string& message);
}
