# One GPU wrapper for every non-NixOS machine. Mesa comes from nixGL; the NVIDIA
# driver comes from the host at launch, so nothing proprietary is built or cached.
{ pkgs, mesa }:
let
  egl = pkgs.runCommand "quickintosh-nvidia-egl-platforms" { } ''
    mkdir $out
    for package in ${pkgs.egl-gbm} ${pkgs.egl-wayland} ${pkgs.egl-wayland2} ${pkgs.egl-x11}; do
      ln -s $package/lib/libnvidia-egl-*.so.1 $out/
    done
  '';
  host = pkgs.runCommand "quickintosh-host-nvidia" { } ''
    mkdir -p $out/bin
    substitute ${./host-nvidia.sh} $out/bin/host-nvidia \
      --replace-fail @bash@ ${pkgs.runtimeShell} \
      --replace-fail @coreutils@ ${pkgs.coreutils} \
      --replace-fail @egl@ ${egl}
    chmod +x $out/bin/host-nvidia
    ${pkgs.shellcheck}/bin/shellcheck $out/bin/host-nvidia
  '';
# Installed updaters accept only store names matching nixGL[A-Za-z]+.
in pkgs.runCommand "nixGLHost" { } ''
  mkdir -p $out/bin $out/lib
  cat > $out/bin/nixGL <<'EOF'
  #!${pkgs.runtimeShell}
  exec ${mesa}/bin/nixGLIntel ${host}/bin/host-nvidia "$@"
  EOF
  chmod +x $out/bin/nixGL
  # arch/gpu_check.py opens the cards through this library.
  ln -s ${pkgs.libgbm}/lib/libgbm.so.1 $out/lib/
''
