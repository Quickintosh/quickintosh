#pragma once
#include "calibration.h"
#include <QtCore>
#include <SDL3/SDL.h>

// SDL's mapping database is indexed by model GUID. Translate user assignments
// on the individual open joystick, without changing a sibling's SDL bindings.
struct ManualMapping {
    enum Kind { Button, Axis, Hat };
    static constexpr int axesBegin=26;
    static_assert(SDL_GAMEPAD_BUTTON_MISC6==25 && SDL_GAMEPAD_AXIS_RIGHT_TRIGGER==5);
    struct Binding {
        Kind kind;
        int index;
        int output;
        int side=0;
        bool reverse=false;
        double value=0;

        double convert(double raw,const QMap<int,RawAxis> &calibration) const {
            if(kind==Hat) return (int(raw)&side)?1.:0.;
            if(kind==Button) return raw;
            auto tuning=calibration.value(index);
            double v=tuning.process(raw);
            if(side) v=std::max(0.,v*side);
            const bool trigger=output>=axesBegin+4;
            if(trigger && !side && !tuning.pedal) v=(v+1)/2;
            if(reverse) v=side || tuning.pedal || trigger ? 1.-v : -v;
            if(output<axesBegin) return v>(value ? .30 : .55) ? 1. : 0.;
            return v;
        }
        double sample(SDL_Joystick *stick) const {
            if(kind==Button) return SDL_GetJoystickButton(stick,index);
            if(kind==Hat) return SDL_GetJoystickHat(stick,index);
            return SDL_GetJoystickAxis(stick,index)/32768.;
        }
    };
    QVector<Binding> entries;
    QJsonObject assignments;
    bool active() const {return !entries.isEmpty();}
    // Validate file syntax before a controller exists. A second pass when
    // the pad is attached checks its physical button, axis and hat counts.
    bool compile(const QJsonObject &map,SDL_Joystick *stick=nullptr) {
        static const QStringList names{"a","b","x","y","back","guide","start","leftstick","rightstick",
            "leftshoulder","rightshoulder","dpup","dpdown","dpleft","dpright","misc1",
            "paddle1","paddle2","paddle3","paddle4","touchpad","misc2","misc3","misc4","misc5","misc6",
            "leftx","lefty","rightx","righty","lefttrigger","righttrigger"};
        static const QRegularExpression syntax(
            R"(\A(?:b(0|[1-9][0-9]{0,2})|([+-]?)a(0|[1-9][0-9]?)(~?)|h([0-7])\.([1248]))\z)");
        if(!map.isEmpty() && (map.size()>names.size() || !map.contains("a") || !map.contains("b"))) return false;
        QVector<Binding> result;
        for(auto it=map.begin();it!=map.end();++it) {
            int output=names.indexOf(it.key());
            auto match=syntax.match(it.value().toString());
            if(output<0 || !match.hasMatch()) return false;
            Binding entry{Button,0,output};
            if(match.hasCaptured(1)) {
                entry.index=match.captured(1).toInt();
                if(entry.index>=128 || (stick && entry.index>=SDL_GetNumJoystickButtons(stick))) return false;
            } else if(match.hasCaptured(3)) {
                entry.kind=Axis;
                entry.index=match.captured(3).toInt();
                if(entry.index>=32 || (stick && entry.index>=SDL_GetNumJoystickAxes(stick))) return false;
                entry.side=match.captured(2)=="-" ? -1 : match.captured(2)=="+" ? 1 : 0;
                entry.reverse=!match.captured(4).isEmpty();
            } else {
                entry.kind=Hat;
                entry.index=match.captured(5).toInt();
                entry.side=match.captured(6).toInt();
                if(stick && entry.index>=SDL_GetNumJoystickHats(stick)) return false;
            }
            for(const auto &prior:std::as_const(result))
                if(prior.kind==entry.kind && prior.index==entry.index &&
                       (!prior.side || !entry.side || prior.side==entry.side)) return false;
            result.append(entry);
        }
        entries=std::move(result);
        assignments=map;
        return true;
    }
    void reset(SDL_Joystick *stick,const QMap<int,RawAxis> &calibration) {
        for(auto &binding:entries) {
            binding.value=0;
            binding.value=binding.convert(binding.sample(stick),calibration);
        }
    }
    bool down(int button) const {
        for(const auto &binding:entries) if(binding.output==button) return binding.value!=0;
        return false;
    }
    template<class Receiver>
    void change(Kind kind,int index,double value,const QMap<int,RawAxis> &calibration,Receiver receive) {
        // Opposite half axes and diagonal hats can change two buttons at once.
        // Release the old direction first, so it cannot form a spurious chord.
        for(int pass=0;pass<2;pass++) for(auto &entry:entries) {
            if(entry.kind!=kind || entry.index!=index) continue;
            const double next=entry.convert(value,calibration);
            if(next==entry.value || (next!=0)!=bool(pass)) continue;
            entry.value=next;
            receive(entry.output,next);
        }
    }
};
