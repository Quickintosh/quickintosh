# Players only run for an explicit sign-in, refresh or game launch.
{ pkgs }:
let
  inherit (pkgs) lib;
  arm = pkgs.stdenv.hostPlatform.isAarch64;
  version = "1.0.8";
  revision = "6099270dca3e9b0f59b9f889c0666d3f0e9adca8";
  upstream = pkgs.fetchzip {
    url = "https://codeload.github.com/OpenCloudGaming/OpenNOW/tar.gz/${revision}";
    extension = "tar.gz";
    hash = "sha256-mGteZX4vfjHPOdebyzz2GuuW+cjhdLiwMzJ8GpisQek=";
  };
  # The standalone application's account vault is independent. Use the
  # same isolated vault in both the catalogue worker and the Qt player.
  # If no keyring is available its private fallback is session-only.
  core = pkgs.rustPlatform.buildRustPackage {
    pname = "quickgaming-opennow-core";
    inherit version;
    src = upstream;
    buildAndTestSubdir = "native/opennow-core";
    cargoRoot = "native/opennow-core";
    cargoLock.lockFile = ./Cargo.lock;
    nativeBuildInputs = [ pkgs.pkg-config ];
    buildInputs = [ pkgs.dbus ];
    OPENNOW_BUILD_VERSION = version;
    postPatch = ''
      substituteInPlace native/opennow-core/src/credential_vault.rs \
        --replace-fail '"app.opennow.auth"' '"org.quickintosh.QuickGaming.gfn"' \
        --replace-fail 'data_dir.join("fallback-sessions")' \
          'PathBuf::from(std::env::var_os("QUICKGAMING_GFN_RUNTIME").expect("Missing QuickGaming session directory")).join("fallback-sessions")'
      substituteInPlace native/opennow-core/src/push/store.rs \
        --replace-fail '"app.opennow.push"' '"org.quickintosh.QuickGaming.gfn.push"'
    '';
    # Upstream integration suites need its SDK, writable user accounts and
    # external services. The private protocol checks run against this binary.
    doCheck = false;
    postInstall = ''
      test -x "$out/bin/opennow-core"
      install -Dm644 ${./OpenNOW.LICENSE} "$out/share/licenses/opennow/LICENSE"
    '';
  };
  src = pkgs.fetchurl {
    url = "https://github.com/OpenCloudGaming/OpenNOW/releases/download/v${version}/OpenNOW-Qt-${version}-Linux-${if arm then "arm64" else "x64"}.AppImage";
    sha256 = if arm then "98fde1a7a93fb34541fa7fbc2c768efeb77e7fc51938d45df2870396f3f8d38f"
                   else "f7a4baa30420917755e62fab7c15964bc2b92a46e19895f9352439fb976bf6f7";
  };
  contents = pkgs.appimageTools.extract {
    pname = "quickgaming-opennow";
    inherit version src;
  };
  # Keep the media engine and the headers from exactly the same upstream
  # release. The Qt window and its input handling are built from source.
  media = pkgs.stdenv.mkDerivation {
    pname = "quickgaming-streamer";
    inherit version;
    dontUnpack = true;
    nativeBuildInputs = [ pkgs.autoPatchelfHook ];
    buildInputs = with pkgs; [ stdenv.cc.cc.lib libva libdrm ];
    runtimeDependencies = with pkgs; [
      alsa-lib libopus libpulseaudio vulkan-loader libglvnd libxkbcommon wayland
    ];
    installPhase = ''
      install -Dm755 ${contents}/usr/lib/libopennow_streamer_ffi.so \
        $out/lib/libopennow_streamer_ffi.so
      cp -r ${contents}/usr/share/doc/opennow $out/notices
    '';
    meta.sourceProvenance = [ lib.sourceTypes.binaryNativeCode ];
  };
  gfn = pkgs.stdenv.mkDerivation {
    pname = "quickgaming-opennow";
    inherit version;
    src = upstream;
    patches = [ ./opennow-quickgaming.patch ];
    postPatch = ''
      cp ${./QuickGamingInput.h} opennow-qt/src/app/QuickGamingInput.h
      cp ${../GameLaunchScene.qml} opennow-qt/qml/screens/GameLaunchScene.qml
      cp ${./StreamLaunch.qml} opennow-qt/qml/screens/StreamLaunch.qml
      # Required only by the offline console queue exercise.
      echo 'qt_add_resources(opennow-qt quickgaming_queue_test PREFIX "/acceptance" BASE tests FILES tests/PendingSettingsClient.qml)' >> opennow-qt/CMakeLists.txt
    '';
    nativeBuildInputs = with pkgs; [
      cmake ninja pkg-config wayland-scanner qt6.wrapQtAppsHook qt6.qtshadertools
    ];
    buildInputs = with pkgs; [
      qt6.qtbase qt6.qtdeclarative qt6.qtmultimedia qt6.qtsvg qt6.qtwayland qt6.qtimageformats
      sdl3 wayland wayland-protocols vulkan-headers vulkan-loader
    ];
    cmakeDir = "../opennow-qt";
    cmakeFlags = [
      "-DOPENNOW_BUILD_VERSION=${version}"
      "-DQUICKGAMING_FFI=${media}/lib/libopennow_streamer_ffi.so"
    ];
    postInstall = ''
      mv $out/bin/opennow-qt $out/bin/quickgaming-opennow
      ln -s ${core}/bin/opennow-core $out/bin/opennow-core
      install -Dm644 ${../../logo/artwork/quickintosh.png} $out/share/quickgaming/leaf.png
      mkdir -p $out/share/licenses
      ln -s ${media}/notices $out/share/licenses/opennow
      ln -s ${media}/notices/THIRD_PARTY_NOTICES $out/bin/THIRD_PARTY_NOTICES
    '';
    # Wrap just the GUI. The core symlink must stay a plain executable.
    dontWrapQtApps = true;
    preFixup = ''
      wrapQtApp "$out/bin/quickgaming-opennow" \
        --unset QTWEBENGINEPROCESS_PATH --unset QML2_IMPORT_PATH \
        --prefix LD_LIBRARY_PATH : ${media}/lib --suffix LD_LIBRARY_PATH : /run/opengl-driver/lib \
        --set QT_QPA_PLATFORM 'wayland;xcb'
    '';
  };

  # Exact modules from the Greenlight desktop player and platform client.
  # Only runtime packages are unpacked. No package scripts or npm at runtime.
  npm = name: v: hash: pkgs.fetchurl {
    url = "https://registry.npmjs.org/${name}/-/${name}-${v}.tgz";
    inherit hash;
  };
  deps = {
    xal-node = npm "xal-node" "1.1.6-beta2" "sha512-C5yyxVl+jJWwk7CFqSMytvOuNX3l/jqx/fMNSQzfInjnL/bnstuCCEyBeXAZ2t2dQYeG/fWiscJ35wAT0V2AXg==";
    uuid = npm "uuid" "14.0.3" "sha512-Sc5u1VVln93y1Xnz4R+CunOZc7R9LUcTmhj7Rc7Eg3HVcf7rVn2FOoa812fe0W8p3jD7xeoGSYbfqCGGH2B6xw==";
    jose = npm "jose" "5.10.0" "sha512-s+3Al/p9g32Iq+oqXxkW//7jk2Vig6FF1CFqzVXoTUXt2qz89YWbL+OwS17NFYEvxC35n0FKeGO2LGYSxeM2Gg==";
    xbox-xcloud-player = npm "xbox-xcloud-player" "0.2.11" "sha512-it21dku4zXA09se2QCLfnE1F8AcP2UBy5UvQskz7bZv08fW49Opy/OmZ/ncsjMT4YjfMCKe+5L4ZkLeWu5+93w==";
    events = npm "events" "3.3.0" "sha512-mQw+2fkQbALzQ7V0MY0IqdnXNOeTtP4r0lN9z7AAawCXgqea7bDii20AYrIBrFd/Hx0M2Ocz6S111CaFkUcb0Q==";
  };
  xbox = pkgs.runCommand "quickgaming-xbox-player" {
    nativeBuildInputs = [ pkgs.gnutar pkgs.gzip pkgs.nodejs_24 pkgs.esbuild ];
  } ''
    mkdir -p $out
    cd $out
    ${lib.concatStringsSep "\n" (lib.mapAttrsToList (name: archive: ''
      mkdir -p node_modules/${name}
      tar xzf ${archive} --no-same-owner --strip-components=1 -C node_modules/${name}
    '') deps)}
    cp ${./xbox-account.cjs} xbox-account.cjs
    cp ${./xbox-stream.cjs} xbox-stream.cjs
    cp ${./xbox-player.cjs} xbox-player.cjs
    cp ${./preload.cjs} preload.cjs
    cp ${./input-status.cjs} input-status.cjs
    cp ${./renderer.cjs} renderer.cjs
    cp ${./player.html} player.html
    cp ${./player.css} player.css
    cp ${../../logo/artwork/quickintosh.png} leaf.png
    cp ${./Greenlight.LICENSE} Greenlight.LICENSE
    cp ${./stream-pad.cjs} stream-pad.cjs
    esbuild renderer.cjs --bundle --platform=browser --outfile=renderer.js --log-level=warning
    node -e 'require("./xbox-account.cjs"); require("./xbox-stream.cjs")'
  '';
in pkgs.runCommand "quickgaming-streaming" {
  nativeBuildInputs = [ pkgs.makeWrapper ];
  passthru = { inherit core xbox gfn media; };
} ''
  mkdir -p "$out/bin"
  ln -s ${gfn}/bin/quickgaming-opennow "$out/bin/"
  ln -s ${core}/bin/opennow-core "$out/bin/quickgaming-opennow-core"
  makeWrapper ${pkgs.nodejs_24}/bin/node "$out/bin/quickgaming-xbox-account" \
    --unset NODE_OPTIONS --unset NODE_PATH \
    --prefix PATH : ${lib.makeBinPath [ pkgs.libsecret ]} --add-flags ${xbox}/xbox-account.cjs
  makeWrapper ${pkgs.electron}/bin/electron "$out/bin/quickgaming-xbox" \
    --unset NODE_OPTIONS --unset NODE_PATH --unset ELECTRON_RUN_AS_NODE \
    --prefix PATH : ${lib.makeBinPath [ pkgs.libsecret ]} \
    --add-flags "--ozone-platform-hint=auto --class=org.quickintosh.QuickGaming.Xbox ${xbox}/xbox-player.cjs"
''
