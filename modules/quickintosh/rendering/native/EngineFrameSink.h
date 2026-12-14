#pragma once
#include <QFile>
#include <QImage>
#include <QTimer>
#include <QUrl>
#include <QVideoFrame>
#include <QVideoSink>
#include <QtQml/qqmlregistration.h>
#include <sys/stat.h>
#include <unistd.h>

// One reader per output. QVideoFrame shares the resulting image between glass
// surfaces. Never map a file in the GUI process that a renderer can truncate.
class EngineFrameSink : public QVideoSink {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QString output READ output WRITE setOutput NOTIFY outputChanged)
public:
    EngineFrameSink() {
        timer.setInterval(50);
        connect(&timer, &QTimer::timeout, this, &EngineFrameSink::sample);
    }
    QString output() const { return name; }
    void setOutput(const QString &value) {
        if (name == value) return;
        name = value;
        timer.stop();
        inode = sequence = 0;
        setVideoFrame({});
        if (!name.isEmpty()) {
            path = qEnvironmentVariable("XDG_RUNTIME_DIR") + "/quickintosh-engine/" +
                   QString::fromLatin1(QUrl::toPercentEncoding(name)) + ".lwfm";
            timer.start();
            sample();
        }
        emit outputChanged();
    }
signals:
    void outputChanged();
private:
    struct Header {
        quint32 magic, version, width, height, stride, slotsCount;
        quint64 frame;
    };
    static_assert(sizeof(Header)==32);
    void sample() {
        QFile file(path);
        if (!file.open(QIODevice::ReadOnly | QIODevice::Unbuffered)) {
            if (sequence) { sequence=0; setVideoFrame({}); }
            return;
        }
        struct stat st{};
        Header h{};
        const int fd = file.handle();
        if (fstat(fd,&st) || !S_ISREG(st.st_mode) ||
            pread(fd,&h,sizeof h,0)!=sizeof h || h.magic!=0x4d46574c || h.version!=1 ||
            !h.frame || h.slotsCount!=3 || !h.width || !h.height || h.width>8192 ||
            h.height>8192 || h.stride!=4*h.width ||
            (inode==st.st_ino && sequence==h.frame)) return;
        const qint64 bytes = qint64(h.stride)*h.height;
        if (bytes>128*1024*1024 || st.st_size!=64+3*bytes) return;
        QImage image(h.width,h.height,QImage::Format_RGB32);
        quint64 end=0;
        if (image.isNull() || pread(fd,image.bits(),bytes,64+(h.frame%3)*bytes)!=bytes ||
            pread(fd,&end,sizeof end,24)!=sizeof end || end-h.frame>=2) return;
        inode=st.st_ino;
        sequence=h.frame;
        if (image.width()>960 || image.height()>960)
            image=image.scaled(960,960,Qt::KeepAspectRatio,Qt::FastTransformation);
        setVideoFrame(QVideoFrame(image));
    }
    QString name, path;
    QTimer timer;
    quint64 inode=0, sequence=0;
};
