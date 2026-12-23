# The shell's sources are the shell

The shell used to be produced at build time: 137 scripts rewrote an imported shell by searching for exact text, so no file in the repository showed what really ran, and a change could break a script far from it. `shell/src` now holds the files as they are installed, and the build only fills program paths (`@@name@@`), compiles shaders and adds the files listed in `shell/gaming.txt` and `shell/notices.txt`.

## Consequences

Updates of the projects the shell came from are no longer applied automatically: a change wanted from them is ported by hand. Their licenses and notices still apply and stay in `THIRD_PARTY.md`.
