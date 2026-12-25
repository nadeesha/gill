import random
import subprocess
import tempfile
import unittest
from terminal import Terminal


def batch(data, *opts):
    proc = subprocess.run(["./gill", *opts], input=data, capture_output=True, timeout=5)
    return proc.returncode, proc.stdout


class Gill(unittest.TestCase):
    def test_status_and_matching(self):
        data = b"x apple\nX orange\nX Apple pie\nx Apple"
        self.assertEqual(batch(data, "-f", "apple x -pie"), (0, b"x apple\nx Apple\n"))
        self.assertEqual(batch(data, "-f", "Orange"), (1, b""))
        self.assertEqual(batch(data, "-i", "-f", "Orange"), (0, b"X orange\n"))
        self.assertEqual(batch(data, "-F", "-f", "pie"), (0, b"X Apple pie\n"))
        self.assertEqual(batch(data, "-f", "x\nX"), (2, b""))
        self.assertEqual(batch(data, "-f"), (2, b""))
        self.assertEqual(batch(b"", "-f", ""), (1, b""))
        self.assertEqual(batch(b"\n\x00\xff", "-f", ""), (0, b"\n\x00\xff\n"))

    def test_boundaries(self):
        line = b"a" * 524285 + b"target" + b"x" * 400000
        self.assertEqual(batch(line + b"\na\ntarget", "-f", "target"), (0, line + b"\ntarget\n"))

    def test_against_reference(self):
        rng = random.Random(538)
        rows = [bytes(rng.choices(b"ABCaBCdbcD $$$", k=rng.randrange(100))) for _ in range(9000)]
        for query in [b"a", b"bcd", b"ab", b"d abc", b"-ac", b"ba -ab", b"abcdabc"]:
            terms = query.split()
            expected = b"".join(row + b"\n" for row in rows if all(
                (term.lstrip(b"-") in row.lower()) != term.startswith(b"-") for term in terms))
            self.assertEqual(batch(b"\n".join(rows) + b"\n", "-f", query.decode()),
                             (0 if expected else 1, expected))

    def test_select(self):
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"apple\nbanana\ncherry")
            f.flush()
            with Terminal(["./gill", f.name], subprocess.DEVNULL) as t:
                t.expect(b"3/3")
                t.send(b"\x1b[B\t\x15app\t\r")
                self.assertEqual(t.finish(), (0, b"apple\nbanana\n"))
                self.assertIn(b"\x1b[?1049l", t.screen)

    def test_live(self):
        with Terminal(["./gill"], subprocess.PIPE) as t:
            with t.proc.stdin as stream:
                stream.write(b"apple\npear\nunfin")
                stream.flush()
                t.expect(b"2/2")
                t.send(b"fin")
                t.expect(b"0/2")
                stream.write(b"ished\n")
                stream.flush()
                t.expect(b"1/3")
                t.send(b"\r")
                self.assertEqual(t.finish(), (0, b"unfinished\n"))

    def test_unicode_and_controls(self):
        with Terminal(["./gill"], subprocess.PIPE) as t:
            row = "猫 xyz\x1b[31m".encode()
            t.proc.stdin.write(b"other\n" + row + b"\n")
            t.proc.stdin.close()
            t.expect(b"2/2")
            self.assertNotIn(b"\x1b[31m", t.screen)
            t.send("猫犬".encode() + b"\x7f")
            t.expect(b"1/2")
            t.send(b"\r")
            self.assertEqual(t.finish(), (0, row + b"\n"))

    def test_resize_cancel(self):
        with Terminal(["./gill"], subprocess.PIPE) as t:
            t.proc.stdin.write(b"line\n")
            t.proc.stdin.close()
            t.expect(b"1/1")
            t.screen = b""
            t.resize(12, 60)
            t.expect(b"1/1", 2)
            t.send(b"\x1b")
            self.assertEqual(t.finish(), (130, b""))
            self.assertIn(b"\x1b[?25h", t.screen)

    def test_empty_selection(self):
        with Terminal(["./gill"], subprocess.DEVNULL) as t:
            t.expect(b"No matches")
            t.send(b"\r")
            self.assertEqual(t.finish(), (1, b""))


if __name__ == "__main__":
    unittest.main()
