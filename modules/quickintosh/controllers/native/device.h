#pragma once
#include "settings.h"
#include "lighting.h"
#include <libudev.h>
#include <libevdev/libevdev.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

inline QString family(SDL_Joystick *stick, SDL_Gamepad *gamepad) {
    switch(SDL_GetJoystickType(stick)) {
    case SDL_JOYSTICK_TYPE_ARCADE_STICK: case SDL_JOYSTICK_TYPE_ARCADE_PAD: return "Arcade";
    case SDL_JOYSTICK_TYPE_WHEEL: return "Wheel";
    case SDL_JOYSTICK_TYPE_FLIGHT_STICK: case SDL_JOYSTICK_TYPE_THROTTLE: return "Joystick";
    default: break;
    }
    if(!gamepad) return "Generic";
    switch(SDL_GetRealGamepadType(gamepad)) {
    case SDL_GAMEPAD_TYPE_PS3: case SDL_GAMEPAD_TYPE_PS4: case SDL_GAMEPAD_TYPE_PS5:
        return "PlayStation";
    case SDL_GAMEPAD_TYPE_XBOX360: case SDL_GAMEPAD_TYPE_XBOXONE: return "Xbox";
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_PRO: case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_LEFT:
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_RIGHT: case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_PAIR:
    case SDL_GAMEPAD_TYPE_GAMECUBE: return "Nintendo";
    default: break;
    }
    if(SDL_GetGamepadSteamHandle(gamepad) || SDL_GetJoystickVendor(stick)==0x28de) return "Steam";
    return "Generic";
}

// USB identifiers follow SDL 3.4.14 src/joystick/usb_ids.h. For a
// third-party XInput pad, prefer its model name over the emulated 360 ID.
// These are visual hints only: input always uses the enumerated SDL controls.
inline QString modelLayout(int vendor,int product,QString name,SDL_GamepadType type) {
    name=name.simplified().toLower();
    if(name.contains("gamesir") && (name.contains("g7 se") || name.contains("g7se"))) return "gameSirG7";
    if(name.contains("f310") && (vendor==0x046d || name.contains("logitech")))return "f310";
    if(vendor==0x2dc8 || name.contains("8bitdo")) {
        if((vendor==0x2dc8 && (product==0x6003 || product==0x6006)) || name.contains("pro 2"))return "pro2";
        if((vendor==0x2dc8 && product==0x6012) || name.contains("ultimate 2 wireless"))return "ultimate2";
    }
    if(vendor==0x054c) {
        if(product==0x0268)return "dualshock3";
        if(product==0x05c4 || product==0x09cc || product==0x0ba0)return "dualshock";
        if(product==0x0df2)return "edge";
        if(product==0x0ce6)return "dualsense";
        if(name.contains("access controller"))return "access";
    }
    if(vendor==0x045e) {
        switch(product) {
        case 0x0b0a: case 0x0b0c: case 0x0b21:return "adaptive";
        case 0x02e3: case 0x0b00: case 0x0b05: case 0x0b22:return "elite";
        case 0x02ea: case 0x02e0: case 0x02fd: case 0x0b20:return "xboxOne";
        case 0x0b12: case 0x0b13:return "xbox";
        case 0x028e: case 0x02a1: case 0x0719: case 0x02a9: case 0x0291:return "xbox360";
        }
    }
    if(vendor==0x057e) {
        switch(product) {
        case 0x2009:return "switch";
        case 0x2069:return "switch2";
        case 0x2006:return "joyLeft";
        case 0x2007:return "joyRight";
        case 0x2008:return "joyPair";
        case 0x0337: case 0x2073:return "gamecube";
        }
    }
    if(name.contains("xbox") && name.contains("adaptive"))return "adaptive";
    if(name.contains("xbox") && name.contains("elite"))return "elite";
    if(name.contains("xbox") && name.contains("series"))return "xbox";
    if(name.contains("switch 2 pro"))return "switch2";
    switch(type) {
    case SDL_GAMEPAD_TYPE_PS3:return "dualshock3";
    case SDL_GAMEPAD_TYPE_PS4:return "dualshock";
    case SDL_GAMEPAD_TYPE_PS5:return name.contains("edge")?"edge":"dualsense";
    case SDL_GAMEPAD_TYPE_XBOX360:return "xbox360";
    case SDL_GAMEPAD_TYPE_XBOXONE:return "xboxOne";
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_LEFT:return "joyLeft";
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_RIGHT:return "joyRight";
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_PAIR:return "joyPair";
    case SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_PRO:return "switch";
    case SDL_GAMEPAD_TYPE_GAMECUBE:return "gamecube";
    default:return {};
    }
}

