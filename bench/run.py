"""Measure a complete filter, startup to a last-row match, and a second query."""
import argparse
import platform
import statistics
import subprocess
import tempfile
import threading
import time
from terminal import Terminal

TOOLS = {
    "gill": ["./gill", "-s"],
    "peco": ["peco", "--initial-filter", "CaseSensitive", "--color", "none"],
    "fzf": ["fzf", "--exact", "+i", "--no-sort", "--layout=reverse"],
}
BATCH = {
    "gill": ["-f", "NEEDLE"],
    "peco": ["--query", "NEEDLE", "--select-all"],
    "fzf": ["--filter", "NEEDLE"],
}
FIRST = b"ORCHID-READY beginquery"
SECOND = b"ZEPHYR-PICK endquery"


def corpus(fp, n):
    hits = []
    for i in range(n - 2):
        label = "NEEDLE" if i % 1000 == 0 else "normal"
        row = f"{i:08d} {label} service-{i%53:02d} GET /v1/projects/{i%293:03d}/events 200 {i%491:03d}ms\n".encode()
        fp.write(row)
        if i % 1000 == 0:
            hits.append(row)
    fp.write(SECOND + b"\n" + FIRST + b"\n")
    fp.flush()
    return b"".join(hits)


def measure(name, source, expected):
    tool = TOOLS[name]
    source.seek(0)
    # peco treats stdin as an infinite stream and delays --select-all by
    # two seconds. Give it the same file by name so it knows it is finite.
    path = [source.name] if name == "peco" else []
    with Terminal(tool + BATCH[name] + path, source) as t:
        # peco --select-all still emits UI traffic. Drain in parallel while
        # blocking in wait(), avoiding wait(timeout)'s polling delay.
        reader = threading.Thread(target=t.drain, args=(60,))
        reader.start()
        code = t.proc.wait()
        elapsed = time.perf_counter() - t.start
        reader.join()
        t.output.seek(0)
        result = t.output.read()
        if code or result != expected:
            raise RuntimeError((tool, code, len(expected), len(result), result[:100], t.screen[-300:]))
    source.seek(0)
    with Terminal(tool + ["--query", "beginquery"], source) as t:
        cold = t.expect(b"ORCHID", 30) - t.start
        # The first marker is on the last line. Give the picker time to
        # finish that frame, then replace the query with a single write.
        time.sleep(0.05)
        start = time.perf_counter()
        t.send(b"\x15endquery")
        warm = t.expect(b"ZEPHYR", 30) - start
        t.send(b"\r")
        code, result = t.finish()
        if code or result != SECOND + b"\n":
            raise RuntimeError((tool, code, result, t.screen[-400:]))
    return [round(x * 1000, 3) for x in (elapsed, cold, warm)]


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--rows", type=int, nargs="+", default=[100000, 1000000])
    args.add_argument("--runs", type=int, default=5)
    options = args.parse_args()
    print(platform.system(), platform.machine(), platform.release(), flush=True)
    for cmd in TOOLS.values():
        subprocess.run([cmd[0], "--version"], check=True)
    for n in options.rows:
        with tempfile.NamedTemporaryFile() as source:
            expected = corpus(source, n)
            print(f"{n} rows, {source.tell()} bytes, {expected.count(bytes([10]))} matches", flush=True)
            samples = {name: [] for name in TOOLS}
            names = list(TOOLS)
            for run in range(options.runs + 1):
                for name in names:
                    result = measure(name, source, expected)
                    if run:
                        samples[name].append(result)
                    print(run, name, result, flush=True)
                names = names[1:] + names[:1]
            for name, values in samples.items():
                print("median ms", n, name, [round(statistics.median(x), 3) for x in zip(*values)], flush=True)


if __name__ == "__main__":
    main()
