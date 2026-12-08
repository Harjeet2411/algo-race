"""Sorting algorithms written as generators so they can be raced step by step.

Every algorithm sorts the list ``a`` in place and takes a ``Stats`` object.
It yields once per basic operation (one comparison, or one write/swap), so the
number of yields is its cost in "ticks". Running them in lock-step makes the
cheaper algorithm finish first, whatever the language runtime does.
"""


class Stats:
    __slots__ = ("cmp", "writes")

    def __init__(self):
        self.cmp = 0
        self.writes = 0


def bubble(a, s):
    n = len(a)
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            s.cmp += 1
            yield
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                s.writes += 1
                swapped = True
                yield
        if not swapped:
            return


def insertion(a, s):
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            s.cmp += 1
            yield
            if a[j] <= key:
                break
            a[j + 1] = a[j]
            s.writes += 1
            yield
            j -= 1
        if j + 1 != i:
            a[j + 1] = key
            s.writes += 1
            yield


def selection(a, s):
    n = len(a)
    for i in range(n - 1):
        smallest = i
        for j in range(i + 1, n):
            s.cmp += 1
            yield
            if a[j] < a[smallest]:
                smallest = j
        if smallest != i:
            a[i], a[smallest] = a[smallest], a[i]
            s.writes += 1
            yield


def merge(a, s):
    """Bottom-up merge sort with a scratch copy of each run."""
    n = len(a)
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            left, right = a[lo:mid], a[mid:hi]
            i = j = 0
            k = lo
            while i < len(left) and j < len(right):
                s.cmp += 1
                yield
                if left[i] <= right[j]:
                    a[k] = left[i]
                    i += 1
                else:
                    a[k] = right[j]
                    j += 1
                s.writes += 1
                yield
                k += 1
            for rest in (left[i:], right[j:]):
                for value in rest:
                    a[k] = value
                    s.writes += 1
                    yield
                    k += 1
        width *= 2


def quick(a, s):
    """Quicksort, Lomuto partition, last element as pivot (slow on sorted input)."""
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        pivot = a[hi]
        i = lo
        for j in range(lo, hi):
            s.cmp += 1
            yield
            if a[j] < pivot:
                if i != j:
                    a[i], a[j] = a[j], a[i]
                    s.writes += 1
                    yield
                i += 1
        if i != hi:
            a[i], a[hi] = a[hi], a[i]
            s.writes += 1
            yield
        stack.append((lo, i - 1))
        stack.append((i + 1, hi))


def heap(a, s):
    n = len(a)

    def sift_down(root, end):
        while True:
            child = 2 * root + 1
            if child >= end:
                return
            if child + 1 < end:
                s.cmp += 1
                yield
                if a[child] < a[child + 1]:
                    child += 1
            s.cmp += 1
            yield
            if a[root] >= a[child]:
                return
            a[root], a[child] = a[child], a[root]
            s.writes += 1
            yield
            root = child

    for start in range(n // 2 - 1, -1, -1):
        yield from sift_down(start, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        s.writes += 1
        yield
        yield from sift_down(0, end)


def shell(a, s):
    n = len(a)
    gaps = [g for g in (701, 301, 132, 57, 23, 10, 4, 1) if g < n] or [1]
    for gap in gaps:
        for i in range(gap, n):
            key = a[i]
            j = i
            while j >= gap:
                s.cmp += 1
                yield
                if a[j - gap] <= key:
                    break
                a[j] = a[j - gap]
                s.writes += 1
                yield
                j -= gap
            if j != i:
                a[j] = key
                s.writes += 1
                yield


ALGORITHMS = {
    "bubble": bubble,
    "insertion": insertion,
    "selection": selection,
    "merge": merge,
    "quick": quick,
    "heap": heap,
    "shell": shell,
}
