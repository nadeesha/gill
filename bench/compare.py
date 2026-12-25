"""Literal and fuzzy timings with per-child peak RSS, using the same PTY as run.py."""
import argparse
import json
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import threading
import time

from run import TOOLS, SECOND, corpus
from terminal import Terminal

FUZZY = {
    "gill": ["./gill", "-F"],
    "peco": ["peco", "--initial-filter", "Fuzzy", "--color", "none"],
    "fzf": ["fzf", "--no-sort", "--layout=reverse"],
}
FIELDS = ["batch_ms", "launch_ms", "requery_ms", "batch_peak_MiB", "picker_peak_MiB"]


def paths(fp, n):
    hits = []
    for i in range(n - 2):
        file = "checkout" if i % 10 == 0 else "profile"
        row = f"src/services/tenant-{i%53:02d}/projects/{i:08d}/views/{file}.ts\n".encode()
        fp.write(row)
        if i % 10 == 0:
            hits.append(row)
    prefix = b"src/services/tenant-00/projects/special/views/"
    first = prefix + b"zebra-queue-ORCHID.ts"
    second = prefix + b"query-ZEPHYR.ts"
    fp.write(second + b"\n" + first + b"\n")
    fp.flush()
    return b"".join(hits), second


def peak(path):
    size = int(path.read_text())
    if size <= 0:
        raise RuntimeError(f"invalid peak RSS: {size}")
    path.unlink()
    return size / 2**20


def measure(name, source, expected, second, fuzzy, launcher):
    flags = (FUZZY if fuzzy else TOOLS)[name]
    report = launcher.with_suffix(".txt")
    cmd = [str(launcher), str(report), *flags]
    query, initial, replacement = (("svpjvck", "svpjvzq", b"svpjvqy") if fuzzy
                                   else ("NEEDLE", "beginquery", b"endquery"))
    # peco's --select-all uses a two-second timer for streaming stdin.
    batch = ["--query", query, "--select-all", source.name] if name == "peco" else ["--filter", query]
    source.seek(0)
    with Terminal(cmd + batch, source) as t:
        reader = threading.Thread(target=t.drain, args=(90,))
        reader.start()
        code = t.proc.wait()
        batch_time = time.perf_counter() - t.start
        reader.join()
        t.output.seek(0)
        result = t.output.read()
        if code or result != expected:
            raise RuntimeError((flags, code, len(expected), len(result), result[:130], t.screen[-300:]))
    batch_rss = peak(report)
    source.seek(0)
    with Terminal(cmd + ["--query", initial], source) as t:
        launch = t.expect(b"ORCHID", 45) - t.start
        time.sleep(0.05)
        start = time.perf_counter()
        t.send(b"\x15" + replacement)
        warm = t.expect(b"ZEPHYR", 45) - start
        t.send(b"\r")
        code, result = t.finish()
        if code or result != second + b"\n":
            raise RuntimeError((flags, code, result, t.screen[-400:]))
    return [round(x, 3) for x in (batch_time * 1000, launch * 1000, warm * 1000,
                                  batch_rss, peak(report))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, nargs="+", default=[100000, 1000000])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--mode", choices=["literal", "fuzzy", "both"], default="both")
    args = parser.parse_args()
    if min(args.rows) < 3 or args.runs < 1:
        parser.error("use at least three rows and one measured run")
    with tempfile.TemporaryDirectory() as folder:
        launcher = Path(folder) / "rss"
        subprocess.run(["clang", "-Wall", "-O2", "bench/rss.c", "-o", launcher], check=True)
        print(platform.system(), platform.machine(), platform.release(), flush=True)
        for cmd in TOOLS.values():
            subprocess.run([cmd[0], "--version"], check=True)
        print(json.dumps(FIELDS), flush=True)
        for mode in (["fuzzy", "literal"] if args.mode == "both" else [args.mode]):
            for n in args.rows:
                with tempfile.NamedTemporaryFile() as source:
                    fuzzy = mode == "fuzzy"
                    if fuzzy:
                        expected, second = paths(source, n)
                    else:
                        expected, second = corpus(source, n), SECOND
                    print(mode, n, "rows,", source.tell(), "bytes,", expected.count(b"\n"), "hits", flush=True)
                    samples = {name: [] for name in TOOLS}
                    names = list(TOOLS)
                    for run in range(args.runs + 1):
                        for name in names:
                            values = measure(name, source, expected, second, fuzzy, launcher)
                            print(run, name, values, flush=True)
                            if run:
                                samples[name].append(values)
                        names = names[1:] + names[:1]
                    for name, values in samples.items():
                        print("median", mode, n, name, list(map(statistics.median, zip(*values))), flush=True)


if __name__ == "__main__":
    main()
