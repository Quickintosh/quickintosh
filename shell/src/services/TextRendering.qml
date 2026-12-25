pragma Singleton
import QtQuick
import Quickshell

// Which glyphs a text uses. Native ones are the crispest at whole display scales. At
// fractional ones (1.2x) their cache can draw wrong letters, so text uses the
// scale-independent ones there.
Singleton {
    function at(ratio) {
        return Math.abs(ratio - Math.round(ratio)) < 0.01 ? Text.NativeRendering : Text.QtRendering
    }
}
