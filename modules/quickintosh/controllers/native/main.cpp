#include <QtCore>
#include <QtNetwork>
#include <SDL3/SDL.h>
#include <systemd/sd-login.h>
#include <sys/socket.h>
#include <sys/prctl.h>
#include <csignal>
#include "device.h"
#include "manual.h"
#include "actions.h"
#include "motion.h"

static QString sessionOf(pid_t pid) {
    char *session=nullptr;
    if(sd_pid_get_session(pid,&session)<0) return {};
    const auto result=QString::fromUtf8(session);
    free(session);
    return result;
}

struct Pad {
    SDL_Joystick *stick=nullptr;
    SDL_Gamepad *handle=nullptr;
    int player=0;
    QString key, alias, named, temporary, assigned, layout, source="SDL";
    Physical info;
    Preferences prefs;
    QMap<int,RawAxis> rawCalibration;
    Object axisSettings;
    ManualMapping manual;
    bool mapped() const {return handle || manual.active();}
    bool down(int key) const {
        return manual.active()?manual.down(key):handle && SDL_GetGamepadButton(handle,SDL_GamepadButton(key));
    }
    // Observe only a continuous Guide hold. A held button at a route change
    // or on reconnect must first be released.
    qint64 guideSince=-2;
    bool guideDown() const {
        if(!manual.active()) return down(SDL_GAMEPAD_BUTTON_GUIDE);
        for(const auto &binding:manual.entries)
            if(binding.output==SDL_GAMEPAD_BUTTON_GUIDE)
                return binding.convert(binding.sample(stick),rawCalibration)!=0;
        return false;
    }
    bool scrollBlocked=false;
    Actions actions;
    Motion movement;
    std::array<quint8,32> sources{};
    double scrollX=0, scrollY=0;
    qint64 lastScroll=0, retryMotion=0;
    int gyroDirection[2]={};
    bool gyroRequested() const {
        auto motion=prefs.motionSettings;
        if(!handle || !navigation() || motion["mode"]=="off") return false;
        int key=motion["hold"].toInt(-1);
        return key<0 || (key<SDL_GAMEPAD_BUTTON_COUNT && !actions.blocked.contains(key) && down(key));
    }
    std::array<double,6> raw{}, filtered{};
    bool motion=false, accel=false, vibrating=false, triggers=false;
    quint32 gyroFrame=0,accelFrame=0;
    bool testedRumble=false, testedTriggers=false, testedLed=false;
    QPointer<QProcess> light;
    QString lightColor;
    qint64 feedbackUntil=0, nextFeedback=0;
    void restoreLight() {
        testedLed=false;
        lightColor.clear();
        if(light) {
            light->closeWriteChannel();
            light.clear();
        }
    }
    Array lastTelemetry;
    bool navigation() const {
        return mapped() && !info.steam && !info.shared;
    }
    void stopFeedback() {
        if(vibrating) SDL_RumbleJoystick(stick,0,0,0);
        if(triggers) SDL_RumbleJoystickTriggers(stick,0,0,0);
        vibrating=false;
        triggers=false;
        feedbackUntil=0;
    }
    void stop() {
        stopFeedback();
        restoreLight();
        if(motion) SDL_SetGamepadSensorEnabled(handle,SDL_SENSOR_GYRO,false);
        if(accel) SDL_SetGamepadSensorEnabled(handle,SDL_SENSOR_ACCEL,false);
        motion=accel=false;
        gyroFrame=accelFrame=0;
        lastTelemetry={};
        resetNavigation();
    }
    void resetNavigation() {
        guideSince=mapped() && guideDown() ? -2 : -1;
        actions=Actions{};
        sources={};
        movement={};
        scrollX=scrollY=lastScroll=retryMotion=0;
        gyroDirection[0]=gyroDirection[1]=0;
        filtered={};
        raw={};
        scrollBlocked=false;
        if(!mapped()) return;
        if(manual.active()) {
            manual.reset(stick,rawCalibration);
            for(const auto &entry:std::as_const(manual.entries))
                if(entry.output>=ManualMapping::axesBegin) raw[entry.output-ManualMapping::axesBegin]=entry.value;
        } else {
            for(int i=0;i<6;i++) raw[i]=SDL_GetGamepadAxis(handle,SDL_GamepadAxis(i))/32768.;
        }
        for(int i=0;i<SDL_GAMEPAD_BUTTON_COUNT;++i) if(down(i)) actions.blocked.insert(i);
        resetAxes();
    }
    void resetAxes() {
        scrollX=scrollY=lastScroll=0;
        scrollBlocked=false;
        auto values=prefs.calibration.process(raw,prefs.invert);
        const int other=prefs.calibration.right?0:2;
        scrollBlocked=std::max(std::abs(values[other]),std::abs(values[other+1]))>.18;
        for(int i=0;i<4;i++) {
            const int axis=i<2 ? i+(prefs.calibration.right?2:0) : i+2;
            actions.direction[i]=std::abs(values[axis])>prefs.threshold/200. ? 2:0;
        }
    }
    void close() {
        stop();
        if(handle) SDL_CloseGamepad(handle);
        if(stick) SDL_CloseJoystick(stick);
    }
    Object describe(Id id) const {
        auto props=SDL_GetJoystickProperties(stick);
        int percent=-1;
        auto power=SDL_GetJoystickPowerInfo(stick,&percent);
        if(power==SDL_POWERSTATE_UNKNOWN || power==SDL_POWERSTATE_ERROR || power==SDL_POWERSTATE_NO_BATTERY ||
            percent<0 || percent>100) percent=-1;
        Array buttons,axes;
        if(manual.active()) {
            for(int i=0;i<32;i++) for(const auto &entry:manual.entries) if(i==entry.output) {
                if(i<ManualMapping::axesBegin) buttons.append(i);
                else axes.append(i-ManualMapping::axesBegin);
            }
        } else if(handle) {
            for(int i=0;i<SDL_GAMEPAD_BUTTON_COUNT;i++)
                if(SDL_GamepadHasButton(handle,SDL_GamepadButton(i))) buttons.append(i);
            for(int i=0;i<SDL_GAMEPAD_AXIS_COUNT;i++)
                if(SDL_GamepadHasAxis(handle,SDL_GamepadAxis(i))) axes.append(i);
        } else {
            for(int i=0;i<std::min(128,SDL_GetNumJoystickButtons(stick));i++) buttons.append(i);
            for(int i=0;i<std::min(32,SDL_GetNumJoystickAxes(stick));i++) axes.append(i);
        }
        QString original=QString::fromUtf8(SDL_GetJoystickName(stick)).left(160);
        Object data{{"id",int(id)},{"name",alias.isEmpty()?original:alias},{"original",original},
            {"layout",layout},{"detectedLayout",info.detectedLayout},{"hardware",info.hardware},
            {"family",info.kind},{"player",player},{"model",info.guid},{"driver",info.driver},
            {"manufacturer",info.manufacturer},{"protocol",info.protocol},
            {"vendor",SDL_GetJoystickVendor(stick)},{"product",SDL_GetJoystickProduct(stick)},
            {"motion",motion},{"accelerometerActive",accel},{"connection",info.transport},
            {"virtual",info.virtualDevice},{"steam",info.steam},{"composite",info.composite},
            {"origin",info.origin},{"conflict",info.shared},{"persistent",info.persistent},
            {"sessionDevice",info.persistent?localDigest(matchPrefix()+info.serialHash.toLatin1()):QString{}},
            {"link",info.link},{"full",power==SDL_POWERSTATE_CHARGED},
            {"battery",percent},{"charging",power==SDL_POWERSTATE_CHARGING},{"buttons",buttons},
            {"rawCalibration",axisSettings},{"manualMapping",manual.assignments},
            {"rawButtons",std::clamp(SDL_GetNumJoystickButtons(stick),0,128)},
            {"rawAxes",std::clamp(SDL_GetNumJoystickAxes(stick),0,32)},{"standard",bool(handle)},
            {"axes",axes},{"hats",std::clamp(SDL_GetNumJoystickHats(stick),0,8)},{"labels",faceLabels(handle)},
            {"mapped",mapped()},{"assigned",assigned},{"mappingSource",manual.active()?"Custom":mapped()?source:"Raw"},{"profile",named},{"override",temporary},
            {"rumble",SDL_GetBooleanProperty(props,SDL_PROP_JOYSTICK_CAP_RUMBLE_BOOLEAN,false)},
            {"triggerRumble",SDL_GetBooleanProperty(props,SDL_PROP_JOYSTICK_CAP_TRIGGER_RUMBLE_BOOLEAN,false)},
            {"lightOptions",true},{"batteryLight",percent>=0},{"reversibleRGB",info.canColor},{"reversiblePlayer",info.canIndicate(player)},{"appliedColor",lightColor},
            {"led",info.canColor || SDL_GetBooleanProperty(props,SDL_PROP_JOYSTICK_CAP_RGB_LED_BOOLEAN,false)},
            {"playerLed",!info.indicatorNumbers.isEmpty() || SDL_GetBooleanProperty(props,SDL_PROP_JOYSTICK_CAP_PLAYER_LED_BOOLEAN,false)},
            {"rumbleAccepted",testedRumble},{"triggerAccepted",testedTriggers},{"ledAccepted",testedLed},
            {"gyro",handle && SDL_GamepadHasSensor(handle,SDL_SENSOR_GYRO)},
            {"accelerometer",handle && SDL_GamepadHasSensor(handle,SDL_SENSOR_ACCEL)},
            {"touchpads",handle?SDL_GetNumGamepadTouchpads(handle):0}};
        auto settings=prefs.json(true);
        for(auto it=settings.begin();it!=settings.end();++it) data[it.key()]=it.value();
        return data;
    }
};