inline QString visualLayout(SDL_Joystick *stick,SDL_Gamepad *gamepad) {
    const auto kind=family(stick,gamepad);
    if(kind=="Wheel" || kind=="Arcade" || kind=="Joystick")return kind.toLower();
    const auto model=modelLayout(SDL_GetJoystickVendor(stick),SDL_GetJoystickProduct(stick),
            QString::fromUtf8(SDL_GetJoystickName(stick)),gamepad?SDL_GetRealGamepadType(gamepad):SDL_GAMEPAD_TYPE_UNKNOWN);
    if(!model.isEmpty())return model;
    if(kind=="Steam")return "steam";
    return "symmetric";
}

inline Array faceLabels(SDL_Gamepad *gamepad) {
    Array result;
    static const QStringList symbols{"","A","B","X","Y","×","○","□","△"};
    if(gamepad) for(int i=0;i<4;++i) {
        int value=SDL_GetGamepadButtonLabel(gamepad,SDL_GamepadButton(i));
        if(value<=0 || value>=symbols.size()) return {};
        result.append(symbols[value]);
    }
    return result;
}

// The QML client only compares local, ephemeral tags with BlueZ and UPower.
// The random prefix changes on every manager restart. Never store a tag or
// use this correlation hint for authentication, profile keys or ownership.
inline QByteArray matchPrefix() {
    static const QByteArray prefix=QUuid::createUuid().toByteArray(QUuid::WithoutBraces);
    return prefix;
}

inline QString addressTag(QByteArray address) {
    address=address.trimmed().toLower().replace(":","").replace("-","");
    if(address.size()!=12 || address=="000000000000" || address=="ffffffffffff" ||
       QByteArray::fromHex(address).toHex()!=address) return {};
    return QString::fromLatin1(QCryptographicHash::hash(matchPrefix()+address,QCryptographicHash::Md5).toHex());
}

