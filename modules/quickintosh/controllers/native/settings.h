#pragma once
#include <QtCore>
#include "manual.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

using Object = QJsonObject;
using Array = QJsonArray;
using Id = SDL_JoystickID;

inline QString localDigest(const QByteArray &value) {
    return QString::fromLatin1(QCryptographicHash::hash(value,QCryptographicHash::Sha256).toHex().left(32));
}

inline bool shortName(const QJsonValue &v, int limit=60) {
    if(!v.isString() || v.toString().size()>limit) return false;
    for(auto ch:v.toString()) if(ch.category()==QChar::Other_Control || ch.category()==QChar::Other_Format) return false;
    return true;
}

inline bool only(const Object &msg, const QStringList &keys) {
    for(auto it=msg.begin(); it!=msg.end(); ++it)
        if(!keys.contains(it.key())) return false;
    return true;
}

struct Preferences {
    int threshold=58, west=2, north=3, vibration=60, repeatDelay=380, repeatRate=95;
    int doubleTapMs=260, holdMs=560;
    bool sequential=false, doubleForHold=false;
    bool swap=false, invert=false, sticky=false, haptic=false;
    Calibration calibration{};
    Object bindings{};
    Object motionSettings{{"bias",Array{0,0,0}},{"gain",100},{"invert",false},{"mode","off"},{"hold",-1},{"touch","off"}};
    Object lighting{{"color","#007aff"},{"brightness",50},{"mode","system"}};

