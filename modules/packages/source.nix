# The QML tree of the shell, with the programs it names.
{
  pkgs, lib, iconThemes, capturePython, quickLookPython, shelfPython, voicePython, activityMonitorPython,
  iconMaterialPython, gamingPython, controllerPhotos, controllerManager, fileActions, quickintoshQuery,
  quickintoshCloud, rosaIslandd, spotifyQueueCli, noctaliaLegacyBase, wallpaperEngine, tahoeIconBank,
  workspaceCapture, wineAudio, ...
}:
rec {
  shellNotices = lib.fileset.toSource {
    root = ../quickintosh;
    fileset = lib.fileset.fileFilter (file:
      builtins.match ".*(LICENSE|NOTICE|COPYING|OFL[.]txt).*" file.name != null
      || builtins.elem file.name [ "SOURCES.json" "SOURCES.md" ]
    ) ../quickintosh;
  };
  quickintoshRoot = import ../../shell {
    inherit pkgs;
    # Use the shell source store path for the label. The derivation tracks src separately.
    version = "unstable-${builtins.substring 0 8 (builtins.unsafeDiscardStringContext (baseNameOf "${../../shell}"))}";
    icons = iconThemes;
    notices = shellNotices;
    programs = {
      python = pkgs.python3;
      inherit capturePython quickLookPython shelfPython voicePython activityMonitorPython iconMaterialPython gamingPython;
      inherit controllerPhotos fileActions;
      query = quickintoshQuery;
      cloud = quickintoshCloud;
      controllers = controllerManager;
      islandd = rosaIslandd;
      spicetify = spotifyQueueCli;
      noctalia = "${noctaliaLegacyBase}";
      updateTool = ../../arch/update.py;
      ffmpeg = pkgs.ffmpeg.bin;
      librsvg = pkgs.librsvg;
      utilLinux = pkgs.util-linux.bin;
      rclone = pkgs.rclone;
      fuse = pkgs.fuse3.bin;
      tzdata = pkgs.tzdata;
      xkeyboardConfig = pkgs.xkeyboard_config;
      # Prepared on demand: the shell names the engine without depending on it.
      wallpaperEngine = builtins.unsafeDiscardStringContext wallpaperEngine.outPath;
    };
    gaming = {
      python = "${gamingPython}/bin/python3";
      gio = "${pkgs.glib.bin}/bin/gio";
      toxcore = "${pkgs.libtoxcore}/lib/libtoxcore.so";
    };
    links = {
      "layered-icons/native" = "${tahoeIconBank}/layered-icons/native";
      "layered-icons/bank.json" = "${tahoeIconBank}/layered-icons/bank.json";
      "workspaceoverview/capture" = "${workspaceCapture}/bin/capture";
    } // lib.optionalAttrs (wineAudio != null) {
      "settingsapp/windows/worker32.exe" = "${wineAudio}/bin/worker32.exe";
      "settingsapp/windows/worker64.exe" = "${wineAudio}/bin/worker64.exe";
      "settingsapp/windows/ladspa" = "${wineAudio}/lib/ladspa";
      "settingsapp/windows/wine" = "${pkgs.wineWow64Packages.stable}/bin/wine";
    };
  };
}