class Manager {
    QLocalServer server;
    QSet<QLocalSocket*> clients;
    QMap<QLocalSocket*,pid_t> peers;
    QPointer<QLocalSocket> owner;
    // Observation has no input owner. Only the shell that started us can opt
    // in to one semantic hold event, without claiming the Settings client.
    QPointer<QLocalSocket> guideClient;
    bool idleGuide() const {
        if(!guideClient || inactive || shellSuspended) return false;
        // Direct mode never emits navigation or button edges. Only a
        // deliberate hold can signal the parent, without grabbing the pad.
        return (!owner && route=="observe") || (route=="direct" && guideClient==owner);
    }
    void checkGuide(Id id,Pad &pad,qint64 now) {
        if(!pad.navigation() || !permitted(id)) return;
        if(!pad.guideDown()) {pad.guideSince=-1;return;}
        if(pad.guideSince==-1) {pad.guideSince=now;return;}
        if(pad.guideSince<0 || now-pad.guideSince<750) return;
        pad.guideSince=-2;
        if(!Actions::opensLibrary(pad.prefs)) return;
        if(!navigator) navigator=id;
        send(guideClient,{{"type","quickGaming"},{"id",int(id)}});
    }
    QTimer pump, refresh, rollback;
    QElapsedTimer clock;
    Profiles profiles;
    // SDL reads its composition policy at initialization. A preference
    // change may not tear down live controllers in the middle of a game.
    const QString joyConMode=profiles.joyConMode();
    QMap<Id,Pad> pads;
    QString route="observe",context="desktop",game,application,gameProfile,session=sessionOf(0);
    // 'selected' can temporarily point to a device under test. Ownership of
    // desktop navigation survives route changes and separate Settings clients.
    Id selected=0,preview=0,navigator=0;
    bool navigationRoute() const {return route=="navigate" || route=="shortcuts";}
    bool assists(Id id) const {return route=="test" && navigator==id && selected && selected!=id;}
    bool permitted(Id id) const {
        if(navigationRoute() && navigator) return id==navigator;
        return !selected || id==selected || assists(id);
    }
    // Raw telemetry must not move focus while recording a stick or trigger.
    bool panelAxes=false;
    bool axisNavigation(Id id) const {
        return route=="navigate" || (route=="test" && panelAxes && !preview &&
            (navigator ? navigator==id : selected==id));
    }
    bool testingMap=false,originalButtons=false;
    Object proposedSetup;
    ManualMapping recovery;
    QSet<int> recoveryBlocked;
    QSet<QString> supplementalModels;
    qint64 revision=0;
    udev *udevContext=udev_new();
    udev_monitor *monitor=nullptr;
    sd_login_monitor *login=nullptr;
    bool inactive=false;
    bool shellSuspended=false;
    void setInactive(bool value) {
        if(inactive==value) return;
        inactive=value;
        if(inactive) {
            reset();
            route="suspended";
            record("sessionInactive");
        } else {
            route=shellSuspended?"suspended":"observe";
            record("sessionActive");
            refresh.start(250);
        }
        broadcast("routingChanged");
    }
    void monitorSession() {
        if(session.isEmpty() || sd_login_monitor_new("session",&login)<0) return;
        int fd=sd_login_monitor_get_fd(login);
        if(fd<0) return;
        auto notifier=new QSocketNotifier(fd,QSocketNotifier::Read,&server);
        QObject::connect(notifier,&QSocketNotifier::activated,&server,[this]{
            sd_login_monitor_flush(login);
            setInactive(sd_session_is_active(qPrintable(session))<=0);
        });
        setInactive(sd_session_is_active(qPrintable(session))<=0);
    }
    void permissions() {
        if(!udevContext) return;
        auto scan=udev_enumerate_new(udevContext);
        if(!scan) return;
        udev_enumerate_add_match_subsystem(scan,"input");
        udev_enumerate_add_match_property(scan,"ID_INPUT_JOYSTICK","1");
        udev_enumerate_add_match_sysname(scan,"event*");
        int count=0;
        if(udev_enumerate_scan_devices(scan)>=0) {
            udev_list_entry *entry=nullptr;
            udev_list_entry_foreach(entry,udev_enumerate_get_list_entry(scan)) {
                auto dev=udev_device_new_from_syspath(udevContext,udev_list_entry_get_name(entry));
                if(!dev) continue;
                auto path=udev_device_get_devnode(dev);
                if(path && !udev_device_get_property_value(dev,"ID_INPUT_KEYBOARD") &&
                   access(path,R_OK)<0 && errno==EACCES) ++count;
                udev_device_unref(dev);
            }
            if(permissionErrors!=count) {
                permissionErrors=count;
                if(count) record("permissionDenied");
                broadcast("deviceChanged");
            }
        }
        udev_enumerate_unref(scan);
    }
    bool ready=false,logging=false;
    QString accent="#007aff";
    int permissionErrors=0;
    QHash<Id,QPointer<QProcess>> restoring;
    QSet<Id> pendingLights;
    void updateLight(Id id) {
        if(!pads.contains(id)) return;
        auto &p=pads[id];
        p.restoreLight();
        const auto settings=p.prefs.lighting;
        auto mode=settings["mode"].toString();
        if(!owner || (route!="test" && route!="navigate") || (route=="test" && selected && id!=selected) ||
           mode=="system" || p.info.shared || p.info.steam || (!p.info.canColor && !p.info.canIndicate(p.player))) return;
        if(restoring.value(id)) {pendingLights.insert(id);return;}
        QString indicators="keep";
        if(p.info.canIndicate(p.player)) {
            if(mode=="off") indicators="off";
            else if(settings.contains("indicators") && p.info.canColor)
                indicators=settings["indicators"].toBool()?"player":"off";
            else if(mode=="player") indicators="player";
        }
        const bool rgb=p.info.canColor;
        if(!rgb && indicators=="keep") return;
        static const QStringList palette{"#308dff","#ff535f","#31d17d","#ffa52f","#ab6cff","#ff6baa","#18bcc9","#fdd756"};
        QString color=settings["color"].toString();
        int level=settings["brightness"].toInt();
        if(mode=="off") {color="#000000";level=0;}
        if(mode=="player") color=palette[(p.player-1)%palette.size()];
        if(mode=="accent") color=accent;
        if(rgb && mode!="off" && (mode=="battery" || settings["lowBattery"].toBool())) {
            const auto device=p.describe(id);
            const int battery=device["battery"].toInt(-1);
            if(mode=="battery") {
                if(battery<0) return;
                color=battery<=15?"#ff453a":battery<=40?"#ffd60a":"#30d158";
            } else if(battery>=0 && battery<=15 && !device["charging"].toBool()) color="#ff453a";
        }
        if(!level) color="#000000";
        auto helper=new QProcess(&server);
        restoring.insert(id,helper);
        p.light=helper;
        QObject::connect(helper,&QProcess::readyReadStandardOutput,&server,[this,helper,id,color,rgb]{
            if(!pads.contains(id) || pads[id].light!=helper || !helper->canReadLine() || helper->readLine()!="ok\n") return;
            auto &current=pads[id];
            current.testedLed=true;
            if(rgb) current.lightColor=color;
            broadcast("deviceChanged",id);
        });
        auto done=[this,helper,id]{
            if(restoring.value(id)!=helper) return;
            restoring.remove(id);
            if(pads.contains(id) && pads[id].light==helper) {
                pads[id].restoreLight();
                record("lightUnavailable",pads[id].player);
                broadcast("deviceChanged",id);
            }
            helper->deleteLater();
            if(pendingLights.remove(id)) updateLight(id);
        };
        QObject::connect(helper,&QProcess::finished,&server,done);
        QObject::connect(helper,&QProcess::errorOccurred,&server,[done](QProcess::ProcessError error) {
            if(error==QProcess::FailedToStart) done();
        });
        helper->start(QCoreApplication::applicationFilePath(),{"--lights",p.info.node,color,QString::number(level),
                      QString::number(p.player),rgb?"color":"none",indicators});
    }
    Array history;
    QSet<Id> suppressed;
    unsigned ticks=0;
    void record(QString event,int player=0,int button=-1) {
        Object row{{"event",event},{"time",double(QDateTime::currentMSecsSinceEpoch())},{"player",player}};
        if(button>=0 && logging) row["button"]=button;
        history.append(row);
        while(history.size()>64) history.removeFirst();
    }
    void load(Pad &p) {
        auto info=profiles.device(p.key);
        p.axisSettings={};
        p.rawCalibration.clear();
        const auto raw=info["rawCalibration"].toObject();
        for(auto it=raw.begin();it!=raw.end();++it) {
            int axis=it.key().toInt();
            RawAxis value;
            if(QString::number(axis)!=it.key() || axis<0 || axis>=std::min(32,SDL_GetNumJoystickAxes(p.stick)) ||
                !value.parse(it.value().toObject())) continue;
            p.rawCalibration[axis]=value;
            p.axisSettings[it.key()]=it.value();
        }
        p.manual={};
        if(!p.info.shared) p.manual.compile(info["mapping"].toObject(),p.stick);
        p.alias=shortName(info["alias"])?info["alias"].toString():"";
        p.assigned=profiles.rules()["device/"+p.key].toString();
        p.named=profiles.resolve(p.temporary,game,application,p.key,context);
        if(p.temporary.isEmpty() && !game.isEmpty() && profiles.entries().contains(gameProfile)) p.named=gameProfile;
        p.prefs=profiles.load(p.key,p.info.guid,p.named);
        // Centre and travel are properties of the physical controller. A
        // named response curve may be shared by multiple devices.
        if(info.contains("travel")) {
            Object cal=p.prefs.calibration.json(),travel=info["travel"].toObject();
            for(const auto &field:{"center","reach"}) cal[field]=travel[field];
            p.prefs.calibration.parse(cal);
        }
        p.layout=info["layout"].toString();
        if(!layoutFamilies().contains(p.layout)) p.layout.clear();
        QString custom=layoutFamilies().value(p.layout,info["family"].toString());
        if(QStringList{"Generic","Xbox","Nintendo","PlayStation","Steam","Arcade","Wheel","Joystick"}.contains(custom))
            p.info.kind=custom;
        else p.info.kind=p.info.hardware;
    }
    bool save(Pad &p) {
        auto data=profiles.device(p.key);
        if(data.contains("travel")) {
            const Object current=p.prefs.calibration.json();
            data["travel"]=Object{{"center",current["center"]},{"reach",current["reach"]}};
        }
        if(p.named.isEmpty()) {
            data["values"]=p.prefs.json();
            return profiles.save(p.key,data);
        }
        auto values=p.prefs.json();
        const auto old=profiles.entries()[p.named].toObject()["values"].toObject()["calibration"].toObject();
        if(data.contains("travel")) {
            auto cal=values["calibration"].toObject();
            for(const auto &field:{"center","reach"}) cal[field]=old[field];
            values["calibration"]=cal;
        }
        return profiles.updateNamed(p.key,data,p.named,values);
    }
    void send(QLocalSocket *client,Object msg) {
        if(!client || client->state()!=QLocalSocket::ConnectedState) return;
        if(msg.contains("devices")) {
            msg["mine"]=owner==client;
            msg["guide"]=guideClient==client;
        }
        msg["version"]=1;
        msg["revision"]=++revision;
        if(client->bytesToWrite()>262144) {client->abort();return;}
        client->write(QJsonDocument(msg).toJson(QJsonDocument::Compact)+"\n");
    }
    void reject(QLocalSocket *client,QString reason="invalid") {
        send(client,{{"type","diagnostics"},{"ok",false},{"reason",reason}});
    }
    Object snapshot(QString type="snapshot",int changed=0) {
        Array devices,names;
        for(auto [id,p]:pads.asKeyValueRange()) devices.append(p.describe(id));
        auto entries=profiles.entries();
        for(auto it=entries.begin();it!=entries.end();++it)
            names.append(Object{{"id",it.key()},{"name",it.value().toObject()["name"]}});
        return {{"type",type},{"devices",devices},{"changed",changed},{"route",route},{"ready",ready},
                {"lastAction",Preferences::LAST_ACTION},{"motionOptions",true},{"clearHistory",true},{"profiles",names},{"muted",profiles.muted()},{"masterVibration",profiles.masterVibration()},{"profileStorage",profiles.ok()},
                {"navigator",int(navigator)},{"preview",int(preview)},{"previewMs",std::max(0,rollback.remainingTime())},
                {"originalButtons",originalButtons},{"monitor",bool(monitor)},{"prefix",QString::fromLatin1(matchPrefix())},{"permissions",permissionErrors},
                {"joycons",profiles.joyConMode()},{"activeJoycons",joyConMode},
                {"duplicates",suppressed.size()},{"context",context},{"logging",logging},
                {"sessionVerified",!session.isEmpty()},{"sessionActive",!inactive},{"sessionWatcher",bool(login)},{"sdl",SDL_GetVersion()}};
    }
    void broadcast(QString type,int changed=0) {
        auto msg=snapshot(type,changed);
        const auto targets=clients;
        for(auto client:targets) send(client,msg);
    }
    void reload() {
        for(auto [id,p]:pads.asKeyValueRange()) {
            load(p);
            if(navigator==id && !p.navigation()) navigator=0;
            p.stop();
            updateLight(id);
        }
    }
    void cancel() {
        rollback.stop();
        if(preview && pads.contains(preview)) {
            auto &p=pads[preview];
            load(p);
            p.stop();
            updateLight(preview);
        }
        endPreview();
    }
    void endPreview() {
        rollback.stop();
        preview=0;
        testingMap=originalButtons=false;
        proposedSetup={};
        recovery={};
        recoveryBlocked.clear();
    }
    void clearLog() {
        logging=false;
        for(int i=history.size()-1;i>=0;--i)
            if(history.at(i).toObject().contains("button")) history.removeAt(i);
    }
    void reset() {
        owner.clear();
        guideClient.clear();
        cancel();
        for(auto &p:pads) p.stop();
        selected=0;
        panelAxes=false;
        context="desktop";
        game.clear();
        application.clear();
        gameProfile.clear();
        clearLog();
        route=(inactive || shellSuspended)?"suspended":"observe";
    }
    void changeRoute(QLocalSocket *client,const Object &msg) {
        const auto name=msg["route"].toString();
        if(!only(msg,{"type","version","route","context","game","app","id","profile","guide"}) ||
           (msg.contains("guide") && (!msg["guide"].isBool() || (msg["guide"]==true && peers.value(client)!=getppid()))) ||
           !QStringList{"observe","shortcuts","navigate","test","suspended","direct","overlay"}.contains(name)) {
            reject(client);
            return;
        }
        if(name=="overlay") {reject(client,"exclusive-required");return;}
        if(msg.contains("context") && !QStringList{"desktop","gaming"}.contains(msg["context"].toString())) {
            reject(client);
            return;
        }
        for(QString key:{"game","app","profile"}) if(msg.contains(key) && !shortName(msg[key],400)) {reject(client);return;}
        if(msg.contains("id") && name!="suspended" && name!="observe" && (msg["id"].toInt(-1)<0 || (msg["id"].toInt() && !pads.contains(msg["id"].toInt())))) {
            reject(client,"removed");return;
        }
        if(peers.value(client)==getppid()) shellSuspended=name=="suspended";
        if(inactive) {
            if(name!="suspended") reject(client,"inactive");
            return;
        }
        reset();
        if(name!="observe") owner=client;
        route=name;
        pump.setInterval(name=="test" || name=="navigate" ? 8 : name=="shortcuts"?24:100);
        context=msg["context"].toString("desktop");
        if(msg["guide"]==true && ((context=="desktop" && (name=="observe" || navigationRoute())) ||
                                  (context=="gaming" && name=="direct")))
            guideClient=client;
        game=msg["game"].toString();
        application=msg["app"].toString();
        gameProfile=msg["profile"].toString();
        selected=Id(msg["id"].toInt());
        if(navigationRoute() && navigator) selected=navigator;
        reload();
        record("routingChanged");
        broadcast("routingChanged");
    }
    // Only the owner in the settings route can inspect a rule. Avoid
    // distributing application IDs and game IDs in the periodic snapshots.
    QString ruleKey(const Object &msg,const Pad &p) const {
        const QString scope=msg["scope"].toString();
        const QString target=msg["target"].toString();
        if(scope=="device") return "device/"+p.key;
        if(scope=="current") return "device/"+p.key+"/"+context;
        if(scope=="game" || scope=="app") {
            if(!shortName(target,400) || target.trimmed().isEmpty()) return {};
            return scope+"/"+target;
        }
        return scope=="global" || scope=="desktop" || scope=="gaming" ? scope : QString{};
    }
    void profileCommand(QLocalSocket *client,Object msg,Pad &p,Id id,QString type) {
        if(type=="confirm") {
            if(preview!=id || !only(msg,{"type","version","id","save"}) || !msg["save"].isBool()) {reject(client);return;}
            if(msg["save"]==true) {
                if(!proposedSetup.isEmpty()) {
                    auto record=proposedSetup["device"].toObject();
                    auto profile=proposedSetup["profile"].toString();
                    cancel();
                    finishSetup(client,p,id,record,profile);
                    return;
                }
                auto data=profiles.device(p.key);
                if(testingMap) data["mapping"]=p.manual.assignments;
                if(testingMap ? profiles.save(p.key,data) : save(p)) {endPreview();reload();}
                else {cancel();reject(client,"storage");}
            } else cancel();
        } else if(type=="profile") {
            msg.remove("version");msg.remove("id");msg.remove("type");
            if(msg.contains("preview") && !msg["preview"].isBool()) {reject(client);return;}
            bool temporary=msg.take("preview").toBool();
            if(msg.isEmpty() || preview || !p.prefs.update(msg)) {reject(client);return;}
            p.stop();
            if(temporary) {
                updateLight(id);
                preview=id;
                rollback.start(15000);
            } else {
                bool ok=save(p);
                reload();
                if(!ok) {reject(client,"storage");return;}
            }
        } else if(type=="named") {
            if(!only(msg,{"type","version","id","action","name","profile","values","scope","target"})) {reject(client);return;}
            for(auto key:{"action","name","profile","scope","target"})
                if(msg.contains(key) && !shortName(msg[key],qstrcmp(key,"target")==0?400:60)) {reject(client);return;}
            auto op=msg["action"].toString();
            auto key=msg["profile"].toString();
            auto entries=profiles.entries();
            bool ok=false;
            if(preview) {reject(client);return;}
            QString saved;
            if(op=="create" || op=="import") {
                Preferences values=p.prefs;
                if(op=="import" && !values.parse(msg["values"].toObject())) {reject(client);return;}
                ok=profiles.named(saved,msg["name"].toString(),values);
            } else if(op=="select" && (key.isEmpty() || entries.contains(key))) {
                p.temporary=key;
                ok=true;
            } else if(op=="associate") {
                const auto scope=ruleKey(msg,p);
                if(scope.isEmpty()) {reject(client);return;}
                ok=profiles.associate(scope,key);
                if(ok) p.temporary.clear();
            } else if(op=="reset") {
                // A reset affects the active profile, potentially shared by
                // other players. Persist it only after the normal trial.
                if(key!=p.named || (selected && selected!=id)) {reject(client,"inactive");return;}
                p.stop();
                p.prefs=Preferences{};
                updateLight(id);
                preview=id;
                rollback.start(15000);
                broadcast("profileChanged",id);
                return;
            } else if(entries.contains(key)) {
                Preferences values;
                if(!values.parse(entries[key].toObject()["values"].toObject())) {reject(client);return;}
                if(op=="delete") {
                    ok=profiles.erase(key);
                    if(ok) for(auto &other:pads) if(other.temporary==key) other.temporary.clear();
                }
                if(op=="duplicate" || op=="rename") {
                    if(op=="rename") saved=key;
                    ok=profiles.named(saved,msg["name"].toString(),values);
                }
                if(op=="export") {
                    send(client,{{"type","export"},{"name",entries[key].toObject()["name"]},{"values",values.json()}});
                    return;
                }
            }
            reload();
            if(!ok) {reject(client,"storage");return;}
            if(op=="import") send(client,{{"type","imported"},{"id",int(id)}});
            if(!saved.isEmpty()) send(client,{{"type","profileSaved"},{"id",int(id)},{"profile",saved},{"action",op}});
        }
        record("profileChanged",p.player);
        broadcast("profileChanged",id);
    }
    void finishSetup(QLocalSocket *client,Pad &p,Id id,const Object &device,const QString &profile) {
        if(!profiles.configureDevice(p.key,device,profile)) {
            reject(client,"storage");
            broadcast("deviceChanged",id);
            return;
        }
        p.temporary.clear();
        reload();
        record("configured",p.player);
        broadcast("configured",id);
    }
    void setup(QLocalSocket *client,const Object &msg,Pad &p,Id id) {
        const auto layout=msg["layout"].toString(), profile=msg["profile"].toString();
        if(!only(msg,{"type","version","id","layout","profile","travel","mapping"}) ||
           !msg["layout"].isString() || (!layout.isEmpty() && !layoutFamilies().contains(layout)) ||
           !msg["profile"].isString() || (!profile.isEmpty() && !profiles.entries().contains(profile)) ||
           preview || (selected && selected!=id) || p.info.shared) {reject(client);return;}
        auto record=profiles.device(p.key);
        record["layout"]=layout;
        record.remove("family");
        if(msg.contains("travel")) {
            const auto travel=msg["travel"].toObject();
            auto cal=p.prefs.calibration.json();
            for(const auto &field:{"center","reach"}) cal[field]=travel[field];
            if(!p.mapped() || travel.size()!=2 || !Calibration{}.parse(cal)) {reject(client);return;}
            record["travel"]=travel;
        }
        if(msg.contains("mapping")) {
            ManualMapping map;
            if(p.mapped() || !map.compile(msg["mapping"].toObject(),p.stick) || !map.active()) {
                reject(client);return;
            }
            record["mapping"]=msg["mapping"];
            proposedSetup=Object{{"device",record},{"profile",profile}};
            p.manual=std::move(map);
            p.layout=layout;
            if(!layout.isEmpty()) p.info.kind=layoutFamilies().value(layout);
            p.stop();
            preview=id;
            rollback.start(15000);
            broadcast("deviceChanged",id);
            return;
        }
        finishSetup(client,p,id,record,profile);
    }
    void information(QLocalSocket *client,const Object &msg,Pad &p,Id id) {
        if(!only(msg,{"type","id","version","alias","family","layout","player","mapping","rawCalibration","travel","expectedPlayer","expectedOccupant"}) || preview) {reject(client);return;}
        // A player can disconnect or change seats while a confirmation is
        // on screen. Commit only the exact two assignments the user saw.
        if(msg.contains("expectedPlayer") || msg.contains("expectedOccupant")) {
            if(!only(msg,{"type","id","version","player","expectedPlayer","expectedOccupant"}) ||
               !msg.contains("player") || msg["expectedPlayer"].toInt(-1)!=p.player) {
                reject(client,"assignment");return;
            }
            int occupant=0;
            for(auto it=pads.cbegin();it!=pads.cend();++it)
                if(it->player==msg["player"].toInt()) {occupant=int(it.key());break;}
            if(msg["expectedOccupant"].toInt(-1)!=occupant) {reject(client,"assignment");return;}
        }
        auto info=profiles.device(p.key);
        if(msg.contains("mapping")) {
            ManualMapping candidate;
            if(!only(msg,{"type","version","id","mapping"}) || (selected && selected!=id) || p.info.shared ||
                !msg["mapping"].isObject() || !candidate.compile(msg["mapping"].toObject(),p.stick) ||
                (!candidate.active() && !p.manual.active())) {reject(client);return;}
            // Continue using the old physical confirm/back pair until the user
            // accepts the new layout. A first map uses its own pair.
            testingMap=true;
            originalButtons=p.mapped();
            recovery=p.manual;
            recovery.reset(p.stick,p.rawCalibration);
            for(int key:{0,1}) if(recovery.active()?recovery.down(key):p.down(key)) recoveryBlocked.insert(key);
            p.manual=std::move(candidate);
            p.stop();
            preview=id;
            rollback.start(15000);
            broadcast("deviceChanged",id);
            return;
        }
        if(msg.contains("alias")) {
            if(!shortName(msg["alias"])) {reject(client);return;}
            info["alias"]=msg["alias"].toString().trimmed();
        }
        if(msg.contains("family")) {
            if(!msg["family"].isString() || !QStringList{"","Generic","Xbox","Nintendo","PlayStation","Steam","Arcade","Wheel","Joystick"}.contains(msg["family"].toString())) {
                reject(client);return;
            }
            info["family"]=msg["family"];
            info.remove("layout");
        }
        if(msg.contains("layout")) {
            const auto layout=msg["layout"].toString();
            if(msg.contains("family") || !msg["layout"].isString() ||
                    (!layout.isEmpty() && !layoutFamilies().contains(layout))) {reject(client);return;}
            info.remove("family");
            info["layout"]=layout;
        }
        if(msg.contains("travel")) {
            const auto travel=msg["travel"].toObject();
            auto cal=p.prefs.calibration.json();
            for(const auto &field:{"center","reach"}) cal[field]=travel[field];
            if(!p.mapped() || p.info.shared || travel.size()!=2 || !Calibration{}.parse(cal)) {reject(client);return;}
            info["travel"]=travel;
        }
        if(msg.contains("rawCalibration")) {
            const auto raw=msg["rawCalibration"].toObject();
            if(!msg["rawCalibration"].isObject() || p.handle || p.info.shared || raw.size()>32) {reject(client);return;}
            for(auto it=raw.begin();it!=raw.end();++it) {
                const int axis=it.key().toInt();
                if(QString::number(axis)!=it.key() || axis<0 || axis>=std::min(32,SDL_GetNumJoystickAxes(p.stick)) ||
                   !RawAxis{}.parse(it.value().toObject())) {reject(client);return;}
            }
            info["rawCalibration"]=raw;
        }
        Object changes;
        const int number=msg["player"].toInt(msg.contains("player")?0:p.player);
        if(number<1 || number>16) {reject(client);return;}
        Pad *partner=nullptr;
        if(msg.contains("player")) {
            for(auto &other:pads) if(other.player==number && &other!=&p) {
                partner=&other;
                auto record=profiles.device(other.key);
                record["player"]=p.player;
                changes[other.key]=record;
                break;
            }
            info["player"]=number;
        }
        // Both player assignments are part of the same atomic replacement.
        changes[p.key]=info;
        if(!profiles.saveDevices(changes)) {
            reject(client,"storage");
            return;
        }
        if(partner) partner->player=p.player;
        p.player=number;
        reload();
        broadcast("deviceChanged",id);
    }
    void feedback(QLocalSocket *client,const Object &msg,Pad &p) {
        auto mode=msg["motor"].toString("both");
        int level=msg["strength"].toInt(-1);
        if(p.info.shared || p.info.hardware=="Wheel" || p.info.kind=="Wheel" || level<0 || level>100 ||
           !QStringList{"both","low","high","leftTrigger","rightTrigger","triggers"}.contains(mode)) {
            reject(client,"unsupported");return;
        }
        const bool trigger=mode.endsWith("Trigger") || mode=="triggers";
        auto cap=trigger ? SDL_PROP_JOYSTICK_CAP_TRIGGER_RUMBLE_BOOLEAN : SDL_PROP_JOYSTICK_CAP_RUMBLE_BOOLEAN;
        if(level>0 && !SDL_GetBooleanProperty(SDL_GetJoystickProperties(p.stick),cap,false)) {
            reject(client,"unsupported");return;
        }
        if(level>0 && (clock.elapsed()<p.nextFeedback || profiles.muted() || !profiles.masterVibration() || !p.prefs.vibration)) {
            reject(client,"limited");return;
        }
        p.stopFeedback();
        level=level*65535/100*p.prefs.vibration/100*profiles.masterVibration()/100;
        bool ok=true;
        if(level>0) {
            if(trigger) {
                ok=SDL_RumbleJoystickTriggers(p.stick,mode=="rightTrigger"?0:level,mode=="leftTrigger"?0:level,350);
                p.testedTriggers=p.triggers=ok;
            } else {
                ok=SDL_RumbleJoystick(p.stick,mode=="high"?0:level,mode=="low"?0:level,350);
                p.testedRumble=p.vibrating=ok;
            }
            p.feedbackUntil=clock.elapsed()+350;
            p.nextFeedback=clock.elapsed()+550;
        }
        send(client,{{"type","feedback"},{"id",int(SDL_GetJoystickID(p.stick))},{"ok",ok},{"active",ok && level>0}});
    }
    void motion(QLocalSocket *client,Pad &p,bool enable) {
        if(p.info.shared || !p.handle) {reject(client,"unsupported");return;}
        bool ok=false;
        if(SDL_GamepadHasSensor(p.handle,SDL_SENSOR_GYRO) && SDL_SetGamepadSensorEnabled(p.handle,SDL_SENSOR_GYRO,enable)) {
            p.motion=enable;
            ok=true;
        }
        if(SDL_GamepadHasSensor(p.handle,SDL_SENSOR_ACCEL) && SDL_SetGamepadSensorEnabled(p.handle,SDL_SENSOR_ACCEL,enable)) {
            p.accel=enable;
            ok=true;
        }
        if(!ok) reject(client,"sensor");
        else {
            p.gyroFrame=p.accelFrame=0;
            p.lastTelemetry={};
            broadcast("deviceChanged",SDL_GetJoystickID(p.stick));
        }
    }
    void request(QLocalSocket *client,Object msg) {
        if(msg["version"]!=1 || !msg["type"].isString() || msg.size()>24) {client->abort();return;}
        auto type=msg["type"].toString();
        if(type=="snapshot" && only(msg,{"type","version"})) {send(client,snapshot());return;}
        const bool parent=peers.value(client)==getppid();
        if((shellSuspended || inactive) && !(parent && type=="route")) {reject(client,"inactive");return;}
        if(type=="accent" && parent && only(msg,{"type","version","color"}) &&
           QRegularExpression("^#[a-fA-F0-9]{6}$").match(msg["color"].toString()).hasMatch()) {
            accent=msg["color"].toString();
            for(auto [id,p]:pads.asKeyValueRange()) if(p.prefs.lighting["mode"]=="accent") updateLight(id);
            return;
        }
        if(owner && owner!=client) {
            if(!(parent && type=="route" && (msg["route"]=="suspended" || msg["route"]=="test" || msg["route"]=="direct" || (msg["route"]=="navigate" && msg["context"]=="gaming")))) {
                send(client,{{"type","busy"}});return;
            }
            // Validate the requested transition before releasing the current client's route.
        }
        if(type=="route") {changeRoute(client,msg);return;}
        if(type=="take") {
            const Id id=Id(msg["id"].toInt());
            if(msg.contains("previous") && msg["previous"].toInt(-1)!=int(navigator)) {
                reject(client,"assignment");return;
            }
            if(!only(msg,{"type","version","id","previous"}) || owner!=client || preview ||
               (route!="test" && !navigationRoute()) || !pads.contains(id) || !pads[id].navigation()) {
                reject(client,"inactive");return;
            }
            navigator=id;
            if(navigationRoute()) selected=navigator;
            for(auto [key,device]:pads.asKeyValueRange()) {
                device.stop();
                updateLight(key);
            }
            record("navigationChanged",pads[id].player);
            broadcast("navigationChanged",id);
            return;
        }
        const bool quickAccess=parent && !preview &&
            ((!owner && route=="observe") || (owner==client && (route=="navigate" || route=="shortcuts")));
        if(type=="quick" && quickAccess && pads.contains(Id(msg["id"].toInt()))) {
            const Id id=Id(msg["id"].toInt());
            auto &p=pads[id];
            if(p.info.shared) {reject(client,"unsupported");return;}
            if(only(msg,{"type","version","id","identify"}) && msg["identify"]==true)
                feedback(client,{{"strength",40}},p);
            else if(only(msg,{"type","version","id","haptic"}) && msg["haptic"].isBool())
                profileCommand(client,{{"haptic",msg["haptic"]}},p,id,"profile");
            else reject(client);
            return;
        }
        if((quickAccess || (owner==client && (route=="navigate" || route=="shortcuts" || route=="direct"))) &&
           type=="named" && msg["action"]=="select" && only(msg,{"type","version","id","action","profile"}) &&
           msg["profile"].isString() && pads.contains(Id(msg["id"].toInt()))) {
            const Id id=Id(msg["id"].toInt());
            if(!quickAccess && route!="direct" && selected && id!=selected) {reject(client,"inactive");return;}
            profileCommand(client,msg,pads[id],id,type);
            return;
        }
        if(owner!=client || route!="test") {reject(client,"inactive");return;}
        if(type=="panelAxes") {
            if(!only(msg,{"version","type","enabled"}) || !msg["enabled"].isBool()) {reject(client);return;}
            panelAxes=msg["enabled"].toBool();
            for(auto [id,p]:pads.asKeyValueRange()) if(permitted(id)) {
                // A held stick must return to centre before acquiring focus.
                p.resetAxes();
            }
            return;
        }
        if(type=="diagnostics") {
            if(!only(msg,{"version","type","logging","clear"}) ||
               (msg.contains("logging") && !msg["logging"].isBool()) ||
               (msg.contains("clear") && (msg["clear"]!=true || msg.contains("logging")))) {reject(client);return;}
            if(msg["clear"]==true) history=Array{};
            if(msg["logging"]==true) {
                if(!selected || !pads.contains(selected) || preview) {reject(client,"inactive");return;}
                logging=true;
            } else if(msg["logging"]==false) clearLog();
            send(client,{{"type","diagnostics"},{"ok",true},{"history",history},{"logging",logging}});
            return;
        }
        if(type=="joycons") {
            const auto mode=msg["mode"].toString();
            if(!only(msg,{"version","type","mode"}) || !Profiles::isJoyConMode(mode) || preview) {
                reject(client);return;
            }
            if(!profiles.setJoyConMode(mode)) {reject(client,"storage");return;}
            broadcast("profileChanged");
            return;
        }
        if(type=="masterVibration") {
            const int value=msg["value"].toInt(-1);
            if(!only(msg,{"version","type","value"}) || value<0 || value>100) {reject(client);return;}
            if(!profiles.setMaster(value)) {reject(client,"storage");return;}
            for(auto &p:pads) p.stopFeedback();
            broadcast("profileChanged");
            return;
        }
        if(type=="mute") {
            if(!only(msg,{"version","type","enabled"})) {reject(client);return;}
            if(!msg["enabled"].isBool()) {reject(client);return;}
            if(!profiles.mute(msg["enabled"].toBool())) {reject(client,"storage");return;}
            if(profiles.muted()) for(auto &p:pads) p.stopFeedback();
            broadcast("profileChanged");
            return;
        }
        Id id=Id(msg["id"].toInt());
        auto it=pads.find(id);
        if(it==pads.end()) {reject(client,"removed");return;}
        auto &p=it.value();
        if(type=="profileRule") {
            const auto key=ruleKey(msg,p);
            if(key.isEmpty() || !only(msg,{"version","type","id","scope","target"}) ||
               (msg.contains("target") && !shortName(msg["target"],400)) || (selected && id!=selected)) {
                reject(client);return;
            }
            send(client,{{"type","profileRule"},{"id",int(id)},{"scope",msg["scope"]},
                         {"target",msg["target"].toString()},{"profile",profiles.rules()[key].toString()}});
        } else if(type=="select" && only(msg,{"version","type","id"})) {
            cancel();
            for(auto &current:pads) current.stop();
            if(id!=selected) clearLog();
            selected=id;
            updateLight(id);
            broadcast("deviceChanged",id);
        } else if(type=="profile" || type=="named" || type=="confirm") {
            // A queued edit for the previous selection must never start a
            // trial on a different device. CLI sessions can omit selection.
            if(selected && selected!=id) {reject(client,"inactive");return;}
            profileCommand(client,msg,p,id,type);
        }
        else if(type=="setup") setup(client,msg,p,id);
        else if(type=="device") information(client,msg,p,id);
        else if(type=="motion" && only(msg,{"type","version","id","enabled"}) && msg["enabled"].isBool() && (!selected || selected==id)) motion(client,p,msg["enabled"].toBool());
        else if(type=="feedback" && only(msg,{"type","version","id","motor","strength"}) && (!selected || selected==id)) feedback(client,msg,p);
        else reject(client);
    }
    void accept() {
        while(auto client=server.nextPendingConnection()) {
            ucred cred{};
            socklen_t len=sizeof cred;
            if(getsockopt(client->socketDescriptor(),SOL_SOCKET,SO_PEERCRED,&cred,&len) ||
               cred.uid!=getuid() || clients.size()>=8 ||
               (!session.isEmpty() && sessionOf(cred.pid)!=session && cred.pid!=getppid())) {
                client->abort();client->deleteLater();continue;
            }
            peers[client]=cred.pid;
            clients.insert(client);
            client->setReadBufferSize(8192);
            QObject::connect(client,&QLocalSocket::disconnected,&server,[this,client] {
                clients.remove(client);
                peers.remove(client);
                if(owner==client || guideClient==client) {reset();reload();broadcast("routingChanged");}
                client->deleteLater();
            });
            QObject::connect(client,&QLocalSocket::readyRead,&server,[this,client] {
                while(clients.contains(client) && client->canReadLine())
                    request(client,QJsonDocument::fromJson(client->readLine()).object());
                if(client->bytesAvailable()>=8192) client->abort();
            });
            send(client,snapshot());
        }
    }
    void reconcileJoyCons() {
        // A virtual pair doesn't include reliable IDs for both source pads.
        // Keep the sources visible for diagnostics, with all actions stopped.
        const bool managed=joyConMode=="external" ||
            std::any_of(pads.cbegin(),pads.cend(),[](const Pad &p) {
                return p.info.external && (p.info.joyCon() || p.info.origin=="InputPlumber");
            });
        for(auto [id,p]:pads.asKeyValueRange()) {
            if(!p.info.joyCon() || p.info.external || p.info.shared==managed) continue;
            p.info.shared=managed;
            if(preview==id) cancel();
            if(navigator==id) navigator=0;
            if(selected==id && navigationRoute()) selected=0;
            p.stop();
            load(p);
            p.resetNavigation();
            if(!managed) updateLight(id);
        }
    }
    void add(Id id) {
        if(pads.contains(id) || suppressed.contains(id) || pads.size()>=16 || !id) return;
        Pad p;
        p.stick=SDL_OpenJoystick(id);
        if(!p.stick) {record("openFailed");return;}
        const auto line=extraMapping(id);
        // Only the exact, pinned database row is model-wide. Never mutate the
        // SDL database when editing an individual controller.
        if(!line.isEmpty()) {
            const QString guid=line.left(32);
            if(supplementalModels.contains(guid) || SDL_SetGamepadMapping(id,line.toUtf8().constData())) {
                supplementalModels.insert(guid);
                p.source="SDL_GameControllerDB";
            }
        }
        if(SDL_IsGamepad(id)) p.handle=SDL_OpenGamepad(id);
        p.info.inspect(udevContext,p.stick,p.handle);
        QSet<int> used;
        QSet<QString> keys;
        for(auto &other:pads) {
            if(!p.info.node.isEmpty() && p.info.node==other.info.node) {
                suppressed.insert(id);p.close();record("duplicate");return;
            }
            used.insert(other.player);
            keys.insert(other.key);
        }
        p.key=p.info.serialHash;
        if(p.key.isEmpty() || keys.contains(p.key)) {
            p.info.persistent=false;
            int slot=0;
            do {p.key=p.info.guid+"-"+QString::number(++slot);} while(keys.contains(p.key));
        }
        auto info=profiles.device(p.key);
        p.player=info["player"].toInt(1);
        if(p.player<1 || p.player>16 || used.contains(p.player)) {
            p.player=1;
            while(used.contains(p.player)) ++p.player;
        }
        load(p);
        p.stop();
        pads.insert(id,p);
        reconcileJoyCons();
        updateLight(id);
        record("deviceAdded",p.player);
        broadcast("deviceAdded",id);
    }
    void remove(Id id) {
        suppressed.remove(id);
        if(!pads.contains(id)) return;
        if(preview==id) cancel();
        if(selected==id) {clearLog();selected=0;}
        if(navigator==id) navigator=0;
        auto p=pads.take(id);
        record("deviceRemoved",p.player);
        p.close();
        reconcileJoyCons();
        broadcast("deviceRemoved",id);
    }
    void emitAction(Pad &p,int action,bool down,bool repeated=false) {
        if(!owner || action<0 || !p.navigation()) return;
        if(route=="shortcuts") {
            // The desktop has no active surface. Never forward ordinary game
            // input, enable sensors, generate repeats, or vibrate here.
            if(repeated || (action!=5 && action<104)) return;
        } else if(route!="navigate") return;
        const auto id=SDL_GetJoystickID(p.stick);
        if(!permitted(id)) return;
        if(!navigator && down && !repeated) navigator=id;
        if(route=="navigate" && down && !repeated && p.prefs.haptic && p.prefs.vibration && !profiles.muted() &&
           p.info.hardware!="Wheel" && p.info.kind!="Wheel" && profiles.masterVibration() && clock.elapsed()>=p.nextFeedback &&
           SDL_GetBooleanProperty(SDL_GetJoystickProperties(p.stick),SDL_PROP_JOYSTICK_CAP_RUMBLE_BOOLEAN,false)) {
            p.vibrating=SDL_RumbleJoystick(p.stick,0,p.prefs.vibration*70*profiles.masterVibration()/100,35);
            p.feedbackUntil=clock.elapsed()+35;
            p.nextFeedback=clock.elapsed()+120;
        }
        send(owner,{{"type","input"},{"id",int(id)},{"button",action},{"down",down},{"repeat",repeated}});
    }
    void input(Pad &p,int key,bool down,quint8 source=1) {
        const auto id=SDL_GetJoystickID(p.stick);
        if(!permitted(id)) return;
        if(route=="test" && source==2) {
            if(axisNavigation(id)) send(owner,{{"type","panelAxis"},{"id",int(id)},{"button",key},{"down",down}});
            return;
        }
        if(logging && selected==id) record(down?"pressed":"released",p.player,key);
        if(route=="test") {
            if(p.actions.blocked.contains(key)) {
                if(!down) p.actions.blocked.remove(key);
                return;
            }
            if(assists(id)) {
                if(down && !preview && p.navigation()) send(owner,{{"type","assist"},{"id",int(id)},{"button",key}});
            } else send(owner,{{"type","input"},{"id",int(id)},{"button",key},{"down",down}});
            return;
        }
        if(!p.navigation()) return;
        if(key>=0 && key<int(p.sources.size())) {
            auto &state=p.sources[key];
            if(down) state|=source;
            else state&=~source;
            if(!down && state) return;
        }
        p.actions.guideShortcut=bool(guideClient);
        p.actions.button(p.prefs,key,down,clock.elapsed(),[&](int code,bool edge){emitAction(p,code,edge);});
    }
    void direction(Pad &p,int slot,int &last,double value,quint8 source) {
        const double limit=p.prefs.threshold/100.;
        int code=slot==0?13:slot==1?11:slot==2?101:102;
        auto asButton=[&](int sign){return slot<2?code+(sign>0):code;};
        if(last==2) {if(std::abs(value)<limit/2) last=0;return;}
        if(last && (std::abs(value)<limit/2 || value*last<0)) {input(p,asButton(last),false,source);last=0;}
        if(!last && std::abs(value)>limit) {
            last=value>0?1:-1;
            input(p,asButton(last),true,source);
        }
    }
    void axis(Pad &p,int index,double value) {
        p.raw[index]=value;
        const auto id=SDL_GetJoystickID(p.stick);
        if(!axisNavigation(id) || !p.navigation() || !permitted(id)) return;
        int offset=p.prefs.calibration.right?2:0;
        auto adjusted=p.prefs.calibration.process(p.raw,p.prefs.invert,&p.filtered);
        if(index<4) {
            // Re-evaluate both components for radial deadzones and nonlinear curves.
            if(index<offset || index>=offset+2) {
                const int other=offset?0:2;
                if(p.scrollBlocked) {
                    if(std::max(std::abs(adjusted[other]),std::abs(adjusted[other+1]))<.18) p.scrollBlocked=false;
                    return;
                }
                p.scrollX=adjusted[other];
                p.scrollY=adjusted[other+1];
                return;
            }
            for(int axis=0;axis<2;axis++)
                direction(p,axis,p.actions.direction[axis],adjusted[offset+axis],2);
        } else direction(p,index-2,p.actions.direction[index-2],adjusted[index],2);
    }
    void intent(Id id,Pad &p,Motion::Intent value) {
        if(value.action>=0) {
            emitAction(p,value.action,true);
            emitAction(p,value.action,false);
        }
        if(value.scroll) send(owner,{{"type","scroll"},{"id",int(id)},{"value",value.scroll}});
        if(value.dx || value.dy) send(owner,{{"type","cursor"},{"id",int(id)},{"dx",value.dx},{"dy",value.dy}});
    }
    void navigateMotion(Id id,Pad &p,qint64 now) {
        if(!permitted(id)) return;
        if((!p.lastScroll || now-p.lastScroll>=16) && (std::abs(p.scrollX)>.24 || std::abs(p.scrollY)>.24)) {
            double dt=p.lastScroll?std::min<qint64>(40,now-p.lastScroll):16;
            p.lastScroll=now;
            send(owner,{{"type","stick"},{"id",int(id)},{"dx",p.scrollX*dt},{"dy",p.scrollY*dt}});
        }
        if(route!="navigate" || !p.handle) return;
        bool requested=p.gyroRequested();
        if(requested!=p.motion && now>=p.retryMotion && SDL_GamepadHasSensor(p.handle,SDL_SENSOR_GYRO)) {
            if(SDL_SetGamepadSensorEnabled(p.handle,SDL_SENSOR_GYRO,requested)) {
                p.motion=requested;
                p.retryMotion=0;
            } else p.retryMotion=now+3000;
            p.movement.last=0;
        }
        float data[3];
        if(!requested || !p.motion) {
            for(int i=0;i<2;i++) if(p.gyroDirection[i]) direction(p,i,p.gyroDirection[i],0,4);
        } else if((!p.movement.last || now-p.movement.last>=16) && SDL_GetGamepadSensorData(p.handle,SDL_SENSOR_GYRO,data,3)) {
            auto value=p.movement.gyro(p.prefs.motionSettings,data,now);
            if(p.prefs.motionSettings["mode"]=="stick") {
                direction(p,0,p.gyroDirection[0],value.dx,4);
                direction(p,1,p.gyroDirection[1],value.dy,4);
            } else if(std::hypot(value.dx,value.dy)>.01) intent(id,p,value);
        }
    }
    void recover(Id id,int key,bool down) {
        if(key<0 || key>1) return;
        if(recoveryBlocked.contains(key)) {
            if(!down) recoveryBlocked.remove(key);
            return;
        }
        if(down) send(owner,{{"type","recovery"},{"id",int(id)},{"button",key}});
    }
    void physical(Id id,ManualMapping::Kind kind,int index,double value) {
        auto it=pads.find(id);
        if(it==pads.end() || !permitted(id)) return;
        auto &p=it.value();
        if(route=="test" && !assists(id) && kind==ManualMapping::Button && index<128 && value)
            send(owner,{{"type","physical"},{"id",int(id)},{"button",index}});
        if(originalButtons && preview==id)
            recovery.change(kind,index,value,p.rawCalibration,[&](int key,double v){recover(id,key,v!=0);});
        if(p.manual.active()) {
            p.manual.change(kind,index,value,p.rawCalibration,[&](int key,double v) {
                if(key<ManualMapping::axesBegin) input(p,key,v!=0);
                else axis(p,key-ManualMapping::axesBegin,v);
            });
        } else if(!p.handle && route=="test" && kind==ManualMapping::Button && index<128)
            input(p,index,value!=0);
    }
    void poll() {
        SDL_Event e;
        while(SDL_PollEvent(&e)) {
            if(e.type==SDL_EVENT_GAMEPAD_ADDED || e.type==SDL_EVENT_JOYSTICK_ADDED) add(e.jdevice.which);
            if(e.type==SDL_EVENT_JOYSTICK_REMOVED) remove(e.jdevice.which);
            if(e.type==SDL_EVENT_GAMEPAD_REMOVED && pads.contains(e.gdevice.which)) {
                auto &p=pads[e.gdevice.which];
                if(!SDL_JoystickConnected(p.stick)) remove(e.gdevice.which);
                else if(p.handle && !SDL_IsGamepad(e.gdevice.which)) {
                    p.stop();SDL_CloseGamepad(p.handle);p.handle=nullptr;
                    broadcast("deviceChanged",e.gdevice.which);
                }
            }
            if(e.type==SDL_EVENT_JOYSTICK_BATTERY_UPDATED && pads.contains(e.jbattery.which) &&
               (pads[e.jbattery.which].prefs.lighting["mode"]=="battery" ||
                pads[e.jbattery.which].prefs.lighting.value("lowBattery").toBool())) updateLight(e.jbattery.which);
            if(e.type==SDL_EVENT_JOYSTICK_BATTERY_UPDATED || e.type==SDL_EVENT_GAMEPAD_REMAPPED)
                broadcast("deviceChanged");
            if(!owner || (route!="navigate" && route!="shortcuts" && route!="test")) continue;
            if(route=="test" && e.type==SDL_EVENT_GAMEPAD_SENSOR_UPDATE) {
                auto it=pads.find(e.gsensor.which);
                if(it!=pads.end()){
                    if(it->motion && e.gsensor.sensor==SDL_SENSOR_GYRO)++it->gyroFrame;
                    if(it->accel && e.gsensor.sensor==SDL_SENSOR_ACCEL)++it->accelFrame;
                }
            }
            if(e.type==SDL_EVENT_GAMEPAD_BUTTON_DOWN || e.type==SDL_EVENT_GAMEPAD_BUTTON_UP) {
                auto it=pads.find(e.gbutton.which);
                if(originalButtons && preview==e.gbutton.which && !recovery.active())
                    recover(preview,e.gbutton.button,e.gbutton.down);
                if(it!=pads.end() && !it->manual.active()) input(it.value(),e.gbutton.button,e.gbutton.down);
            }
            if(e.type==SDL_EVENT_JOYSTICK_BUTTON_DOWN || e.type==SDL_EVENT_JOYSTICK_BUTTON_UP)
                physical(e.jbutton.which,ManualMapping::Button,e.jbutton.button,e.jbutton.down);
            if(e.type==SDL_EVENT_JOYSTICK_AXIS_MOTION)
                physical(e.jaxis.which,ManualMapping::Axis,e.jaxis.axis,e.jaxis.value/32768.);
            if(e.type==SDL_EVENT_JOYSTICK_HAT_MOTION)
                physical(e.jhat.which,ManualMapping::Hat,e.jhat.hat,e.jhat.value);
            if(route=="navigate" && (e.type==SDL_EVENT_GAMEPAD_TOUCHPAD_DOWN || e.type==SDL_EVENT_GAMEPAD_TOUCHPAD_MOTION ||
                                    e.type==SDL_EVENT_GAMEPAD_TOUCHPAD_UP)) {
                const Id id=e.gtouchpad.which;
                auto it=pads.find(id);
                if(it!=pads.end() && it->navigation() && permitted(id)) {
                    intent(id,it.value(),it->movement.touch(e.gtouchpad,it->prefs.motionSettings,clock.elapsed()));
                }
            }
            if(e.type==SDL_EVENT_GAMEPAD_AXIS_MOTION && e.gaxis.axis<6) {
                auto it=pads.find(e.gaxis.which);
                if(it!=pads.end() && !it->manual.active()) axis(it.value(),e.gaxis.axis,e.gaxis.value/32768.);
            }
        }
    }
    void telemetry(Id id,Pad &p) {
        if(selected && selected!=id) return;
        Array axes,adjusted,gyro,accel,touch,hats,physicalAxes,calibratedAxes;
        const int rawCount=std::clamp(SDL_GetNumJoystickAxes(p.stick),0,32);
        for(int i=0;i<rawCount;i++) {
            const double v=SDL_GetJoystickAxis(p.stick,i)/32768.;
            physicalAxes.append(v);
            calibratedAxes.append(p.rawCalibration.value(i).process(v));
        }
        const int count=p.mapped()?6:rawCount;
        for(int i=0;i<count;i++) {
            if(!p.mapped()) axes.append(physicalAxes.at(i));
            else {
                if(!p.manual.active()) p.raw[i]=SDL_GetGamepadAxis(p.handle,SDL_GamepadAxis(i))/32768.;
                axes.append(p.raw[i]);
            }
        }
        auto processed=p.prefs.calibration.process(p.raw,p.prefs.invert,&p.filtered);
        for(int i=0;i<count;i++) {
            adjusted.append(p.mapped()?processed[i]:calibratedAxes.at(i).toDouble());
        }
        for(int i=0;i<std::min(8,SDL_GetNumJoystickHats(p.stick));++i) hats.append(SDL_GetJoystickHat(p.stick,i));
        float data[3];
        if(p.motion && p.gyroFrame && SDL_GetGamepadSensorData(p.handle,SDL_SENSOR_GYRO,data,3))
            for(float value:data) gyro.append(value);
        if(p.accel && p.accelFrame && SDL_GetGamepadSensorData(p.handle,SDL_SENSOR_ACCEL,data,3))
            for(float value:data) accel.append(value);
        const int surfaces=p.handle?std::clamp(SDL_GetNumGamepadTouchpads(p.handle),0,8):0;
        for(int surface=0;surface<surfaces;++surface) {
            const int fingers=std::clamp(SDL_GetNumGamepadTouchpadFingers(p.handle,surface),0,16);
            for(int i=0;i<fingers;i++) {
                bool down=false;
                float x,y,pressure;
                if(SDL_GetGamepadTouchpadFinger(p.handle,surface,i,&down,&x,&y,&pressure) && down)
                    touch.append(Object{{"pad",surface},{"finger",i},{"x",x},{"y",y},{"pressure",pressure}});
            }
        }
        // Two identical readings can be two distinct samples. Never let
        // the calibration UI count the same cached sample repeatedly.
        const Array current{axes,adjusted,gyro,touch,accel,hats,physicalAxes,double(p.gyroFrame),double(p.accelFrame)};
        if(p.lastTelemetry==current) return;
        p.lastTelemetry=current;
        if(owner) send(owner,{{"type","telemetry"},{"id",int(id)},{"axes",axes},{"hats",hats},{"physicalAxes",physicalAxes},{"calibratedAxes",calibratedAxes},
            {"adjusted",adjusted},{"gyro",gyro},{"gyroFrame",double(p.gyroFrame)},{"accel",accel},
            {"accelFrame",double(p.accelFrame)},{"touch",touch}});
    }
    void discover() {
        permissions();
        const bool recovering=!ready;
        if(!ready) ready=SDL_Init(SDL_INIT_GAMEPAD);
        if(!ready) {broadcast("serviceChanged");refresh.start(5000);return;}
        if(recovering && !clients.isEmpty()) broadcast("serviceChanged");
        SDL_PumpEvents();
        int count=0;
        auto ids=SDL_GetJoysticks(&count);
        for(int i=0;i<count;i++) add(ids[i]);
        SDL_free(ids);
        poll();
        if(!pads.isEmpty()) pump.start();
    }
public:
    bool start(QString path) {
        clock.start();
        QLocalServer::removeServer(path);
        server.setSocketOptions(QLocalServer::UserAccessOption);
        if(!server.listen(path)) return false;
        QObject::connect(&server,&QLocalServer::newConnection,[this]{accept();});
        SDL_SetHintWithPriority(SDL_HINT_JOYSTICK_HIDAPI_COMBINE_JOY_CONS,
                                joyConMode=="together"?"1":"0",SDL_HINT_OVERRIDE);
        if(joyConMode=="external") SDL_SetHintWithPriority(SDL_HINT_JOYSTICK_HIDAPI_JOY_CONS,"0",SDL_HINT_OVERRIDE);
        SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
        SDL_SetHint(SDL_HINT_JOYSTICK_ENHANCED_REPORTS,"0");
        pump.setInterval(8);
        QObject::connect(&pump,&QTimer::timeout,[this] {
            poll();
            if(pads.isEmpty()) {pump.stop();return;}
            auto now=clock.elapsed();
            for(auto [id,p]:pads.asKeyValueRange()) {
                if(p.feedbackUntil && now>=p.feedbackUntil) p.stopFeedback();
                if(!owner || route=="direct") {
                    if(idleGuide()) checkGuide(id,p,now);
                    continue;
                }
                if(route=="test" && !(ticks%4)) telemetry(id,p);
                if(axisNavigation(id) && p.navigation()) navigateMotion(id,p,now);
                if(navigationRoute() && p.navigation()) p.actions.tick(p.prefs,now,[&](int code,bool edge,bool repeat=false){
                    emitAction(p,code,edge,repeat);
                });
            }
            ++ticks;
            int interval=(route=="test" || route=="navigate")?8:route=="shortcuts"?24:100;
            if(pump.interval()!=interval) pump.setInterval(interval);
        });
        rollback.setSingleShot(true);
        QObject::connect(&rollback,&QTimer::timeout,[this] {
            const Id id=preview;
            cancel();
            broadcast("profileChanged",id);
        });
        refresh.setSingleShot(true);
        QObject::connect(&refresh,&QTimer::timeout,[this]{discover();});
        if(udevContext) monitor=udev_monitor_new_from_netlink(udevContext,"udev");
        if(monitor && udev_monitor_filter_add_match_subsystem_devtype(monitor,"input",nullptr)>=0
           && udev_monitor_filter_add_match_subsystem_devtype(monitor,"hidraw",nullptr)>=0
           && udev_monitor_enable_receiving(monitor)>=0 && udev_monitor_get_fd(monitor)>=0) {
            auto notifier=new QSocketNotifier(udev_monitor_get_fd(monitor),QSocketNotifier::Read,&server);
            QObject::connect(notifier,&QSocketNotifier::activated,[this]{
                bool changed=false;
                while(auto dev=udev_monitor_receive_device(monitor)) {
                    const char *joystick=udev_device_get_property_value(dev,"ID_INPUT_JOYSTICK");
                    const QString action=QString::fromLatin1(udev_device_get_action(dev));
                    const QString node=QString::fromUtf8(udev_device_get_devnode(dev));
                    // Some HIDAPI controllers have no joystick input node at all.
                    if(action=="add" && node.startsWith("/dev/hidraw")) changed=true;
                    if((joystick && !strcmp(joystick,"1")) || node.startsWith("/dev/input/js")) changed=true;
                    if(!changed && !node.isEmpty() && (action=="change" || action=="remove")) {
                        for(const auto &pad:std::as_const(pads)) if(pad.info.node==node) {changed=true;break;}
                    }
                    udev_device_unref(dev);
                }
                if(changed) refresh.start(250);
            });
        } else {
            if(monitor) {udev_monitor_unref(monitor);monitor=nullptr;}
            refresh.setSingleShot(false);
            refresh.start(5000);
        }
        monitorSession();
        discover();
        return true;
    }
#ifdef QUICKINTOSH_TEST_DEVICE
    void testPoll() { discover(); }
    void testSession(bool inactive) { setInactive(inactive); }
#endif
    bool test() {
        // Recognition chooses artwork only, never capability or identity.
        if(modelLayout(0x045e,0x028e,"",SDL_GAMEPAD_TYPE_UNKNOWN)!="xbox360" ||
           modelLayout(0x045e,0x02ea,"",SDL_GAMEPAD_TYPE_XBOXONE)!="xboxOne" ||
           modelLayout(0x045e,0x0b13,"Xbox Wireless Controller",SDL_GAMEPAD_TYPE_XBOXONE)!="xbox" ||
           modelLayout(0x045e,0x0b05,"",SDL_GAMEPAD_TYPE_XBOXONE)!="elite" ||
           modelLayout(0,0,"Xbox Wireless Controller",SDL_GAMEPAD_TYPE_XBOX360)!="xbox360" ||
           modelLayout(0,0,"",SDL_GAMEPAD_TYPE_PS3)!="dualshock3" ||
           modelLayout(0x054c,0x0df2,"",SDL_GAMEPAD_TYPE_PS5)!="edge" ||
           modelLayout(0x057e,0x2069,"",SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_PRO)!="switch2" ||
           modelLayout(0x2dc8,0x6006,"",SDL_GAMEPAD_TYPE_UNKNOWN)!="pro2" ||
           modelLayout(0,0,"GameSir G7 SE",SDL_GAMEPAD_TYPE_XBOXONE)!="gameSirG7" ||
           !modelLayout(0,0,"Generic USB Gamepad",SDL_GAMEPAD_TYPE_UNKNOWN).isEmpty()) return false;
        Calibration cal;
        cal.inner=15;
        cal.radial=true;
        if(cal.process({.09,.09},false)[0]!=0 || cal.process({0,1},true)[1]!=-1) return false;
        auto invalid=cal.json();
        invalid["gain"]=0;
        if(cal.parse(invalid) || !cal.parse(cal.json())) return false;
        SDL_VirtualJoystickDesc desc;
        SDL_INIT_INTERFACE(&desc);
        desc.type=SDL_JOYSTICK_TYPE_GAMEPAD;
        desc.naxes=6;
        desc.nbuttons=15;
        QList<SDL_JoystickID> ids;
        for(int i=0;i<4;i++) ids<<SDL_AttachVirtualJoystick(&desc);
        poll();
        if(pads.size()!=4 || pads.last().player!=4) return false;
        SDL_DetachVirtualJoystick(ids[1]);
        poll();
        if(pads.size()!=3) return false;
        auto id=SDL_AttachVirtualJoystick(&desc);
        poll();
        if(pads.size()!=4 || pads.value(id).player!=2) return false;
        for(int i=0;i<100;i++) {
            SDL_DetachVirtualJoystick(id);
            poll();
            id=SDL_AttachVirtualJoystick(&desc);
            poll();
            if(pads.size()!=4 || pads.value(id).player!=2) return false;
        }
        for(auto key:pads.keys()) SDL_DetachVirtualJoystick(key);
        poll();
        return pads.isEmpty();
    }
    ~Manager() {
        for(auto client:std::as_const(clients)) client->disconnect(&server);
        reset();
        for(auto &p:pads) p.close();
        const auto outstanding=restoring;
        for(auto helper:outstanding) if(helper) helper->waitForFinished(1000);
        SDL_Quit();
        if(login) sd_login_monitor_unref(login);
        if(monitor) udev_monitor_unref(monitor);
        if(udevContext) udev_unref(udevContext);
    }
};
int main(int argc,char **argv) {
    QCoreApplication app(argc,argv);
    if(app.arguments().value(1)=="--lights") {
        std::signal(SIGPIPE,SIG_IGN);
        return runLightSession(app.arguments());
    }
    const pid_t parent = getppid();
    if (prctl(PR_SET_PDEATHSIG, SIGTERM) != 0 || getppid() != parent) return 2;
    SDL_SetHint(SDL_HINT_NO_SIGNAL_HANDLERS,"1");
    umask(0077);
    QString runtime=qEnvironmentVariable("XDG_RUNTIME_DIR");
    struct stat info{};
    if(!runtime.startsWith('/') || lstat(qPrintable(runtime),&info) || !S_ISDIR(info.st_mode)
       || info.st_uid!=getuid() || (info.st_mode&077)) return 2;
    QString session=qEnvironmentVariable("WAYLAND_DISPLAY","headless").section('/',-1);
    QString path=runtime+"/qi-pads-"+session;
    QLockFile lock(path+".lock");
    if(!lock.tryLock()) return 3;
    Manager manager;
    if(!manager.start(path)) return 4;
    puts("ready");
    fflush(stdout);
    if(app.arguments().contains("--self-test")) return manager.test()?0:5;
    return app.exec();
}
