import QtQuick
import Quickshell
import qs.services
import "logo"
import "logo/LogoCatalog.js" as Catalog
LogoMark {
    options: ShellConfig.options.topbar
    size: Math.max(12, Math.min(28, options.logoSize))
    tint: Catalog.color(options, String(TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, 'left')))
}
