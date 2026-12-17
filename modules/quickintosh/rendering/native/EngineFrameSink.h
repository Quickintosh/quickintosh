#pragma once
#include <QFile>
#include <QImage>
#include <QTimer>
#include <QFutureWatcher>
#include <QMetaMethod>
#include <QThread>
#include <QtConcurrent/QtConcurrentRun>
#include <QUrl>
#include <QVideoFrame>
#include <QVideoSink>
#include <QtQml/qqmlregistration.h>
#include <memory>
#include <mutex>
#include <vector>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

// One reader per output. QVideoFrame shares the resulting image between glass
// surfaces. Never map a file in the GUI process that a renderer can truncate.
// A glass surface is a consumer while its relay is connected to the frame
// signal. Without one the reader sleeps and keeps no picture, and the engine
// is not asked to copy any.
class EngineFrameSink : public QVideoSink {
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(QString output READ output WRITE setOutput NOTIFY outputChanged)
public:
    EngineFrameSink() : frameSignal(QMetaMethod::fromSignal(&QVideoSink::videoFrameChanged)) {
        timer.setInterval(16);
        timer.setTimerType(Qt::PreciseTimer);
        connect(&worker,&QFutureWatcher<Sample>::finished,this,[this] {
            pending=false;
            accept(worker.result());
        });
        connect(&timer, &QTimer::timeout, this, &EngineFrameSink::sample);
    }
    ~EngineFrameSink() override { release(); }
    QString output() const { return name; }
    void setOutput(const QString &value) {
        if (name == value) return;
        name = value;
        ++generation;
        timer.stop();
        release();
        inode = sequence = 0;
        setVideoFrame({});
        if (!name.isEmpty())
            path = qEnvironmentVariable("XDG_RUNTIME_DIR") + "/quickintosh-engine/" +
                   QString::fromLatin1(QUrl::toPercentEncoding(name)) + ".lwfm";
        if (isSignalConnected(frameSignal)) start();
        emit outputChanged();
    }
signals:
    void outputChanged();
protected:
    void connectNotify(const QMetaMethod &signal) override {
        if (signal != frameSignal) return;
        if (QThread::currentThread() == thread()) start();
        else QMetaObject::invokeMethod(this, &EngineFrameSink::start, Qt::QueuedConnection);
    }
private:
    const QMetaMethod frameSignal;
    void start() {
        if (timer.isActive() || name.isEmpty()) return;
        timer.start();
        ask();
        // Glass is about to be drawn: take the newest picture now instead of
        // showing the still until a worker answers. The renderer may overtake
        // one read, so allow a second attempt.
        for (int attempt = 0; attempt < 2 && !videoFrame().isValid(); ++attempt)
            accept(readFrame(path,generation,0,0,scaler));
    }
    // The engine copies frames only while someone holds this shared lock. The
    // kernel drops it with the process. A restarted player makes a new file.
    void ask() {
        if (name.isEmpty()) return;
        const QByteArray file=QFile::encodeName(path.chopped(5)+QStringLiteral(".demand"));
        struct stat now{};
        if (stat(file.constData(),&now)) { release(); return; }
        if (demand>=0 && now.st_ino==demandFile.st_ino && now.st_dev==demandFile.st_dev) return;
        release();
        demand=open(file.constData(),O_RDONLY|O_CLOEXEC);
        // The engine's own check lasts an instant; the next tick tries again.
        if (demand>=0 && (fstat(demand,&demandFile) || flock(demand,LOCK_SH|LOCK_NB))) release();
    }
    void release() {
        if (demand>=0) ::close(demand);
        demand=-1;
    }
    int demand=-1;
    struct stat demandFile{};
    struct Header {
        quint32 magic, version, width, height, stride, slotsCount;
        quint64 frame;
    };
    static_assert(sizeof(Header)==32);
    struct Sample {
        quint64 generation, inode, sequence;
        QImage image;
    };
    QFutureWatcher<Sample> worker;
    bool pending=false;
    quint64 generation=0;
    void accept(const Sample &frame) {
        if (frame.generation!=generation) return;
        inode=frame.inode;
        sequence=frame.sequence;
        if (!frame.image.isNull()) setVideoFrame(QVideoFrame(frame.image));
        else if (!sequence && videoFrame().isValid()) setVideoFrame({});
    }
    void sample() {
        if (!isSignalConnected(frameSignal)) {
            timer.stop();
            release();
            ++generation;
            inode = sequence = 0;
            setVideoFrame({});
            return;
        }
        ask();
        // Never queue a backlog. A slow reader skips directly to the newest frame.
        if (pending || name.isEmpty()) return;
        pending=true;
        worker.setFuture(QtConcurrent::run(&EngineFrameSink::readFrame,path,generation,inode,sequence,scaler));
    }
    // Glass uses at most 960 pixels a side. Qt's fast scaling only picks source
    // pixels, so ask it once which ones and read nothing but their rows.
    struct Scaler {
        std::mutex mutex;
        QSize source;
        std::vector<int> columns, rows;
        std::vector<quint32> line;
        static std::vector<int> picks(int from, int to) {
            QImage index(from,1,QImage::Format_RGB32);
            auto *pixel=reinterpret_cast<quint32*>(index.bits());
            for (int i=0;i<from;++i) pixel[i]=0xff000000u|quint32(i);
            index=index.scaled(to,1,Qt::IgnoreAspectRatio,Qt::FastTransformation);
            std::vector<int> result(to);
            for (int i=0;i<to;++i) result[i]=index.pixel(i,0)&0xffffff;
            return result;
        }
        QImage read(int fd, qint64 start, const Header &h) {
            const std::lock_guard lock(mutex);
            const QSize size(h.width,h.height);
            if (source!=size) {
                const auto target=size.scaled(960,960,Qt::KeepAspectRatio).expandedTo({1,1});
                columns=picks(size.width(),target.width());
                rows=picks(size.height(),target.height());
                line.resize(h.width);
                source=size;
            }
            QImage image(int(columns.size()),int(rows.size()),QImage::Format_RGB32);
            if (image.isNull()) return {};
            auto *out=reinterpret_cast<quint32*>(image.bits());
            for (const int row : rows) {
                if (pread(fd,line.data(),h.stride,start+qint64(row)*h.stride)!=h.stride) return {};
                for (const int column : columns) *out++=line[column];
            }
            return image;
        }
    };
    const std::shared_ptr<Scaler> scaler=std::make_shared<Scaler>();
    static Sample readFrame(QString path, quint64 generation, quint64 inode, quint64 sequence, std::shared_ptr<Scaler> scaler) {
        const Sample unchanged{generation,inode,sequence,{}};
        QFile file(path);
        if (!file.open(QIODevice::ReadOnly | QIODevice::Unbuffered)) {
            return {generation,0,0,{}};
        }
        struct stat st{};
        Header h{};
        const int fd = file.handle();
        if (fstat(fd,&st) || !S_ISREG(st.st_mode) ||
            pread(fd,&h,sizeof h,0)!=sizeof h || h.magic!=0x4d46574c || h.version!=1 ||
            !h.frame || h.slotsCount!=3 || !h.width || !h.height || h.width>8192 ||
            h.height>8192 || h.stride!=4*h.width ||
            (inode==st.st_ino && sequence==h.frame)) return unchanged;
        const qint64 bytes = qint64(h.stride)*h.height;
        if (bytes>128*1024*1024 || st.st_size!=64+3*bytes) return unchanged;
        const qint64 start=64+qint64(h.frame%3)*bytes;
        QImage image;
        if (h.width>960 || h.height>960) image=scaler->read(fd,start,h);
        else {
            image=QImage(h.width,h.height,QImage::Format_RGB32);
            if (!image.isNull() && pread(fd,image.bits(),bytes,start)!=bytes) return unchanged;
        }
        quint64 end=0;
        if (image.isNull() || pread(fd,&end,sizeof end,24)!=sizeof end || end-h.frame>=2) return unchanged;
        return {generation,st.st_ino,h.frame,image};
    }
    QString name, path;
    QTimer timer;
    quint64 inode=0, sequence=0;
};