    // 114..120 are explicit bindings for the console and the active media
    // player. Raw SDL indices occupy 0..25 and keep their existing meaning.
    static constexpr int LAST_ACTION = 120;
    static bool action(const QJsonValue &v) {
        int code=v.toInt(-99);
        return (code>=-1 && code<=25) || (code>=101 && code<=LAST_ACTION);
    }
    static bool validateBindings(const Object &bindings) {
        if(bindings.size()>40) return false;
        for(auto it=bindings.begin();it!=bindings.end();++it) {
            bool ok=false;
            const int button=it.key().toInt(&ok);
            auto rule=it.value().toObject();
            if(!ok || QString::number(button)!=it.key() || button<0 || button>31 || rule.isEmpty() ||
               !only(rule,{"tap","hold","double","layer","chord","with"})) return false;
            for(auto r=rule.begin();r!=rule.end();++r) {
                if(r.key()=="with") {
                    int partner=r.value().toInt(-1);
                    if(partner<0 || partner>31 || partner==button || !rule.contains("chord")) return false;
                } else if(!action(r.value())) return false;
                if(r.key()=="chord" && !rule.contains("with")) return false;
                // Semantic outputs are terminal. Layer activation cannot call itself.
                if(r.value()==103 && r.key()!="tap" && r.key()!="with") return false;
            }
        }
        return true;
    }
    static bool motionOptions(const Object &motion) {
        if(!only(motion,{"bias","gain","invert","mode","hold","touch","invertX","touchGain","scroll","gestures"}))return false;
        for(const auto &field:{"invertX","scroll"})
            if(motion.contains(field) && !motion[field].isBool())return false;
        const int gain=motion.contains("touchGain")?motion["touchGain"].toInt(-1):100;
        if(gain<10 || gain>300)return false;
        if(!motion.contains("gestures"))return true;
        if(!motion["gestures"].isObject())return false;
        const auto gestures=motion["gestures"].toObject();
        if(!only(gestures,{"tap","left","right","up","down","two"}))return false;
        for(const auto &value:gestures) {
            const int code=value.toInt(-2);
            if(!((code>=-1 && code<=14) || code==101 || code==102 || (code>=114 && code<=LAST_ACTION)))return false;
        }
        return true;
    }
    Object json(bool capabilities=false) const {
        Object out{{"threshold",threshold},{"swap",swap},{"invert",invert},{"west",west},{"north",north},
                {"calibration",calibration.json()},{"bindings",bindings},{"vibration",vibration},
                {"haptic",haptic},{"repeatDelay",repeatDelay},{"repeatRate",repeatRate},
                {"sticky",sticky},{"motionSettings",motionSettings},{"lighting",lighting}};
        // Avoid rewriting old v3 profiles when all the new controls have
        // their original behaviour. The live device always advertises them.
        if(capabilities || doubleTapMs!=260) out["doubleTapMs"]=doubleTapMs;
        if(capabilities || holdMs!=560) out["holdMs"]=holdMs;
        if(capabilities || sequential) out["sequential"]=sequential;
        if(capabilities || doubleForHold) out["doubleForHold"]=doubleForHold;
        return out;
    }
    bool parse(const Object &o) {
        // Old v3 profiles predate adjustable timings. Only missing fields
        // inherit the old values. An explicitly invalid value must fail.
        auto expected=json(true);
        for(auto key:{"doubleTapMs","holdMs","sequential","doubleForHold"}) if(!o.contains(key)) expected.remove(key);
        if(o.keys()!=expected.keys()) return false;
        for(const auto &key:{"swap","invert","sticky","haptic"}) if(!o[key].isBool()) return false;
        auto allowed=[](int code){return code==2 || code==3 || code==6 || code==9 || code==10 || code==-1;};
        if(!o["bindings"].isObject() || !validateBindings(o["bindings"].toObject())) return false;
        Preferences next;
        for(auto key:{"sequential","doubleForHold"}) if(o.contains(key) && !o[key].isBool())return false;
        next.sequential=o["sequential"].toBool();
        next.doubleForHold=o["doubleForHold"].toBool();
        next.threshold=o["threshold"].toInt(-1);
        next.west=o["west"].toInt(-2);
        next.north=o["north"].toInt(-2);
        next.vibration=o["vibration"].toInt(-1);
        next.repeatDelay=o["repeatDelay"].toInt(-1);
        next.repeatRate=o["repeatRate"].toInt(-1);
        if(o.contains("doubleTapMs")) next.doubleTapMs=o["doubleTapMs"].toInt(-1);
        if(o.contains("holdMs")) next.holdMs=o["holdMs"].toInt(-1);
        if(next.doubleTapMs<150 || next.doubleTapMs>650 || next.holdMs<300 || next.holdMs>1600) return false;
        if(next.threshold<25 || next.threshold>90 || !allowed(next.west) || !allowed(next.north) ||
           next.vibration<0 || next.vibration>100 || next.repeatDelay<180 || next.repeatDelay>1200 ||
           next.repeatRate<40 || next.repeatRate>500 || !next.calibration.parse(o["calibration"].toObject())) return false;
        auto motion=o["motionSettings"].toObject(), light=o["lighting"].toObject();
        if(!only(light,{"mode","brightness","color","indicators","lowBattery"}) ||
            (light.contains("indicators") && !light["indicators"].isBool()) ||
            (light.contains("lowBattery") && !light["lowBattery"].isBool()) || !motionOptions(motion) ||
            !QStringList{"system","color","accent","player","battery","off"}.contains(light["mode"].toString()) ||
            !QRegularExpression("^#[a-fA-F0-9]{6}$").match(light["color"].toString()).hasMatch() ||
            light["brightness"].toInt(-1)<0 || light["brightness"].toInt(101)>100 ||
            !QStringList{"off","cursor","stick"}.contains(motion["mode"].toString()) ||
            !QStringList{"off","cursor","gestures"}.contains(motion["touch"].toString()) ||
            motion["gain"].toInt(-1)<1 || motion["gain"].toInt(401)>400 ||
            motion["hold"].toInt(-2)<-1 || motion["hold"].toInt(32)>31 ||
            !motion["invert"].isBool() || motion["bias"].toArray().size()!=3) return false;
        for(auto value:motion["bias"].toArray()) if(std::abs(value.toDouble(10))>3.) return false;
        next.motionSettings=motion;
        next.lighting=light;
        next.bindings=o["bindings"].toObject();
        next.swap=o["swap"].toBool();
        next.invert=o["invert"].toBool();
        next.sticky=o["sticky"].toBool();
        next.haptic=o["haptic"].toBool();
        *this=next;
        return true;
    }
    bool update(Object changes) {
        auto merged=json(true);
        for(auto it=changes.begin();it!=changes.end();++it) merged[it.key()]=it.value();
        return parse(merged);
    }
};

