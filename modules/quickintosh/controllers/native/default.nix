{ pkgs }:
let
  rev = "f0e9ec465dd6b976c34ce20bde27a149a1815926";
  base = "https://raw.githubusercontent.com/mdqinc/SDL_GameControllerDB/${rev}";
  database = pkgs.fetchurl {
    url = "${base}/gamecontrollerdb.txt";
    hash = "sha256-NdnSMeXywrr+CuNGf3pD4KEJsGhPYlgXLaDtkTVA1fA=";
  };
  notice = pkgs.fetchurl {
    url = "${base}/LICENSE";
    hash = "sha256-l/NbMCs2FoDsHokeldLVIJe7lav/NhQ0kW2Z3BMF8Sc=";
  };
in pkgs.stdenv.mkDerivation {
  pname = "quickintosh-controllers";
  version = "1";
  src = ./.;
  nativeBuildInputs = [ pkgs.pkg-config ];
  buildInputs = with pkgs; [ qt6.qtbase sdl3 systemd libevdev ];
  dontWrapQtApps = true;
  buildPhase = ''
    ${pkgs.python3}/bin/python3 mappings.py ${database} gamecontrollerdb.txt
    $CXX -std=c++20 -Wall -Wextra -pthread main.cpp -o controllers $(pkg-config --cflags --libs Qt6Network sdl3 libudev libevdev libsystemd)
  '';
  doCheck = true;
  checkPhase = ''
    export XDG_RUNTIME_DIR=$(mktemp -d) HOME=$(mktemp -d)
    ./controllers --self-test
  '';
  installPhase = ''
    install -Dm755 controllers $out/bin/quickintosh-controllers
    install -Dm644 gamecontrollerdb.txt $out/share/quickintosh/gamecontrollerdb.txt
    install -Dm644 ${notice} $out/share/licenses/SDL_GameControllerDB/LICENSE
  '';
}
