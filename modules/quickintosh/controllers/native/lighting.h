#pragma once
#include <libudev.h>
#include <QtCore>
#include <unistd.h>

// Only use LED attributes belonging to the HID parent of this joystick.
// Keep a descriptor for every changed attribute so a replug cannot redirect
// restoration to a new device that happens to reuse the same sysfs path.
class LightSession {
    struct Channel {
        std::shared_ptr<QFile> file;
        QByteArray original, changed;
        QString trigger;
    };
    QList<Channel> updates;

    static QByteArray read(QFile &f) {
        if(!f.seek(0)) return {};
        return f.read(4096).simplified();
    }
    static QByteArray read(const QString &path) {
        QFile file(path);
        return file.open(QIODevice::ReadOnly) ? read(file) : QByteArray{};
    }
    static bool idle(const QString &path) {
        return !QFileInfo::exists(path) || read(path).split(' ').contains("[none]");
    }
    static bool write(QFile &file,const QByteArray &value) {
#ifdef QUICKINTOSH_TEST_DEVICE
        if(!file.fileName().startsWith("/sys/") && !file.resize(0)) return false;
#endif
        auto line=value+'\n';
        return file.seek(0) && file.write(line)==line.size() && file.flush() && read(file)==value;
    }
    bool stage(const QString &path,const QString &attr,QByteArray next,int maximum) {
        auto file=std::make_shared<QFile>(path+"/"+attr);
        auto trigger=path+"/trigger";
        if(!idle(trigger) || !file->open(QIODevice::ReadWrite|QIODevice::ExistingOnly|QIODevice::Unbuffered)) return false;
        const auto previous=read(*file);
        if(previous.isEmpty() || previous.split(' ').size()!=next.split(' ').size()) return false;
        for(const auto &number:(previous+" "+next).split(' ')) {
            bool ok=false;
            int n=number.toInt(&ok);
            if(!ok || n<0 || n>maximum) return false;
        }
        updates.append({file,previous,next,trigger});
        return true;
    }
public:
    static QString directory(udev_device *event) {
        if(!event || qstrcmp(udev_device_get_property_value(event,"ID_INPUT_JOYSTICK"),"1") ||
            udev_device_get_property_value(event,"ID_INPUT_KEYBOARD")) return {};
        auto hid=udev_device_get_parent_with_subsystem_devtype(event,"hid",nullptr);
        if(!hid) return {};
        const QString path=QString::fromLocal8Bit(udev_device_get_syspath(hid))+"/leds";
        return path.startsWith("/sys/devices/") && QDir(path).exists()?path:QString{};
    }
    static QStringList available(const QString &location,bool rgb) {
        if(location.isEmpty()) return {};
        QStringList result;
        QDir folder(location);
        for(auto name:folder.entryList(QDir::Dirs|QDir::NoSymLinks|QDir::NoDotAndDotDot)) {
            if(rgb ? !name.endsWith(":rgb:indicator") :
                !name.contains(QRegularExpression(":(?:green|white):player-?[1-5]$"))) continue;
            auto path=folder.filePath(name);
            if(!idle(path+"/trigger") || !QFileInfo(path+"/brightness").isWritable() ||
                !QFileInfo(path+"/brightness").isReadable()) continue;
            if(rgb) {
                auto channels=read(path+"/multi_index").split(' ');
                if(channels.size()!=3 || !channels.contains("red") || !channels.contains("green") ||
                   !channels.contains("blue") || !QFileInfo(path+"/multi_intensity").isWritable() ||
                   !QFileInfo(path+"/multi_intensity").isReadable()) continue;
            } else if(read(path+"/max_brightness")!="1") continue;
            result.append(path);
        }
        return result;
    }
    // Indices are not necessarily contiguous. Reject duplicate slots,
    // e.g. several physical LED groups exposed under the same HID parent.
    static QSet<int> playerNumbers(const QStringList &channels) {
        QSet<int> result;
        for(const auto &channel:channels) {
            if(channel.isEmpty())return {};
            const int number=channel.back().digitValue();
            if(number<1 || number>5 || result.contains(number))return {};
            result.insert(number);
        }
        return result;
    }
    enum class Indicators { Keep, Player, Off };
    bool apply(const QString &location,QString color,int brightness,int player,bool useColor,Indicators indicators) {
        if(!QRegularExpression("^#[a-fA-F0-9]{6}$").match(color).hasMatch() ||
           brightness<0 || brightness>100 || player<1 || player>16) return false;
        // All requested channels must be present and readable. Hotplug or a
        // new trigger can change capabilities between discovery and apply.
        if(useColor) {
            const auto rgb=available(location,true);
            if(rgb.size()!=1) return false;
            const auto &path=rgb.first();
            int max=read(path+"/max_brightness").toInt();
            if(max<1 || max>65535) return false;
            QList<QByteArray> values;
            for(const auto &component:read(path+"/multi_index").split(' ')) {
                int offset=component=="red"?1:component=="green"?3:5;
                values.append(QByteArray::number(qRound(color.mid(offset,2).toInt(nullptr,16)*max/255.)));
            }
            if(!stage(path,"multi_intensity",values.join(' '),max) ||
               !stage(path,"brightness",QByteArray::number(qRound(max*brightness/100.)),max)) return false;
        }
        if(indicators!=Indicators::Keep) {
            const auto leds=available(location,false);
            const auto numbers=playerNumbers(leds);
            if(numbers.isEmpty() || (indicators==Indicators::Player && !numbers.contains(player))) return false;
            for(const auto &path:leds) {
                const int number=path.back().digitValue();
                const bool on=indicators==Indicators::Player && number==player;
                if(!stage(path,"brightness",on?"1":"0",1)) return false;
            }
        }
        return !updates.isEmpty() && commit();
    }
    bool commit() {
        for(auto &ch:updates) {
            if(!idle(ch.trigger) || read(*ch.file)!=ch.original ||
               (ch.original!=ch.changed && !write(*ch.file,ch.changed))) return false;
            applied++;
        }
        return true;
    }
    ~LightSession() {
        while(applied>0) {
            auto &ch=updates[--applied];
            if(ch.original!=ch.changed && idle(ch.trigger) && read(*ch.file)==ch.changed)
                write(*ch.file,ch.original);
        }
    }
private:
    int applied=0;
};

// This process owns no joystick and has no command socket. The writer closes
// automatically if the manager crashes, so the saved state outlives the UI.
inline int runLightSession(const QStringList &args) {
    if(args.size()!=8 || (args[6]!="color" && args[6]!="none") ||
       !QStringList{"keep","player","off"}.contains(args[7]) || !QRegularExpression("^/dev/input/event[0-9]{1,6}$").match(args[2]).hasMatch()) return 1;
    auto context=udev_new();
    if(!context) return 2;
    auto device=udev_device_new_from_subsystem_sysname(context,"input",qPrintable(args[2].section('/',-1)));
    const auto path=LightSession::directory(device);
    if(device) udev_device_unref(device);
    udev_unref(context);
    LightSession session;
    using Indicators=LightSession::Indicators;
    const auto leds=args[7]=="player"?Indicators::Player:args[7]=="off"?Indicators::Off:Indicators::Keep;
    if(path.isEmpty() || !session.apply(path,args[3],args[4].toInt(),args[5].toInt(),args[6]=="color",leds)) return 3;
    if(::write(STDOUT_FILENO,"ok\n",3)!=3) return 4;
    char ignored;
    while(::read(STDIN_FILENO,&ignored,1)<0 && errno==EINTR) {}
    return 0;
}
