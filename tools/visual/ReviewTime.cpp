// Test-only QML plugin. Advance Qt's animation clock independently of GPU latency.
#include <QtCore/QAbstractAnimation>
#include <QtCore/QTimer>
#include <QtQml/QQmlExtensionPlugin>
#include <QtQml/qqml.h>

class ReviewTime : public QAnimationDriver {
    Q_OBJECT
    qint64 now = 0;
    void start() override { now = 0; QAnimationDriver::start(); }
public:
    ReviewTime() { install(); }
    ~ReviewTime() override { uninstall(); }
    qint64 elapsed() const override { return now; }

    Q_INVOKABLE void step(int milliseconds) {
        // Allow pending animation starts to register before advancing time.
        QTimer::singleShot(40, this, [this, milliseconds] {
            now += milliseconds;
            advanceAnimation();
            QTimer::singleShot(65, this, &ReviewTime::ready);
        });
    }
signals:
    void ready();
};

class ReviewPlugin : public QQmlExtensionPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override {
        qmlRegisterType<ReviewTime>(uri, 1, 0, "ReviewTime");
    }
};
#include "ReviewTime.moc"
