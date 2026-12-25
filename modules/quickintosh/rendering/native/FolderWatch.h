#pragma once
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QObject>
#include <QSocketNotifier>
#include <QString>
#include <QtQml/qqmlparserstatus.h>
#include <QtQml/qqmlregistration.h>
#include <cerrno>
#include <cstring>
#include <sys/inotify.h>
#include <unistd.h>

// Says which files are finished in a folder, without a process that waits for them.
// A file is finished when its writer closes it or when it is moved in. Hidden files are left out,
// because programs write under such a name before they rename the file.
class FolderWatch : public QObject, public QQmlParserStatus {
    Q_OBJECT
    Q_INTERFACES(QQmlParserStatus)
    QML_ELEMENT
    Q_PROPERTY(QString folder READ folder WRITE setFolder NOTIFY folderChanged)
    Q_PROPERTY(bool enabled READ enabled WRITE setEnabled NOTIFY enabledChanged)
    // Make the folder when watching begins, for one that others are expected to fill.
    Q_PROPERTY(bool create MEMBER m_create NOTIFY createChanged)
    // The folder is there and watched. When it is removed, this waits for it to come back.
    Q_PROPERTY(bool watching READ watching NOTIFY watchingChanged)
public:
    explicit FolderWatch(QObject *parent = nullptr) : QObject(parent) {}
    ~FolderWatch() override { close(); }

    QString folder() const { return m_folder; }
    void setFolder(const QString &folder) {
        const QString clean = folder.isEmpty() ? QString() : QDir::cleanPath(folder);
        if (clean == m_folder) return;
        m_folder = clean;
        emit folderChanged();
        restart();
    }
    bool enabled() const { return m_enabled; }
    void setEnabled(bool enabled) {
        if (enabled == m_enabled) return;
        m_enabled = enabled;
        emit enabledChanged();
        restart();
    }
    bool watching() const { return m_target >= 0; }

    void classBegin() override { m_complete = false; }
    void componentComplete() override { m_complete = true; restart(); }

signals:
    void folderChanged();
    void enabledChanged();
    void createChanged();
    void watchingChanged();
    void finished(const QString &path);

private:
    static constexpr quint32 Finished = IN_CLOSE_WRITE | IN_MOVED_TO;
    static constexpr quint32 Gone = IN_DELETE_SELF | IN_MOVE_SELF;
    static constexpr quint32 Appeared = IN_CREATE | IN_MOVED_TO;

    void close() {
        if (m_notifier) {
            // This may run from its own signal.
            m_notifier->setEnabled(false);
            m_notifier->deleteLater();
            m_notifier = nullptr;
        }
        if (m_fd >= 0) ::close(m_fd);
        m_fd = m_target = m_above = -1;
    }
    void restart() {
        if (!m_complete) return;
        if (m_create && m_enabled && !m_folder.isEmpty() && !QDir().mkpath(m_folder))
            qWarning("FolderWatch: cannot make %s", qPrintable(m_folder));
        renew();
    }
    void renew() {
        const bool before = watching();
        close();
        if (m_enabled && !m_folder.isEmpty()) {
            m_fd = inotify_init1(IN_CLOEXEC | IN_NONBLOCK);
            if (m_fd < 0) qWarning("FolderWatch: inotify is not available: %s", std::strerror(errno));
            else {
                m_notifier = new QSocketNotifier(m_fd, QSocketNotifier::Read, this);
                connect(m_notifier, &QSocketNotifier::activated, this, &FolderWatch::read);
                attach();
            }
        }
        if (watching() != before) emit watchingChanged();
    }
    int add(const QString &path, quint32 events) {
        return inotify_add_watch(m_fd, QFile::encodeName(path).constData(), events | IN_ONLYDIR);
    }
    static bool missing(const QString &path) {
        if (errno == ENOENT || errno == ENOTDIR) return true;
        qWarning("FolderWatch: %s: %s", qPrintable(path), std::strerror(errno));
        return false;
    }
    // The folder, or else the closest one above it that exists, until the folder appears.
    void attach() {
        forever {
            m_target = add(m_folder, Finished | Gone);
            if (m_target >= 0) return;
            if (!missing(m_folder)) return;
            QString above = m_folder;
            do {
                const QString next = QFileInfo(above).path();
                if (next == above) return;
                above = next;
                m_above = add(above, Appeared | Gone);
                if (m_above < 0 && !missing(above)) return;
            } while (m_above < 0);
            // What was made between the two looks would not be announced any more.
            const QString below = m_folder.mid(above == QLatin1String("/") ? 1 : above.size() + 1).section(QLatin1Char('/'), 0, 0);
            if (!QFileInfo(QDir(above).filePath(below)).isDir()) return;
            inotify_rm_watch(m_fd, m_above);
            m_above = -1;
        }
    }
    void read() {
        alignas(inotify_event) char buffer[16384];
        QStringList files;
        bool moved = false;
        forever {
            const ssize_t size = ::read(m_fd, buffer, sizeof buffer);
            if (size < 0 && errno == EINTR) continue;
            if (size <= 0) break;
            for (ssize_t offset = 0; offset < size;) {
                const auto *event = reinterpret_cast<const inotify_event *>(buffer + offset);
                offset += ssize_t(sizeof *event) + event->len;
                if (event->wd == m_target && m_target >= 0) {
                    if (event->mask & (Gone | IN_IGNORED | IN_UNMOUNT)) moved = true;
                    else if (event->mask & Finished && !(event->mask & IN_ISDIR) && event->len && event->name[0] != '.')
                        files << m_folder + QLatin1Char('/') + QFile::decodeName(event->name);
                } else if (event->wd == m_above && m_above >= 0) moved = true;
            }
        }
        if (moved) renew();
        files.removeDuplicates();
        for (const QString &file : std::as_const(files)) emit finished(file);
    }

    QString m_folder;
    bool m_enabled = true;
    bool m_complete = true;
    bool m_create = false;
    int m_fd = -1;
    int m_target = -1;
    int m_above = -1;
    QSocketNotifier *m_notifier = nullptr;
};
