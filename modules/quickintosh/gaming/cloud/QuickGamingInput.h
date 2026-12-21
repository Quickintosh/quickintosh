// Read-only player status for one game. Numeric media samples are optional
// and never influence the controller handoff. No incoming commands.
#pragma once

#include "input/ControllerInput.h"
#include <QLocalServer>
#include <QMetaProperty>
#include <QLocalSocket>
#include <QQuickWindow>
#include <QSet>
#include <QTimer>
#include <utility>

class QuickGamingInput final : public QObject {
    Q_OBJECT
public:
    QuickGamingInput(QQuickWindow &window, ControllerInput &input)
        : QObject(&window), m_window(window), m_input(input) {
        const auto endpoint = qEnvironmentVariable("QUICKGAMING_INPUT_SOCKET");
        if (endpoint.isEmpty()) return;
        m_samples.setInterval(1500);
        connect(&m_samples, &QTimer::timeout, this, &QuickGamingInput::sample);
        m_server.setSocketOptions(QLocalServer::UserAccessOption);
        m_server.setMaxPendingConnections(3);
        connect(&m_server, &QLocalServer::newConnection, this, [this] {
            while (auto *client = m_server.nextPendingConnection()) {
                if (m_clients.size() >= 3) {
                    client->abort();
                    client->deleteLater();
                    continue;
                }
                m_clients.insert(client);
                connect(client, &QLocalSocket::disconnected, this, [this, client] {
                    m_clients.remove(client);
                    if (m_clients.isEmpty()) m_samples.stop();
                    client->deleteLater();
                });
                connect(client, &QLocalSocket::readyRead, client, &QLocalSocket::abort);
                send(client);
            }
        });
        // The property belongs to Main.qml and only reports a decoded frame.
        // QMetaMethod allows a typed connection without wiring QML into C++.
        const auto *meta = window.metaObject();
        const int index = meta->indexOfProperty("consoleStreamReady");
        if (index >= 0) {
            const auto prop = meta->property(index);
            if (prop.hasNotifySignal())
                connect(&window, prop.notifySignal(), this, metaObject()->method(metaObject()->indexOfSlot("notify()")));
        }
        connect(&window, &QWindow::activeChanged, this, [this] { notify(); });
        connect(&input, &ControllerInput::inputSuspendedChanged, this, [this] { notify(); });
        if (!m_server.listen(endpoint))
            qWarning("QuickGaming controller handoff is unavailable");
    }

    ~QuickGamingInput() override {
        for (auto *client : std::as_const(m_clients))
            client->disconnect(this);
        m_server.close();
    }

private slots:
    void notify() {
        const auto connections = m_clients;
        for (auto *client : connections) send(client);
    }

private:
    void send(QLocalSocket *client) {
        if (client->bytesToWrite() > 256) {
            client->abort();
            return;
        }
        const bool neutral = !m_window.isActive() && m_input.inputSuspended();
        const bool video = m_window.property("consoleStreamReady").toBool();
        if (neutral && video) {
            if (!m_samples.isActive()) m_samples.start();
        } else m_samples.stop();
        client->write(neutral ? (video ? "released\n" : "released-pending\n")
                              : (video ? "playing\n" : "pending\n"));
    }

    void sample() {
        if (m_window.isActive() || !m_input.inputSuspended() || m_clients.isEmpty()) return;
        QString data;
        if (!QMetaObject::invokeMethod(&m_window, "quickGamingMeasurements", Qt::DirectConnection,
                                       Q_RETURN_ARG(QString, data)) || data.isEmpty() || data.size() > 256) return;
        const QByteArray line = QByteArrayLiteral("metrics ") + data.toUtf8() + '\n';
        const auto clients = m_clients;
        for (auto *client : clients) {
            if (client->bytesToWrite() == 0) client->write(line);
        }
    }

    QTimer m_samples;
    QQuickWindow &m_window;
    ControllerInput &m_input;
    QLocalServer m_server;
    QSet<QLocalSocket *> m_clients;
};
