"""Generate GitHub-ready SVGs from the saved million-path fuzzy runs."""
import json
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results" / "optimized"
OUTPUT = ROOT / "charts"
SYSTEMS = {"macos": "macOS", "linux": "Linux · Docker"}
COLORS = {"gill": "#50e3bd", "fzf": "#92b9ff", "peco": "#ffb47b"}


def read_samples(system, suite):
    """Recompute medians, excluding round zero, and verify the saved summary."""
    path = RESULTS / f"{suite}-{system}-arm64.txt"
    samples = {tool: {} for tool in COLORS}
    saved = {}
    active = suite == "extend"
    for line in path.read_text().splitlines():
        if suite == "compare" and " rows, " in line:
            active = line.startswith("fuzzy 1000000 rows,")
        if not active:
            continue
        if line.startswith("median "):
            if suite == "compare":
                _, _, _, tool, values = line.split(" ", 4)
            else:
                _, tool, values = line.split()
            saved[tool] = json.loads(values)
        elif line.split(" ", 1)[0] in {"1", "2", "3", "4", "5"}:
            run, tool, values = line.split(" ", 2)
            samples[tool][int(run)] = json.loads(values)
    for tool, rounds in samples.items():
        if sorted(rounds) != [1, 2, 3, 4, 5]:
            raise ValueError(f"{path}: missing sample for {tool}")
        if suite == "compare":
            result = list(map(median, zip(*rounds.values())))
        else:
            result = median(rounds.values())
        if result != saved[tool]:
            raise ValueError(f"{path}: median mismatch for {tool}")
    return saved


def draw(name, title, unit, panels, data):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="450" viewBox="0 0 1000 450" role="img">',
           f'<title>{escape(title)} on one million paths, median {unit}</title>',
           '<rect width="1000" height="450" fill="#101923" rx="14"/>']

    def label(x, y, value, size=18, color="#ecf1f7", weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-family="Helvetica,Arial,sans-serif" '
                   f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
                   f'fill="{color}">{escape(value)}</text>')

    label(32, 43, title, 28, weight=700)
    label(967, 41, "1M paths   /   5-run median   /   Lower is better", 17, "#b2c4d7", anchor="end")
    for j, (heading, column) in enumerate(panels):
        y = 66 + j * 188
        svg.append(f'<path d="M32 {y}H968" stroke="#334354"/>')
        label(32, y + 32, f"{heading}  ({unit})", 20, weight=700)
        # Both platforms share the same zero-based scale for each measure.
        largest = max(data[os][tool][column] for os in SYSTEMS for tool in COLORS)
        for i, (os, system) in enumerate(SYSTEMS.items()):
            x = 32 + i * 488
            label(x, y + 61, system, 16, "#b2c4d7", 600)
            for k, (tool, color) in enumerate(COLORS.items()):
                row = y + 91 + k * 32
                value = data[os][tool][column]
                label(x, row, tool, 19, color, 700)
                for length, fill in [(286, "#253343"), (286 * value / largest, color)]:
                    svg.append(f'<rect x="{x+62}" y="{row-12}" width="{length:.3f}" height="11" rx="2" fill="{fill}"/>')
                label(x + 447, row, f"{value:,.2f}", 19, anchor="end")
    svg.append("</svg>")
    (OUTPUT / f"{name}.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    data = {}
    for system in SYSTEMS:
        data[system] = read_samples(system, "compare")
        for tool, value in read_samples(system, "extend").items():
            data[system][tool].append(value)
    draw("interactive", "Fuzzy search latency", "ms",
         [("Replace the query", 2), ("Append one character", 5)], data)
    draw("memory", "Peak resident memory", "MiB",
         [("Interactive picker", 4), ("Batch filter", 3)], data)
    draw("throughput", "Fuzzy filtering time", "ms",
         [("Launch to first match", 1), ("Print 100,000 matching lines", 0)], data)
