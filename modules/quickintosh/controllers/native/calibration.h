#pragma once
#include <array>
#include <cmath>
#include <algorithm>
#include <QJsonArray>
#include <QJsonObject>

struct Response {
    int inner = 0, outer = 0, gain = 100, noise = 0;
    bool radial = false, exponential = false, invertX = false, invertY = false;
    std::array<int, 3> points{25,50,75};
    bool custom = false;

    QJsonObject json() const {
        return {{"inner",inner},{"outer",outer},{"gain",gain},{"noise",noise},
                {"radial",radial},{"exponential",exponential},{"invertX",invertX},
                {"invertY",invertY},{"custom",custom},{"points",QJsonArray{points[0],points[1],points[2]}}};
    }
    bool parse(const QJsonObject &o) {
        inner=o["inner"].toInt(-1);
        outer=o["outer"].toInt(-1);
        gain=o["gain"].toInt(-1);
        noise=o["noise"].toInt(-1);
        if (o.size()!=10 || inner<0 || inner>40 || outer<0 || outer>30 || gain<50 || gain>200 ||
            noise<0 || noise>10 || !o["radial"].isBool() || !o["exponential"].isBool() ||
            !o["invertX"].isBool() || !o["invertY"].isBool() || !o["custom"].isBool()) return false;
        auto values=o["points"].toArray();
        if(values.size()!=3) return false;
        for(int i=0;i<3;i++) {
            points[i]=values[i].toInt(-1);
            if(points[i]<(i?points[i-1]:0) || points[i]>100) return false;
        }
        radial=o["radial"].toBool();
        exponential=o["exponential"].toBool();
        custom=o["custom"].toBool();
        invertX=o["invertX"].toBool();
        invertY=o["invertY"].toBool();
        return true;
    }
    double curve(double value) const {
        double t=std::clamp((std::abs(value)*100-inner)/(100-inner-outer),0.,1.);
        if(custom) {
            const int index=std::min(3,int(t*4));
            const double low=index?points[index-1]:0.;
            const double high=index<3?points[index]:100.;
            t=std::lerp(low,high,t*4-index)/100.;
        } else if(exponential) t*=t;
        return std::copysign(std::min(1.,t*gain/100),value);
    }
};

struct Calibration : Response {
    std::array<double, 6> center{};
    std::array<double, 6> reach{1,1,1,1,1,1};
    bool right = false;
    bool independent = false;
    std::array<Response,4> tuning{};
    QJsonObject json() const {
        QJsonArray c,r;
        for(int i=0;i<6;++i) { c.append(center[i]); r.append(reach[i]); }
        QJsonObject result{{"center",c},{"reach",r},{"inner",inner},{"outer",outer},{"gain",gain},
                           {"radial",radial},{"exponential",exponential},{"right",right}};
        if(independent) {
            QJsonArray opts;
            for(const auto &response:tuning) opts.append(response.json());
            result["tuning"]=opts;
        }
        return result;
    }
    bool parse(const QJsonObject &o) {
        Calibration validated;
        auto c=o["center"].toArray(), r=o["reach"].toArray();
        if (o.size()!=(o.contains("tuning")?9:8) || c.size()!=6 || r.size()!=6) return false;
        for(int i=0;i<6;++i) {
            validated.center[i]=c[i].toDouble(9);
            validated.reach[i]=r[i].toDouble(0);
            if(!std::isfinite(validated.center[i]) || !std::isfinite(validated.reach[i]) ||
               std::abs(validated.center[i])>.3 || validated.reach[i]<.45 || validated.reach[i]>1.3)
                return false;
        }
        validated.inner=o["inner"].toInt(-1);
        validated.outer=o["outer"].toInt(-1);
        validated.gain=o["gain"].toInt(-1);
        if (validated.inner<0 || validated.inner>40 || validated.outer<0 || validated.outer>30 ||
            validated.gain<50 || validated.gain>200 || !o["radial"].isBool() ||
            !o["exponential"].isBool() || !o["right"].isBool()) return false;
        validated.radial=o["radial"].toBool();
        validated.exponential=o["exponential"].toBool();
        validated.right=o["right"].toBool();
        if(o.contains("tuning")) {
            auto opts=o["tuning"].toArray();
            if(opts.size()!=4) return false;
            for(int i=0;i<4;i++) if(!validated.tuning[i].parse(opts[i].toObject())) return false;
            validated.independent=true;
        }
        *this=validated;
        return true;
    }
    const Response &forAxis(int axis) const {
        return independent ? tuning[axis<4?axis/2:axis-2] : static_cast<const Response&>(*this);
    }
    std::array<double,6> process(std::array<double,6> raw, bool invert,
                                 std::array<double,6> *previous=nullptr) const {
        for(int i=0;i<6;++i) {
            raw[i]=(raw[i]-center[i])/reach[i];
            if(previous) {
                const double floor=forAxis(i).noise/100.;
                if(std::abs(raw[i])<=floor) raw[i]=0;
                else if(std::abs(raw[i]-(*previous)[i])<floor) raw[i]=(*previous)[i];
                (*previous)[i]=raw[i];
            }
        }
        for(int i=0;i<4;i+=2) {
            const auto &options=forAxis(i);
            if(options.radial) {
                const double magnitude=std::hypot(raw[i],raw[i+1]);
                const double factor=magnitude>0 ? options.curve(magnitude)/magnitude : 0;
                raw[i]*=factor;
                raw[i+1]*=factor;
            } else {
                raw[i]=options.curve(raw[i]);
                raw[i+1]=options.curve(raw[i+1]);
            }
            if(options.invertX) raw[i]*=-1;
            if(invert!=options.invertY) raw[i+1]*=-1;
        }
        for(int i=4;i<6;++i) raw[i]=std::max(0.,forAxis(i).curve(raw[i]));
        return raw;
    }
};

// Raw joystick inputs can be signed, centred or unipolar, and the ordering is
// device-specific. Keep this transform separate from the six SDL gamepad axes.
struct RawAxis {
    double low=-1,center=0,high=1;
    bool pedal=false,invert=false;
    int deadzone=0;
    bool parse(const QJsonObject &item) {
        if(item.size()!=6 || !item["invert"].isBool() || !item["pedal"].isBool()) return false;
        low=item["low"].toDouble(-2);
        center=item["center"].toDouble(-2);
        high=item["high"].toDouble(-2);
        deadzone=item["deadzone"].toInt(-1);
        pedal=item["pedal"].toBool();
        invert=item["invert"].toBool();
        return std::isfinite(low) && std::isfinite(high) && std::isfinite(center) &&
               low>=-1 && high<=1 && center>=low && center<=high && high-low>=.15 &&
               (pedal || (center-low>=.075 && high-center>=.075)) && deadzone>=0 && deadzone<=40;
    }
    double process(double value) const {
        value=std::clamp(value,low,high);
        const double normal=pedal ? (value-low)/(high-low) :
            (value-center)/(value<center?center-low:high-center);
        const double directed=invert ? (pedal?1.-normal:-normal) : normal;
        const double limit=deadzone/100.;
        return std::copysign(std::clamp((std::abs(directed)-limit)/(1.-limit),0.,1.),directed);
    }
};
