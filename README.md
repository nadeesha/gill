# ![Gill](assets/gill-banner.png)

An interactive line filter for shell pipelines, written in [Blood](https://github.com/anomalyco/blood).

> [!WARNING]
> **Experimental.** Gill targets Blood 0.0.23, a pre-alpha toolchain with
> [known gaps in ownership checking](https://github.com/anomalyco/blood/blob/dev/.github/SECURITY.md#what-blood-does-and-doesnt-protect).
> The CLI may change. The picker keeps all input in memory, so long-running
> streams can exhaust available memory.

## Quick install

Sign in to GitHub CLI with an account that has access to this private repo.
Then clone, build and link Gill in one step.

```sh
gh repo clone https://github.com/nadeesha/gill && cd gill && make install
export PATH="$HOME/.local/bin:$PATH"
gill --version
```

Already in the checkout? Run `make install`. If `~/.local/bin` isn't on your
`PATH`, add the `export` line above to `~/.zshrc` or `~/.bashrc` for future shells.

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

[Build and test](#build-and-test) · [Replace peco and fzf](#replace-peco-and-fzf-on-path) · [Benchmarks](#benchmarks) · [Safety in Blood](#safety-in-blood)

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

## Replace peco and fzf on PATH

For simple pipelines like `git ls-files | fzf`, put a dedicated directory
ahead of the original commands. The `peco` name runs Gill's literal matcher.
The `fzf` wrapper adds `-F` for fuzzy matching and forwards your arguments.
Both keep input order. Your existing installations stay in place.

> [!CAUTION]
> This affects scripts and shell integrations that look up these names on
> `PATH`. Gill takes a file or piped input and understands only its own flags.
> Options such as `fzf --preview`, `fzf --bind` and `peco --select-all` will
> fail. Skip the wrappers if you rely on those features. Use `gill -F` or
> `gill --filter TEXT` directly instead.

After the [default install](#quick-install), run this once in Bash or Zsh.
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

## Benchmarks

On one million synthetic paths, Gill took **4.50 ms on macOS** and
**2.35 ms on Linux** to replace one fuzzy query with another. Each time
is the median of five measured runs on an Apple M1 Pro. Linux ran in an
arm64 Docker container on the same Mac.

![Time to replace a fuzzy query and append one character in Gill, fzf and peco on macOS and Linux](bench/charts/interactive.svg)

Peak memory includes the tool's runtime and buffers. With the same input,
the picker retained the paths for later searches. The batch filter streamed
the matches to a file.

![Peak memory for the picker and batch filter. Gill used 72.23 MiB and 2.58 MiB on macOS, and 64.54 MiB and 2.03 MiB on Linux](bench/charts/memory.svg)

All three tools kept input order. The test used fzf 0.76.0 with `--no-sort`
and peco 0.6.0 with its Fuzzy filter. The queries contain rare characters
that help Gill skip rows. Common queries can require a full scan. These
measurements do not evaluate fuzzy ranking.

[Full results, startup and batch charts, methodology and raw samples](BENCHMARKS.md)

## Safety in Blood

Gill uses Blood's type system to constrain the values passed to the search
loop and the terminal.

| Refinement type | Valid values | What it protects |
| --- | --- | --- |
| [`ScanWindow`](model.blood) | 1–16,384 rows | Each scan advances by a bounded number of rows when work remains. |
| [`Descriptor`](wait.blood) | 0–1,023 | Gill rejects invalid file descriptors before indexing the `select` bitset. |
| [`WaitMillis`](wait.blood) | 0–999 ms | The timeout fits in the subsecond field of the native timer. |

- **Ownership.** [Row slices](model.blood) borrow their backing buffer. [Linear file descriptors](main.blood) are closed with `defer`, including on error paths.
- **Effects and errors.** [Terminal operations](ui.blood) declare their services with `needs` and I/O failures with `fails`. Gill defers terminal restoration after entering raw mode.
- **Native boundary.** The [package](package.blood) lists `select` as its only direct external symbol. Gill uses no `std.Unsafe` or wrapping arithmetic annotations. The [binding](wait.blood) still depends on platform-specific memory layouts.

The [property tests](search_tests.blood) compare Unicode matching, batch
results and interactive query edits against reference behavior. The tested
build passed 768 generated cases. See the [guard and AddressSanitizer runs](BENCHMARKS.md#safety-checks-on-the-measured-source)
for the scope of the checks.

## Build and test

Tested with Blood 0.0.23 on Apple Silicon and Ubuntu 24.04 arm64.
After [quick install](#quick-install), run the following from the checkout.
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

## Implementation and limits

The picker stores input in a byte buffer with an offset per line. A single
literal search scans blocks of bytes and maps matching positions back to rows.
For fuzzy queries, Gill samples up to 2 KiB per window to find a rare byte
that every matching row must contain. It skips rows missing that byte, then
verifies candidate rows with the full matcher. If the sample offers no
selective byte, Gill tests each row.

Extending a single positive word with the same case rule reuses up to
16,384 prior matches. New input still gets scanned. Broader result sets,
backspacing and mode changes use fresh scans. The event loop reads up to
256 KiB at a time and scans up to 16,384 rows per pass. Gill only renders
visible rows.

Interactive memory grows with input, including live streams. Gill shows lines
when it sees LF or EOF. Long lines are clipped on screen. The batch filter
streams complete blocks and retains the unfinished line. This first version
has no regex engine, ranked fuzzy scoring, or peco configuration compatibility.
The POSIX wait binding supports descriptor numbers below 1024.
