#pragma once
#include <QHostAddress>
#include <QObject>
#include <QString>
#include <QTcpServer>
#include <QTcpSocket>
#include <QtQml/qqmlparserstatus.h>
#include <QtQml/qqmlregistration.h>

// Says that a program on this computer wants to reach a port, so that the service behind it only
// has to run then. It answers nothing: it hangs up and leaves the port to the service. The program
// must try again by itself.
class PortWatch : public QObject, public QQmlParserStatus {
    Q_OBJECT
    Q_INTERFACES(QQmlParserStatus)
    QML_ELEMENT
    Q_PROPERTY(int port READ port WRITE setPort NOTIFY portChanged)
    // Turn it off before the service starts, and on again after it ended.
    Q_PROPERTY(bool enabled READ enabled WRITE setEnabled NOTIFY enabledChanged)
    Q_PROPERTY(bool listening READ listening NOTIFY listeningChanged)
public:
    explicit PortWatch(QObject *parent = nullptr) : QObject(parent) {
        connect(&m_server, &QTcpServer::newConnection, this, &PortWatch::answer);
    }

    int port() const { return m_port; }
    void setPort(int port) {
        if (port == m_port) return;
        m_port = port;
        emit portChanged();
        restart();
    }
    bool enabled() const { return m_enabled; }
    void setEnabled(bool enabled) {
        if (enabled == m_enabled) return;
        m_enabled = enabled;
        emit enabledChanged();
        restart();
    }
    bool listening() const { return m_server.isListening(); }

    void classBegin() override { m_complete = false; }
    void componentComplete() override { m_complete = true; restart(); }

signals:
    void portChanged();
    void enabledChanged();
    void listeningChanged();
    void wanted();
    // Another program has the port. It is tried again when this is turned off and on.
    void failed(const QString &reason);

private:
    void restart() {
        if (!m_complete) return;
        const bool before = listening();
        m_server.close();
        bool refused = false;
        if (m_enabled && m_port > 0 && m_port < 65536)
            refused = !m_server.listen(QHostAddress::LocalHost, quint16(m_port));
        if (listening() != before) emit listeningChanged();
        if (refused) emit failed(m_server.errorString());
    }
    void answer() {
        while (QTcpSocket *caller = m_server.nextPendingConnection()) {
            caller->abort();
            caller->deleteLater();
        }
        // The port is free for the service from here on.
        m_server.close();
        emit listeningChanged();
        emit wanted();
    }

    QTcpServer m_server;
    int m_port = 0;
    bool m_enabled = true;
    bool m_complete = true;
};
