import QtQuick
import Quickshell
import qs.services
import "logo"
import "logo/LogoCatalog.js" as Catalog
LogoMark {
    options: ShellConfig.options.topbar
    inBar: true
    size: Math.max(12, Math.min(Catalog.maxBarSize(options.logoType), options.logoSize))
    tint: Catalog.color(options, String(TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, 'left')))
}
