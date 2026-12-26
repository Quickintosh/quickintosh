#include "PortWatch.h"
#include <QCoreApplication>
#include <QElapsedTimer>
#include <cstdio>

static int failures = 0;
static void require(bool condition, const char *message) {
    if (condition) return;
    std::fprintf(stderr, "%s\n", message);
    ++failures;
}
template <typename F> static bool until(F done, int limit = 5000) {
    QElapsedTimer timer;
    timer.start();
    while (!done() && timer.elapsed() < limit) QCoreApplication::processEvents(QEventLoop::WaitForMoreEvents | QEventLoop::AllEvents, 20);
    return done();
}

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    QTcpServer service;
    if (!service.listen(QHostAddress::LocalHost, 0)) qFatal("No port is free");
    const quint16 port = service.serverPort();

    PortWatch watch;
    int wanted = 0, failed = 0;
    QObject::connect(&watch, &PortWatch::wanted, [&] { ++wanted; });
    QObject::connect(&watch, &PortWatch::failed, [&] { ++failed; });

    // The port has an owner: that is said once, and it is not taken.
    watch.setPort(port);
    require(failed == 1 && !watch.listening(), "a taken port was not reported");
    service.close();
    watch.setEnabled(false);
    watch.setEnabled(true);
    require(watch.listening() && failed == 1, "a port that became free is not watched");

    // Two callers at once are one wish. Both are hung up on.
    QTcpSocket first, second;
    first.connectToHost(QHostAddress::LocalHost, port);
    second.connectToHost(QHostAddress::LocalHost, port);
    require(until([&] { return wanted > 0; }), "a caller was not noticed");
    require(until([&] { return first.state() == QAbstractSocket::UnconnectedState && second.state() == QAbstractSocket::UnconnectedState; }),
            "a caller was kept waiting");
    require(wanted == 1 && !watch.listening(), "a caller was announced twice");

    // The service gets the port at once, although callers were just hung up on.
    require(service.listen(QHostAddress::LocalHost, port), "the service did not get the port");
    service.close();

    // Only this computer can call.
    watch.setEnabled(false);
    require(!watch.listening(), "turned off, it still listens");
    if (!failures) std::puts("port watch: passed");
    return failures ? 1 : 0;
}
