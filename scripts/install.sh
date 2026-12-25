#!/bin/sh
set -eu
prefix=$1
compiler=$2
case "$prefix" in
    /*) ;;
    *) echo "PREFIX must be an absolute path." >&2; exit 1 ;;
esac
target="$prefix/gill/bin/gill"
link="$prefix/bin/gill"

# Only reuse the link created by this installer. Keep existing executables intact.
if [ -e "$link" ] || [ -L "$link" ]; then
    if [ ! -L "$link" ] || [ "$(readlink "$link")" != "$target" ]; then
        echo "Refusing to replace $link. Choose a different PREFIX." >&2
        exit 1
    fi
fi
if [ -L "$target" ] || { [ -e "$target" ] && [ ! -f "$target" ]; }; then
    echo "Expected a regular file at $target." >&2
    exit 1
fi

if ! command -v "$compiler" >/dev/null 2>&1; then
    if [ "$compiler" != blood ]; then
        echo "Cannot find Blood compiler at $compiler." >&2
        exit 1
    fi
    sh scripts/bootstrap-blood.sh
    compiler=.tools/compiler/blood
fi
"$compiler" build -o gill
mkdir -p "$prefix/bin" "$prefix/gill/bin"
install -m 755 ./gill "$target"
if [ ! -L "$link" ]; then
    ln -s "$target" "$link"
fi
"$link" --version
echo "Installed $link -> $target"
case ":$PATH:" in
    *":$prefix/bin:"*) ;;
    *) printf 'Run this in your shell to use Gill\n  export PATH="%s/bin:$PATH"\n' "$prefix" ;;
esac
