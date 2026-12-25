"""Use a real controlling tty for keys and screen, and a separate file for stdout."""
import fcntl
import os
import pty
import re
import select
import signal
import struct
import subprocess
import tempfile
import termios
import time


def controlling_tty():
    os.setsid()
    fcntl.ioctl(2, termios.TIOCSCTTY, 0)


class Terminal:
    def __init__(self, command, source, rows=24, cols=100):
        self.master, self.slave = pty.openpty()
        self.resize(rows, cols)
        self.original = termios.tcgetattr(self.slave)
        self.output = tempfile.TemporaryFile()
        self.screen = b""
        env = dict(os.environ, TERM="xterm-256color", LC_ALL="C.UTF-8",
                   FZF_DEFAULT_OPTS="", FZF_DEFAULT_OPTS_FILE="")
        self.start = time.perf_counter()
        self.proc = subprocess.Popen(command, stdin=source, stdout=self.output, stderr=self.slave,
                                     preexec_fn=controlling_tty, env=env)

    def resize(self, rows, cols):
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def send(self, keys):
        self.screen = b""
        os.write(self.master, keys)

    def read(self):
        data = os.read(self.master, 65536)
        # Answer fzf's terminal probes instead of measuring a query timeout.
        for probe, reply in [(b"\x1b[6n", b"\x1b[1;1R"), (b"\x1b[?2004$p", b"\x1b[?2004;2$y")]:
            for _ in range(data.count(probe)):
                os.write(self.master, reply)
        self.screen = self.screen[-65536:] + data

    def expect(self, marker, timeout=10):
        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            if select.select([self.master], [], [], 0.05)[0]:
                self.read()
                plain = re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]", b"", self.screen)
                if marker in plain:
                    return time.perf_counter()
            elif self.proc.poll() is not None:
                break
        raise AssertionError((self.proc.args, marker, self.proc.poll(), self.screen[-650:]))

    def finish(self, timeout=10):
        self.drain(timeout)
        code = self.proc.wait(0.1)
        self.output.seek(0)
        return code, self.output.read()

    def drain(self, timeout):
        end = time.perf_counter() + timeout
        while self.proc.poll() is None and time.perf_counter() < end:
            if select.select([self.master], [], [], 0.003)[0]:
                self.read()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            self.drain(0.5)
            try:
                self.proc.wait(0.1)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.drain(0.5)
        self.output.close()
        os.close(self.master)
        os.close(self.slave)
