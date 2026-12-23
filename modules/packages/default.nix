# Every package of the desktop, by name. Each file takes the packages it needs as arguments.
# home: the home folder of the user who receives the desktop.
{ pkgs, lib, home, storePkgs, enginePkgs, caelestia-shell, noctalia-legacy-src, rosa-src, eqsh-src }:
let
  system = pkgs.stdenv.hostPlatform.system;
  iconThemes = ../../upstream/quickintosh/assets/icons_desktop;
  fonts = ../../shell/src/assets/fonts;
  shellFiles = folder: files: lib.fileset.toSource {
    root = folder;
    fileset = lib.fileset.unions (map (lib.path.append folder) files);
  };
  load = file: import file (packages // {
    inherit pkgs lib home iconThemes fonts shellFiles caelestia-shell noctalia-legacy-src rosa-src eqsh-src;
  });
  # The names are spelled out so that the files can use each other's packages.
  packages = {
    capturePython = pkgs.python3.withPackages (p: [ p.pillow ]);
    quickLookPython = pkgs.python3.withPackages (p: [ p.pillow p.pygobject3 ]);
    shelfPython = pkgs.python3.withPackages (p: [ p.pillow p.pygobject3 p.holidays p.icalendar p.pymupdf p.rembg p.onnxruntime ]);
    voicePython = pkgs.python3.withPackages (p: [ p.websockets ]);
    activityMonitorPython = pkgs.python3.withPackages (ps: [ ps.pyside6 ps.psutil ps.pygobject3 ]);
    iconMaterialPython = pkgs.python3.withPackages (p: [ p.pillow p.numpy ]);
    gamingPython = pkgs.python3.withPackages (p: [ p.pyyaml p.jeepney p.pillow p.pygobject3 p.mutagen p.qrcode ]);
    quickintoshQs = (caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; }).withModules [ pkgs.qt6.qtimageformats caelestia-shell.inputs.m3shapes.packages.${system}.default ];
    quickintoshWindowGlass = pkgs.callPackage ../quickintosh/compositor/hyprglass.nix {};
    quickintoshWindowFrames = pkgs.callPackage ../quickintosh/window-manager/frame.nix { inherit (packages) tahoeGtk; };
    quickintoshGeometry = pkgs.callPackage ../quickintosh/rendering/geometry {};
    quickintoshRendering = pkgs.callPackage ../quickintosh/rendering/native {};
    quickintoshAnima = pkgs.callPackage ../quickintosh/live-backdrop/anima {};
    wallpaperEngine = import ../../packages/wallpaper-engine/engine.nix { pkgs = enginePkgs; };
    gamingStream = import ../quickintosh/gaming/cloud { inherit pkgs; };
    controllerManager = import ../quickintosh/controllers/native { inherit pkgs; };
    spotifyQueueCli = import ../quickintosh/island-shelf/spicetify.nix { inherit pkgs; };
    tahoeGtk = import ../quickintosh/tahoe-theme.nix { inherit pkgs; };
    appleEmojiFont = import ../quickintosh/emoji/font.nix { inherit pkgs; };
    appStore = import ../quickintosh/app-store { inherit pkgs storePkgs; };
    wineAudio = if system == "x86_64-linux" then import ../quickintosh/sound-polish/windows { inherit pkgs; } else null;
    inherit (load ./native.nix)
      workspaceCapture gamingTV rosaIslandd rosaTools quickintoshQuery;
    inherit (load ./themes.nix)
      tahoeIconBank tahoeIcons sfFonts desktopProfile;
    inherit (load ./finder.nix)
      finderNautilus finderThemeLive fileActions finder finderDesktop riceFileManager quickLookOpener
      quickLookDesktop;
    inherit (load ./source.nix)
      quickintoshRoot;
    inherit (load ./shell.nix)
      quickintoshShellPackage quickintoshPackage;
    inherit (load ./apps.nix)
      controllerPhotos shelfJobRunner shelfMcp calculatorLauncher calculatorDesktop wallpaperBenchmark
      quickGamingDesktop activityMonitor activityMonitorDesktop quickintoshCloud quickintoshClose;
    inherit (load ./intelligence.nix)
      intelligenceTunnelRuntime intelligenceAgentBrowser intelligenceWebRuntime intelligencePopup intelligence
      musicRecognition;
    inherit (load ./shells.nix)
      caelestiaPackage caelestiaCli noctaliaLegacyBase noctaliaLegacyPackage eqshPackage shellManifest riceShell
      riceManager shellDefaults cliDefaults;
  };
in packages