inline const QHash<QString,QString> &layoutFamilies() {
    static const QHash<QString,QString> layouts{
        {"dualshock","PlayStation"},{"dualsense","PlayStation"},{"edge","PlayStation"},
        {"xbox","Xbox"},{"elite","Xbox"},{"switch","Nintendo"},{"joyLeft","Nintendo"},
        {"joyRight","Nintendo"},{"joyPair","Nintendo"},{"steam","Steam"},
        {"symmetric","Generic"},{"asymmetric","Generic"},{"arcade","Arcade"},
        {"wheel","Wheel"},{"joystick","Joystick"},
        {"xbox360","Xbox"},{"xboxOne","Xbox"},{"dualshock3","PlayStation"},
        {"adaptive","Xbox"},{"access","PlayStation"},{"switch2","Nintendo"},
        {"gamecube","Nintendo"},{"gameSirG7","Xbox"},{"ultimate2","Xbox"},
        {"pro2","Nintendo"},{"f310","Generic"}};
    return layouts;
}

class Profiles {
    const QString folder=QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)+"/quickintosh";
    const QString path=folder+"/controllers-v3.json";
    Object data{{"version",3},{"devices",Object{}},{"profiles",Object{}},{"rules",Object{}},{"muted",false},{"masterVibration",100},{"joycons","separate"}};
    bool writable=true;
    static constexpr int limit=1024*1024;
    QByteArray revision;
    static bool readFile(const QString &name,QByteArray &bytes) {
        const int fd=::open(QFile::encodeName(name).constData(),O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
        if(fd<0) return errno==ENOENT;
        struct stat st{};
        QFile src;
        if(::fstat(fd,&st)!=0 || !S_ISREG(st.st_mode) || st.st_uid!=getuid() || st.st_size>limit ||
                !src.open(fd,QIODevice::ReadOnly,QFileDevice::AutoCloseHandle)) {
            ::close(fd);
            return false;
        }
        bytes=src.read(limit+1);
        return src.error()==QFileDevice::NoError && bytes.size()==st.st_size && !bytes.isEmpty();
    }
    static QByteArray digest(const QByteArray &bytes) {
        return bytes.isEmpty() ? QByteArray{} : QCryptographicHash::hash(bytes,QCryptographicHash::Sha256);
    }
    static bool deviceKey(const QString &id) {
        static const QRegularExpression syntax(R"(\A[0-9a-f]{32}(?:-(?:[1-9]|1[0-6]))?\z)");
        return syntax.match(id).hasMatch();
    }
    static bool validRule(const QString &key) {
        if(key=="global" || key=="desktop" || key=="gaming") return true;
        if(key.startsWith("device/")) {
            auto parts=key.split('/');
            return (parts.size()==2 || (parts.size()==3 && (parts.last()=="desktop" || parts.last()=="gaming"))) &&
                deviceKey(parts[1]);
        }
        const auto name=key.section('/',1);
        return (key.startsWith("app/") || key.startsWith("game/")) && !name.isEmpty() && shortName(name,400);
    }
    static bool validDevice(const Object &o) {
        if(!only(o,{"mapping","family","layout","alias","values","player","rawCalibration","travel"})) return false;
        if(o.contains("alias") && !shortName(o["alias"])) return false;
        if(o.contains("player") && (o["player"].toInt()<1 || o["player"].toInt()>16)) return false;
        if(o.contains("family") && (o.contains("layout") || !o["family"].isString() ||
                (!o["family"].toString().isEmpty() && !layoutFamilies().values().contains(o["family"].toString())))) return false;
        if(o.contains("layout") && (!o["layout"].isString() ||
                (!o["layout"].toString().isEmpty() && !layoutFamilies().contains(o["layout"].toString())))) return false;
        if(o.contains("values") && !Preferences{}.parse(o["values"].toObject())) return false;
        if(o.contains("mapping") && (!o["mapping"].isObject() || !ManualMapping{}.compile(o["mapping"].toObject()))) return false;
        if(o.contains("rawCalibration")) {
            const auto axes=o["rawCalibration"].toObject();
            if(!o["rawCalibration"].isObject() || axes.size()>32) return false;
            for(auto it=axes.begin();it!=axes.end();++it) {
                int i=it.key().toInt();
                if(i<0 || i>=32 || QString::number(i)!=it.key() || !RawAxis{}.parse(it.value().toObject())) return false;
            }
        }
        if(o.contains("travel")) {
            const auto travel=o["travel"].toObject();
            auto cal=Calibration{}.json();
            for(auto field:{"center","reach"}) cal[field]=travel[field];
            if(travel.size()!=2 || !Calibration{}.parse(cal)) return false;
        }
        return true;
    }
    bool valid(const Object &parsed) const {
        if(!isJoyConMode(parsed["joycons"].toString()) || parsed.keys()!=data.keys() || parsed["version"]!=3 || !parsed["muted"].isBool() ||
           parsed["masterVibration"].toInt(-1)<0 || parsed["masterVibration"].toInt(101)>100) return false;
        for(auto key:{"profiles","rules","devices"}) if(!parsed[key].isObject()) return false;
        const auto names=parsed["profiles"].toObject(), rules=parsed["rules"].toObject(), devices=parsed["devices"].toObject();
        if(names.size()>256 || devices.size()>256 || rules.size()>1024) return false;
        static const QRegularExpression profileId(R"(\A[0-9a-f]{32}\z)");
        for(auto it=names.begin();it!=names.end();++it) {
            const auto o=it.value().toObject();
            if(!profileId.match(it.key()).hasMatch() || o.size()!=2 || !shortName(o["name"]) ||
               o["name"].toString().trimmed().isEmpty() || !Preferences{}.parse(o["values"].toObject())) return false;
        }
        for(auto it=rules.begin();it!=rules.end();++it)
            if(!validRule(it.key()) || !names.contains(it.value().toString())) return false;
        for(auto it=devices.begin();it!=devices.end();++it)
            if(!deviceKey(it.key()) || !it.value().isObject() || !validDevice(it.value().toObject())) return false;
        return true;
    }
public:
    Profiles() {
        QByteArray bytes;
        writable=readFile(path,bytes);
        if(!writable || bytes.isEmpty()) return;
        auto parsed=QJsonDocument::fromJson(bytes).object();
        if(!parsed.contains("joycons")) parsed["joycons"]="separate";
        if(!parsed.contains("masterVibration")) parsed["masterVibration"]=100;
        writable=valid(parsed);
        if(writable) {
            data=parsed;
            revision=digest(bytes);
        }
    }
    bool commit(const Object &next) {
        if(!writable || !QDir().mkpath(folder)) return false;
        if(next["devices"].toObject().size()>256 || next["profiles"].toObject().size()>256 ||
                next["rules"].toObject().size()>1024) return false;
        // Managers on different Wayland displays share one user file.
        // Never overwrite a newer revision from another session.
        QLockFile lock(path+".lock");
        if(!lock.tryLock()) return false;
        QByteArray prior;
        if(!readFile(path,prior) || digest(prior)!=revision) { writable=false;return false; }
        QSaveFile file(path);
        QByteArray bytes=QJsonDocument(next).toJson(QJsonDocument::Compact);
        if(bytes.size()>limit || !file.open(QFile::WriteOnly) ||
           !file.setPermissions(QFile::ReadOwner|QFile::WriteOwner) || file.write(bytes)!=bytes.size() || !file.commit()) return false;
        data=next;
        revision=digest(bytes);
        return true;
    }
    bool ok() const {return writable;}
    static bool isJoyConMode(const QString &mode) {
        return mode=="separate" || mode=="together" || mode=="external";
    }
    QString joyConMode() const {return data["joycons"].toString();}
    bool setJoyConMode(const QString &mode) {
        if(!isJoyConMode(mode)) return false;
        auto next=data;
        next["joycons"]=mode;
        return commit(next);
    }
    bool muted() const {return data["muted"].toBool();}
    int masterVibration() const {return data["masterVibration"].toInt(100);}
    bool setMaster(int value) {
        if(value<0 || value>100) return false;
        auto next=data;
        next["masterVibration"]=value;
        return commit(next);
    }
    bool mute(bool value) {
        auto next=data;
        next["muted"]=value;
        return commit(next);
    }
    Object device(const QString &key) const {return data["devices"].toObject()[key].toObject();}
    Object entries() const {return data["profiles"].toObject();}
    Object rules() const {return data["rules"].toObject();}
    bool persist(QString section,QString key,Object record) {
        auto next=data;
        auto group=data[section].toObject();
        if(record.isEmpty()) group.remove(key);
        else group[key]=record;
        if(group.size()>256) return false;
        next[section]=group;
        return commit(next);
    }
    bool save(QString key,Object record) {return persist("devices",key,record);}
    bool configureDevice(const QString &key,const Object &record,const QString &profile) {
        if(!profile.isEmpty() && !entries().contains(profile)) return false;
        auto next=data, all=data["devices"].toObject(), assigned=rules();
        all[key]=record;
        const QString target="device/"+key;
        if(profile.isEmpty()) assigned.remove(target);
        else assigned[target]=profile;
        if(all.size()>256 || assigned.size()>1024) return false;
        next["devices"]=all;
        next["rules"]=assigned;
        return commit(next);
    }
    bool saveDevices(const Object &changes) {
        Object next=data, all=data["devices"].toObject();
        for(auto it=changes.begin();it!=changes.end();++it) all[it.key()]=it.value();
        if(all.size()>256) return false;
        next["devices"]=all;
        return commit(next);
    }
    bool named(QString &id,QString name,const Preferences &p) {
        if(!shortName(name) || name.trimmed().isEmpty()) return false;
        if(id.isEmpty()) id=QUuid::createUuid().toString(QUuid::Id128);
        else if(!entries().contains(id)) return false;
        return persist("profiles",id,{{"name",name.trimmed()},{"values",p.json()}});
    }
    bool updateNamed(const QString &key,const Object &record,const QString &id,const Object &values) {
        if(!entries().contains(id) || !Preferences{}.parse(values)) return false;
        auto next=data, names=entries(), devices=data["devices"].toObject();
        auto profile=names[id].toObject();
        profile["values"]=values;
        names[id]=profile;
        if(!record.isEmpty()) devices[key]=record;
        next["profiles"]=names;
        next["devices"]=devices;
        return commit(next);
    }
    bool erase(const QString &id) {
        if(!entries().contains(id)) return false;
        Object next=data, names=entries(), assigned=rules();
        names.remove(id);
        for(const auto &key:assigned.keys()) if(assigned[key]==id) assigned.remove(key);
        next["rules"]=assigned;
        next["profiles"]=names;
        return commit(next);
    }
    bool associate(QString key,QString id) {
        if(key.size()>512 || (!id.isEmpty() && !entries().contains(id))) return false;
        Object next=data, assigned=rules();
        if(id.isEmpty()) assigned.remove(key);
        else assigned[key]=id;
        if(assigned.size()>1024) return false;
        next["rules"]=assigned;
        return commit(next);
    }
    QString resolve(const QString &manual,const QString &game,const QString &app,
                    const QString &device,const QString &context) const {
        auto assigned=rules(), names=entries();
        if(names.contains(manual)) return manual;
        QStringList order;
        if(!game.isEmpty()) order<<"game/"+game;
        if(!app.isEmpty()) order<<"app/"+app;
        order<<"device/"+device+"/"+context<<"device/"+device<<context<<"global";
        for(auto key:order) {
            auto id=assigned[key].toString();
            if(names.contains(id)) return id;
        }
        return {};
    }
    Preferences load(QString key,QString guid,QString profile) const {
        Preferences result;
        if(!profile.isEmpty() && result.parse(entries()[profile].toObject()["values"].toObject())) return result;
        if(result.parse(device(key)["values"].toObject())) return result;
        const QString legacy=folder+"/controller-navigation-v1.ini";
        QFileInfo legacyFile(legacy);
        if(!legacyFile.isFile() || legacyFile.isSymLink() || legacyFile.ownerId()!=getuid() ||
                legacyFile.size()>limit) return result;
        QSettings old(legacy,QSettings::IniFormat);
        if(!old.childGroups().contains(guid)) return result;
        old.beginGroup(guid);
        Object partial;
        for(auto field:{"west","north","threshold"})
            if(old.contains(field)) partial[field]=old.value(field).toInt();
        for(auto field:{"swap","invert"})
            if(old.contains(field)) partial[field]=old.value(field).toBool();
        auto cal=QJsonDocument::fromJson(old.value("calibration").toByteArray()).object();
        if(!cal.isEmpty()) partial["calibration"]=cal;
        result.update(partial);
        return result;
    }
};
