{ pkgs }:
let
  python = pkgs.python312;
  ps = python.pkgs;
  arm = pkgs.stdenv.hostPlatform.isAarch64;
  core = ps.buildPythonPackage {
    pname = "shazamio-core"; version = "2.0.0"; format = "wheel";
    src = pkgs.fetchurl {
      url = if arm then "https://files.pythonhosted.org/packages/5a/f3/5f3474e9218d98bbb152aa1742de877e16dea404387a09e8bf211ec91c15/shazamio_core-2.0.0-cp310-abi3-manylinux_2_28_aarch64.whl" else "https://files.pythonhosted.org/packages/13/a1/9b4fe5c0a7a03565b4dcc9a7659c7877786ab395010342ff89671693ed60/shazamio_core-2.0.0-cp310-abi3-manylinux_2_28_x86_64.whl";
      sha256 = if arm then "b5fab1063d47bd13048aa316728e593ec2bb074a0ec2c05a56473556ddf9a962" else "66b4897a58c0c82b087acc7c8117f3ce8a30a89c8e17103f8ff35c45af11bb48";
    };
    nativeBuildInputs = [ pkgs.autoPatchelfHook ];
    buildInputs = [ pkgs.stdenv.cc.cc.lib pkgs.openssl ];
    pythonImportsCheck = [ "shazamio_core" ];
  };
  shazamio = ps.buildPythonPackage {
    pname = "shazamio"; version = "0.9.0"; format = "wheel";
    src = pkgs.fetchurl {
      url = "https://files.pythonhosted.org/packages/0f/fb/27267417f849f87f0013f9f154fb43a75d55a19eac025b74efef0a08e96a/shazamio-0.9.0-py3-none-any.whl";
      sha256 = "41ef42a74cd100ffdf498f48a74e702fe362ec1df3071e14b20f237dd6e82654";
    };
    dependencies = [ ps.aiohttp ps.aiohttp-retry ps.pydantic core ];
    pythonImportsCheck = [ "shazamio" ];
  };
in python.withPackages (_: [ shazamio ])
