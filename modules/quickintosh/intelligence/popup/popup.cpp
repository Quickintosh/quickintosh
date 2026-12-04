#include <QWindow>
#include <QMargins>
#include <QSize>
#include <LayerShellQt/Window>

// A small stable C boundary for PySide. Owns no QWindow or Python object.
extern "C" bool quickintosh_popup_attach(void *handle)
{
    auto *window = static_cast<QWindow *>(handle);
    if (!window) return false;
    auto *layer = LayerShellQt::Window::get(window);
    if (!layer) return false;
    layer->setScope(QStringLiteral("quickintosh-inteligence"));
    layer->setAnchors(LayerShellQt::Window::Anchors(LayerShellQt::Window::AnchorTop) | LayerShellQt::Window::AnchorRight);
    layer->setMargins(QMargins(0, 43, 14, 0));
    layer->setExclusiveZone(-1);
    layer->setDesiredSize(QSize(350, 46));
    layer->setLayer(LayerShellQt::Window::LayerOverlay);
    layer->setKeyboardInteractivity(LayerShellQt::Window::KeyboardInteractivityOnDemand);
    layer->setActivateOnShow(true);
    return true;
}

extern "C" void quickintosh_popup_resize(void *handle, int height)
{
    if (auto *window = static_cast<QWindow *>(handle))
        LayerShellQt::Window::get(window)->setDesiredSize(QSize(350, qBound(46, height, 600)));
}
