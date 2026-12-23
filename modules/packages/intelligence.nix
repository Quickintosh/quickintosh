# The assistant and music recognition.
{ pkgs, lib, activityMonitorPython, quickintoshRoot, ... }:
rec {
  intelligenceTunnelRuntime = import ../quickintosh/intelligence/tunnel-runtime.nix { inherit pkgs; };
  intelligenceAgentBrowser = pkgs.writeShellScript "quickintosh-agent-browser" ''
    exec ${pkgs.chromium}/bin/chromium --ozone-platform=wayland "$@"
  '';
  intelligenceWebRuntime = import ../quickintosh/intelligence/upstream-runtime.nix { inherit pkgs; };
  intelligencePopup = import ../quickintosh/intelligence/popup.nix { inherit pkgs; };
  musicRecognitionPython = import ../quickintosh/intelligence/shazamio.nix { inherit pkgs; };
  # For the assistant itself and for the shell, which draws its window.
  intelligenceEnvironment = ''
    export QTWEBENGINEPROCESS_PATH=${pkgs.qt6.qtwebengine}/libexec/QtWebEngineProcess
    export QUICKINTOSH_INTELLIGENCE_NODE=${pkgs.nodejs_24}/bin/node
    export QUICKINTOSH_INTELLIGENCE_PYTHON=${activityMonitorPython}/bin/python3
    export QUICKINTOSH_TUNNEL_CLIENT=${intelligenceTunnelRuntime}/bin/tunnel-client
    export QUICKINTOSH_WEB_TUNNEL=${intelligenceWebRuntime}/bin/quickintosh-web-tunnel
    export QUICKINTOSH_WEB_CATALOG=${intelligenceWebRuntime}/bin/quickintosh-web-catalog
    export QUICKINTOSH_WEB_RUNTIME=${intelligenceWebRuntime}/bin/quickintosh-web-runtime
    export QUICKINTOSH_AGENT_CHROMIUM=${intelligenceAgentBrowser}
    export QUICKINTOSH_PRIVATE_COMPOSITOR=${pkgs.sway-unwrapped}/bin/sway
    export QUICKINTOSH_DOTOOL=${pkgs.dotool}/bin/dotool
    export QUICKINTOSH_CODEX=${pkgs.codex}/bin/codex
    export QUICKINTOSH_INTELIGENCE_POPUP=${intelligencePopup}/lib/libquickintosh-inteligence-popup.so
    export QUICKINTOSH_INTELIGENCE_QML_IMPORTS="${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtwebengine qtwebchannel ])}"
    export QT_PLUGIN_PATH="${pkgs.kdePackages.layer-shell-qt}/lib/qt-6/plugins:''${QT_PLUGIN_PATH:-}"'';
  intelligence = pkgs.writeShellApplication {
    name = "quickintosh-intelligence";
    runtimeInputs = [ pkgs.nodejs_24 pkgs.codex pkgs.xdg-utils pkgs.pulseaudio pkgs.pipewire ];
    text = ''
      ${intelligenceEnvironment}
      exec ${activityMonitorPython}/bin/python3 -S ${quickintoshRoot}/intelligence/control.py "$@"
    '';
  };
  musicRecognition = pkgs.writeShellApplication {
    name = "quickintosh-recognize-music";
    runtimeInputs = [ intelligence pkgs.pulseaudio pkgs.libnotify pkgs.xdg-utils ];
    text = ''
      exec ${musicRecognitionPython}/bin/python3 ${quickintoshRoot}/intelligence/recognize_music.py "$@"
    '';
  };
}
