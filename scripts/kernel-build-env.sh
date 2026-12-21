#!/usr/bin/env bash
# Isolated, rootless kernel build environment for the pc-trigger module.
#
# It never loads a module, never resets USB and never writes to a phone. It
# either uses the running kernel's headers on Wimblton, or downloads the pinned
# Ubuntu headers package from deps.lock and extracts it with dpkg-deb under
# build/kernel-env/. No root, apt or system change is needed.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

BUILD=0
PRINT_KDIR=0
RELEASE=${SE2020_KERNEL_RELEASE:-$(uname -r)}

usage() {
    cat <<'EOF'
Usage: scripts/kernel-build-env.sh [options]
  --build         compile the payload test and the kernel module (W=1, no load)
  --print-kdir    print only the header directory path
  --release REL   kernel release to build against (default: uname -r)
  --clean         remove build/kernel-env/<release> before setting up
  -h, --help      show this help
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --build) BUILD=1 ;;
        --print-kdir) PRINT_KDIR=1 ;;
        --clean) CLEAN=1 ;;
        --release)
            [[ $# -ge 2 ]] || die "--release needs a value"
            RELEASE=$2
            shift
            ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unknown option: $1" ;;
    esac
    shift
done

need_cmd python3

section="ubuntu_kernel_headers_$(printf '%s' "${RELEASE%-generic}" | tr '.-' '__')"

pin() {
    awk -v sec="[$section]" -v key="$1" '
        $0 == sec { inside = 1; next }
        /^\[/ { inside = 0 }
        inside && $1 == key {
            sub(/^[^=]*=[ \t]*"/, "")
            sub(/"[ \t]*$/, "")
            print
            exit
        }
    ' "$ROOT/deps.lock"
}

cache_root="$ROOT/build/kernel-env/$RELEASE"
if [[ -n "${CLEAN:-}" ]]; then
    rm -rf "$cache_root"
fi

native_build="/lib/modules/$RELEASE/build"
KDIR=""
if [[ -f "$native_build/Makefile" ]]; then
    KDIR=$(cd -- "$native_build" && pwd)
    say "Using installed kernel headers for $RELEASE: $KDIR"
else
    version=$(pin version)
    base_url=$(pin base_url)
    pool_path=$(pin pool_path)
    [[ -n "$version" && -n "$base_url" && -n "$pool_path" ]] || \
        die "No pinned headers for $RELEASE in deps.lock ([$section]). On Wimblton install linux-headers-$RELEASE."

    sysroot="$cache_root/sysroot"
    debs="$cache_root/debs"
    kdir_candidate="$sysroot/usr/src/linux-headers-$RELEASE"
    if [[ ! -f "$kdir_candidate/Makefile" ]]; then
        need_cmd dpkg-deb
        need_cmd sha256sum
        mkdir -p "$debs" "$sysroot"
        say "Setting up isolated headers for $RELEASE (Ubuntu $version) under $cache_root"
        index=1
        while :; do
            entry=$(pin "package_$index")
            [[ -n "$entry" ]] || break
            file=${entry%% *}
            sha=${entry##* }
            [[ -n "$file" && -n "$sha" && "$file" != "$entry" ]] || \
                die "Malformed package_$index pin in deps.lock ([$section])"
            deb="$debs/$file"
            if [[ ! -f "$deb" ]] || ! printf '%s  %s\n' "$sha" "$deb" | sha256sum -c - >/dev/null 2>&1; then
                say "Downloading $file"
                curl -fSL --retry 3 "$base_url/$pool_path/$file" -o "$deb" || \
                    die "Download failed: $base_url/$pool_path/$file"
            fi
            printf '%s  %s\n' "$sha" "$deb" | sha256sum -c - >/dev/null || \
                die "Checksum mismatch for $file"
            dpkg-deb -x "$deb" "$sysroot"
            index=$((index + 1))
        done
    fi
    [[ -f "$kdir_candidate/Makefile" ]] || die "Headers extraction did not produce $kdir_candidate/Makefile"
    KDIR=$(cd -- "$kdir_candidate" && pwd)
    say "Using isolated kernel headers for $RELEASE: $KDIR"
fi

uts="$KDIR/include/generated/utsrelease.h"
if [[ -f "$uts" ]] && ! grep -q "\"$RELEASE\"" "$uts"; then
    die "Header tree is not $RELEASE: $(cat "$uts")"
fi

if [[ "$PRINT_KDIR" -eq 1 ]]; then
    printf '%s\n' "$KDIR"
    exit 0
fi

if [[ "$BUILD" -eq 0 ]]; then
    cat <<EOF
Kernel build environment ready (no root, no module load, no phone access).
  Release: $RELEASE
  KDIR:    $KDIR
  Build:   $ROOT/scripts/kernel-build-env.sh --build
EOF
    exit 0
fi

need_cmd make
cc=${CC:-$(command -v cc || command -v gcc || true)}
[[ -n "$cc" ]] || die "No C compiler found."

say "Compiling and running the host-only payload test"
test_bin="$ROOT/build/kernel-env/$RELEASE/test_payloads"
mkdir -p "$(dirname -- "$test_bin")"
"$cc" -std=gnu11 -Wall -Wextra -I "$ROOT/pc-trigger" \
    -o "$test_bin" "$ROOT/pc-trigger/tests/test_t8030.c" || die "Payload test build failed"
"$test_bin" || die "Payload test failed"

say "Compiling the kernel module against $RELEASE (W=1; it is NOT loaded)"
log="$ROOT/build/kernel-env/$RELEASE/build.log"
make -C "$KDIR" M="$ROOT/pc-trigger" KERNELRELEASE="$RELEASE" clean >/dev/null 2>&1 || true
if ! make -C "$KDIR" M="$ROOT/pc-trigger" KERNELRELEASE="$RELEASE" W=1 modules >"$log" 2>&1; then
    tail -60 "$log" >&2
    die "kernel module build failed; full log: $log"
fi

module="$ROOT/pc-trigger/se2020_xhci.ko"
[[ -f "$module" ]] || { tail -60 "$log" >&2; die "make succeeded but $module is missing"; }

# Known non-code notes emitted by the Ubuntu headers package. Anything else is
# treated as a compiler warning and fails the audit build.
warnings=$(grep 'warning:' "$log" \
    | grep -v 'the compiler differs from the one used to build the kernel' \
    | grep -v 'pahole version differs from the one used to build the kernel' || true)
if [[ -n "$warnings" ]]; then
    printf '%s\n' "$warnings" >&2
    die "The module build has compiler warnings (see $log)"
fi

if command -v modinfo >/dev/null 2>&1; then
    modinfo "$module" > "$ROOT/build/kernel-env/$RELEASE/modinfo.txt" 2>/dev/null || true
fi
if grep -q "vermagic:.*$RELEASE" "$log" 2>/dev/null || \
   (command -v modinfo >/dev/null 2>&1 && modinfo "$module" 2>/dev/null | grep -q "^vermagic:.*$RELEASE"); then
    vermagic="matches $RELEASE"
else
    vermagic="not confirmed in modinfo output"
fi

summary="$ROOT/build/kernel-env/$RELEASE/summary.txt"
{
    echo "Kernel build environment: isolated headers, rootless"
    echo "Release: $RELEASE"
    echo "KDIR: $KDIR"
    echo "Compiler: $($cc --version | head -1)"
    echo "Module: $module"
    echo "Module bytes: $(stat -c %s "$module" 2>/dev/null || wc -c < "$module")"
    echo "Vermagic: $vermagic"
    echo "Warnings (excluding Ubuntu header notes): 0"
    echo "Module loaded: no (compile only)"
    echo "Full log: $log"
} | tee "$summary"

say "Build complete. No module was loaded and no USB device was touched."
