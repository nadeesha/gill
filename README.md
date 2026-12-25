# ![Gill](assets/gill-banner.png)

Gill is an alternative to [fzf](https://github.com/junegunn/fzf) and
[peco](https://github.com/peco/peco) for picking lines in shell pipelines.

| One million synthetic paths | Gill | vs. fzf | vs. peco |
| --- | ---: | ---: | ---: |
| Replace a fuzzy query · macOS | 4.50 ms | **71% less time** | **98% less time** |
| Replace a fuzzy query · Linux | 2.35 ms | **89% less time** | **99% less time** |
| Peak picker memory · macOS | 72.23 MiB | **48% less** | **78% less** |
| Peak picker memory · Linux | 64.54 MiB | **48% less** | **81% less** |

[Five-run medians](BENCHMARKS.md#fuzzy-search-and-peak-memory) on an M1 Pro
(Linux in Docker). All three tools kept input order. Rare characters in the
queries helped Gill skip rows.

## Quick start

```sh
gh repo clone nadeesha/gill && cd gill && make install
export PATH="$HOME/.local/bin:$PATH"
git ls-files | gill -F
```

Type to filter, press Tab to mark lines, then Enter to print your selection.
Omit `-F` for literal matching.

**Optional.** Use Gill as a drop-in replacement for `fzf` in simple pipelines
like `git ls-files | fzf`. Run this in your shell or add it to `~/.zshrc` or `~/.bashrc`.

```sh
alias fzf='gill -F'
```

## Compatibility

Gill reads stdin or a file and writes selected lines to stdout. It uses its
own flags and keeps matches in input order. See the [guide](GUIDE.md) for
installation, key bindings and [optional fzf and peco wrappers](GUIDE.md#compatibility-with-fzf-and-peco).

Written in [Blood](https://github.com/anomalyco/blood).
