# Independent of the running desktop. The virtual SDL device is linked only into
# this test tool and is never included in the session or in the Arch bundle.
{ pkgs, quickintoshControllers, quickintoshGamingPython, quickintoshGamingStream, quickintoshSource }:
let
  inherit (pkgs) lib;
  sources = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      (lib.fileset.fileFilter
        (f: builtins.match "(test_gam(e_.*|ing)|gaming-.*|check_gaming_source)\\.py" f.name != null)
        ../tests)
      ../tests/controller-layouts.cjs
      ../tests/fixtures/controllers
      ../tests/gaming-xbox-session.cjs
      ../tests/test_display_transactions.py
      ../tests/tst_AccessoryPower.qml
      ../tests/tst_ControllerTimer.qml
      ../tests/tst_ControllerTravel.qml
      ../tests/tst_SpatialFocus.qml
      ../tools/controller_profiles.py
      ../tools/controller_report.py
      ../modules/quickintosh/controllers
      ../modules/quickintosh/gaming
      ../shell/src/PadGeometry.js
      ../shell/src/ControllerTravel.qml
      ../shell/src/SpatialFocus.qml
      ../shell/src/services/BatterySources.js
      ../shell/src/services/Controllers.qml
      ../shell/src/services/ControllerPhotos.qml
      ../shell/src/services/ControllerTimer.qml
      ../shell/src/island-shelf/media_queue.py
      ../shell/src/tahoedock/app_catalog.py
      ../shell/src/tahoedock/app_identity.py
      ../shell/src/tahoedock/controller_files.py
      ../shell/src/tahoedock/plumber.py
      ../shell/src/tools/display-manager.py
      ../shell/src/tools/first_use.py
      ../shell/src/ui/settings/pages/MonitorsPage.qml
    ];
  };
  tools = pkgs.stdenv.mkDerivation {
    pname = "quickintosh-controller-test-tools";
    version = "1";
    src = lib.fileset.toSource {
      root = ../.;
      fileset = lib.fileset.unions [
        ../modules/quickintosh/controllers/native
        ../tests/gaming-virtual.cpp
        ../tests/gaming-lighting.cpp
      ];
    };
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = with pkgs; [ qt6.qtbase sdl3 systemd libevdev ];
    dontWrapQtApps = true;
    buildPhase = ''
      for name in virtual lighting; do
        $CXX -std=c++20 -Wall -Wextra -UNDEBUG -pthread tests/gaming-$name.cpp \
          -o gaming-$name $(pkg-config --cflags --libs Qt6Network sdl3 libudev libevdev libsystemd)
      done
    '';
    installPhase = ''
      install -Dt "$out/bin" -m755 gaming-virtual gaming-lighting
    '';
  };
  isolate = ''
    set -euo pipefail
    export HOME=$(mktemp -d)
    export XDG_RUNTIME_DIR=$(mktemp -d)
    export DBUS_SYSTEM_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/no-system"
    export PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8
    unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS
    cd ${sources}
  '';
in {
  inherit tools;
  tests = pkgs.runCommand "quickintosh-gaming-tests" {
    nativeBuildInputs = [ quickintoshGamingPython pkgs.nodejs_24 pkgs.dbus pkgs.aria2 pkgs.mpv pkgs.ffmpeg ];
  } ''
    ${isolate}
    export QUICKINTOSH_CONTROLLERS=${quickintoshControllers}/bin/quickintosh-controllers
    export GI_TYPELIB_PATH=${pkgs.glib.out}/lib/girepository-1.0
    export QI_MUSIC_TEST=private QI_TRANSFER_LOCAL=1 QI_TOX_LIB=${pkgs.libtoxcore}/lib/libtoxcore.so
    for cmd in mpv aria2c ffmpeg ffprobe; do command -v "$cmd"; done
    test -s "$QI_TOX_LIB"
    test -s ${quickintoshControllers}/share/licenses/SDL_GameControllerDB/LICENSE
    test "$(grep -c ',platform:Linux,' ${quickintoshControllers}/share/quickintosh/gamecontrollerdb.txt)" -eq 754
    node tests/controller-layouts.cjs
    node tests/gaming-xbox-session.cjs ${quickintoshGamingStream.xbox}
    export QI_GFN_CORE=${quickintoshGamingStream.core}/bin/opennow-core
    export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
    export QT_PLUGIN_PATH=${pkgs.qt6.qtbase}/lib/qt-6/plugins
    export QML_IMPORT_PATH=${pkgs.qt6.qtdeclarative}/lib/qt-6/qml
    for item in AccessoryPower ControllerTimer ControllerTravel SpatialFocus; do
      ${pkgs.qt6.qtdeclarative}/bin/qmltestrunner -input "tests/tst_$item.qml"
    done
    ${tools}/bin/gaming-lighting
    for suite in virtual routing manual setup joycons guide; do
      echo "Testing $suite"
      timeout 120 python3 "tests/gaming-$suite.py" ${tools}/bin/gaming-virtual
    done
    # The sandbox has no system D-Bus configuration. Start private buses
    # without service activation or references to the user's session.
    export QI_BUS_CONFIG="$TMPDIR/quickgaming-session.conf"
    cat > "$QI_BUS_CONFIG" <<EOF
    <busconfig>
      <type>session</type>
      <listen>unix:tmpdir=$TMPDIR</listen>
      <auth>EXTERNAL</auth>
      <policy context="default">
        <allow send_destination="*"/>
        <allow receive_sender="*"/>
        <allow own="*"/>
      </policy>
    </busconfig>
    EOF
    timeout 60 python3 tests/gaming-plumber.py
    cd tests
    timeout 240 dbus-run-session --config-file="$QI_BUS_CONFIG" -- python3 -m unittest -v test_gaming test_game_runners \
      test_game_capture test_game_transfers test_game_music test_game_social test_game_network test_game_streaming test_game_tv test_display_transactions
    touch "$out"
  '';
  shell = pkgs.runCommand "quickintosh-gaming-integration" {
    nativeBuildInputs = [ quickintoshGamingPython ];
  } ''
    ${isolate}
    test "$(python3 tests/check_gaming_source.py ${quickintoshSource})" = \
         "${quickintoshControllers}/bin/quickintosh-controllers"
    python3 tests/gaming-launch.py ${quickintoshSource}
    touch "$out"
  '';
}
