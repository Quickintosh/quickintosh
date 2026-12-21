// Use an isolated replica of the kernel LED class. No hardware writes.
#define QUICKINTOSH_TEST_DEVICE
#include "../modules/quickintosh/controllers/native/lighting.h"
#include <sys/wait.h>
#include <cassert>
#include <csignal>

int main() {
    using Indicators=LightSession::Indicators;
    QTemporaryDir tree;
    assert(tree.isValid());
    const auto path=tree.path();
    const auto rgb=path+"/input5:rgb:indicator";
    const auto one=path+"/5:green:player-1";
    const auto two=path+"/5:green:player-2";
    auto get=[](QString path) {
        QFile file(path);
        assert(file.open(QIODevice::ReadOnly));
        return file.readAll().trimmed();
    };
    auto put=[](QString path,QByteArray text) {
        QFile file(path);
        assert(file.open(QIODevice::WriteOnly));
        assert(file.write(text)==text.size());
    };
    for(auto folder:{rgb,one,two}) {
        assert(QDir().mkpath(folder));
        put(folder+"/max_brightness",folder==rgb?"255":"1");
        put(folder+"/brightness",folder==rgb?"193":folder==one?"1":"0");
        put(folder+"/trigger","[none] heartbeat");
    }
    put(rgb+"/multi_index","blue red green");
    put(rgb+"/multi_intensity","90 80 70");
    const auto playerNumbers=LightSession::playerNumbers(LightSession::available(path,false));
    assert(playerNumbers.size()==2 && playerNumbers.contains(1) && playerNumbers.contains(2));
    assert(!playerNumbers.contains(3));
    assert(LightSession::playerNumbers({one,one}).isEmpty());
    assert(LightSession::playerNumbers({two}).contains(2));
    // A player without a numbered lamp may still use the RGB light.
    {
        LightSession control;
        const auto request=playerNumbers.contains(3)?Indicators::Player:Indicators::Keep;
        assert(control.apply(path,"#010203",50,3,true,request));
        assert(get(rgb+"/brightness")=="128");
        assert(get(one+"/brightness")=="1" && get(two+"/brightness")=="0");
    }
    {
        LightSession control;
        assert(control.apply(path,"#010203",50,2,true,Indicators::Player));
        assert(get(rgb+"/multi_intensity")=="3 1 2");
        assert(get(rgb+"/brightness")=="128");
        assert(get(one+"/brightness")=="0" && get(two+"/brightness")=="1");
    }
    assert(get(rgb+"/multi_intensity")=="90 80 70" && get(rgb+"/brightness")=="193");
    assert(get(one+"/brightness")=="1" && get(two+"/brightness")=="0");
    {
        LightSession control;
        assert(control.apply(path,"#fffc03",20,2,true,Indicators::Keep));
        put(rgb+"/brightness","131");
    }
    assert(get(rgb+"/brightness")=="131");
    put(rgb+"/trigger","none [heartbeat]");
    {
        LightSession control;
        assert(!control.apply(path,"#fffc03",20,2,true,Indicators::Keep));
    }
    put(rgb+"/trigger","[none] heartbeat");
    {
        LightSession control;
        assert(!control.apply(path,"#fffc03",20,3,true,Indicators::Player));
        assert(get(rgb+"/brightness")=="131");
    }
    {
        LightSession control;
        assert(control.apply(path,"#fffc03",20,3,true,Indicators::Off));
        assert(get(one+"/brightness")=="0" && get(two+"/brightness")=="0");
    }
    assert(get(one+"/brightness")=="1");
    put(rgb+"/trigger","none [heartbeat]");
    {
        LightSession control;
        assert(!control.apply(path,"#fffc03",20,2,true,Indicators::Player));
        assert(get(one+"/brightness")=="1" && get(two+"/brightness")=="0");
    }
    {
        LightSession control;
        assert(control.apply(path,"#fffc03",20,2,false,Indicators::Player));
        assert(get(two+"/brightness")=="1" && get(rgb+"/brightness")=="131");
    }
    put(rgb+"/trigger","[none] heartbeat");
    // Exercise the exact EOF recovery condition produced by a dead manager.
    int request[2], response[2];
    assert(pipe(request)==0 && pipe(response)==0);
    pid_t child=fork();
    assert(child>=0);
    if(!child) {
        close(request[1]);
        close(response[0]);
        {
            LightSession led;
            assert(led.apply(path,"#000000",0,1,true,Indicators::Keep));
            assert(write(response[1],"y",1)==1);
            char value;
            assert(read(request[0],&value,1)==0);
        }
        _exit(0);
    }
    close(request[0]);
    close(response[1]);
    char value;
    assert(read(response[0],&value,1)==1 && get(rgb+"/brightness")=="0");
    close(request[1]);
    int status=0;
    assert(waitpid(child,&status,0)==child && status==0);
    assert(get(rgb+"/brightness")=="131" && get(rgb+"/multi_intensity")=="90 80 70");
    puts("PASS RGB, channel order, player lights, trigger, restoration, external changes and EOF recovery");
}
