pragma Singleton
import QtQuick
import Quickshell
import qs.services

QtObject {
    function action(label, id) {
        return {label: I18n.tr(label), command: [Quickshell.env("QUICKINTOSH_ARDIA_CLI") || (Quickshell.env("HOME") + "/.local/bin/ardia"), "run", id]};
    }
    function key(label, mods, value) { return {label: I18n.tr(label), mods: mods, key: value}; }
    readonly property var menus: [
        {label: I18n.tr("File"), items: [
            action("New Tab", "newTab"), action("New Window", "newWindow"),
            action("New Incognito Window", "newIncognitoWindow"), {separator: true},
            action("Close Tab", "closeTab"), action("Reopen Closed Tab", "reopenClosedTab"),
            {separator: true}, action("Settings", "openSettings")
        ]},
        {label: I18n.tr("Edit"), items: [
            key("Undo", "CTRL", "Z"), key("Redo", "CTRL SHIFT", "Z"), {separator: true},
            key("Cut", "CTRL", "X"), key("Copy", "CTRL", "C"), key("Paste", "CTRL", "V"),
            key("Select All", "CTRL", "A"), {separator: true}, action("Find", "findInPage"),
            action("Copy URL", "copyUrl"), action("Copy URL as Markdown", "copyUrlAsMarkdown")
        ]},
        {label: I18n.tr("View"), items: [
            action("Reload", "reload"), action("Force Reload", "forceReload"), {separator: true},
            action("Zoom In", "zoomIn"), action("Zoom Out", "zoomOut"), action("Actual Size", "zoomReset"),
            {separator: true}, action("Auto-Hide Tabs", "toggleSidebar"),
            action("Show Reader", "toggleReader"), action("Developer Tools", "toggleDevTools")
        ]},
        {label: I18n.tr("History"), items: [
            action("Back", "back"), action("Forward", "forward"), {separator: true},
            action("Show History", "showHistory"), action("Reopen Closed Tab", "reopenClosedTab"),
            action("Reopen Closed Window", "reopenClosedWindow")
        ]},
        {label: I18n.tr("Bookmarks"), items: [
            action("Add to Bookmarks", "bookmarkPage"), action("Manage Bookmarks", "manageBookmarks"),
            action("Toggle Bookmarks Bar", "toggleBookmarksBar")
        ]},
        {label: I18n.tr("Tools"), items: [action("Downloads", "downloads"), action("Settings", "openSettings")]}
    ]
}
