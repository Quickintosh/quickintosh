# The voice companion that Discord clients load, and the tools that install it.
{ lib }:
lib.fileset.toSource {
  root = ../shell/src/rosa;
  fileset = lib.fileset.unions [
    ../shell/src/rosa/discord-bridge.js
    ../shell/src/rosa/electron-menu.cjs
    ../shell/src/rosa/guard.py
    ../shell/src/rosa/install-clients.py
    ../shell/src/rosa/main-hook.cjs
  ];
}
