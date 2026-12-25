#pragma once
#include <QHash>
#include <QPointer>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSet>
#include <QtQml/qqmlregistration.h>
#include <private/qquickitem_p.h>
#include <private/qquickwindow_p.h>
#include <dlfcn.h>
#include <vector>

// Qt draws all of a window for each frame, and tells the compositor that all of it changed. Behind a layer as
// large as the screen the compositor then draws the whole screen again, for a clock that ticks. This finds out
// where a frame can differ from the one before, and leaves it to Quickshell to say so (swap-damage.patch).
//
// Only what is inside the items that a DamageArea names is reported alone. A frame that changed anything else,
// or that nobody can explain, is reported whole, as Qt does. An animator turns an item without marking it: a
// window that uses one must turn its areas off.
class DamageAreas;
class DamageArea : public QObject {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QQuickItem *item READ item WRITE setItem NOTIFY itemChanged)
    Q_PROPERTY(bool enabled READ enabled WRITE setEnabled NOTIFY enabledChanged)
public:
    using QObject::QObject;
    ~DamageArea() override { leave(); }
    QQuickItem *item() const { return m_item; }
    inline void setItem(QQuickItem *item);
    bool enabled() const { return m_enabled; }
    inline void setEnabled(bool enabled);

signals:
    void itemChanged();
    void enabledChanged();

private:
    friend class DamageAreas;
    inline void enter();
    inline void leave();
    QPointer<QQuickItem> m_item;
    QPointer<DamageAreas> m_areas;
    QRectF m_extent; // What it covered in the last frame.
    bool m_enabled = true;
};

// The areas of one window.
class DamageAreas : public QObject {
    Q_OBJECT
public:
    // The rectangles are in the window's own units, from its upper left corner.
    using Report = void (*)(const double *rectangles, int count, double width, double height);

    static DamageAreas *of(QQuickWindow *window) {
        if (auto *known = window->findChild<DamageAreas *>(QString(), Qt::FindDirectChildrenOnly)) return known;
        return new DamageAreas(window);
    }
    explicit DamageAreas(QQuickWindow *window) : QObject(window), m_window(window) {
        if (!s_report) s_report = reinterpret_cast<Report>(dlsym(RTLD_DEFAULT, "quickshell_report_swap_damage"));
        // All of these come from the thread that draws, in this order. The first while the interface waits for it.
        connect(window, &QQuickWindow::beforeSynchronizing, this, &DamageAreas::compare, Qt::DirectConnection);
        connect(window, &QQuickWindow::afterRendering, this, &DamageAreas::report, Qt::DirectConnection);
        connect(window, &QQuickWindow::afterFrameEnd, this, &DamageAreas::discard, Qt::DirectConnection);
        connect(window, &QQuickWindow::frameSwapped, this, &DamageAreas::shown, Qt::DirectConnection);
    }

    void insert(DamageArea *area) {
        m_areas.insert(area->item(), area);
        m_joined = true;
    }
    void remove(DamageArea *area) { m_areas.removeIf([area](auto it) { return it.value() == area; }); }

    // For the tests: where the frame that is being drawn differs. Empty for all of it.
    const std::vector<QRectF> &changed() const { return m_changed; }
    static void setReport(Report report) { s_report = report; }

private:
    DamageArea *areaOf(QQuickItem *item) const {
        for (; item; item = item->parentItem())
            if (auto *area = m_areas.value(item)) return area;
        return nullptr;
    }
    // Children can reach out of their parent, as shadows do.
    static QRectF extent(const QQuickItem *item) {
        if (!item->isVisible() || item->opacity() <= 0) return {};
        QRectF all = item->mapRectToScene(item->boundingRect());
        const auto children = item->childItems();
        for (const auto *child : children) all |= extent(child);
        return all;
    }
    void compare() {
        auto *window = QQuickWindowPrivate::get(m_window);
        const QSizeF size = m_window->size();
        const void *surface = m_window->handle();
        bool explained = window->dirtyItemList && size == m_size && surface == m_surface &&
            m_window->effectiveDevicePixelRatio() == m_ratio && !m_joined;
        m_joined = false;
        m_size = size;
        m_surface = surface;
        m_ratio = m_window->effectiveDevicePixelRatio();

        QSet<DamageArea *> touched;
        for (auto *item = window->dirtyItemList; item && explained; item = QQuickItemPrivate::get(item)->nextDirtyItem) {
            if (auto *area = areaOf(item)) touched.insert(area);
            else explained = false;
        }
        // After a frame that is reported whole, the next one still needs to know where the areas were.
        for (auto *area : std::as_const(m_areas)) {
            if (explained && !touched.contains(area)) continue;
            const QRectF now = extent(area->item());
            if (explained) add(area->m_extent | now);
            area->m_extent = now;
        }
        if (!explained) { m_whole = true; m_changed.clear(); }
    }
    void add(const QRectF &extent) {
        if (extent.isEmpty() || m_whole) return;
        // Smooth edges and letters reach a little further than their items.
        const QRectF part = extent.adjusted(-6, -6, 6, 6) & QRectF(QPointF(), m_size);
        if (part.isEmpty()) return;
        for (auto &known : m_changed)
            if (known.intersects(part)) { known |= part; return; }
        // A long list costs the compositor more than the space between them.
        if (m_changed.size() < 8) m_changed.push_back(part);
        else m_changed.back() |= part;
    }
    void report() {
        if (!s_report) return;
        std::vector<double> flat;
        if (!m_whole)
            for (const auto &part : m_changed) flat.insert(flat.end(), {part.x(), part.y(), part.width(), part.height()});
        s_report(flat.data(), int(flat.size() / 4), m_size.width(), m_size.height());
    }
    // The next surface that this thread shows can be another window's.
    void discard() { if (s_report) s_report(nullptr, 0, 0, 0); }
    // A frame that was drawn but never shown stays part of the next one.
    void shown() { m_whole = false; m_changed.clear(); }

    static inline Report s_report = nullptr;
    QQuickWindow *m_window;
    QHash<QQuickItem *, DamageArea *> m_areas;
    std::vector<QRectF> m_changed;
    QSizeF m_size;
    qreal m_ratio = 0;
    const void *m_surface = nullptr;
    bool m_whole = true;
    bool m_joined = false; // An area came, of which nobody knows yet what it covered.
};

inline void DamageArea::setItem(QQuickItem *item) {
    if (item == m_item) return;
    leave();
    if (m_item) disconnect(m_item, nullptr, this, nullptr);
    m_item = item;
    if (item) {
        connect(item, &QQuickItem::windowChanged, this, [this] { leave(); enter(); });
        connect(item, &QObject::destroyed, this, [this] { leave(); });
    }
    enter();
    emit itemChanged();
}
inline void DamageArea::setEnabled(bool enabled) {
    if (enabled == m_enabled) return;
    m_enabled = enabled;
    leave();
    enter();
    emit enabledChanged();
}
inline void DamageArea::enter() {
    if (!m_enabled || !m_item || !m_item->window()) return;
    m_areas = DamageAreas::of(m_item->window());
    m_areas->insert(this);
}
inline void DamageArea::leave() {
    if (m_areas) m_areas->remove(this);
    m_areas = nullptr;
}
