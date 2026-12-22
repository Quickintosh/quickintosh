{
  caelestia-shell,
  config,
  lib,
  noctalia-legacy-src,
  quickintosh-src,
  rosa-src,
  eqsh-src,
  storePkgs,
  enginePkgs,
  pkgs,
  ...
}:
let
  supportsWineAudio = pkgs.stdenv.hostPlatform.system == "x86_64-linux";
  wineAudio = import ./quickintosh/sound-polish/windows { inherit pkgs; };
  # Keep notices with the assembled shell, including those for nested artwork.
  shellNotices = lib.fileset.toSource {
    root = ./quickintosh;
    fileset = lib.fileset.fileFilter (file:
      builtins.match ".*(LICENSE|NOTICE|COPYING|OFL[.]txt).*" file.name != null
      || builtins.elem file.name [ "Rickky-MIT.txt" "SOURCES.json" "SOURCES.md" ]
    ) ./quickintosh;
  };
  workspaceCapture = pkgs.runCommand "quickintosh-workspace-capture" {
    nativeBuildInputs = [ pkgs.stdenv.cc pkgs.pkg-config pkgs.wayland-scanner ];
    buildInputs = [ pkgs.wayland pkgs.glib pkgs.cairo ];
  } ''
    cp ${./quickintosh/workspace-overview}/{scene.c,workspace.xml,build.sh} .
    protocols=${pkgs.wayland-protocols}/share/wayland-protocols bash build.sh
    install -Dm755 capture $out/bin/capture
  '';
  gamingPython = pkgs.python3.withPackages (p: [ p.pyyaml p.jeepney p.pillow p.pygobject3 p.mutagen p.qrcode ]);
  gamingTV = pkgs.sunshine.overrideAttrs (old: {
    patches = (old.patches or []) ++ [ ./quickintosh/gaming/sunshine-idle.patch ];
  });
  gamingStream = import ./quickintosh/gaming/cloud { inherit pkgs; };
  controllerPhotos = pkgs.writeShellApplication {
    name = "quickintosh-controller-photos";
    runtimeInputs = [ pkgs.imagemagick ];
    text = ''
      exec ${iconMaterialPython}/bin/python3 ${./quickintosh/controllers/photos}/prepare.py "$@"
    '';
  };
  controllerManager = import ./quickintosh/controllers/native { inherit pkgs; };
  finderNautilus = pkgs.nautilus.overrideAttrs (old: {
    patches = (old.patches or [ ]) ++ [ ./quickintosh/finder/local-drag-move.patch ./quickintosh/finder/recent-trash.patch ./quickintosh/finder/locale-native.patch ./quickintosh/finder/favorites.patch ];
    postPatch = (old.postPatch or "") + ''
      cp ${./quickintosh/finder/locale-native.c} src/locale-native.c
      cp ${./quickintosh/finder/locale-native.h} src/locale-native.h
      cp ${./quickintosh/finder/locale-window.inc} src/locale-window.inc
      cp ${./quickintosh/finder/locale-slot.inc} src/locale-slot.inc
      cp ${./quickintosh/finder/locale-view.inc} src/locale-view.inc
      cp ${./quickintosh/finder/locale-query.inc} src/locale-query.inc
      ${pkgs.python3}/bin/python3 ${./quickintosh/file-menu}/finder.py
    '';
  });
  spotifyQueueCli = import ./quickintosh/island-shelf/spicetify.nix { inherit pkgs; };
  riceUser = config.quickintosh.user;
  riceHome = config.users.users.${riceUser}.home;
  system = pkgs.stdenv.hostPlatform.system;
  caelestiaPackage = caelestia-shell.packages.${system}.with-cli.override {
    hyprland = pkgs.hyprland;
  };
  caelestiaCli = caelestia-shell.inputs.caelestia-cli.packages.${system}.default;
  noctaliaLegacyRevision = builtins.substring 0 8 (noctalia-legacy-src.rev or "a08ff361");
  noctaliaLegacyVersion = "4.7.7+legacy.${noctaliaLegacyRevision}";
  noctaliaLegacyBase = noctalia-legacy-src.packages.${system}.default;
  noctaliaLegacyPackage =
    (pkgs.writeShellApplication {
      name = "noctalia-legacy";
      runtimeInputs = [ noctaliaLegacyBase ];
      text = ''
        export NOCTALIA_CONFIG_DIR="''${NOCTALIA_CONFIG_DIR:-${riceHome}/.config/noctalia-legacy}"
        export NOCTALIA_CACHE_DIR="''${NOCTALIA_CACHE_DIR:-${riceHome}/.cache/noctalia-legacy}"
        exec ${noctaliaLegacyBase}/bin/noctalia-shell "$@"
      '';
    }).overrideAttrs
      {
        pname = "noctalia-legacy";
        version = noctaliaLegacyVersion;
        meta = {
          description = "Noctalia v4 legacy desktop shell built with Quickshell";
          license = lib.licenses.mit;
          mainProgram = "noctalia-legacy";
          platforms = lib.platforms.linux;
        };
      };
  quickintoshQs = (caelestia-shell.inputs.quickshell.packages.${system}.default.override { withX11 = false; withI3 = false; }).withModules [ pkgs.qt6.qtimageformats caelestia-shell.inputs.m3shapes.packages.${system}.default ];
  appleEmojiFont = import ./quickintosh/emoji/font.nix { inherit pkgs; };
  capturePython = pkgs.python3.withPackages (p: [ p.pillow ]);
  shelfPython = pkgs.python3.withPackages (p: [ p.pillow p.pygobject3 p.holidays p.icalendar p.pymupdf p.rembg p.onnxruntime ]);
  quickLookPython = pkgs.python3.withPackages (p: [ p.pillow p.pygobject3 ]);
  voicePython = pkgs.python3.withPackages (p: [ p.websockets ]);
  rosaIslandd = pkgs.rustPlatform.buildRustPackage {
    pname = "rosa-islandd";
    version = "0.1.0-${builtins.substring 0 8 rosa-src.rev}";
    src = rosa-src + "/src/islandd";
    cargoLock.lockFile = rosa-src + "/src/islandd/Cargo.lock";
    patches = [ ./quickintosh/islandd-downloads.patch ./quickintosh/islandd-nvidia.patch ];
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = [ pkgs.dbus pkgs.libpulseaudio ];
  };
  rosaTools = pkgs.runCommand "rosa-island-tools" { } ''
    mkdir -p $out/bin
    cp ${rosa-src}/bin/hyprdo $out/bin/hyprdo
    chmod +x $out/bin/hyprdo
    patchShebangs $out/bin
  '';
  tahoeGtk = import ./quickintosh/tahoe-theme.nix { inherit pkgs; };
  iconMaterialPython = pkgs.python3.withPackages (p: [ p.pillow p.numpy ]);
  tahoeDesignIcons = pkgs.fetchzip {
    extension = "tar.gz";
    url = "https://codeload.github.com/MiaowCham/macOS_Tahoe_Themes_for_MDF/tar.gz/48c6a0aaaca1c6023790815842f1c0e3ddb779dc";
    sha256 = "1a8qnvcad35jn1y04p6c8cmwb7ma1gwrhx3kgyzcvm15c6yd2wkb";
  };
  tahoeLinuxIcons = pkgs.fetchzip {
    extension = "tar.gz";
    url = "https://codeload.github.com/Scrimas/MacOS-Like/tar.gz/838dfd392b24d2e5886b6618bee63f84328baa52";
    sha256 = "1k78lciq9p6zf5ybf308cjxm71vvwirysqac8wdz92ms76kb20h8";
  };
  tahoeIconBank = pkgs.runCommand "quickintosh-native-icon-bank" {} ''
    mkdir -p $out/layered-icons
    ${pkgs.python3}/bin/python3 ${./quickintosh/layered-icons/bank.py} $out ${tahoeDesignIcons} ${tahoeLinuxIcons} ${pkgs.librsvg}/bin/rsvg-convert ${./quickintosh/layered-icons/artwork/discord-canary.png}
  '';
  tahoeIcons = pkgs.runCommand "quickintosh-tahoe-icons" {} ''
    mkdir -p $out/share/icons
    for theme in ${quickintosh-src}/assets/icons_desktop/MacTahoe*; do
      ln -s "$theme" "$out/share/icons/$(basename "$theme")"
    done
  '';
  desktopProfileSource = pkgs.runCommand "quickintosh-desktop-profile-source" {} ''
    mkdir -p $out/quicklook
    cp ${./quickintosh/desktop-profile.py} $out/desktop-profile.py
    cp ${./quickintosh/wallpaper_theme.py} $out/wallpaper_theme.py
    cp ${./quickintosh/font_preferences.py} $out/font_preferences.py
    cp ${./quickintosh/finder-glass.css} $out/finder-glass.css
    cp ${./quickintosh/app-store/app-store.css} $out/app-store.css
    cp ${./quickintosh/quicklook/mime_types.py} $out/quicklook/mime_types.py
  '';
  desktopProfile = pkgs.writeShellApplication {
    name = "quickintosh-desktop-profile";
    runtimeInputs = [ quickLookPython pkgs.glib pkgs.gsettings-desktop-schemas ];
    text = ''
      export GIO_EXTRA_MODULES="${pkgs.dconf.lib}/lib/gio/modules''${GIO_EXTRA_MODULES:+:$GIO_EXTRA_MODULES}"
      export XDG_DATA_DIRS="${finderNautilus}/share/gsettings-schemas/${finderNautilus.name}:${pkgs.nemo}/share/gsettings-schemas/${pkgs.nemo.name}:${pkgs.gsettings-desktop-schemas}/share/gsettings-schemas/${pkgs.gsettings-desktop-schemas.name}:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
      action="''${1:-enter}"
      shift || true
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      exec python3 ${desktopProfileSource}/desktop-profile.py "$action" ${tahoeGtk} ${tahoeIcons} "$@"
    '';
  };
  quickLookOpener = pkgs.writeShellApplication {
    name = "quickintosh-quicklook";
    runtimeInputs = [ quickLookPython pkgs.libnotify ];
    text = ''
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      export GIO_EXTRA_MODULES="${pkgs.gvfs}/lib/gio/modules:''${GIO_EXTRA_MODULES:-}"
      export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
      exec python3 ${./quickintosh/quicklook}/open.py "$@"
    '';
  };
  quickLookDesktop = pkgs.makeDesktopItem {
    name = "quickintosh-quicklook";
    desktopName = "Quick Look";
    genericName = "Quickintosh File Preview";
    exec = "${quickLookOpener}/bin/quickintosh-quicklook %U";
    icon = "document-preview";
    categories = [ "Utility" "Viewer" ];
    # Associations are installed/restored by the rice profile, never globally.
    extraConfig.NoDisplay = "true";
  };
  finderUi = pkgs.runCommand "quickintosh-finder-ui" { nativeBuildInputs = [ pkgs.glib.dev pkgs.python3 ]; } ''
    mkdir -p $out
    gresource extract ${finderNautilus}/bin/.nautilus-wrapped /org/gnome/nautilus/ui/nautilus-window.ui > window-original.ui
    gresource extract ${finderNautilus}/bin/.nautilus-wrapped /org/gnome/nautilus/ui/nautilus-history-controls.ui > history-original.ui
    gresource extract ${finderNautilus}/bin/.nautilus-wrapped /org/gnome/nautilus/ui/nautilus-toolbar.ui > toolbar-original.ui
    python3 ${./quickintosh/finder/overlay.py} window-original.ui $out/nautilus-window.ui history-original.ui $out/nautilus-history-controls.ui toolbar-original.ui $out/nautilus-toolbar.ui
  '';
  finderThemeLive = pkgs.stdenv.mkDerivation {
    pname = "quickintosh-finder-theme-live"; version = "1";
    src = ./quickintosh/finder;
    nativeBuildInputs = [ pkgs.pkg-config ]; buildInputs = [ pkgs.gtk4 ];
    buildPhase = ''$CC -shared -fPIC -O2 -Wall -Wextra theme-live.c focus-input.c -o theme-live.so $(pkg-config --cflags --libs gtk4) -ldl'';
    installPhase = ''install -Dm755 theme-live.so $out/lib/theme-live.so'';
  };
  fileActions = pkgs.writeShellScript "quickintosh-file-actions" ''
    export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
    exec ${quickLookPython}/bin/python3 ${./quickintosh/file-menu/actions.py} "$@"
  '';
  finderWindowControl = pkgs.writeShellScriptBin "quickintosh-finder-control" ''
    export QUICKINTOSH_HYPRCTL="${pkgs.hyprland}/bin/hyprctl"
    export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
    exec ${pkgs.python3}/bin/python3 ${./quickintosh/finder/window_control.py} "$@"
  '';
  finder = pkgs.writeShellApplication {
    name = "quickintosh-finder";
    runtimeInputs = [ finderNautilus pkgs.gsettings-desktop-schemas pkgs.glib ];
    text = ''
      if [[ $# == 0 || ( $# == 1 && "$1" == --new-window ) ]]; then
        if ${pkgs.glib}/bin/gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus --method org.freedesktop.DBus.NameHasOwner org.gnome.Nautilus | grep -q true; then
          if ${pkgs.glib}/bin/gdbus call --session --dest org.gnome.Nautilus --object-path /org/gnome/Nautilus --method org.gtk.Actions.Activate new-window '[]' '{}' >/dev/null; then
            exit 0
          fi
        fi
      fi
      ${shelfPython}/bin/python3 ${./quickintosh/island-shelf/install_finder_services.py} ${shelfPython}/bin/python3 ${./quickintosh/island-shelf/finder_service.py}
      export XDG_DATA_DIRS="${tahoeGtk}/share:${tahoeIcons}/share:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      export GIO_EXTRA_MODULES="${pkgs.gvfs}/lib/gio/modules:''${GIO_EXTRA_MODULES:-}"
      export LD_PRELOAD="${finderThemeLive}/lib/theme-live.so''${LD_PRELOAD:+:$LD_PRELOAD}"
      export QUICKINTOSH_FILE_ACTIONS="${fileActions}"
      export QUICKINTOSH_FINDER_CONTROL="${finderWindowControl}/bin/quickintosh-finder-control"
      export QUICKINTOSH_FINDER_PYTHON="${pkgs.python3}/bin/python3"
      export QUICKINTOSH_FINDER_LOCALE_HELPER="${./quickintosh/finder/locale.py}"
      export QUICKINTOSH_FINDER_RESTART_COMMAND="$0"
      export QUICKINTOSH_FINDER_LOCALE_ARCHIVE="${pkgs.glibcLocales}/lib/locale/locale-archive"
      # GTK 4.22 partial surface damage can briefly retain path-bar glyphs
      # after navigation under the compositor's glass renderer. Repaint the
      # scheduled frame in full; this does not schedule additional frames.
      # theme-live restores the inherited environment after renderer creation,
      # so documents/applications opened from Finder do not inherit this flag.
      export QUICKINTOSH_FINDER_PARENT_GSK_DEBUG="''${GSK_DEBUG-}"
      export GSK_DEBUG="''${GSK_DEBUG:+$GSK_DEBUG,}full-redraw"
      export G_RESOURCE_OVERLAYS="/org/gnome/nautilus/ui=${finderUi}''${G_RESOURCE_OVERLAYS:+:$G_RESOURCE_OVERLAYS}"
      if [[ "''${1:-}" == --gapplication-service ]]; then
        export QUICKINTOSH_FINDER_WARM=1
        if [[ -z "''${GSK_RENDERER:-}" ]]; then
          export QUICKINTOSH_FINDER_TEMP_RENDERER=1 GSK_RENDERER=cairo
        fi
        exec ${pkgs.python3}/bin/python3 ${./quickintosh/finder/locale.py} -- nautilus "$@"
      fi
      exec ${pkgs.python3}/bin/python3 ${./quickintosh/finder/locale.py} -- nautilus --new-window "$@"
    '';
  };
  finderDesktop = pkgs.makeDesktopItem {
    name = "quickintosh-finder";
    desktopName = "Finder";
    genericName = "Quickintosh File Manager";
    exec = "${finder}/bin/quickintosh-finder %U";
    icon = "system-file-manager";
    mimeTypes = [ "inode/directory" ];
    categories = [ "System" "FileManager" ];
    extraConfig.NoDisplay = "true";
  };
  riceFileManager = pkgs.writeShellApplication {
    name = "rice-file-manager";
    text = ''
      state_dir="''${RICE_SHELL_STATE_DIR:-$HOME/.local/state/nixos-rice}"
      if [[ "$(cat "$state_dir/active-shell" 2>/dev/null || true)" == quickintosh ]]; then
        exec ${finder}/bin/quickintosh-finder "$@"
      fi
      exec ${pkgs.kdePackages.dolphin}/bin/dolphin "$@"
    '';
  };
  quickintoshWindowGlass = pkgs.callPackage ./quickintosh/compositor/hyprglass.nix {};
  supportsHyprimate = lib.versions.majorMinor pkgs.hyprland.version == "0.57";
  quickintoshHyprimate = pkgs.callPackage ./quickintosh/compositor/hyprimate.nix {};

  quickintoshWindowFrames = pkgs.callPackage ./quickintosh/window-manager/frame.nix { inherit tahoeGtk; };
  quickintoshGeometry = pkgs.callPackage ./quickintosh/rendering/geometry {};
  wallpaperEngine = import ../packages/wallpaper-engine/engine.nix { pkgs = enginePkgs; };
  quickintoshRendering = pkgs.callPackage ./quickintosh/rendering/native {};
  quickintoshAnima = pkgs.callPackage ./quickintosh/live-backdrop/anima {};
  quickintoshQuery = pkgs.runCommand "quickintosh-query" {
    nativeBuildInputs = [ pkgs.stdenv.cc ];
  } ''
    mkdir -p "$out/bin"
    $CC -O2 -Wall -Wextra -Werror ${./quickintosh/runtime-efficiency/query.c} -o "$out/bin/quickintosh-query"
  '';
  quickintoshRoot = pkgs.stdenvNoCC.mkDerivation {
    pname = "quickintosh-source";
    version = "unstable-${builtins.substring 0 8 (quickintosh-src.rev or "6e8f51b8")}";
    src = quickintosh-src;
    patches = [ ./quickintosh/desktop-delete.patch ./quickintosh/notch-labels.patch ./quickintosh/special-workspace-glass.patch ./quickintosh/wallpaper-directory.patch ./quickintosh/dock-visibility.patch ];
    nativeBuildInputs = [ pkgs.qt6.qtshadertools ];
    dontWrapQtApps = true;
    # Keep immutable icon trees shared even during unpacking; copying these
    # tens of thousands of files twice can exhaust inodes on updates.
    unpackPhase = ''
      runHook preUnpack
      mkdir source
      for entry in ${quickintosh-src}/*; do
        if [ "$(basename "$entry")" = assets ]; then
          mkdir source/assets
          for asset in "$entry"/*; do
            if [ "$(basename "$asset")" = icons_desktop ]; then
              ln -s "$asset" source/assets/icons_desktop
            else
              cp -r "$asset" source/assets/
            fi
          done
        else
          cp -r "$entry" source/
        fi
      done
      chmod -R u+w source
      sourceRoot=source
      runHook postUnpack
    '';
    dontBuild = true;
    dontFixup = true; # QML/assets only; helper shebangs are patched explicitly.
    installPhase = ''
      mkdir -p $out
      cp -r shell.qml settings.qml installer.qml services components core ui tools LICENSE $out/
      mkdir -p $out/THIRD_PARTY_LICENSES
      # history/ documents retired components in older source revisions.
      for notice in THIRD_PARTY_LICENSES/*; do
        if [ "$(basename "$notice")" != history ]; then cp -r "$notice" $out/THIRD_PARTY_LICENSES/; fi
      done
      cp ${../THIRD_PARTY.md} $out/THIRD_PARTY.md
      cp ${../upstream/SOURCES.json} $out/SOURCES.json
      cp ${../THIRD_PARTY_LICENSES}/* $out/THIRD_PARTY_LICENSES/
      cp -r ${shellNotices} $out/THIRD_PARTY_LICENSES/quickintosh
      mkdir -p $out/assets
      for asset in assets/*; do
        if [ "$(basename "$asset")" = icons_desktop ]; then
          ln -s ${quickintosh-src}/assets/icons_desktop $out/assets/icons_desktop
        else
          cp -r "$asset" $out/assets/
        fi
      done
      chmod -R u+w $out
      cp ${./quickintosh/wallpapers}/* $out/assets/wallpapers/
      # Use Qt's standard vertex stage and compile both fragment variants
      # from the same material source for the pinned Qt runtime.
      prism=${./quickintosh/rendering/glass}
      cp "$prism/PrismSurface.qml" $out/components/glass/
      mkdir -p $out/assets/shaders/prism
      cp "$prism/Prism.frag" "$prism/build.sh" $out/assets/shaders/prism/
      bash $out/assets/shaders/prism/build.sh
      cp ${pkgs.writeText "quickintosh-shell.qml" (builtins.replaceStrings
        [ "    id: appRoot" "model: appRoot.interfaceShown ? Quickshell.screens : []" "active: appRoot.interfaceShown; Dock {}" ]
        [ ("    id: appRoot\n" + builtins.readFile ./quickintosh/ipc.qml)
          "model: appRoot.interfaceShown && appRoot.riceBarVisible ? Quickshell.screens : []"
          "active: appRoot.interfaceShown && ShellConfig.options.dockAppearance.enable; Dock {}" ]
        (builtins.readFile (quickintosh-src + "/shell.qml")))} $out/shell.qml
      substituteInPlace $out/ui/lockscreen/LockContext.qml \
        --replace-fail 'configDirectory: Quickshell.shellDir + "/ui/lockscreen/pam.d"' 'configDirectory: "/etc/pam.d"'
      substituteInPlace $out/ui/topbar/statusarea/spotlight/SpotlightWindow.qml \
        --replace-fail 'function clickAction(action) {' 'function clickAction(action) { if (action === "spotlight" || action === "applications") { searchField.text = ""; if (action === "spotlight") action = "" } if (action === "emoji") { searchField.text = ">emoji "; action = "actions" } else if (action === "command") { searchField.text = ">sh "; action = "actions" }'
      substituteInPlace $out/services/ShellConfig.qml \
        --replace-fail 'root.seedWallpaper()' 'root.ready = true'
      dockActive='["sh", "-c", "hyprctl activewindow -j 2>/dev/null"]'
      substituteInPlace $out/ui/dock/Dock.qml \
        --replace-fail 'Quickshell.env("HOME") + "/.icons/"' 'Quickshell.shellDir + "/assets/icons_desktop/"'
      substituteInPlace $out/services/ShellConfig.qml $out/ui/dock/Dock.qml \
        --replace '"dolphin"' '"quickintosh-finder"' --replace '"trash:/"' '"trash:///"'
      # The desktop configuration owns opacity, blur and window rules.
      substituteInPlace $out/services/Theme.qml \
        --replace-fail 'property bool applyToCompositor: true' 'property bool applyToCompositor: false'
      mkdir -p $out/share/icons
      for theme in $out/assets/icons_desktop/*; do
        ln -s "../../assets/icons_desktop/$(basename "$theme")" "$out/share/icons/$(basename "$theme")"
      done
      ${pkgs.python3}/bin/python3 ${./quickintosh/optimize.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/fluid-glass.py} $out
      cp -r ${rosa-src}/config/quickshell/f $out/rosa
      chmod -R u+w $out/rosa
      cp ${rosa-src}/LICENSE $out/rosa/LICENSE
      cp ${rosa-src}/config/cava/config-bar $out/rosa/cava.conf
      cp -r ${rosa-src}/config/hypr/scripts $out/rosa/helpers
      chmod -R u+w $out/rosa
      ${pkgs.python3}/bin/python3 ${./quickintosh/rosa-integrate.py} $out ${rosaIslandd}/bin/islandd ${./quickintosh/RosaIntegration.qml} ${./quickintosh/RosaPage.qml}
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-options.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/voice}/integrate.py $out ${voicePython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/interface}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/interface}/glass.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/capture}/integrate.py $out ${capturePython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/interface/responsive-panels.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/theming}/integrate.py $out ${capturePython}/bin/python3 ${noctaliaLegacyBase}/share/noctalia-shell
      ${pkgs.python3}/bin/python3 ${./quickintosh/interface/transient-notifications.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/dock}/integrate.py $out ${capturePython}/bin/python3 ${pkgs.librsvg}/bin/rsvg-convert ${./quickintosh/finder/window_control.py}
      ${pkgs.python3}/bin/python3 ${./quickintosh/quicklook}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/experience}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings}/integrate.py $out ${quickLookPython}/bin/python3 ${../arch/update.py}
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-idle-hide}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-cleanup.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/appearance-polish}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/profile-sync}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/corners}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/corners}/menus-glass.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/statusbar-fix}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/visual-consistency}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/tahoe-unification}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/tahoe-unification}/runtime.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/spotlight-search}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/system}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/image}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/motion}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/privacy-controls}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/icon-styles}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/layered-icons}/integrate.py $out ${iconMaterialPython}/bin/python3 ${pkgs.librsvg}/bin/rsvg-convert
      ln -s ${tahoeIconBank}/layered-icons/native $out/layered-icons/native
      ln -s ${tahoeIconBank}/layered-icons/bank.json $out/layered-icons/bank.json
      ${pkgs.python3}/bin/python3 ${./quickintosh/performance}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/tahoe-feedback}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/voice}/incoming-ui.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/notification-sounds}/integrate.py $out
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/components/icon-style.frag.qsb $out/components/icon-style.frag
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/components/bar-tint.frag.qsb $out/components/bar-tint.frag

      ${pkgs.python3}/bin/python3 ${./quickintosh/desktop-polish}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/finder-menus}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/layout}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/stability}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-media}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/tray-colors}/integrate.py $out
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/components/tray-tint.frag.qsb $out/components/tray-tint.frag
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/media}/integrate.py $out ${pkgs.python3}/bin/python3 ${pkgs.ffmpeg}/bin/ffmpeg ${pkgs.ffmpeg}/bin/ffprobe
      ${pkgs.python3}/bin/python3 ${./quickintosh/editor-layout}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widget-review}/integrate.py $out ${pkgs.python3}/bin/python3 ${pkgs.tzdata}/share/zoneinfo
      ${pkgs.python3}/bin/python3 ${./quickintosh/notification-polish}/integrate.py $out ${./infinite-desktop/special-toggle.sh} ${pkgs.python3}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/native-app-menu}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/display-wallpaper}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/dock}/identity-integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/runtime-efficiency}/integrate.py $out ${pkgs.util-linux}/bin/setpriv
      ${pkgs.python3}/bin/python3 ${./quickintosh/rendering}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/personalization}/integrate.py $out
      mkdir -p $out/assets/weather-backgrounds
      cp ${./quickintosh/island-dashboard/assets/rain.webp} $out/assets/weather-backgrounds/rain.webp
      ${pkgs.python3}/bin/python3 ${./quickintosh/compositor}/integrate.py $out
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/assets/shaders/liquidglass/ClockColors.frag.qsb $out/assets/shaders/liquidglass/ClockColors.frag
      for weather in cloud rain snow stars sun; do
        qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/assets/shaders/weather/weather_$weather.frag.qsb $out/assets/shaders/weather/weather_$weather.frag
      done
      ${pkgs.python3}/bin/python3 ${./quickintosh/scale-geometry.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/icon-raster-quality.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/portrait-quality}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/lock-clock-material.py} $out
      # Rebuild the edited sources: shipped upstream QSB blobs are otherwise stale.
      for material in GlyphGlass LiquidGlass; do
        qsb --glsl "100 es,120,150,300 es,320 es,440" --hlsl 50 --msl 12 -o $out/assets/shaders/liquidglass/$material.frag.qsb $out/assets/shaders/liquidglass/$material.frag
      done
      # Upstream's blobs are desktop GLSL only, so nothing inside CFClippingRect
      # was drawn when the driver (NVIDIA) gives Qt an OpenGL ES context.
      for shader in cliprect.frag grxframe.vert settings-glass.frag settings-frame.frag; do
        qsb --glsl "100 es,120,150,300 es,320 es,440" --hlsl 50 --msl 12 -o $out/assets/shaders/$shader.qsb ${./quickintosh/rendering/shaders}/$shader
      done
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/ui/lockscreen/mac/liquidglass.frag.qsb $out/ui/lockscreen/mac/liquidglass.frag
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/ui/lockscreen/mac/contourglow.frag.qsb $out/ui/lockscreen/mac/contourglow.frag
      ${pkgs.python3}/bin/python3 ${./quickintosh/lock-state-sync.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/lock-network}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/locale-auth-integrate.py} $out ${./quickintosh/arch-pam.py}
      ${pkgs.python3}/bin/python3 ${./quickintosh/lock-password.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/process-icons.py} $out ${./quickintosh/island-shelf/icons/review/applications-a.png}
      ${pkgs.python3}/bin/python3 ${./quickintosh/localize-ui.py} $out ${./quickintosh/english-ui.json}
      cp -r ${../defaults} $out/quickintosh-defaults
      chmod u+w $out/quickintosh-defaults
      cp ${../profiles/current-desktop/profile.json} $out/quickintosh-defaults/appearance.json
      ${pkgs.python3}/bin/python3 ${./quickintosh/branding.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/i18n}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-dashboard/integrate.py} $out ${./quickintosh/island-dashboard} ${./quickintosh/focus}
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-shelf}/integrate.py $out ${shelfPython}/bin/python3 ${./quickintosh/island-shelf} ${spotifyQueueCli}/bin/spicetify
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/island-shelf/shaders/smooth-surface.frag.qsb $out/island-shelf/shaders/smooth-surface.frag
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/island-shelf/shaders/scroll-edge.frag.qsb $out/island-shelf/shaders/scroll-edge.frag
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-tahoe}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/emoji}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/calculator}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/ardia-menus}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/interface/menu-motion.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-organization}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-review}/review.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/cursor}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/dock/glass}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/live-backdrop}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/desktop-files}/integrate.py $out ${quickLookPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/wallpaper-theme}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-consistency}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/memory-efficiency}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/desktop-polish}/free-placement.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/switcher-polish}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-polish}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/quickintosh-menu-review}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/notification-polish}/activity_fix.py $out ${./quickintosh/island-shelf}
      ${pkgs.python3}/bin/python3 ${./quickintosh/branding}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-icons}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-refinement}/integrate.py $out ${./quickintosh/i18n/pt-BR.txt}
      ${pkgs.python3}/bin/python3 ${./quickintosh/island-reveal}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widget-review/presentation.py} $out ${./quickintosh/widget-review}
      ${pkgs.python3}/bin/python3 ${./quickintosh/desktop-files/presentation.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/special-workspace-ui.py} $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/status-menus.py} $out ${./quickintosh/compositor/StatusMenuState.qml}
      ${pkgs.python3}/bin/python3 ${./quickintosh/lock-video}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/activity}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-interaction}/integrate.py $out ${pkgs.xkeyboard_config}/share/X11/xkb/rules/evdev.xml
      ${pkgs.python3}/bin/python3 ${./quickintosh/cloud-drives}/integrate.py $out ${pkgs.rclone}/bin/rclone ${pkgs.fuse3}/bin/fusermount3 ${quickintoshCloud}/bin/quickintosh-cloud
      ${pkgs.python3}/bin/python3 ${./quickintosh/file-drag}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/app-registry}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/intelligence}/integrate.py $out ${activityMonitorPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/menu-bar/layout}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/menu-actions}/integrate.py $out ${activityMonitorPython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/workspace-indicators}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/sound-polish}/integrate.py $out
      ${lib.optionalString supportsWineAudio ''
        chmod u+w "$out/settingsapp/windows"
        ln -s ${wineAudio}/bin/worker{32,64}.exe $out/settingsapp/windows/
        ln -s ${wineAudio}/lib/ladspa $out/settingsapp/windows/ladspa
        ln -s ${pkgs.wineWow64Packages.stable}/bin/wine $out/settingsapp/windows/wine
      ''}
      ${pkgs.python3}/bin/python3 ${./quickintosh/control-gallery}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/appearance-panel}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/window-controls}/integrate.py $out ${tahoeGtk} ${capturePython}/bin/python3
      ${pkgs.python3}/bin/python3 ${./quickintosh/apps-icon}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/spotlight-search/clipboard}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/localization}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/control-gallery}/menus.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/file-menu}/integrate.py $out ${fileActions}
      chmod u+w $out/intelligence
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/intelligence/edge-glow.frag.qsb $out/intelligence/edge-glow.frag
      test -s $out/intelligence/edge-glow.frag.qsb
      ${pkgs.python3}/bin/python3 ${./quickintosh/icon-raster-quality.py} $out --late
      ${quickLookPython}/bin/python3 ${./quickintosh/engine}/integrate.py $out ${../packages/wallpaper-engine.nix} ${../packages/wallpaper-engine} ${builtins.unsafeDiscardStringContext wallpaperEngine.outPath}
      ${pkgs.python3}/bin/python3 ${./quickintosh/wifi}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/wifi}/menus.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/ethernet}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/control-center/navigation}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/menu-bar/symbols}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/logo}/integrate.py $out ${capturePython}/bin/python3 ${pkgs.librsvg}/bin/rsvg-convert
      ${pkgs.python3}/bin/python3 ${./quickintosh/workspace-overview}/integrate.py $out
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/workspaceoverview/WorkspaceGlass.frag.qsb ${./quickintosh/workspace-overview}/WorkspaceGlass.frag
      qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o $out/workspaceoverview/WorkspaceBand.frag.qsb ${./quickintosh/workspace-overview}/WorkspaceBand.frag
      ln -s ${workspaceCapture}/bin/capture $out/workspaceoverview/capture
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-consistency}/index_controls.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/macos-shortcuts}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-windows}/integrate.py $out
      cp ${./hyprland-lua/macos-windows.lua} $out/minimize.lua
      ${pkgs.python3}/bin/python3 ${./quickintosh/window-manager}/integrate.py $out ${pkgs.qt6.qtshadertools}/bin/qsb
      ${pkgs.python3}/bin/python3 ${./quickintosh/tahoe-ui}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/widgets/placement}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/hotspot}/integrate.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/settings-flow}/integrate.py $out ${quickLookPython}/bin/python3
      # Install after the tray, Settings and menus have their final structure.
      # The gaming integrator supplies its own offline en, pt_BR and es catalogs.
      ${pkgs.python3}/bin/python3 ${./quickintosh/controllers}/integrate.py $out ${controllerManager}/bin/quickintosh-controllers ${gamingPython}/bin/python3 ${../tools/controller_report.py} ${../tools/controller_profiles.py} ${controllerPhotos}/bin/quickintosh-controller-photos
      ${pkgs.python3}/bin/python3 ${./quickintosh/gaming}/integrate.py $out ${gamingPython}/bin/python3 ${pkgs.glib.bin}/bin/gio ${pkgs.libtoxcore}/lib/libtoxcore.so
      ${pkgs.python3}/bin/python3 ${./quickintosh/spotlight-search/browser}/integrate.py $out ${quickLookPython}/bin/python3
      patchShebangs $out/tools $out/rosa/helpers
      ${pkgs.python3}/bin/python3 ${./quickintosh/boot-ready.py} $out ${./quickintosh/BootScreen.qml}
      # Only the isolated Arch/NixOS bundle uses this pinned IPC protocol.
      query='(Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? "${quickintoshQuery}/bin/quickintosh-query" : "hyprctl")'
      dockInventory='["${capturePython}/bin/python3",Quickshell.shellDir+"/tahoedock/window_state.py","clients"]'
      dockProbe='(Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? ["${quickintoshQuery}/bin/quickintosh-query","--dock"] : [])'
      dockActive='["sh", "-c", "hyprctl activewindow -j 2>/dev/null"]'
      substituteInPlace $out/ui/dock/Dock.qml \
        --replace-fail "command: $dockInventory" "command: $dockProbe.concat($dockInventory)" \
        --replace-fail "$dockActive" '(Quickshell.env("QUICKINTOSH_ISOLATED")==="1" ? ["${quickintoshQuery}/bin/quickintosh-query","activewindow","-j"] : '"$dockActive"')'
      substituteInPlace $out/components/glass/GlassTracker.qml \
        --replace-fail '"hyprctl","clients","-j"' "$query"',"clients","-j"' \
        --replace-fail '"hyprctl", "monitors", "-j"' "$query"', "monitors", "-j"'
      substituteInPlace $out/ui/topbar/menubar/globalmenu/GlobalMenuService.qml \
        --replace-fail '"hyprctl","activewindow","-j"' "$query"',"activewindow","-j"'
      substituteInPlace $out/services/PrivacyPresentation.qml \
        --replace-fail "'hyprctl','-j','--batch','activewindow;monitors'" "$query,'-j','--batch','activewindow;monitors'"
      # The commands above stay as the fallback of reads over the socket.
      ${pkgs.python3}/bin/python3 ${./quickintosh/runtime-efficiency}/compositor_query.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/panel-review.py} $out ${./quickintosh/island-shelf/icons/ai/send.png}
      ${pkgs.python3}/bin/python3 ${./quickintosh/control-gallery}/shared_panels.py $out
      ${pkgs.python3}/bin/python3 ${./quickintosh/rendering/shaders}/check_variants.py $out ${pkgs.qt6.qtshadertools}/bin/qsb
    '';
  };
  settingsNetworkApplet = pkgs.networkmanagerapplet.overrideAttrs (old: {
    postPatch = (old.postPatch or "") + ''
      sed '/initialize_treeview (list);/r ${./quickintosh/settings-windows/header.c}' -i src/connection-editor/nm-connection-list.c
      substituteInPlace src/connection-editor/nm-connection-list.c --replace-fail '@CLOSE_PNG@' '${./quickintosh/settings-windows/close.png}'
    '';
  });
  quickintoshShellPackage = (pkgs.writeShellApplication {
    name = "quickintosh";
    runtimeInputs = [ gamingTV pkgs.systemd gamingStream pkgs.mpv pkgs.yt-dlp pkgs.aria2 pkgs.libsecret pkgs.rclone pkgs.fuse3 pkgs.nodejs_24 pkgs.asar pkgs.codex pkgs.pipewire quickintoshQs rosaIslandd rosaTools pkgs.whisper-cpp pkgs.localsend pkgs.poppler-utils pkgs.tesseract pkgs.zbar pkgs.wf-recorder pkgs.ffmpeg pkgs.pulseaudio pkgs.libnotify pkgs.cava pkgs.psmisc pkgs.libcanberra-gtk3 pkgs.cups pkgs.python3 pkgs.imagemagick pkgs.brightnessctl pkgs.ddcutil
      desktopProfile finder pkgs.glib pkgs.trash-cli pkgs.seahorse pkgs.pika-backup settingsNetworkApplet pkgs.simple-scan pkgs.sane-backends
      pkgs.playerctl pkgs.khal pkgs.vdirsyncer pkgs.translate-shell pkgs.wl-clipboard pkgs.cliphist pkgs.grim pkgs.slurp
      pkgs.hyprpicker pkgs.jq pkgs.curl pkgs.xdg-utils pkgs.xdg-user-dirs
      pkgs.pipewire pkgs.wireplumber pkgs.networkmanager pkgs.bluez pkgs.upower
      pkgs.power-profiles-daemon pkgs.hyprsunset pkgs.procps pkgs.coreutils
      pkgs.util-linux pkgs.findutils pkgs.gnugrep pkgs.gawk pkgs.gnused ];
    text = ''
      export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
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
      export QT_PLUGIN_PATH="${pkgs.kdePackages.layer-shell-qt}/lib/qt-6/plugins:''${QT_PLUGIN_PATH:-}"
      export QUICKINTOSH_BOOT_QS=${quickintoshQs}/bin/qs
      if [ "''${1:-}" = boot-screen ]; then
        # Only the first splash owns the overlay layer. Claim it atomically.
        session="''${HYPRLAND_INSTANCE_SIGNATURE:-}"
        [[ -n "''${XDG_RUNTIME_DIR:-}" && "$session" =~ ^[a-zA-Z0-9_.-]+$ ]] || exit 0
        mode=restart
        if ${pkgs.coreutils}/bin/mkdir -m 700 "$XDG_RUNTIME_DIR/quickintosh-boot-$session" 2>/dev/null; then
          mode=login
        fi
        export QUICKINTOSH_SPLASH_MODE="$mode"
        splash=(${quickintoshQs}/bin/qs -p ${quickintoshRoot}/BootScreen.qml --no-duplicate)
        if [[ "''${2:-}" == --spawn ]]; then
          "''${splash[@]}" </dev/null >/dev/null 2>&1 &
          echo "$mode"
          exit 0
        fi
        exec "''${splash[@]}"
      fi
      # IPC and registry inspection do not instantiate QML. Do not rerun config
      # migrations and font/plugin setup for every volume key or panel shortcut.
      case "''${1:-}" in
        update)
          shift
          exec ${pkgs.python3}/bin/python3 -I ${../arch/update.py} "$@"
          ;;
        brightness)
          shift
          exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/tools/brightness.py "$@"
          ;;
        settings-restore)
          exec ${quickLookPython}/bin/python3 ${quickintoshRoot}/settingsapp/backend.py --restore
          ;;
        spotify-queue)
          shift
          exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/spotify_flatpak.py "$@"
          ;;
        ipc|kill)
          active_config="$(${pkgs.python3}/bin/python3 ${./quickintosh/icon-styles/ipc-path.py} ${quickintoshRoot})"
          # The IPC client reserves "show" for introspection. Existing sessions
          # can still have the old, unescaped Action Ring shortcut loaded.
          if [[ "$*" == "ipc call actionRing show" ]]; then
            set -- ipc call -- actionRing show
          fi
          exec ${quickintoshQs}/bin/qs -p "$active_config" "$@"
          ;;
        list|log|--help|--version)
          if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ]; then
            ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/ensure_ring_shortcut.py
          fi
          exec ${quickintoshQs}/bin/qs -p ${quickintoshRoot} "$@"
          ;;
      esac
      case "''${1:-}" in
        ""|--no-duplicate)
          mode="''${QUICKINTOSH_BOOT_STARTED:-}"
          unset QUICKINTOSH_BOOT_STARTED
          # Delay the service until the desktop has had time to map.
          (sleep 5; exec ${finder}/bin/quickintosh-finder --gapplication-service) </dev/null >/dev/null 2>&1 &
          if [[ -z "$mode" ]]; then
            mode="$("$0" boot-screen --spawn)"
          fi
          # Detached apps inherit the environment but have a different PID.
          if [[ "$mode" == restart || "$mode" == 1 ]]; then
            export QUICKINTOSH_RESTART_PID=$$
          fi
          ;;
      esac
      # Direct systemd startup also repairs a legacy host binding after reboot.
      if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ]; then
        ${pkgs.python3}/bin/python3 ${./rice/legacy_glass.py}
        ${pkgs.python3}/bin/python3 ${./rice/browser_bind.py}
      fi
      # An isolated session moves wallpapers at login, outside live updates.
      keep_wallpapers=
      if [ "''${QUICKINTOSH_ISOLATED:-}" != 1 ] || [ ! -e "$HOME/.config/quickintosh/shell-config.json" ]; then
        keep_wallpapers=1
      fi
      ${pkgs.python3}/bin/python3 ${../scripts/setup-defaults.py} ${quickintoshRoot}/quickintosh-defaults ${quickintoshRoot}/assets/wallpapers/1760340810.jpg ${quickintoshRoot}/assets/wallpapers/1760340810.mp4
      mkdir -p "$HOME/.config/quickintosh/core" "$HOME/.config/quickintosh/rosa" "$HOME/.local/state/quickintosh/emoji"
      # Prepare the official Flatpak companion without blocking QML startup or
      # restarting music. The desktop launcher also repairs it after updates.
      ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/spotify_flatpak.py --auto --register "$0" >> "$HOME/.local/state/quickintosh/spotify-queue-setup.log" 2>&1 &
      ${pkgs.python3}/bin/python3 ${./quickintosh/bootstrap.py} ${quickintoshRoot}/assets/wallpapers/1760340810.jpg
      if [ -n "$keep_wallpapers" ]; then
        ${pkgs.python3}/bin/python3 ${../arch/wallpapers.py} ${quickintoshRoot}/assets || true
      fi
      export QUICKINTOSH_WHISPER_MODEL="${whisperModel}"
      export QML_IMPORT_PATH="${quickintoshRendering}/lib/qt-6/qml:${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtgraphs qtquick3d qtquicktimeline qtmultimedia qt5compat qtsvg ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia qtimageformats ])}:''${QT_PLUGIN_PATH:-}"
      export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ (quickintosh-src + "/assets/fonts") ./quickintosh/widget-review/fonts appleEmojiFont (pkgs.nerd-fonts.symbols-only + "/share/fonts") ]; }}
      export GI_TYPELIB_PATH="${pkgs.glib.out}/lib/girepository-1.0:''${GI_TYPELIB_PATH:-}"
      export GIO_EXTRA_MODULES="${pkgs.gvfs}/lib/gio/modules:''${GIO_EXTRA_MODULES:-}"
      export XDG_DATA_DIRS="${quickintoshRoot}/share:''${XDG_DATA_DIRS:-/run/current-system/sw/share}"
      ${pkgs.python3}/bin/python3 ${./quickintosh/rendering/ensure-geometry.py} ${quickintoshGeometry}/lib/quickintosh-geometry.so
      ${lib.optionalString supportsHyprimate ''
        ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-capture-guard ${quickintoshGeometry}/lib/quickintosh-capture-guard.so
        ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-maximize-contour ${quickintoshGeometry}/lib/quickintosh-maximize-contour.so
      ''}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-window-frames ${quickintoshWindowFrames}/lib/quickintosh-window-frames.so"}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-minimize ${quickintoshWindowFrames}/lib/quickintosh-minimize.so"}
      ${lib.optionalString supportsHyprimate "${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-terminal ${quickintoshWindowFrames}/lib/quickintosh-terminal.so"}
      ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} hyprglass ${quickintoshWindowGlass}/lib/hyprglass.so ${./quickintosh/compositor/native_glass.py}
      ${lib.optionalString supportsHyprimate ''
        ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} hyprimate ${quickintoshHyprimate}/lib/hyprimate.so
        ${pkgs.python3}/bin/python3 ${./quickintosh/compositor/load-plugin.py} quickintosh-quicklook-order ${quickintoshGeometry}/lib/quickintosh-quicklook-order.so
      ''}

      # Electron loads this optional menu exporter with dlopen. Keep this
      # directory restricted to libdbusmenu; never inject a full runtime here.
      export LD_LIBRARY_PATH="${lib.makeLibraryPath [ pkgs.libdbusmenu ]}:''${LD_LIBRARY_PATH:-}"
      export XDG_SESSION_TYPE=wayland
      export XDG_CURRENT_DESKTOP=Hyprland
      export XDG_SESSION_DESKTOP=Hyprland
      QUICKINTOSH_RENDERER="$(${pkgs.python3}/bin/python3 ${./quickintosh/rendering/launcher-env.py})"
      export QUICKINTOSH_RENDERER
      case "$QUICKINTOSH_RENDERER" in threaded|basic) export QSG_RENDER_LOOP="$QUICKINTOSH_RENDERER" ;; esac
      QT_SCALE_FACTOR="$(${pkgs.python3}/bin/python3 ${./quickintosh/interface-scale.py})"
      export QT_SCALE_FACTOR
      exec ${quickintoshQs}/bin/qs -p ${quickintoshRoot} "$@"
    '';
  }).overrideAttrs { version = quickintoshRoot.version; };
  whisperModel = pkgs.fetchurl {
    url = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin";
    sha256 = "1zifp9gk9220vysx8a00mzf2sy05ni4l6crx95baivhlvp1mpvb0";
  };
  shelfJobRunner = pkgs.writeShellApplication {
    name = "quickintosh-run";
    runtimeInputs = [ pkgs.python3 pkgs.libnotify ];
    text = ''exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/activity_runner.py "$@"'';
  };
  shelfMcp = pkgs.writeShellApplication {
    name = "quickintosh-mcp";
    runtimeInputs = [ pkgs.python3 ];
    text = ''exec ${pkgs.python3}/bin/python3 ${quickintoshRoot}/island-shelf/mcp_server.py "$@"'';
  };
  calculatorLauncher = pkgs.writeShellApplication {
    name = "quickintosh-calculator";
    runtimeInputs = [ quickintoshQs pkgs.wl-clipboard pkgs.hyprland ];
    text = ''
      export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
      if [ "$#" -eq 0 ]; then
        if qs -p ${quickintoshRoot}/calculator.qml ipc call calculator open 2>/dev/null; then exit 0; fi
      else
        if qs -p ${quickintoshRoot}/calculator.qml ipc call calculator command "$1" 2>/dev/null; then exit 0; fi
      fi
      export QML_IMPORT_PATH="${quickintoshRendering}/lib/qt-6/qml:${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtgraphs qtquick3d qtquicktimeline qtmultimedia qt5compat qtsvg ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia qtimageformats ])}:''${QT_PLUGIN_PATH:-}"
      export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ (quickintosh-src + "/assets/fonts") ./quickintosh/widget-review/fonts appleEmojiFont (pkgs.nerd-fonts.symbols-only + "/share/fonts") ]; }}
      QT_SCALE_FACTOR="$(${pkgs.python3}/bin/python3 ${./quickintosh/interface-scale.py})"
      export QT_SCALE_FACTOR
      # Electron loads this optional menu exporter with dlopen. Keep this
      # directory restricted to libdbusmenu; never inject a full runtime here.
      export LD_LIBRARY_PATH="${lib.makeLibraryPath [ pkgs.libdbusmenu ]}:''${LD_LIBRARY_PATH:-}"
      export XDG_SESSION_TYPE=wayland
      export XDG_CURRENT_DESKTOP=Hyprland
      export XDG_SESSION_DESKTOP=Hyprland
      QUICKINTOSH_RENDERER="$(${pkgs.python3}/bin/python3 ${./quickintosh/rendering/launcher-env.py})"
      case "$QUICKINTOSH_RENDERER" in threaded|basic) export QSG_RENDER_LOOP="$QUICKINTOSH_RENDERER" ;; esac
      export QUICKINTOSH_CALCULATOR_ACTION="''${1:-}"
      exec qs -p ${quickintoshRoot}/calculator.qml --no-duplicate
    '';
  };
  wallpaperBenchmark = pkgs.writeShellApplication {
    name = "quickintosh-wallpaper-benchmark";
    runtimeInputs = [ quickintoshQs pkgs.ffmpeg pkgs.hyprland ];
    text = ''
      export QML_IMPORT_PATH="${quickintoshRendering}/lib/qt-6/qml:${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtmultimedia qt5compat ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia ])}:''${QT_PLUGIN_PATH:-}"
      exec ${pkgs.python3}/bin/python3 ${./quickintosh/live-backdrop/benchmark.py} --qs ${quickintoshQs}/bin/qs --qt-root ${quickintoshRoot} --daemon ${quickintoshAnima}/bin/quickintosh-animad --cli ${quickintoshAnima}/bin/quickintosh-anima "$@"
    '';
  };
  quickGamingDesktop = pkgs.runCommand "org.quickintosh.QuickGaming.desktop" {
    nativeBuildInputs = [ pkgs.imagemagick pkgs.desktop-file-utils ];
  } ''
    mkdir -p "$out/share/applications" "$out/share/pixmaps"
    leaf="$out/share/pixmaps/org.quickintosh.QuickGaming.png"
    # Keep the menu leaf legible at launcher sizes on light and dark wallpaper.
    magick ${./quickintosh/logo/artwork/quickintosh.png} -trim +repage \
      -gravity center -background none -extent 368x368 \
      \( +clone -channel A -morphology Dilate Disk:6 +channel -fill '#24262a' -colorize 100 \) \
      +swap -compose over -composite "$leaf"
    entry="$out/share/applications/org.quickintosh.QuickGaming.desktop"
    substitute ${./quickintosh/gaming/org.quickintosh.QuickGaming.desktop.in} "$entry" \
      --replace-fail '@quickintosh@' '${quickintoshShellPackage}/bin/quickintosh' \
      --replace-fail '@leaf@' "$leaf"
    desktop-file-validate "$entry"
  '';
  calculatorDesktop = pkgs.makeDesktopItem {
    name = "org.quickintosh.Calculator";
    desktopName = "Calculator";
    genericName = "Calculator";
    comment = "Quickintosh scientific calculator, conversions and math notes";
    exec = "${calculatorLauncher}/bin/quickintosh-calculator";
    icon = "accessories-calculator";
    categories = [ "Utility" "Calculator" ];
    keywords = [ "calculadora" "calculatrice" "math" "calculator" "convert" ];
    startupWMClass = "org.quickintosh.Calculator";
  };
  appStore = import ./quickintosh/app-store { inherit pkgs storePkgs; };
  intelligenceTunnelRuntime = import ./quickintosh/intelligence/tunnel-runtime.nix { inherit pkgs; };
  intelligenceAgentBrowser = pkgs.writeShellScript "quickintosh-agent-browser" ''
    exec ${pkgs.chromium}/bin/chromium --ozone-platform=wayland "$@"
  '';
  intelligenceWebRuntime = import ./quickintosh/intelligence/upstream-runtime.nix { inherit pkgs; };
  intelligencePopup = import ./quickintosh/intelligence/popup.nix { inherit pkgs; };
  activityMonitorPython = pkgs.python3.withPackages (ps: [ ps.pyside6 ps.psutil ps.pygobject3 ]);
  intelligence = pkgs.writeShellApplication {
    name = "quickintosh-intelligence";
    runtimeInputs = [ pkgs.nodejs_24 pkgs.codex pkgs.xdg-utils pkgs.pulseaudio pkgs.pipewire ];
    text = ''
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
      export QT_PLUGIN_PATH="${pkgs.kdePackages.layer-shell-qt}/lib/qt-6/plugins:''${QT_PLUGIN_PATH:-}"
      exec ${activityMonitorPython}/bin/python3 -S ${quickintoshRoot}/intelligence/control.py "$@"
    '';
  };
  musicRecognitionPython = import ./quickintosh/intelligence/shazamio.nix { inherit pkgs; };
  musicRecognition = pkgs.writeShellApplication {
    name = "quickintosh-recognize-music";
    runtimeInputs = [ intelligence pkgs.pulseaudio pkgs.libnotify pkgs.xdg-utils ];
    text = ''
      exec ${musicRecognitionPython}/bin/python3 ${quickintoshRoot}/intelligence/recognize_music.py "$@"
    '';
  };
  activityMonitor = pkgs.writeShellScriptBin "quickintosh-activity-monitor" ''
    export QUICKINTOSH_CLI="''${QUICKINTOSH_CLI:-quickintosh}"
    export QUICKINTOSH_TRAFFIC_ASSETS=${tahoeGtk}/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets
    export QUICKINTOSH_WINDOW_STATE=${quickintoshRoot}/window-controls/window_state.py
    exec ${activityMonitorPython}/bin/python3 ${./quickintosh/activity-monitor}/app.py "$@"
  '';
  activityMonitorDesktop = pkgs.makeDesktopItem {
    name = "org.quickintosh.ActivityMonitor";
    desktopName = "Activity Monitor";
    genericName = "System Monitor";
    exec = "${activityMonitor}/bin/quickintosh-activity-monitor";
    icon = "utilities-system-monitor";
    categories = [ "System" "Monitor" ];
    keywords = [ "process" "CPU" "memory" "task manager" "monitor" ];
    startupWMClass = "org.quickintosh.ActivityMonitor";
  };
  quickintoshCloud = pkgs.writeShellApplication {
    name = "quickintosh-cloud";
    runtimeInputs = [ pkgs.rclone pkgs.fuse3 pkgs.coreutils pkgs.xdg-utils ];
    text = ''
      export QUICKINTOSH_CLOUD_COMMAND="$0"
      export QUICKINTOSH_RCLONE=${pkgs.rclone}/bin/rclone
      export QUICKINTOSH_FUSERMOUNT=${pkgs.fuse3}/bin/fusermount3
      exec ${pkgs.python3}/bin/python3 ${./quickintosh/cloud-drives}/cloud.py "$@"
    '';
  };
  quickintoshPackage = pkgs.runCommand "quickintosh" {} ''
    mkdir -p $out/bin $out/share/applications
    ln -s ${pkgs.asar}/bin/asar $out/bin/asar
    ln -s ${quickintoshCloud}/bin/quickintosh-cloud $out/bin/quickintosh-cloud
    ln -s ${activityMonitor}/bin/quickintosh-activity-monitor $out/bin/quickintosh-activity-monitor
    ln -s ${activityMonitorDesktop}/share/applications/* $out/share/applications/
    ln -s ${quickintoshShellPackage}/bin/quickintosh $out/bin/quickintosh
    ln -s ${finder}/bin/quickintosh-finder $out/bin/quickintosh-finder
    ln -s ${quickLookOpener}/bin/quickintosh-quicklook $out/bin/quickintosh-quicklook
    ln -s ${appStore}/bin/quickintosh-app-store $out/bin/quickintosh-app-store
    # Keep the standalone Nix package as complete as the NixOS session.
    for package in ${musicRecognition} ${intelligence} ${shelfJobRunner} ${shelfMcp} ${calculatorLauncher} ${desktopProfile} ${quickintoshAnima} ${wallpaperBenchmark}; do
      for command in "$package"/bin/*; do
        ln -s "$command" "$out/bin/$(basename "$command")"
      done
    done
    for desktop in ${finderDesktop} ${quickLookDesktop} ${calculatorDesktop} ${quickGamingDesktop} ${appStore}; do
      ln -s "$desktop"/share/applications/* $out/share/applications/
    done
  '';
  eqshRoot = pkgs.stdenvNoCC.mkDerivation {
    pname = "eqsh-source";
    version = "26.1.1-${builtins.substring 0 8 eqsh-src.rev}";
    src = eqsh-src;
    dontBuild = true;
    dontFixup = true;
    installPhase = ''
      cp -r eqsh $out
      chmod -R u+w $out
      ${pkgs.python3}/bin/python3 ${./eqsh/patch-source.py} $out ${./eqsh/ipc.qml}
    '';
  };
  eqshPackage = (pkgs.writeShellApplication {
    name = "eqsh";
    runtimeInputs = [ quickintoshQs pkgs.python3 pkgs.coreutils pkgs.findutils pkgs.gnugrep pkgs.gawk pkgs.gnused pkgs.util-linux
      pkgs.pipewire pkgs.wireplumber pkgs.networkmanager pkgs.bluez pkgs.upower pkgs.playerctl
      pkgs.wl-clipboard pkgs.cliphist pkgs.grim pkgs.slurp pkgs.satty pkgs.brightnessctl pkgs.ddcutil
      pkgs.hyprland pkgs.curl pkgs.jq pkgs.glib pkgs.xdg-utils pkgs.which pkgs.procps ];
    text = ''
      python3 ${./eqsh/bootstrap.py}
      export QML_IMPORT_PATH="${lib.makeSearchPath "lib/qt-6/qml" (with pkgs.qt6; [ qtmultimedia qt5compat qtsvg ])}:''${QML_IMPORT_PATH:-}"
      export QT_PLUGIN_PATH="${lib.makeSearchPath "lib/qt-6/plugins" (with pkgs.qt6; [ qtmultimedia qtimageformats ])}:''${QT_PLUGIN_PATH:-}"
      export FONTCONFIG_FILE=${pkgs.makeFontsConf { fontDirectories = [ (eqsh-src + "/eqsh/media/fonts") ]; }}
      exec ${quickintoshQs}/bin/qs -p ${eqshRoot} "$@"
    '';
  }).overrideAttrs { version = eqshRoot.version; };
  shells = {
    default = "noctalia";
    shells = {
      noctalia = {
        label = "Noctalia C++";
        version = pkgs.noctalia-shell.version;
      };
      noctalia-legacy = {
        label = "Noctalia Stable (Legacy/Quickshell)";
        version = noctaliaLegacyVersion;
      };
      eqsh = { label = "eqSh"; version = eqshRoot.version; };
      quickintosh = {
        label = "Quickintosh";
        version = quickintoshRoot.version;
      };
      caelestia = {
        label = "Caelestia Shell";
        version = caelestiaPackage.version;
      };
    };
  };
  shellManifest = pkgs.writeText "nixos-rice-shells.json" (builtins.toJSON shells);
  riceShell = pkgs.stdenvNoCC.mkDerivation {
    pname = "rice-shell-manager";
    version = "1.0.0";
    src = ./rice;
    nativeBuildInputs = [ pkgs.makeWrapper ];
    dontBuild = true;
    installPhase = ''
      install -Dm755 rice-shell.py $out/libexec/rice-shell/rice-shell.py
      install -Dm644 browser_bind.py $out/libexec/rice-shell/browser_bind.py
      install -Dm644 legacy_glass.py $out/libexec/rice-shell/legacy_glass.py
      install -Dm644 ${./quickintosh/appearance-polish/brightness.py} $out/libexec/rice-shell/brightness.py
      makeWrapper ${pkgs.python3}/bin/python3 $out/bin/rice-shell \
        --add-flags "$out/libexec/rice-shell/rice-shell.py" \
        --set-default RICE_SHELL_MANIFEST /etc/nixos-rice/shells.json \
        --prefix PATH : ${
          lib.makeBinPath [
            desktopProfile
            caelestiaPackage
            caelestiaCli
            pkgs.coreutils
            pkgs.brightnessctl
            pkgs.ddcutil
            pkgs.fuzzel
            pkgs.grim
            pkgs.hyprland
            pkgs.hyprsunset
            pkgs.noctalia-shell
            noctaliaLegacyPackage
            quickintoshShellPackage
            eqshPackage
            pkgs.procps
            pkgs.slurp
            pkgs.wf-recorder
            pkgs.wireplumber
            pkgs.wl-clipboard
          ]
        }
    '';
    meta = {
      description = "Runtime desktop-shell selector for Noctalia C++, Noctalia legacy and Caelestia";
      license = lib.licenses.mit;
      mainProgram = "rice-shell";
      platforms = lib.platforms.linux;
    };
  };
  riceManager = pkgs.stdenvNoCC.mkDerivation {
    pname = "nixos-rice-manager";
    version = "1.0.0";
    src = ./rice;
    nativeBuildInputs = [ pkgs.makeWrapper ];
    dontBuild = true;
    installPhase = ''
      install -Dm755 rice-manager.py $out/libexec/nixos-rice/rice-manager.py
      install -Dm644 catalog.json $out/share/nixos-rice/catalog.json
      makeWrapper ${pkgs.python3}/bin/python3 $out/bin/rice-manager \
        --add-flags "$out/libexec/nixos-rice/rice-manager.py" \
        --set-default RICE_CATALOG /etc/nixos-rice/rices.json \
        --set-default RICE_SHELL_BIN ${riceShell}/bin/rice-shell \
        --prefix PATH : ${
          lib.makeBinPath [
            caelestiaPackage
            caelestiaCli
            pkgs.coreutils
            pkgs.kitty
            pkgs.noctalia-shell
            noctaliaLegacyPackage
            riceShell
          ]
        }
    '';
    meta = {
      description = "Transactional rice profiles for Noctalia and Caelestia";
      license = lib.licenses.mit;
      mainProgram = "rice-manager";
      platforms = lib.platforms.linux;
    };
  };
  shellDefaults = pkgs.writeText "caelestia-shell-defaults.json" (
    builtins.toJSON {
      general = {
        showOverFullscreen = true;
        apps = {
          terminal = [ "kitty" ];
          audio = [ "pavucontrol" ];
          playback = [ "mpv" ];
          explorer = [ "dolphin" ];
        };
        idle.timeouts = [
          {
            timeout = 600;
            idleAction = "dpms off";
            returnAction = "dpms on";
          }
          {
            timeout = 660;
            idleAction = "lock";
          }
          {
            enabled = false;
            timeout = 1800;
            idleAction = [ "suspendThenHibernate" ];
          }
        ];
      };
      paths.wallpaperDir = "${riceHome}/Pictures/Wallpapers";
    }
  );
  cliDefaults = pkgs.writeText "caelestia-cli-defaults.json" (
    builtins.toJSON {
      theme = {
        enableTerm = false;
        enableHypr = false;
        enableDiscord = false;
        enableSpicetify = false;
        enablePandora = false;
        enableFuzzel = true;
        enableBtop = false;
        enableNvtop = false;
        enableHtop = false;
        enableGtk = false;
        enableQt = false;
        enableWarp = false;
        enableChromium = false;
        enableZed = false;
        enableCava = false;
      };
    }
  );
in
{
  # Expose the exact installed wrapper as a cheap, explicit source-update
  # target without searching through environment.systemPackages.
  system.build.noctaliaLegacy = noctaliaLegacyPackage;
  system.build.quickintosh = quickintoshPackage;
  system.build.quickintoshClose = pkgs.writeShellApplication {
    name = "quickintosh-close";
    runtimeInputs = [ quickintoshQs pkgs.util-linux pkgs.jq pkgs.coreutils pkgs.procps ];
    text = builtins.readFile ./rice/close-active.sh;
  };
  system.build.quickintoshActivityMonitor = activityMonitor;
  system.build.quickintoshControllerPhotos = controllerPhotos;
  system.build.quickintoshControllers = controllerManager;
  system.build.quickintoshGamingPython = gamingPython;
  # Moonlight discovery and streaming on private IPv4 networks only.
  # Never expose Sunshine's administrative port (47990).
  services.avahi.enable = lib.mkDefault true;
  services.avahi.publish = {
    enable = lib.mkDefault true;
    userServices = lib.mkDefault true;
    addresses = lib.mkDefault true;
  };
  networking.firewall = let
    networks = [ "10.0.0.0/8" "172.16.0.0/12" "192.168.0.0/16" ];
    ports = { tcp = "47984,47989,48010"; udp = "47998,47999,48000,48002,48010"; };
  in {
    extraInputRules = lib.mkIf config.networking.nftables.enable
      (lib.concatStringsSep "\n" (lib.mapAttrsToList (proto: values:
        "ip saddr { ${lib.concatStringsSep ", " networks} } ${proto} dport { ${values} } accept"
      ) ports));
    extraCommands = lib.mkIf (!config.networking.nftables.enable)
      (lib.concatMapStringsSep "\n" (network: lib.concatStringsSep "\n"
        (lib.mapAttrsToList (proto: values:
          "iptables -A nixos-fw -s ${network} -p ${proto} -m multiport --dports ${values} -j nixos-fw-accept"
        ) ports)) networks);
  };
  boot.kernelModules = [ "uinput" ];
  environment.etc."udev/rules.d/70-quickgaming-input.rules".text = ''
    KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess"
  '';
  system.build.quickintoshGamingStream = gamingStream;
  system.build.quickintoshSource = quickintoshRoot;
  system.build.quickintoshWindowFrames = quickintoshWindowFrames;
  system.build.quickintoshGlass = quickintoshWindowGlass;
  system.build.quickintoshGeometry = quickintoshGeometry;
  system.build.quickintoshFinderTheme = finderThemeLive;
  system.build.appleEmoji = appleEmojiFont;
  system.build.quickintoshGtk = tahoeGtk;
  system.build.quickintoshIcons = tahoeIcons;
  fonts.packages = [ appleEmojiFont (pkgs.runCommand "quickintosh-sf-fonts" {} ''
    mkdir -p $out/share/fonts/opentype
    for family in SFM SFPD SFPT SFPR; do
      ln -s ${quickintosh-src}/assets/fonts/$family $out/share/fonts/opentype/$family
    done
  '') ];
  fonts.fontconfig.defaultFonts.emoji = lib.mkBefore [ "Apple Color Emoji" ];
  fonts.fontconfig.localConf = ''
    <match target="pattern"><test name="family" compare="eq"><string>Noto Color Emoji</string></test><edit name="family" mode="prepend" binding="strong"><string>Apple Color Emoji</string></edit></match>
  '';
  system.build.rosa-islandd = rosaIslandd;
  system.build.eqsh = eqshPackage;
  security.pam.services.eqsh-lock = { };
  system.build.riceShell = riceShell;
  security.pam.services.quickintosh-lock = { };
  security.pam.services.quickintosh-lock-fprint = { };

  # D-Bus activation is needed by the file manager's trash, metadata and removable-device backends.
  # These are filesystem capabilities; rice selection still owns all appearance/defaults.
  programs.fuse.enable = lib.mkDefault true;
  services.dbus.packages = [ pkgs.gvfs ];
  systemd.packages = [ pkgs.gvfs ];
  environment.sessionVariables.LD_LIBRARY_PATH = lib.makeLibraryPath [ pkgs.libdbusmenu ];
  systemd.user.services.pipewire.environment.LADSPA_PATH =
    lib.mkIf (supportsWineAudio && config.services.pipewire.enable)
      (lib.mkDefault "${wineAudio}/lib/ladspa:/run/current-system/sw/lib/ladspa:%h/.nix-profile/lib/ladspa:%h/.ladspa:/usr/local/lib/ladspa:/usr/lib64/ladspa:/usr/lib/ladspa");
  systemd.user.services.quickintosh-startup-router = {
    description = "Keep legacy Quickintosh startup on the selected user router";
    wantedBy = [ "default.target" ];
    before = [ "graphical-session-pre.target" ];
    unitConfig.ConditionUser = riceUser;
    serviceConfig = {
      Type = "oneshot";
      ExecStart = "${pkgs.python3}/bin/python3 ${../tools/repair-startup-router.py}";
      RemainAfterExit = true;
    };
  };
  services.udisks2.enable = true;
  environment.systemPackages = [ controllerPhotos activityMonitor activityMonitorDesktop intelligence musicRecognition shelfJobRunner shelfMcp desktopProfile finder finderDesktop riceFileManager quickLookOpener quickLookDesktop calculatorLauncher calculatorDesktop quickGamingDesktop appStore quickintoshAnima wallpaperBenchmark
    pkgs.noctalia-shell
    noctaliaLegacyPackage
    quickintoshShellPackage
    quickintoshPackage
    eqshPackage
    caelestiaPackage
    caelestiaCli
    riceShell
    riceManager
  ];

  environment.etc."nixos-rice/shells.json".source = shellManifest;
  environment.etc."nixos-rice/rices.json".source = ./rice/catalog.json;

  # Merge safe defaults into an existing hand-edited Caelestia setup. User
  # values win, so Nexus remains the source of truth after the first rebuild.
  system.activationScripts.caelestia-config = {
    deps = [ "users" ];
    text = ''
      config_dir=${riceHome}/.config/caelestia
      mkdir -p "$config_dir"
      chown ${riceUser}:users "$config_dir"

      merge_config() {
        defaults="$1"
        destination="$2"
        temporary="$destination.tmp"
        if [ -f "$destination" ]; then
          ${pkgs.jq}/bin/jq -S -s '.[0] * .[1]' "$defaults" "$destination" > "$temporary"
        else
          ${pkgs.jq}/bin/jq -S . "$defaults" > "$temporary"
        fi
        if ! ${pkgs.diffutils}/bin/cmp -s "$temporary" "$destination"; then
          ${pkgs.coreutils}/bin/mv "$temporary" "$destination"
        else
          ${pkgs.coreutils}/bin/rm -f "$temporary"
        fi
        chown ${riceUser}:users "$destination"
        chmod 600 "$destination"
      }

      merge_config ${shellDefaults} "$config_dir/shell.json"
      merge_config ${cliDefaults} "$config_dir/cli.json"
    '';
  };
}
