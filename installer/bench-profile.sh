#!/usr/bin/env bash
# Benchmark only validation and user activation. Requires existing store paths.
set -euo pipefail
bundle=$(realpath -e "${1:?provide the arch bundle}")
graphics=$(realpath -e "${2:?provide the GPU wrapper}")
[[ $bundle == /nix/store/*-quickintosh-arch-bundle && $graphics == /nix/store/*-nixGL* ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for revision in 1794e3ed HEAD; do
    mkdir "$tmp/$revision"
    git archive "$revision" arch | tar -x -C "$tmp/$revision"
done
for revision in 1794e3ed HEAD HEAD 1794e3ed; do
    git rev-parse "$revision"
    bwrap --clearenv --setenv PATH /usr/bin --setenv HOME /home/test --setenv LANG C.UTF-8 \
        --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib /lib64 --symlink usr/bin /bin \
        --ro-bind /etc /etc --ro-bind /nix/store /nix/store --ro-bind "$tmp/$revision" /src \
        --proc /proc --dev /dev --tmpfs /tmp --dir /home/test --chdir /src \
        python - "$bundle" "$graphics" <<'PY'
import json, resource, sys, time
from pathlib import Path
sys.path.insert(0, '/src/arch')
from standalone import Activation, validate
bundle, gpu = map(Path, sys.argv[1:])
samples = [[], []]
for i in range(9):
    home = Path.home()/str(i)
    for group in samples:
        start = time.monotonic()
        validate(bundle, gpu)
        Activation(home, 'arch').activate(bundle, gpu)
        group.append(round((time.monotonic()-start)*1000, 2))
usage = resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps(dict(clean_ms=samples[0], repeat_ms=samples[1],
                      python_cpu_s=usage.ru_utime+usage.ru_stime, python_rss_kib=usage.ru_maxrss)))
PY
done
