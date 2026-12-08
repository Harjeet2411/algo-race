"""Scenarios and the lock-step race runner."""

import random

from .algorithms import ALGORITHMS, Stats

SCENARIOS = ("random", "sorted", "reversed", "nearly-sorted", "few-unique")


def make_data(scenario, n, seed):
    """Return a list of n ints between 1 and n for the named scenario."""
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario %r (choose from %s)" % (scenario, ", ".join(SCENARIOS)))
    if n < 0:
        raise ValueError("n must not be negative")
    rng = random.Random(seed)
    if scenario == "sorted":
        return list(range(1, n + 1))
    if scenario == "reversed":
        return list(range(n, 0, -1))
    if scenario == "few-unique":
        values = [max(1, n * k // 4) for k in range(1, 5)]
        return [rng.choice(values) for _ in range(n)]
    data = list(range(1, n + 1))
    rng.shuffle(data)
    if scenario == "nearly-sorted":
        data = sorted(data)
        for _ in range(max(1, n // 10) if n > 1 else 0):
            i, j = rng.randrange(n), rng.randrange(n)
            data[i], data[j] = data[j], data[i]
    return data


class Runner:
    def __init__(self, name, data):
        self.name = name
        self.data = list(data)
        self.expected = sorted(data)
        self.stats = Stats()
        self.ticks = 0
        self.done = False
        self._gen = ALGORITHMS[name](self.data, self.stats)

    def step(self):
        if self.done:
            return
        try:
            next(self._gen)
            self.ticks += 1
        except StopIteration:
            self.done = True

    @property
    def sorted_ok(self):
        return self.data == self.expected


class Race:
    """Runs several algorithms on the same input, one tick each per step."""

    def __init__(self, names, data):
        unknown = [n for n in names if n not in ALGORITHMS]
        if unknown:
            raise ValueError("unknown algorithm(s): %s (choose from %s)" % (", ".join(unknown), ", ".join(ALGORITHMS)))
        if len(set(names)) != len(names):
            raise ValueError("algorithms must not repeat")
        self.runners = [Runner(n, data) for n in names]
        self.tick = 0
        self.finish_order = []

    @property
    def finished(self):
        return all(r.done for r in self.runners)

    def step(self):
        """Advance every running algorithm by one tick."""
        self.tick += 1
        for r in self.runners:
            was_done = r.done
            r.step()
            if r.done and not was_done:
                self.finish_order.append(r.name)

    def run(self, until=None):
        while not self.finished and (until is None or self.tick < until):
            self.step()

    def results(self):
        """Runners ranked by cost: fewest ticks first, ties in the order given."""
        order = {r.name: i for i, r in enumerate(self.runners)}
        return sorted(self.runners, key=lambda r: (r.ticks, order[r.name]))
