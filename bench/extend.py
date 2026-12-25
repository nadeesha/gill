"""Time one appended key on an already filtered list in a PTY."""
import statistics
import tempfile
import time

from compare import FUZZY
from terminal import Terminal


def measure(command, source, selected):
    source.seek(0)
    with Terminal(command + ["--query", "rtqzlu"], source) as t:
        # The last row establishes that the entire input has been read.
        t.expect(b"LOADED", 30)
        t.send(b"\x15rtq")
        t.expect(b"PREFIX", 30)
        # Let each picker finish the broad query and drain any queued frames.
        t.drain(0.35)
        started = time.perf_counter()
        t.send(b"n")
        elapsed = t.expect(b"TARGET", 30) - started
        t.send(b"\r")
        if t.finish() != (0, selected):
            raise RuntimeError(f"Wrong selection: {command}")
        return round(1000 * elapsed, 3)


def main():
    with tempfile.TemporaryFile() as source:
        for i in range(999998):
            name = "query-PREFIX" if i % 1000 == 0 else "profile"
            source.write(f"src/services/{i:08d}/router/{name}.ts\n".encode())
        selected = b"src/services/99999998/router/query-zinc-TARGET.ts\n"
        source.write(selected + b"src/services/99999999/router/queue-zulu-LOADED.ts\n")
        source.flush()
        print("1000000 rows, rtq -> rtqn, 1002 -> 1 matches, milliseconds", flush=True)
        tools = list(FUZZY)
        results = {name: [] for name in tools}
        for run in range(6):
            for name in tools:
                value = measure(FUZZY[name], source, selected)
                if run:
                    results[name].append(value)
                print(run, name, value, flush=True)
            tools = tools[1:] + tools[:1]
        for name, samples in results.items():
            print("median", name, statistics.median(samples))


if __name__ == "__main__":
    main()
