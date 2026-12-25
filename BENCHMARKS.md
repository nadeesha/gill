# Gill benchmarks

> [!IMPORTANT]
> Gill is experimental. These results cover synthetic inputs and unranked
> matching on one machine. Rare characters favor Gill's search strategy.

See [fuzzy search and peak memory](#fuzzy-search-and-peak-memory) for the
complete comparison. The tables below use the optimized Gill build.
Original [Mac](bench/results/compare-macos-arm64.txt) and
[Linux](bench/results/compare-linux-arm64.txt) results are retained separately.

Median wall time in milliseconds, lower is better. Each tool had one warmup
and five measured runs per size. Tool order rotated after each round.
The host was an Apple M1 Pro running macOS 27.0.1. Linux ran in an arm64
Ubuntu 24.04 container under OrbStack on that host. Compare within a platform.

Gill 0.1.0 was compiled with Blood 0.0.23's default release build. The reference
tools were peco 0.6.0 and fzf 0.76.0, both official arm64 releases.

## Interactive fuzzy search on one million paths

![Median query replacement and single-character latency on macOS and Linux](bench/charts/interactive.svg)

| Platform | Gill before | Gill now | fzf now | peco now | Gill picker MiB before → now |
| --- | ---: | ---: | ---: | ---: | ---: |
| macOS | 50.50 ms | 4.50 ms | 15.56 ms | 275.69 ms | 127.5 → 72.2 |
| Linux | 49.09 ms | 2.35 ms | 20.63 ms | 363.40 ms | 66.6 → 64.5 |

This is a full replacement of one query with another. The two queries select
different rows, so the previous hit list cannot be reused. Both contain rare
bytes that let Gill skip large spans. Queries composed of frequent bytes may
require a full row scan. These results apply to this input and unranked
subsequence matching.

## Appending a single character

The [extension benchmark](bench/extend.py) uses a separate million-path input.
After displaying the final row with a startup query, the harness types
`rtq` and allows 350 ms for the 1,002 matches to settle. It measures from
sending `n` until the terminal emits a marker on the remaining row, then
checks the exact selection. Gill can reuse the 1,002 candidate IDs for
this edit. The same fuzzy flags, rotated order and five measured runs
apply. Run `python3 bench/extend.py` with peco and fzf on PATH.

| Platform | Gill ms | fzf ms | peco ms |
| --- | ---: | ---: | ---: |
| [macOS](bench/results/optimized/extend-macos-arm64.txt) | 1.174 | 3.225 | 52.411 |
| [Linux](bench/results/optimized/extend-linux-arm64.txt) | 2.470 | 6.697 | 54.454 |

## Literal search without the memory launcher

Timings for the original literal-only workload, in milliseconds.

### macOS

| Rows | Tool | Batch | Launch to result | Second query |
| ---: | --- | ---: | ---: | ---: |
| 100,000 | gill | 6.05 | 7.12 | 1.04 |
| 100,000 | peco | 100.17 | 100.07 | 71.12 |
| 100,000 | fzf | 16.09 | 23.08 | 2.85 |
| 1,000,000 | gill | 14.81 | 28.92 | 4.58 |
| 1,000,000 | peco | 935.74 | 911.81 | 237.09 |
| 1,000,000 | fzf | 80.57 | 87.57 | 9.78 |

[Raw macOS samples](bench/results/optimized/macos-arm64.txt). The first round (0) is the warmup.

### Linux in Docker

| Rows | Tool | Batch | Launch to result | Second query |
| ---: | --- | ---: | ---: | ---: |
| 100,000 | gill | 4.50 | 6.37 | 1.38 |
| 100,000 | peco | 116.36 | 102.11 | 79.77 |
| 100,000 | fzf | 18.63 | 38.79 | 2.93 |
| 1,000,000 | gill | 20.43 | 36.20 | 11.41 |
| 1,000,000 | peco | 858.92 | 875.81 | 294.40 |
| 1,000,000 | fzf | 139.21 | 112.83 | 16.46 |

[Raw Linux in Docker samples](bench/results/optimized/linux-arm64.txt). The first round (0) is the warmup.

## What was timed

The [harness](bench/run.py) generates deterministic ASCII access logs of
6,499,915 or 64,999,915 bytes in a temporary file. Generation is excluded.
The data was in the filesystem cache. All tools used case-sensitive literal
matching in input order. Gill used `-s`, peco used `--initial-filter CaseSensitive
--color none`, and fzf used `--exact +i --no-sort --layout=reverse`.

* **Batch** includes process startup through exit and writing 100 or 1,000
  matching lines to a file. The harness checks every byte against the expected
  output. Gill and fzf use their filter flags with stdin redirected from the
  file. peco uses `--query NEEDLE --select-all FILE` and still initializes a
  terminal. Passing the filename avoids peco's [two-second stream timer](https://github.com/peco/peco/blob/v0.6.0/peco.go#L939-L988).
* **Launch to result** starts just before launching with an initial query
  and ends when the PTY receives a unique marker from the last row. All
  pickers receive the same file on stdin and a separate 100 × 24 controlling
  terminal. The marker differs from the query so prompt echo cannot trigger it.
* **Second query** starts 50 ms after the first result. The harness sends
  Ctrl-U and a replacement query in one write and waits for a different
  unique marker on the penultimate line. It then presses Enter and checks
  the exact selected row and exit status.

Timings include Python process-launch or terminal observation overhead where
applicable. Interactive latency ends at the PTY, before a terminal emulator
paints pixels. These tests favor sparse single literals. They do not measure
ranked fuzzy matching, broad queries, memory use, or disk-cold startup.

## Reproduction

Run `make bench` with the versions above on PATH or in the local tool directories
described in the README. To change the sizes or sample count, use
`python3 bench/run.py --rows 100000 1000000 --runs 5` with peco and fzf on PATH.

For `make linux-bench`, extract the official Linux arm64 releases of
[Blood](https://github.com/anomalyco/blood/releases/tag/v0.0.23) into
`.tools/linux/compiler/` and the [peco](https://github.com/peco/peco/releases/tag/v0.6.0)
and [fzf](https://github.com/junegunn/fzf/releases/tag/v0.76.0) binaries into
`.tools/linux/`. The [Dockerfile](bench/Dockerfile) installs Clang and Python.
The benchmark container has networking disabled and reads the source and
tool directories through read-only mounts. It compiles and measures inside
its disposable filesystem.

## Fuzzy search and peak memory

![Fuzzy search launch and batch time across Gill, fzf and peco](bench/charts/throughput.svg)

![Peak process memory for interactive and batch fuzzy search](bench/charts/memory.svg)

The [comparison harness](bench/compare.py) measures both fuzzy and literal
search with peak resident memory (RSS). Each number is the median of five
measured runs after one warmup. Timings are milliseconds. Peak RSS is MiB
for a single tool process over its lifetime. It includes the tool's runtime,
code, input and temporary buffers. It excludes the Python harness and launcher.

The fuzzy corpus contains synthetic paths such as
`src/services/tenant-07/projects/00000060/views/checkout.ts`. All rows share
a long partial match. The noncontiguous query `svpjvck` selects the checkout
rows (10%). The two interactive queries, `svpjvzq` and `svpjvqy`, select
unique paths at the end of the input, using the same terminal protocol as
the literal benchmark. The million-row fuzzy file is 58,100,014 bytes.
The batch test checks all 100,000 output lines in order. The picker test checks
the two screen markers and the final selected path.

Gill uses `-F`, peco uses `--initial-filter Fuzzy --color none`, and fzf
uses `--no-sort --layout=reverse`. All three retain input order. The queries
are lowercase ASCII with smart case. These measurements cover subsequence
matching. They do not evaluate ranking quality or fzf's default sorted mode.
The literal comparison uses the original access-log corpus and flags.

### macOS

| Search | Rows | Tool | Batch ms | Launch ms | Re-query ms | Batch MiB | Picker MiB |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| fuzzy | 100,000 | gill | 10.79 | 9.61 | 0.77 | 2.58 | 8.39 |
| fuzzy | 100,000 | peco | 119.66 | 106.15 | 77.03 | 42.22 | 43.14 |
| fuzzy | 100,000 | fzf | 60.34 | 25.80 | 2.23 | 11.36 | 24.11 |
| fuzzy | 1,000,000 | gill | 28.36 | 30.96 | 4.50 | 2.58 | 72.23 |
| fuzzy | 1,000,000 | peco | 1078.73 | 1022.24 | 275.69 | 298.03 | 331.02 |
| fuzzy | 1,000,000 | fzf | 505.70 | 90.30 | 15.56 | 12.19 | 138.02 |
| literal | 100,000 | gill | 9.70 | 9.60 | 0.59 | 2.17 | 9.06 |
| literal | 100,000 | peco | 101.95 | 102.53 | 73.65 | 31.14 | 31.59 |
| literal | 100,000 | fzf | 20.24 | 25.32 | 1.69 | 11.55 | 23.41 |
| literal | 1,000,000 | gill | 18.45 | 30.82 | 5.13 | 2.17 | 78.81 |
| literal | 1,000,000 | peco | 966.33 | 931.68 | 240.92 | 190.69 | 193.11 |
| literal | 1,000,000 | fzf | 86.20 | 87.01 | 14.94 | 12.52 | 152.81 |

[Raw macOS samples](bench/results/optimized/compare-macos-arm64.txt). The first round (0) is the warmup.

### Linux in Docker

| Search | Rows | Tool | Batch ms | Launch ms | Re-query ms | Batch MiB | Picker MiB |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| fuzzy | 100,000 | gill | 4.00 | 4.63 | 0.42 | 2.04 | 7.80 |
| fuzzy | 100,000 | peco | 152.86 | 127.00 | 97.12 | 46.48 | 53.01 |
| fuzzy | 100,000 | fzf | 36.67 | 24.82 | 4.90 | 9.92 | 19.84 |
| fuzzy | 1,000,000 | gill | 20.44 | 27.24 | 2.35 | 2.03 | 64.54 |
| fuzzy | 1,000,000 | peco | 1142.46 | 1040.87 | 363.40 | 306.55 | 345.26 |
| fuzzy | 1,000,000 | fzf | 321.55 | 116.41 | 20.63 | 10.95 | 124.93 |
| literal | 100,000 | gill | 4.20 | 6.06 | 1.50 | 2.04 | 8.54 |
| literal | 100,000 | peco | 115.76 | 109.22 | 82.03 | 27.95 | 27.89 |
| literal | 100,000 | fzf | 18.58 | 36.21 | 5.27 | 10.24 | 20.50 |
| literal | 1,000,000 | gill | 21.19 | 38.23 | 11.39 | 2.04 | 75.17 |
| literal | 1,000,000 | peco | 888.83 | 859.69 | 285.16 | 187.75 | 189.59 |
| literal | 1,000,000 | fzf | 143.02 | 116.36 | 19.06 | 14.79 | 131.68 |

[Raw Linux in Docker samples](bench/results/optimized/compare-linux-arm64.txt). The first round (0) is the warmup.

### Regenerating the charts

Run `make charts` with Python 3. The [chart generator](bench/charts.py)
recomputes each median from rounds 1–5 in the [saved runs](bench/results/optimized/),
checks it against the recorded summary and writes SVGs. Each metric shares a
linear scale across platforms, starting at zero.

### How memory was measured

A [small native launcher](bench/rss.c) calls `posix_spawnp` and collects the
child's `wait4` high-water mark. It converts Darwin bytes and Linux KiB to
MiB. The launcher is only used by the benchmark. This keeps Python's memory
out of the tool's peak. Launch and batch times in these tables include the
extra launcher, so compare tools within each table. The earlier literal-only
run above used a direct launch. The second query measures the time between
writing the keystrokes and observing the matching row on the PTY.

The picker holds the input plus line offsets and any match IDs. Batch mode
streams blocks. RSS scales differently for these two paths. These figures
describe regular-file input and are not memory limits for a live stream.

Run `make compare` on macOS. For Docker, use the same arm64 tools as above,
build the image with `docker build --platform linux/arm64 -t gill-bench:local - < bench/Dockerfile`,
then run `make linux-compare`. For only fuzzy search, run
`python3 bench/compare.py --mode fuzzy` with peco and fzf on PATH.

### Buffer allocation

For files up to 128 MiB, the [picker](ui.blood) now reserves the file size
plus one full 256 KiB read. Blood reserves space before issuing the read
that discovers EOF. Leaving room for that read prevents an extra buffer
growth and copy. The [prior Mac experiment](bench/results/reserve-macos-arm64.txt)
isolated this change. The new tables include it in the regular binary.
Larger files and streams can still cause buffer growth.

## Safety checks on the measured source

[ScanWindow](model.blood) limits each scan to 1 through 16,384 rows.
[Descriptor and WaitMillis](wait.blood) constrain descriptor indices to
0–1023 and timeout values to 0–999 ms. Out-of-range descriptors produce
an I/O error before any bitset access. The [POSIX binding](package.blood)
still relies on the platform layout of the descriptor and timeout structures.
Gill uses borrowed row slices, linear file descriptors and explicit effects.
It uses no `std.Unsafe` or wrapping arithmetic annotations. Blood documents
[known ownership-checker gaps](https://github.com/anomalyco/blood/blob/dev/.github/SECURITY.md#what-blood-does-and-doesnt-protect).

The [property suite](search_tests.blood) uses Blood's VM and shrinking tape
inputs. `make properties` passed 256 seeds per property on macOS, 768 cases
total. It checks Unicode subsequence matching against an independent scalar
reference, compares batch and interactive output with exhaustive scans, and
checks query edits between partial scans.

On macOS, the nine native tests passed with each of the following settings.

```sh
blood test --skip-tag property --release --guard
blood test --skip-tag property --release --guard=underflow
blood test --skip-tag property --release --asan
```

All eight CLI tests passed against the macOS AddressSanitizer build. The
regular test suite, integration tests, checker and linter passed on macOS
and Linux. All benchmark binaries use release builds without sanitizers.
