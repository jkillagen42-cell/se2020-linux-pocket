#!/usr/bin/env bash
# Build a source archive for a GitHub release. No Apple firmware or large caches.
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

VERSION=$(cat "$ROOT/VERSION" 2>/dev/null || printf '0.1.0-dev')
name="se2020-linux-pocket-${VERSION}"
dist="$ROOT/dist"
mkdir -p "$dist"
archive="$dist/${name}.tar.gz"

say "Packaging $archive"
if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 && git -C "$ROOT" rev-parse HEAD >/dev/null 2>&1; then
    git -C "$ROOT" archive --format=tar.gz --prefix="${name}/" -o "$archive" HEAD
else
    tar -C "$ROOT" \
        --exclude='.git' --exclude='state' --exclude='logs' --exclude='build' \
        --exclude='dist' --exclude='out' --exclude='*.ko' --exclude='*.o' \
        --exclude='__pycache__' --exclude='*.pyc' \
        --transform "s,^,${name}/," -czf "$archive" .
fi

(
    cd "$dist"
    sha256sum "${name}.tar.gz" > "${name}.tar.gz.sha256"
)
say "Source archive and checksum written to $dist"
echo "  $archive"
echo "  ${archive}.sha256"
