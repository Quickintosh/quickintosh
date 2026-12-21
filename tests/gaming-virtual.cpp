// Test executable only. Never register simulated devices in the production manager.
#define QUICKINTOSH_TEST_DEVICE
#define main controller_entry_point
#include "../modules/quickintosh/controllers/native/main.cpp"
#undef main

int main(int argc, char **argv) {
    QCoreApplication app(argc,argv);
    const QString directory=qEnvironmentVariable("XDG_RUNTIME_DIR");
    const bool ui=app.arguments().contains("--ui");
    if(directory.isEmpty() || (!ui && !qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY"))) return 2;
    const QString home=QDir::homePath();
    const bool testHome=QRegularExpression("^/(tmp|dev/shm)/qi-review-gaming-[a-zA-Z0-9]{8}$").match(home).hasMatch();
    if(ui && (!testHome || QFileInfo(home).canonicalFilePath()!=home || qEnvironmentVariable("WLR_BACKENDS")!="headless" ||
              directory!=home+"/run" || qEnvironmentVariable("WAYLAND_DISPLAY")!="wayland-1")) return 2;
    SDL_SetHint(SDL_HINT_NO_SIGNAL_HANDLERS,"1");
    if(!SDL_Init(SDL_INIT_GAMEPAD)) return 3;
    SDL_VirtualJoystickDesc desc;
    SDL_INIT_INTERFACE(&desc);
    desc.type=SDL_JOYSTICK_TYPE_GAMEPAD;
    desc.naxes=6;
    desc.nbuttons=15;
    desc.name="SDL Virtual Gamepad";
    SDL_VirtualJoystickTouchpadDesc touch[]={{2,{}},{2,{}}};
    SDL_VirtualJoystickSensorDesc sensors[]={{SDL_SENSOR_GYRO,60},{SDL_SENSOR_ACCEL,60}};
    desc.ntouchpads=2;
    desc.touchpads=touch;
    desc.nsensors=2;
    desc.sensors=sensors;
    desc.Rumble=[](void*,Uint16,Uint16){return true;};
    desc.RumbleTriggers=[](void*,Uint16,Uint16){return true;};
    desc.SetLED=[](void*,Uint8,Uint8,Uint8){return true;};
    desc.SetSensorsEnabled=[](void*,bool){return true;};
    QList<SDL_JoystickID> ids;
    SDL_Joystick *stick=nullptr;
    auto attach=[&] {
        auto id=SDL_AttachVirtualJoystick(&desc);
        ids.append(id);
        if(!stick) stick=SDL_OpenJoystick(id);
        return id;
    };
    if(!ui && (!attach() || !stick)) return 4;
    QLockFile lock(directory+(ui?"/qi-pads-wayland-1.lock":"/qi-pads-headless.lock"));
    if(!lock.tryLock()) return 6;
    Manager manager;
    if(!manager.start(directory+(ui?"/qi-pads-wayland-1":"/qi-pads-headless"))) return 5;
    QFileSystemWatcher watch;
    QFile timestamps(directory+"/latency");
    if(ui && app.arguments().contains("--measure") &&
       !timestamps.open(QFile::WriteOnly|QFile::NewOnly|QFile::Unbuffered)) return 7;
    QSocketNotifier commands(STDIN_FILENO,QSocketNotifier::Read);
    commands.setEnabled(!ui);
    auto issue=[&](int command) {
        if(command==EOF) {app.quit();return;}
        if(command=='s' || command=='v') {manager.testSession(command=='s');return;}
        if(command=='+' && ids.size()<4) {attach();manager.testPoll();return;}
        if(command=='-' && ids.size()>1) {SDL_DetachVirtualJoystick(ids.takeLast());manager.testPoll();return;}
        if((command=='N' || command=='J' || command=='I' || command=='T') && ids.size()<4) {
            const auto saved=desc;
            desc.name=command=='N' ? "Nintendo Switch Joy-Con (L)" :
                      command=='J' ? "Nintendo Switch Combined Joy-Cons" :
                      command=='I' ? "InputPlumber Composite" : "Steam Virtual Gamepad";
            if(command=='N') {
                desc.vendor_id=0x057e;
                desc.product_id=0x2006;
            }
            attach();
            desc=saved;
            manager.testPoll();
            return;
        }
        if(command=='r') {
            desc.name="SDL Virtual Wheel";
            desc.type=SDL_JOYSTICK_TYPE_WHEEL;
            desc.nhats=1;
            attach();manager.testPoll();return;
        }
        if(!stick) return;
        // Timing commands leave the SDL event in the normal polling queue.
        if(command=='<' || command=='>' || command=='.') {
            if(command!='.' && timestamps.isOpen()) {
                timestamps.write(QByteArray::number(QDateTime::currentMSecsSinceEpoch())+'\n');
            }
            SDL_SetJoystickVirtualButton(stick,13,command=='<');
            SDL_SetJoystickVirtualButton(stick,14,command=='>');
            // Make each edge visible to SDL, even if the event loop is late.
            // The manager consumes the queued events on its regular timer.
            SDL_UpdateJoysticks();
            return;
        }
        if(command>='0' && command<='9') {
            SDL_Joystick *target=SDL_OpenJoystick(ids.last());
            if(!target) return;
            switch(command) {
            case '0': case '1': SDL_SetJoystickVirtualButton(target,0,command=='1');break;
            case '2': case '3': SDL_SetJoystickVirtualButton(target,1,command=='3');break;
            case '4': case '5': SDL_SetJoystickVirtualHat(target,0,command=='5'?SDL_HAT_UP:SDL_HAT_CENTERED);break;
            case '6': case '7': case '8':
                SDL_SetJoystickVirtualAxis(target,1,command=='6'?0:command=='7'?30000:-30000);break;
            case '9': SDL_SetJoystickVirtualHat(target,0,SDL_HAT_RIGHTUP);break;
            }
            manager.testPoll();
            SDL_CloseJoystick(target);
            return;
        }
        switch(command) {
        case 'B': SDL_SetJoystickVirtualButton(stick,1,true);break;
        case 'C': SDL_SetJoystickVirtualButton(stick,1,false);break;
        case 'Y': SDL_SetJoystickVirtualButton(stick,3,true);break;
        case 'Z': SDL_SetJoystickVirtualButton(stick,3,false);break;
        case 'R': SDL_SetJoystickVirtualButton(stick,10,true);break;
        case 'S': SDL_SetJoystickVirtualButton(stick,10,false);break;
        case 'm': SDL_SetJoystickVirtualAxis(stick,2,26000);break;
        case 'o': SDL_SetJoystickVirtualAxis(stick,2,0);break;
        case 'G': SDL_SetJoystickVirtualButton(stick,5,true);break;
        case 'H': SDL_SetJoystickVirtualButton(stick,5,false);break;
        case 'a': SDL_SetJoystickVirtualButton(stick,0,true);break;
        case 'b': SDL_SetJoystickVirtualButton(stick,0,false);break;
        case 'x': SDL_SetJoystickVirtualButton(stick,2,true);break;
        case 'z': SDL_SetJoystickVirtualButton(stick,2,false);break;
        case 'i': SDL_SetJoystickVirtualAxis(stick,1,-32000);break;
        case 'j': SDL_SetJoystickVirtualAxis(stick,3,24500);break;
        case 'k': SDL_SetJoystickVirtualAxis(stick,3,0);break;
        case 'P': SDL_SetJoystickVirtualAxis(stick,5,30000);break;
        case 'Q': SDL_SetJoystickVirtualAxis(stick,5,-32768);break;
        case 'y': SDL_SetJoystickVirtualAxis(stick,1,32000);break;
        case 'n': SDL_SetJoystickVirtualAxis(stick,1,0);break;
        case 'd': SDL_SetJoystickVirtualButton(stick,12,true);break;
        case 'u': SDL_SetJoystickVirtualButton(stick,12,false);break;
        case 'K': SDL_SetJoystickVirtualTouchpad(stick,1,1,true,.21,.58,.55);break;
        case 'L': SDL_SetJoystickVirtualTouchpad(stick,1,1,false,.21,.58,0);break;
        case 'U': SDL_SetJoystickVirtualTouchpad(stick,0,1,true,.41,.46,.6);break;
        case 'V': SDL_SetJoystickVirtualTouchpad(stick,0,1,true,.41,.85,.6);break;
        case 'W': SDL_SetJoystickVirtualTouchpad(stick,0,1,false,.41,.46,0);break;
        case 'D': SDL_SetJoystickVirtualTouchpad(stick,0,0,false,.12,.6,0);break;
        case 'q': SDL_SetJoystickVirtualTouchpad(stick,0,0,true,.12,.6,.85);break;
        case 'w': SDL_SetJoystickVirtualTouchpad(stick,0,0,true,.78,.6,.85);break;
        case 'e': SDL_SetJoystickVirtualTouchpad(stick,0,0,false,.78,.6,0);break;
        case 'g': {
            const float gyro[]={.1,-2.2,.02};
            SDL_SendJoystickVirtualSensorData(stick,SDL_SENSOR_GYRO,SDL_GetTicksNS(),gyro,3);
            break;
        }
        case 't': {
            SDL_SetJoystickVirtualAxis(stick,0,12000);
            SDL_SetJoystickVirtualAxis(stick,1,-24800);
            SDL_SetJoystickVirtualAxis(stick,4,11000);
            SDL_SetJoystickVirtualTouchpad(stick,0,0,true,.35,.62,.85);
            const float gyro[]={.08,-.02,.04};
            const float accel[]={0,9.81,0};
            SDL_SendJoystickVirtualSensorData(stick,SDL_SENSOR_GYRO,SDL_GetTicksNS(),gyro,3);
            SDL_SendJoystickVirtualSensorData(stick,SDL_SENSOR_ACCEL,SDL_GetTicksNS(),accel,3);
            break;
        }
        }
        manager.testPoll();
    };
    QFile fixture;
    if(ui) {
        fixture.setFileName(directory+"/fixture");
        if(!fixture.open(QFile::ReadOnly) || !watch.addPath(fixture.fileName())) return 7;
        // One append can trigger several inotify events. Read each command once.
        QObject::connect(&watch,&QFileSystemWatcher::fileChanged,[&] {
            while(fixture.bytesAvailable()>0) {
                const auto command=fixture.readLine(64).trimmed();
                if(command.size()==1) issue(command[0]);
            }
        });
    }
    QObject::connect(&commands,&QSocketNotifier::activated,[&]{
        unsigned char code;
        issue(::read(STDIN_FILENO,&code,1)==1?code:EOF);
    });
    puts("ready");
    fflush(stdout);
    const int result=app.exec();
    if(stick) SDL_CloseJoystick(stick);
    return result;
}
