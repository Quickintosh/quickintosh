#!@bash@
# Runs inside the Mesa wrapper and adds the NVIDIA driver installed on the host.
# The libraries must match the loaded kernel module, so they are linked at launch
# instead of being pinned: a driver update needs a reboot and nothing else.

warn() { printf 'Quickintosh: %s\n' "$*" >&2; }

link_driver() {
    local source=$1 target=$2 file
    @coreutils@/bin/mkdir "$target/gbm" "$target/egl_vendor.d" || return
    # The platform plugins link against the C library and come from Nix.
    @coreutils@/bin/ln -s @egl@/* "$target/" || return
    for file in "$source"/lib*nvidia*.so* "$source"/libcuda.so* "$source"/libnvcuvid.so*; do
        [[ -e $file && ${file##*/} != libnvidia-egl-* ]] || continue
        @coreutils@/bin/ln -s "$file" "$target/" || return
    done
    @coreutils@/bin/ln -s "$source/libnvidia-allocator.so.1" "$target/gbm/nvidia-drm_gbm.so" || return
    printf '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}\n' \
        >"$target/egl_vendor.d/10_nvidia.json"
}

add_nvidia() {
    local source='' dir version root farm draft
    [[ -r /proc/driver/nvidia/version ]] || return 0
    # Debian and Fedora keep 64-bit libraries outside /usr/lib.
    for dir in /usr/lib/x86_64-linux-gnu /usr/lib64 /usr/lib; do
        if [[ -e $dir/libEGL_nvidia.so.0 ]]; then source=$dir; break; fi
    done
    if [[ -z $source ]]; then
        warn 'The NVIDIA libraries are missing. Install nvidia-utils. Continuing with Mesa.'
        return
    fi
    version=$(@coreutils@/bin/readlink -f "$source/libEGL_nvidia.so.0")
    version=${version##*/libEGL_nvidia.so.}
    if [[ $(</proc/driver/nvidia/version) != *" $version "* ]]; then
        warn "The NVIDIA driver was updated to $version. Restart the computer to use it. Continuing with Mesa."
        return
    fi
    if [[ ! -d ${XDG_RUNTIME_DIR:-} ]]; then
        warn 'XDG_RUNTIME_DIR is missing, so the NVIDIA driver cannot be linked. Continuing with Mesa.'
        return
    fi
    root=$XDG_RUNTIME_DIR/quickintosh-gpu
    # A new wrapper or driver gets its own directory; running programs keep theirs.
    dir=${BASH_SOURCE[0]%/bin/*}
    farm=$root/$version-${dir##*/}
    if [[ ! -d $farm ]]; then
        if ! { @coreutils@/bin/mkdir -p "$root" && draft=$(@coreutils@/bin/mktemp -d "$root/.draft.XXXXXX"); }; then
            warn 'The NVIDIA driver could not be linked. Continuing with Mesa.'
            return
        fi
        # Publish atomically: several programs may start at once.
        if ! link_driver "$source" "$draft" || ! @coreutils@/bin/mv -T "$draft" "$farm" 2>/dev/null; then
            @coreutils@/bin/rm -rf -- "$draft"
            if [[ ! -d $farm ]]; then
                warn 'The NVIDIA driver could not be linked. Continuing with Mesa.'
                return
            fi
        fi
    fi
    export GBM_BACKENDS_PATH=$farm/gbm${GBM_BACKENDS_PATH:+:$GBM_BACKENDS_PATH}
    export __EGL_VENDOR_LIBRARY_FILENAMES=$farm/egl_vendor.d/10_nvidia.json${__EGL_VENDOR_LIBRARY_FILENAMES:+:$__EGL_VENDOR_LIBRARY_FILENAMES}
    export LD_LIBRARY_PATH=${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$farm
}

add_nvidia
exec "$@"
