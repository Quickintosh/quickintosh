#pragma once
#include "settings.h"

// Routes consume semantic actions. Physical inputs never recursively execute other bindings.
struct Actions {
    struct Press {
        int output=-1;
        qint64 started=0, repeat=0;
        bool reserved=false;
    };
    QMap<int,Press> pressed;
    QMap<int,qint64> pending;
    QSet<int> blocked;
    int direction[4]={};
    bool layer=false;
    bool sticky=false;
    bool guideShortcut=false;
    int modifier=-1;
    static int standard(const Preferences &settings,int code) {
        if(code<2 && settings.swap) return 1-code;
        if(code==2) return settings.west;
        if(code==3) return settings.north;
        return code;
    }
    static Object rule(const Preferences &p,int b) {return p.bindings[QString::number(b)].toObject();}
    static bool opensLibrary(const Preferences &p) {
        const auto guide=rule(p,SDL_GAMEPAD_BUTTON_GUIDE);
        return guide["hold"].toInt(guide["tap"].toInt(5)==5 ? 104 : -1)==104;
    }
    bool defaultGuide(const Preferences &p,int key) const {
        return guideShortcut && key==SDL_GAMEPAD_BUTTON_GUIDE && opensLibrary(p) && !rule(p,key).contains("hold");
    }
    static bool partnerKey(const Preferences &p,int key) {
        for(const auto &candidate:p.bindings)
            if(candidate.toObject()["with"].toInt(-1)==key) return true;
        return false;
    }
    static int tap(const Preferences &p,int b) {return rule(p,b)["tap"].toInt(standard(p,b));}
    template<class Callback> void single(const Preferences &p,int key,Callback deliver) {
        const auto action=tap(p,key);
        if(action==103) {
            // A deferred modifier has already been released. Latch one
            // layer action rather than leaking an internal code to the UI.
            modifier=key;
            sticky=true;
            layer=!layer;
        } else if(action>=0) {deliver(action,true);deliver(action,false);}
    }
    // Also evaluate the release edge. SDL can report a release after
    // the threshold but before the next 8/24 ms navigation tick.
    template<class Callback> void resolveHold(const Preferences &p,int key,Press &press,qint64 now,Callback deliver) {
        if(!press.reserved) return;
        const bool guide=defaultGuide(p,key);
        if(now-press.started<(guide ? 750:p.holdMs)) return;
        const auto settings=rule(p,key);
        if(!guide && !settings.contains("hold")) return;
        press.reserved=false;
        press.output=guide ? 104:settings["hold"].toInt(-1);
        if(press.output>=0) deliver(press.output,true);
    }
    template<class Callback> void tick(const Preferences &p,qint64 now,Callback deliver) {
        for(int key:pending.keys()) if(now>=pending[key]) {
            pending.remove(key);
            single(p,key,deliver);
        }
        for(auto [key,press]:pressed.asKeyValueRange()) {
            resolveHold(p,key,press,now,deliver);
            if(press.repeat>0 && now>=press.repeat) {
                press.repeat=now+std::max(40,p.repeatRate-(now-press.started>=1500 ? p.repeatRate/3:0));
                deliver(press.output,true,true);
            }
        }
    }
    template<class Callback> void button(const Preferences &p,int key,bool down,qint64 now,Callback deliver) {
        if(blocked.contains(key)) {if(!down) blocked.remove(key);return;}
        if(pressed.contains(key)==down) return;
        const auto settings=rule(p,key);
        const bool twice=settings.contains("double") || (p.doubleForHold && settings.contains("hold"));
        if(down) {
            const int partner=settings["with"].toInt(-1);
            // Only adjacent presses form a sequence. Resolve any earlier
            // single tap before processing an unrelated button, including
            // when the event arrives between two timer ticks.
            for(int prior:pending.keys()) {
                const bool unrelated=!p.sequential && prior!=key;
                const bool match=unrelated || (prior==key && twice) || (p.sequential && prior==partner);
                if(match && now<pending.value(prior))continue;
                pending.remove(prior);
                single(p,prior,deliver);
            }
            auto &press=pressed[key];
            press.started=now;
            if(partner>=0 && pressed.contains(partner)) {
                auto &prior=pressed[partner];
                if(prior.output>=0) deliver(prior.output,false);
                prior.output=-1;
                prior.repeat=0;
                prior.reserved=false;
                press.output=settings["chord"].toInt(-1);
                pending.remove(key);
            } else if(p.sequential && partner>=0 && pending.remove(partner)) {
                press.output=settings["chord"].toInt(-1);
            } else if(layer && settings.contains("layer")) {
                pending.remove(key);
                press.output=settings["layer"].toInt(-1);
                if(sticky) layer=false;
            } else if(pending.remove(key)) press.output=settings.contains("double") ?
                settings["double"].toInt(-1):settings["hold"].toInt(-1);
            else if(defaultGuide(p,key) || settings.contains("hold") || twice || partnerKey(p,key)) press.reserved=true;
            else press.output=tap(p,key);
            if(press.output==103) {
                modifier=key;
                sticky=p.sticky;
                layer=sticky?!layer:true;
                press.output=-1;
            }
            if(press.output>=0) {
                deliver(press.output,true);
                if((press.output>=11 && press.output<=14) || press.output==2)
                    press.repeat=now+p.repeatDelay;
            }
        } else {
            auto press=pressed.take(key);
            resolveHold(p,key,press,now,deliver);
            if(modifier==key && !sticky) {layer=false; modifier=-1;}
            if(press.reserved) {
                if(twice || (p.sequential && partnerKey(p,key))) pending[key]=now+p.doubleTapMs;
                else single(p,key,deliver);
            }
            if(press.output>=0) deliver(press.output,false);
        }
    }
};