struct Physical {
    QString link, hardware, detectedLayout;
    QString transport, driver, serialHash, node, guid, origin="SDL", kind, manufacturer, protocol;
    bool canColor=false;
    QSet<int> indicatorNumbers;
    bool canIndicate(int player) const {return indicatorNumbers.contains(player);}
    bool virtualDevice=false, steam=false, composite=false, shared=false, persistent=false;
    bool joyCon() const {
        return detectedLayout=="joyLeft" || detectedLayout=="joyRight" || detectedLayout=="joyPair";
    }
    bool external=false;
    void metadata(udev_device *device) {
        for(auto parent=device;parent;parent=udev_device_get_parent(parent)) {
            if(driver.isEmpty()) driver=QString::fromUtf8(udev_device_get_driver(parent)).left(64);
            if(manufacturer.isEmpty()) {
                const char *vendor=udev_device_get_property_value(parent,"ID_VENDOR_FROM_DATABASE");
                if(!vendor) vendor=udev_device_get_property_value(parent,"ID_VENDOR");
                manufacturer=QString::fromUtf8(vendor).left(96).replace('_',' ').simplified();
            }
            // Stop before walking up to the USB hub or Bluetooth radio.
            const auto type=QByteArray(udev_device_get_devtype(parent));
            if(type=="usb_device" || QByteArray(udev_device_get_subsystem(parent))=="bluetooth") break;
        }
    }
    void inspect(udev *context,SDL_Joystick *stick,SDL_Gamepad *gamepad) {
        Id id=SDL_GetJoystickID(stick);
        char guidText[33];
        SDL_GUIDToString(SDL_GetJoystickGUID(stick),guidText,sizeof guidText);
        guid=QString::fromLatin1(guidText);
        hardware=kind=family(stick,gamepad);
        detectedLayout=visualLayout(stick,gamepad);
        auto name=QString::fromUtf8(SDL_GetJoystickName(stick));
        steam=(gamepad && SDL_GetGamepadSteamHandle(gamepad)) || name.contains("Steam Virtual Gamepad",Qt::CaseInsensitive);
        if(SDL_IsJoystickVirtual(id)) {virtualDevice=true;origin="SDL Virtual";protocol="SDL Virtual";}
        if(steam) {virtualDevice=true;origin="Steam Input";}
        const bool joycond=name.compare("Nintendo Switch Combined Joy-Cons",Qt::CaseInsensitive)==0
                           || name.contains("joycond",Qt::CaseInsensitive);
        if(joycond || name.contains("InputPlumber",Qt::CaseInsensitive) || name.contains("Handheld Daemon",Qt::CaseInsensitive)) {
            composite=true;
            virtualDevice=true;
            origin=name.contains("InputPlumber",Qt::CaseInsensitive)?"InputPlumber":joycond?"joycond":"HHD";
            if(joycond) {
                hardware=kind="Nintendo";
                detectedLayout="joyPair";
            }
        }
        if(joyCon() && detectedLayout=="joyPair") composite=true;
        if(gamepad && SDL_GetGamepadType(gamepad)==SDL_GAMEPAD_TYPE_NINTENDO_SWITCH_JOYCON_PAIR) composite=true;
        if(name.contains("AntiMicroX",Qt::CaseInsensitive) || name.contains("DSTX",Qt::CaseInsensitive)) {
            virtualDevice=true;
            origin=name.contains("DSTX",Qt::CaseInsensitive)?"DSTX":"AntiMicroX";
        }
        QByteArray identity=SDL_GetJoystickSerial(stick);
        QByteArray unique;
        const char *path=SDL_GetJoystickPath(stick);
        if(path && QByteArrayView(path).startsWith("/dev/input/event")) {
            int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
            if(fd>=0) {
                struct stat info{};
                libevdev *device=nullptr;
                if(!fstat(fd,&info) && S_ISCHR(info.st_mode) && !libevdev_new_from_fd(fd,&device)) {
                    protocol="evdev";
                    int bus=libevdev_get_id_bustype(device);
                    transport=bus==BUS_USB?"USB":bus==BUS_BLUETOOTH?"Bluetooth":"";
                    node=QString::fromLocal8Bit(path);
                    unique=libevdev_get_uniq(device);
                    if(identity.isEmpty()) identity=unique;
                    if(auto d=context?udev_device_new_from_devnum(context,'c',info.st_rdev):nullptr) {
                        const QByteArray sys=udev_device_get_syspath(d);
                        if(sys.contains("/devices/virtual/input/")) {
                            virtualDevice=true;
                            if(origin=="SDL") origin="uinput";
                        }
                        metadata(d);
                        if(!virtualDevice) {
                            auto location=LightSession::directory(d);
                            canColor=LightSession::available(location,true).size()==1;
                            indicatorNumbers=LightSession::playerNumbers(LightSession::available(location,false));
                        }
                        udev_device_unref(d);
                    }
                    libevdev_free(device);
                }
                close(fd);
            }
        } else if(context && path && QByteArrayView(path).startsWith("/dev/hidraw")) {
            struct stat info{};
            if(!lstat(path,&info) && S_ISCHR(info.st_mode)) {
                if(auto d=udev_device_new_from_devnum(context,'c',info.st_rdev)) {
                    if(QByteArray(udev_device_get_subsystem(d))=="hidraw") {
                        protocol="hidraw";
                        node=QString::fromLocal8Bit(path);
                        metadata(d);
                    }
                    udev_device_unref(d);
                }
            }
        }
        if(transport.isEmpty()) {
            const auto state=SDL_GetJoystickConnectionState(stick);
            if(state==SDL_JOYSTICK_CONNECTION_WIRED) transport="Wired";
            if(state==SDL_JOYSTICK_CONNECTION_WIRELESS) transport="Wireless";
        }
        if(!virtualDevice) {
            link=addressTag(unique);
            if(link.isEmpty()) link=addressTag(identity);
        }
        external=shared=steam || (virtualDevice && origin!="SDL Virtual");
        // Do not expose persistent hardware identifiers to clients or use one model as one device.
        identity=identity.trimmed().toLower();
        identity.replace(":","");
        if(!virtualDevice && identity.size()>=4 && identity.size()<=256 && identity!=QByteArray(identity.size(),'0')) {
            serialHash=localDigest(guid.toLatin1()+'\0'+identity);
            persistent=true;
        }
    }
};

inline QString extraMapping(Id id) {
    static const auto lines=[] {
        QHash<QString,QString> db;
        QFile file(QCoreApplication::applicationDirPath()+"/../share/quickintosh/gamecontrollerdb.txt");
        if(file.open(QFile::ReadOnly) && file.size()<=1048576) {
            while(!file.atEnd()) {
                QString row=QString::fromUtf8(file.readLine(1538)).trimmed();
                if(row.size()>=34 && !row.startsWith('#') && row.contains(",platform:Linux,")) db[row.left(32)]=row;
            }
        }
        return db;
    }();
    char guid[33];
    SDL_GUIDToString(SDL_GetJoystickGUIDForID(id),guid,sizeof guid);
    return lines.value(QString::fromLatin1(guid));
}
