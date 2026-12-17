set -eu
for protocol in ext-workspace ext-image-capture-source ext-image-copy-capture ext-foreign-toplevel-list workspace; do
    xml="$protocol.xml"
    if [ "$protocol" != workspace ]; then xml="$protocols/staging/$protocol/$protocol-v1.xml"; fi
    wayland-scanner client-header "$xml" "$protocol.h"
    wayland-scanner private-code "$xml" "$protocol.c"
done
cc -O2 -Wall -Werror *.c -o capture $(pkg-config --cflags --libs wayland-client cairo glib-2.0)
