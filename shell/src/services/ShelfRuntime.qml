pragma Singleton
import Quickshell
// The Python environment of the shelf helpers, for pages that need only one of
// them and must not create ShelfState.
Singleton{
 readonly property string python:'@@shelfPython@@/bin/python3'
}
