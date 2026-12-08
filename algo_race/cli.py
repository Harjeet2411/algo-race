"""Command line: animate a race, print one frame, or print only the ranking."""

import argparse
import os
import shutil
import sys
import time

from . import __version__
from .algorithms import ALGORITHMS
from .race import SCENARIOS, Race, make_data
from .render import frame, table


def build_parser():
    p = argparse.ArgumentParser(prog="algo-race", description="Race sorting algorithms side by side in the terminal.")
    p.add_argument("-n", "--size", type=int, default=32, help="number of items to sort, 1 to 400 (default 32)")
    p.add_argument("--scenario", choices=SCENARIOS, default="random", help="shape of the input (default random)")
    p.add_argument("--seed", type=int, default=1, help="random seed, so a race can be repeated (default 1)")
    p.add_argument("--algos", default=",".join(ALGORITHMS), help="comma-separated algorithms (default all)")
    p.add_argument("--fps", type=float, default=30, help="animation frames per second (default 30)")
    p.add_argument("--ticks-per-frame", type=int, default=4, help="ticks advanced between frames (default 4)")
    p.add_argument("--report", action="store_true", help="skip the animation and print only the ranking table")
    p.add_argument("--snapshot", type=int, metavar="TICK", help="print one frame after TICK ticks and the table, then exit")
    p.add_argument("--no-color", action="store_true", help="no ANSI colors")
    p.add_argument("--list", action="store_true", help="list algorithms and scenarios, then exit")
    p.add_argument("--version", action="version", version="algo-race " + __version__)
    return p


def _use_color(args, stream):
    return not args.no_color and "NO_COLOR" not in os.environ and stream.isatty()


def main(argv=None, out=None):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    if args.list:
        print("algorithms:", ", ".join(ALGORITHMS), file=out)
        print("scenarios: ", ", ".join(SCENARIOS), file=out)
        return 0
    if args.size < 1 or args.size > 400:
        print("algo-race: --size must be between 1 and 400", file=sys.stderr)
        return 2
    if args.ticks_per_frame < 1 or args.fps <= 0:
        print("algo-race: --fps and --ticks-per-frame must be positive", file=sys.stderr)
        return 2
    names = [n.strip() for n in args.algos.split(",") if n.strip()]
    try:
        data = make_data(args.scenario, args.size, args.seed)
        race = Race(names, data)
    except ValueError as exc:
        print("algo-race: %s" % exc, file=sys.stderr)
        return 2

    columns = shutil.get_terminal_size((100, 24)).columns
    color = _use_color(args, out)

    if args.snapshot is not None:
        race.run(until=max(0, args.snapshot))
        print(frame(race, columns=columns, color=color), file=out)
        print(file=out)
        print(table(race), file=out)
        return 0

    if not args.report and out.isatty():
        lines = frame(race, columns=columns, color=color).count("\n") + 1
        print(frame(race, columns=columns, color=color), file=out, flush=True)
        while not race.finished:
            for _ in range(args.ticks_per_frame):
                if not race.finished:
                    race.step()
            time.sleep(1.0 / args.fps)
            out.write("\x1b[%dA" % lines)
            out.write(frame(race, columns=columns, color=color).replace("\n", "\x1b[K\n") + "\x1b[K\n")
            out.flush()
        print(file=out)
    else:
        race.run()
    print(table(race), file=out)
    return 0 if all(r.sorted_ok for r in race.runners) else 1
