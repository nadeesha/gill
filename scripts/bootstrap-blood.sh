#!/bin/sh
# Install the pinned compiler only inside this checkout.
set -eu
version=0.0.23
case "$(uname -sm)" in
    "Darwin arm64")
        target=macos-arm64
        digest=f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355 ;;
    "Linux aarch64"|"Linux arm64")
        target=linux-arm64
        digest=d91624e00ac7560d213b17b6e0e44bd147710971a15a4fbd6985bf6efb506d7e ;;
    "Linux x86_64")
        target=linux-x86_64
        digest=22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a ;;
    *)
        echo "No automatic Blood install for $(uname -sm). Set BLOOD to your compiler path." >&2
        exit 1 ;;
esac

if [ -e .tools/compiler ] || [ -L .tools/compiler ]; then
    echo "Check the existing .tools/compiler directory or set BLOOD to a working compiler." >&2
    exit 1
fi
mkdir -p .tools
tmp=$(mktemp -d .tools/blood.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
archive="blood-$version-$target.tar.gz"
echo "Downloading Blood $version for $target into .tools/compiler"
curl -fsSL --retry 2 "https://github.com/anomalyco/blood/releases/download/v$version/$archive" -o "$tmp/$archive"
(
    cd "$tmp"
    printf '%s  %s\n' "$digest" "$archive" > checksum
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum -c checksum
    else
        shasum -a 256 -c checksum
    fi
    mkdir compiler
    tar -xzf "$archive" -C compiler
    test -x compiler/blood
    test -s compiler/std-store/sysroot.k2
)
mv "$tmp/compiler" .tools/compiler
