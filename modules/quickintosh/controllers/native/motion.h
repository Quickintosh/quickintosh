#pragma once
#include "settings.h"

// Emit movements relative to the current Quickintosh surface. No global input injection.
struct Motion {
    struct Contact {
        float x=0, y=0, originX=0, originY=0;
        qint64 started=0;
        bool multiple=false, moved=false, two=false;
    };
    QMap<quint64,Contact> touches;
    qint64 last=0;
    struct Intent {
        double dx=0, dy=0, scroll=0;
        int action=-1;
    };
    static double deadzone(double value) {
        return std::copysign(std::max(0.,std::abs(value)-.025),value);
    }
    Intent gyro(const Object &settings,const float *data,qint64 now) {
        double elapsed=last?std::clamp(double(now-last),0.,45.)/1000:0;
        last=now;
        const auto bias=settings["bias"].toArray();
        double gain=settings["gain"].toInt()/100.;
        const bool cursor=settings["mode"]=="cursor";
        const double scale=gain*(cursor?elapsed*720:1./2.5);
        return {(settings["invertX"].toBool()?1:-1)*deadzone(data[1]-bias[1].toDouble())*scale,
                (settings["invert"].toBool()?1:-1)*deadzone(data[0]-bias[0].toDouble())*scale};
    }
    Intent touch(SDL_GamepadTouchpadEvent e,const Object &settings,qint64 now) {
        const QString mode=settings["touch"].toString();
        if(mode=="off")return {};
        const auto gestures=settings["gestures"].toObject();
        const auto surface=quint32(e.touchpad);
        auto samePad=[&](quint64 key){return (key>>32)==surface;};
        const quint64 id=(quint64(e.touchpad)<<32)|quint32(e.finger);
        Intent result;
        if(e.type==SDL_EVENT_GAMEPAD_TOUCHPAD_DOWN) {
            if(touches.size()>=12 || touches.contains(id)) return {};
            touches.insert(id,{e.x,e.y,e.x,e.y,now});
            int count=0;
            for(const auto [key,other]:std::as_const(touches).asKeyValueRange())if(samePad(key))++count;
            if(count>1) {
                const bool pair=count==2 && std::none_of(touches.keyBegin(),touches.keyEnd(),[&](quint64 key){
                    return samePad(key) && (touches.value(key).multiple || touches.value(key).moved);
                });
                qint64 first=now;
                for(const auto [key,other]:std::as_const(touches).asKeyValueRange())
                    if(samePad(key)) first=std::min(first,other.started);
                for(auto [key,other]:touches.asKeyValueRange())if(samePad(key)){
                    other.multiple=true;
                    other.two=pair && now-first<500;
                    other.started=first;
                }
            }
            return {};
        }
        if(!touches.contains(id)) return {};
        auto &contact=touches[id];
        const double x=e.x-contact.x, y=e.y-contact.y;
        const double across=e.x-contact.originX, down=e.y-contact.originY;
        contact.x=e.x;
        contact.y=e.y;
        const double distance=std::hypot(across,down);
        contact.moved|=distance>=.045;
        const bool quick=now-contact.started<500;
        int contacts=0;
        for(auto [key,other]:touches.asKeyValueRange())if(samePad(key)){
            ++contacts;
            if(contact.moved || !quick)other.two=false;
        }
        if(e.type==SDL_EVENT_GAMEPAD_TOUCHPAD_UP) {
            if(contact.two && contacts==1 && quick)result.action=gestures["two"].toInt(-1);
            else if(!contact.multiple && quick) {
                if(!contact.moved) result.action=gestures["tap"].toInt(0);
                else if(mode=="gestures" && std::max(std::abs(across),std::abs(down))>.22) {
                    const bool horizontal=std::abs(across)>std::abs(down);
                    const auto key=horizontal?(across>0?"right":"left"):(down>0?"down":"up");
                    result.action=gestures[key].toInt(horizontal?(across>0?14:13):(down>0?12:11));
                }
            }
            touches.remove(id);
        } else if(contact.multiple) {
            if(contacts>=2 && settings["scroll"].toBool(true) && (!contact.two || gestures["two"].toInt(-1)<0))
                result.scroll=-y*12/contacts;
        } else if(mode=="cursor") {
            const double scale=settings["touchGain"].toInt(100)/100.;
            result.dx=x*920*scale;
            result.dy=y*650*scale;
        }
        return result;
    }
};
