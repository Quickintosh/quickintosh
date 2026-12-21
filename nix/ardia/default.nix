{ pkgs }:
let
  # Fetch the original AppImage on the target. Never package a user profile.
  version = "0.2.51";
  src = pkgs.fetchurl {
    url = "https://github.com/ardia-browser/ardia/releases/download/v${version}/Ardia-${version}-linux-x64.AppImage";
    sha256 = "5f5b687e9dbee9feda1006fb71ed9174f683aeba9d64d5bbf8ffab3ab214c9db";
  };
  contents = pkgs.appimageTools.extract {
    pname = "quickintosh-ardia";
    inherit version src;
    postExtract = ''
      cd "$out/lib/ardia"
      chmod u+w .
      mkdir -p cli-bundled/current
      tar -xzf cli/ardia-cli-${version}-linux-x64.tar.gz -C cli-bundled/current --strip-components=1
      test -x cli-bundled/current/bin/ardia
    '';
  };
  # The sandbox replaces /usr, which hides the host's fonts and breaks Arch's
  # /etc/fonts/conf.d links. Mount the fonts elsewhere and bring working rules.
  # 50-user.conf in those rules still applies the Quickintosh SF Pro defaults.
  fontsConf = pkgs.makeFontsConf {
    fontDirectories = [ pkgs.liberation_ttf (import ../../modules/quickintosh/emoji/font.nix { inherit pkgs; }) ];
    impureFontDirectories = [
      "/.host-fonts" "/.host-local-fonts"
      "~/.nix-profile/share/fonts" "/nix/var/nix/profiles/default/share/fonts"
    ];
    includes = [
      ../../modules/quickintosh/emoji/fontconfig.conf
      "${pkgs.fontconfig.out}/etc/fonts/conf.d"
      "/etc/fonts/conf.d"
    ];
  };
  downloadFolder = pkgs.writeShellApplication {
    name = "quickintosh-ardia-download-folder";
    runtimeInputs = [ pkgs.coreutils pkgs.jq pkgs.xdg-user-dirs ];
    text = builtins.readFile ./download-folder.sh;
  };
  browser = pkgs.appimageTools.wrapAppImage {
    pname = "ardia-browser";
    inherit version contents src;
    extraBwrapArgs = [
      "--ro-bind-try /usr/share/fonts /.host-fonts"
      "--ro-bind-try /usr/local/share/fonts /.host-local-fonts"
    ];
    profile = ''
      # Never inherit the shell's FONTCONFIG_FILE: it lists only widget fonts.
      export FONTCONFIG_FILE=${fontsConf}
      export ARDIA_DATA_DIR="$HOME/.local/share/quickintosh/ardia-profile"
      config="$ARDIA_DATA_DIR/config/config.json"
      if [ ! -e "$config" ] && [ ! -L "$config" ]; then
        (umask 077
         mkdir -p "$ARDIA_DATA_DIR/config" &&
         set -C && printf '%s\n' '{"settings":{"windowButtons":"trafficLights"}}' > "$config"
        ) || test -f "$config" || exit 1
      fi
      unset config
      # Downloads go to the desktop's Downloads folder, never inside the profile.
      ${downloadFolder}/bin/quickintosh-ardia-download-folder || true
      export ARDIA_CLI_HOME=${contents}/lib/ardia/cli-bundled
    '';
  };
in pkgs.runCommand "quickintosh-ardia-${version}" {} ''
  mkdir -p $out/bin $out/share/applications
  ln -s ${contents} $out/appdir
  ln -s ${browser}/bin/ardia-browser $out/bin/ardia
  ln -s ardia $out/bin/ardia-browser
  test -x $out/bin/ardia
  test -f $out/appdir/ardia.png
  substitute ${contents}/ardia.desktop "$out/share/applications/quickintosh-ardia.desktop" \
    --replace-fail 'Name=Ardia' 'Name=Ardia (Quickintosh)' \
    --replace-fail 'Exec=AppRun %U' "Exec=$out/bin/ardia-browser %U" \
    --replace-fail 'Icon=ardia' "Icon=$out/appdir/ardia.png"
''
