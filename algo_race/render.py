"""Plain-text rendering of a race: bar panels and the result table."""

BLOCKS = " ▁▂▃▄▅▆▇█"
GREEN, DIM, RESET = "\x1b[32m", "\x1b[2m", "\x1b[0m"
MIN_CELL = 24


def bars(values, vmax, height):
    """Return `height` strings (top row first), one character column per value."""
    if vmax <= 0:
        vmax = 1
    eighths = [round(v / vmax * height * 8) for v in values]
    rows = []
    for row in range(height, 0, -1):
        line = []
        for e in eighths:
            fill = min(8, max(0, e - (row - 1) * 8))
            line.append(BLOCKS[fill])
        rows.append("".join(line))
    return rows


def panel(runner, vmax, height, width, color=False):
    """One algorithm's panel: title, status line and bars, all the same width."""
    state = "done" if runner.done else "running"
    title = runner.name.ljust(width)
    status = ("%d ticks, %s" % (runner.ticks, state)).ljust(width)
    body = [row.ljust(width) for row in bars(runner.data, vmax, height)]
    if color:
        if runner.done:
            body = [GREEN + row + RESET for row in body]
        status = DIM + status + RESET
    return [title, status] + body


def frame(race, height=6, columns=None, color=False):
    """All panels laid out in a grid that fits `columns` characters."""
    runners = race.runners
    vmax = max((max(r.data) for r in runners if r.data), default=1)
    cell = max([MIN_CELL] + [len(r.data) for r in runners])
    panels = [panel(r, vmax, height, cell, color) for r in runners]
    gap = 3
    per_row = max(1, (columns + gap) // (cell + gap)) if columns else len(panels)
    lines = []
    for start in range(0, len(panels), per_row):
        for parts in zip(*panels[start:start + per_row]):
            lines.append((" " * gap).join(parts).rstrip())
        lines.append("")
    return "\n".join(lines).rstrip("\n")


def table(race):
    """Ranked result table for a finished (or running) race."""
    rows = [("rank", "algorithm", "ticks", "compares", "writes", "sorted")]
    for i, r in enumerate(race.results(), 1):
        rows.append((str(i) if r.done else "-", r.name, str(r.ticks), str(r.stats.cmp), str(r.stats.writes),
                     "yes" if r.sorted_ok else ("no" if r.done else "running")))
    widths = [max(len(row[c]) for row in rows) for c in range(len(rows[0]))]
    out = []
    for n, row in enumerate(rows):
        cells = [row[c].ljust(widths[c]) if c in (1, 5) else row[c].rjust(widths[c]) for c in range(len(row))]
        out.append("  ".join(cells).rstrip())
        if n == 0:
            out.append("  ".join("-" * w for w in widths))
    return "\n".join(out)
