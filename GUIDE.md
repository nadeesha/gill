# Gill guide

## Installation

Follow the [quick start](README.md#quick-start) or run `make install` from
an existing checkout. To keep Gill on your `PATH` in future shells, add
`export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` or `~/.bashrc`.

You'll need Make and Clang (Xcode Command Line Tools on macOS, Clang 16+
on Linux). If Blood is missing, the installer uses `curl` and `tar` to fetch
[Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23),
verifies its SHA-256, and extracts it into `.tools/compiler/`. Automatic
setup supports Apple Silicon and Linux arm64 or x86-64.

Gill installs to `~/.local/gill/bin/gill` with a symlink at `~/.local/bin/gill`.
The installer leaves shell startup files and other commands alone. To update, run
`git pull --ff-only && make install`. For another location, use
`make install PREFIX="$HOME/apps"` and put `$HOME/apps/bin` on your `PATH`.

## Using Gill

Type to narrow the list, mark lines with Tab, and press Enter to send the
selection to stdout. Gill reads keyboard input and draws on `/dev/tty`, so it
can sit in the middle of a pipeline.

```sh
git ls-files | gill
git log --oneline | gill -q 'fix -merge'
gill -F paths.txt
docker logs -f api 2>&1 | gill -q 'timeout -health'
gill -f 'error -debug' server.log | head
```

Space-separated words must all occur on the line, in any order. Prefix a word
with `-` to exclude it, or use `\-full` to search for the literal text `-full`.
Each word containing uppercase ASCII matches case exactly. Other words ignore
ASCII case. Use `-s` or `-i` to override this. Non-ASCII text matches exactly.

| Key | Action |
| --- | --- |
| ↑ ↓ or Ctrl-P / Ctrl-N | Move through matches |
| PgUp / PgDn | Move one page |
| Home / End or Ctrl-A / Ctrl-E | First or last current match |
| Tab | Toggle a mark and advance |
| Ctrl-F | Toggle fuzzy matching |
| Backspace / Ctrl-U | Erase a character or clear the query |
| Enter | Print marked lines in input order, or the current line |
| Esc / Ctrl-C | Cancel without printing a selection |

Marks survive query changes. Fuzzy mode (`-F`) looks for each positive word's
characters in order. It preserves input order and treats exclusions literally.
The screen substitutes spaces for control characters. Output retains the
original bytes and terminates each selected line with LF.

Use `-q TEXT` to start with a query or `-f TEXT` to print all matches without a
terminal. A single filename or stdin is accepted. Exit statuses are 0 for a
selection, 1 for no match, 2 for usage or I/O errors, and 130 for cancellation.

## Build and test

Tested with Blood 0.0.23 on Apple Silicon and Ubuntu 24.04 arm64.
After [quick install](README.md#quick-start), run the following from the checkout.
To build without installing Gill, provide Blood and Clang on `PATH` and run
the same commands. Use `./gill` for the local binary.

```sh
make
make test
make properties
```

The equivalent build command is `blood build -o gill`. The Makefile also
recognizes a workspace-local compiler in `.tools/compiler/` with its
`std-store` alongside it. Integration tests need Python 3 and a functional
pseudo-terminal. The [benchmarks](BENCHMARKS.md) additionally use peco and fzf.

Run `make bench` for literal search timings and `make compare` to include fuzzy
search and peak memory. Run `make charts` to rebuild the charts from the
[checked-in samples](bench/results/optimized/).

## Compatibility with fzf and peco

For simple pipelines like `git ls-files | fzf`, put a dedicated directory
ahead of the original commands. The `peco` name runs Gill's literal matcher.
The `fzf` wrapper adds `-F` for fuzzy matching and forwards your arguments.
Both keep input order. Your existing installations stay in place.

These wrappers affect every script and shell integration that looks up
`peco` or `fzf` on `PATH`. Gill uses its own flags. If you rely on
`fzf --preview`, `fzf --bind` or `peco --select-all`, keep the original
commands and invoke Gill directly.

After the [default install](README.md#quick-start), run this once in Bash or Zsh.
Omit the symlink or the wrapper if you only want one.

```sh
bin="$HOME/.local/gill/bin"

# peco
ln -s gill "$bin/peco"

# fzf
cat > "$bin/fzf" <<'EOF'
#!/bin/sh
exec "${0%/*}/gill" -F "$@"
EOF
chmod 755 "$bin/fzf"
```

Try it in the current shell first. The first path listed for each command
should be in `~/.local/gill/bin`. An alias or shell function can take priority.

```sh
export PATH="$HOME/.local/gill/bin:$PATH"
hash -r
type -a peco fzf
printf 'apple\napricot\n' | peco --filter app  # apple
printf 'apple\napricot\n' | fzf --filter apt   # apricot
```

To make it permanent, add the `export PATH` line to the end of `~/.zshrc`
or `~/.bashrc`. To undo it, remove that line and open a fresh terminal.
Run the benchmarks with the original peco and fzf on `PATH`.
