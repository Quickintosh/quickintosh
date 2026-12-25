#include "DamageArea.h"
#include <QElapsedTimer>
#include <QGuiApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <cstdio>

static int failures = 0;
static void require(bool condition, const char *message) {
    if (condition) return;
    std::fprintf(stderr, "%s\n", message);
    ++failures;
}
static std::vector<QRectF> reported;
static int reports = 0;
static void remember(const double *rectangles, int count, double width, double) {
    if (width <= 0) return;
    reported.clear();
    for (int i = 0; i < count; ++i, rectangles += 4) reported.emplace_back(rectangles[0], rectangles[1], rectangles[2], rectangles[3]);
    ++reports;
}
static bool frame(QQuickWindow *window) {
    const int before = reports;
    window->update();
    QElapsedTimer timer;
    timer.start();
    while (reports == before && timer.elapsed() < 5000) QCoreApplication::processEvents(QEventLoop::AllEvents, 20);
    return reports > before;
}

int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    qmlRegisterType<DamageArea>("Test", 1, 0, "DamageArea");
    DamageAreas::setReport(remember);
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData(R"(import QtQuick
import Test
Window {
    width: 800; height: 600; visible: true; color: "black"
    property alias inside: hand
    property alias shadow: shadow
    property alias moving: slot
    property alias outside: other
    property alias areaEnabled: area.enabled
    Item {
        id: slot; x: 100; y: 100; width: 80; height: 80
        Rectangle { id: face; anchors.fill: parent; color: "gray"
            Rectangle { id: hand; x: 30; y: 30; width: 10; height: 10; color: "red" }
            Rectangle { id: shadow; x: 70; y: 70; width: 40; height: 10; color: "blue"; visible: false }
        }
        DamageArea { id: area; item: face }
    }
    Rectangle { id: other; x: 500; y: 400; width: 50; height: 50; color: "green" }
})", {});
    std::unique_ptr<QObject> root(component.create());
    auto *window = qobject_cast<QQuickWindow *>(root.get());
    if (!window) qFatal("%s", qPrintable(component.errorString()));
    auto *hand = root->property("inside").value<QQuickItem *>();
    auto *shadow = root->property("shadow").value<QQuickItem *>();
    auto *slot = root->property("moving").value<QQuickItem *>();
    auto *other = root->property("outside").value<QQuickItem *>();

    require(frame(window) && reported.empty(), "the first frame is not reported whole");
    require(frame(window) && reported.empty(), "a frame without a changed item is not reported whole");

    hand->setOpacity(.5);
    require(frame(window) && reported.size() == 1 && reported[0] == QRectF(94, 94, 92, 92), "a change inside an area is not reported alone");

    // What reached out of the area is part of the change that takes it away.
    shadow->setVisible(true);
    require(frame(window) && reported.size() == 1 && reported[0].contains(QRectF(170, 170, 40, 10)), "a child outside of its area is missing");
    shadow->setVisible(false);
    require(frame(window) && reported.size() == 1 && reported[0].contains(QRectF(170, 170, 40, 10)), "what left is missing");
    hand->setX(20);
    require(frame(window) && reported.size() == 1 && reported[0] == QRectF(94, 94, 92, 92), "an area does not shrink again");

    hand->setX(30);
    other->setX(510);
    require(frame(window) && reported.empty(), "a change elsewhere was forgotten");
    slot->setX(140);
    require(frame(window) && reported.empty(), "a moved area is not reported whole");
    hand->setX(20);
    require(frame(window) && reported.size() == 1 && reported[0] == QRectF(134, 94, 92, 92), "an area is not where it moved to");

    root->setProperty("areaEnabled", false);
    hand->setX(30);
    require(frame(window) && reported.empty(), "an area that is off is used");
    root->setProperty("areaEnabled", true);
    hand->setX(20);
    require(frame(window) && reported.empty(), "a new area is used before its place is known");
    hand->setX(30);
    require(frame(window) && reported.size() == 1, "an area that is on again is not used");

    window->resize(820, 600);
    hand->setX(20);
    require(frame(window) && reported.empty(), "a window of another size is not reported whole");

    // Outside of what is reported the picture must be the same.
    const auto picture = [&] { const QImage image = window->grabWindow().convertToFormat(QImage::Format_ARGB32); frame(window); frame(window); return image; };
    const QImage before = picture();
    hand->setRotation(30);
    shadow->setVisible(true);
    frame(window);
    const auto parts = reported;
    const QImage after = picture();
    int stray = 0, changed = 0;
    for (int y = 0; y < before.height(); ++y)
        for (int x = 0; x < before.width(); ++x) {
            if (before.pixel(x, y) == after.pixel(x, y)) continue;
            ++changed;
            if (parts.empty() || !std::ranges::any_of(parts, [&](const QRectF &part) { return part.contains(QPointF(x + .5, y + .5)); })) ++stray;
        }
    require(changed > 0 && !parts.empty() && stray == 0, "pixels changed outside of what was reported");

    // Nobody can say where a deleted area was, except for the frame that shows it gone.
    delete slot;
    require(frame(window) && reported.empty(), "a deleted area is not reported whole");
    return failures ? 1 : 0;
}
