"""Game-dev coding: implement common game-logic functions; hidden tests run in a Docker sandbox.

Original to this repo. Expected outputs come from the reference implementations below, on fixed
edge cases plus seeded random inputs (change the seed for fresh tests). A problem passes only if
every test passes.
"""

from __future__ import annotations

import json
import math
import random
from collections import deque
from typing import Any, Callable

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState, generate, system_message
from inspect_ai.util import sandbox as get_sandbox

from ._common import SANDBOX, extract_code

# ---------------- reference implementations (never shown to the model) ----------------


def aabb_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def path_length(grid, start, goal):
    h, w = len(grid), len(grid[0])
    if grid[start[0]][start[1]] == "#" or grid[goal[0]][goal[1]] == "#":
        return -1
    dist = {tuple(start): 0}
    dq = deque([tuple(start)])
    while dq:
        r, c = dq.popleft()
        if (r, c) == tuple(goal):
            return dist[(r, c)]
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#" and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                dq.append((nr, nc))
    return -1


def flood_fill_count(grid, r, c):
    h, w = len(grid), len(grid[0])
    ch = grid[r][c]
    seen = {(r, c)}
    dq = deque([(r, c)])
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and (ny, nx) not in seen and grid[ny][nx] == ch:
                seen.add((ny, nx))
                dq.append((ny, nx))
    return len(seen)


def fixed_steps(frame_times, dt):
    acc, steps = 0.0, 0
    for f in frame_times:
        acc += f
        while acc >= dt - 1e-12:
            acc -= dt
            steps += 1
    return [steps, round(acc, 6)]


def sprite_frame(elapsed_ms, fps, frames, loop):
    i = math.floor(elapsed_ms / 1000 * fps)
    return i % frames if loop else min(i, frames - 1)


def stack_items(items, max_stack):
    totals, order = {}, []
    for name, n in items:
        if name not in totals:
            totals[name] = 0
            order.append(name)
        totals[name] += n
    out = []
    for name in order:
        t = totals[name]
        while t > 0:
            out.append([name, min(t, max_stack)])
            t -= max_stack
    return out


def line_cells(x0, y0, x1, y1):
    cells = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        cells.append([x0, y0])
        if x0 == x1 and y0 == y1:
            return cells
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle_rect_hit(cx, cy, r, rect):
    x, y, w, h = rect
    nx, ny = min(max(cx, x), x + w), min(max(cy, y), y + h)
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= r * r


def lerp_angle(a, b, t):
    d = ((b - a + 180) % 360) - 180
    return round((a + d * t) % 360, 6)


# ---------------- problems ----------------

PROBLEMS: list[dict[str, Any]] = [
    {"name": "aabb_overlap", "ref": aabb_overlap,
     "sig": "def aabb_overlap(a: tuple, b: tuple) -> bool",
     "doc": "Boxes are (x, y, width, height) with (x, y) the bottom-left corner. Return True if the boxes overlap "
            "with positive area. Boxes that only touch at an edge or corner do not overlap."},
    {"name": "path_length", "ref": path_length,
     "sig": "def path_length(grid: list[str], start: tuple, goal: tuple) -> int",
     "doc": "grid is a list of equal-length strings; '#' is a wall, anything else is floor. start and goal are "
            "(row, col). Moves go one cell up, down, left or right. Return the fewest moves, or -1 if the goal "
            "can't be reached or either cell is a wall."},
    {"name": "flood_fill_count", "ref": flood_fill_count,
     "sig": "def flood_fill_count(grid: list[str], r: int, c: int) -> int",
     "doc": "Return how many cells are 4-connected to (r, c) through cells with the same character as grid[r][c], "
            "including (r, c) itself."},
    {"name": "fixed_steps", "ref": fixed_steps,
     "sig": "def fixed_steps(frame_times: list[float], dt: float) -> list",
     "doc": "Simulate a fixed-timestep accumulator starting at 0: for each frame add its time, then while the "
            "accumulator is at least dt (allow 1e-12 slack), subtract dt and count a step. Return "
            "[steps, leftover] with leftover rounded to 6 decimals."},
    {"name": "sprite_frame", "ref": sprite_frame,
     "sig": "def sprite_frame(elapsed_ms: int, fps: int, frames: int, loop: bool) -> int",
     "doc": "Frame index is floor(elapsed_ms / 1000 * fps). If loop, wrap with modulo frames; otherwise stop on "
            "the last frame (frames - 1)."},
    {"name": "stack_items", "ref": stack_items,
     "sig": "def stack_items(items: list[tuple[str, int]], max_stack: int) -> list",
     "doc": "Merge item counts by name, keeping names in order of first appearance, then split each total into "
            "stacks of at most max_stack (full stacks first). Return a list of [name, count] pairs."},
    {"name": "line_cells", "ref": line_cells,
     "sig": "def line_cells(x0: int, y0: int, x1: int, y1: int) -> list",
     "doc": "Return the grid cells on the line from (x0, y0) to (x1, y1), inclusive, using Bresenham's integer "
            "line algorithm (the all-octant version with err = dx + dy where dy is negative). Each cell is [x, y]."},
    {"name": "circle_rect_hit", "ref": circle_rect_hit,
     "sig": "def circle_rect_hit(cx: float, cy: float, r: float, rect: tuple) -> bool",
     "doc": "rect is (x, y, width, height) with (x, y) the bottom-left corner. Return True if the circle touches "
            "or overlaps the rectangle (distance from the centre to the nearest point is at most r)."},
    {"name": "lerp_angle", "ref": lerp_angle,
     "sig": "def lerp_angle(a: float, b: float, t: float) -> float",
     "doc": "Interpolate from angle a to angle b (degrees) along the shorter way round, by fraction t. Return the "
            "result in [0, 360), rounded to 6 decimals. When the two ways are equal (180 degrees apart), go in "
            "the negative direction."},
]


def _cases(name: str, rng: random.Random) -> list[list]:
    def grid(h, w, p=0.25):
        g = [["#" if rng.random() < p else "." for _ in range(w)] for _ in range(h)]
        return ["".join(r) for r in g]

    if name == "aabb_overlap":
        fixed = [[(0, 0, 2, 2), (2, 0, 2, 2)], [(0, 0, 2, 2), (1, 1, 2, 2)], [(0, 0, 1, 1), (1, 1, 1, 1)],
                 [(0, 0, 5, 5), (1, 1, 1, 1)]]
        return fixed + [[tuple(rng.randint(-5, 5) for _ in range(2)) + tuple(rng.randint(1, 4) for _ in range(2)),
                         tuple(rng.randint(-5, 5) for _ in range(2)) + tuple(rng.randint(1, 4) for _ in range(2))]
                        for _ in range(12)]
    if name == "path_length":
        out = [[["..", ".."], (0, 0), (1, 1)], [[".#", "#."], (0, 0), (1, 1)], [["#.", ".."], (0, 0), (1, 1)]]
        for _ in range(10):
            h, w = rng.randint(3, 8), rng.randint(3, 8)
            out.append([grid(h, w), (0, 0), (h - 1, w - 1)])
        return out
    if name == "flood_fill_count":
        out = [[["aab", "abb", "bbb"], 0, 0], [["x"], 0, 0]]
        for _ in range(10):
            h, w = rng.randint(2, 7), rng.randint(2, 7)
            g = ["".join(rng.choice("ab") for _ in range(w)) for _ in range(h)]
            out.append([g, rng.randrange(h), rng.randrange(w)])
        return out
    if name == "fixed_steps":
        return [[[], 0.02], [[0.02, 0.02], 0.02]] + [
            [[round(rng.uniform(0.001, 0.06), 4) for _ in range(rng.randint(1, 10))], rng.choice([1 / 60, 0.02, 1 / 30])]
            for _ in range(10)]
    if name == "sprite_frame":
        return [[0, 10, 4, True], [999, 10, 4, False], [1000, 12, 12, True]] + [
            [rng.randint(0, 10000), rng.choice([6, 8, 12, 24, 30]), rng.randint(1, 16), rng.random() < 0.5]
            for _ in range(12)]
    if name == "stack_items":
        names = ["arrow", "potion", "gem", "wood"]
        return [[[], 10], [[["gem", 0]], 5]] + [
            [[[rng.choice(names), rng.randint(1, 30)] for _ in range(rng.randint(1, 8))], rng.choice([1, 5, 10, 20, 64])]
            for _ in range(10)]
    if name == "line_cells":
        return [[0, 0, 0, 0], [0, 0, 5, 0], [0, 0, 0, -4], [0, 0, 3, 3]] + [
            [rng.randint(-8, 8) for _ in range(4)] for _ in range(12)]
    if name == "circle_rect_hit":
        return [[0, 0, 1, (1, -1, 2, 2)], [0, 0, 1, (1.01, -1, 2, 2)], [3, 3, 0.5, (0, 0, 4, 4)]] + [
            [rng.randint(-6, 6), rng.randint(-6, 6), rng.choice([0.5, 1, 2, 3]),
             (rng.randint(-5, 5), rng.randint(-5, 5), rng.randint(1, 5), rng.randint(1, 5))] for _ in range(12)]
    if name == "lerp_angle":
        return [[350, 10, 0.5], [10, 350, 0.5], [0, 180, 0.5], [90, 90, 0.3]] + [
            [rng.randint(0, 359), rng.randint(0, 359), rng.choice([0, 0.25, 0.5, 0.75, 1])] for _ in range(12)]
    raise KeyError(name)


def build_tests(seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    out = []
    for p in PROBLEMS:
        ref: Callable = p["ref"]
        cases = [[json.loads(json.dumps(a)) for a in args] for args in _cases(p["name"], rng)]
        out.append({**{k: v for k, v in p.items() if k != "ref"},
                    "tests": [{"args": c, "expected": json.loads(json.dumps(ref(*c)))} for c in cases]})
    return out


RUNNER = """
import json, math, sys
sys.path.insert(0, ".")
from solution import {name} as f
tests = json.load(open("tests.json"))
def norm(x):
    return json.loads(json.dumps(x, default=list))
def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), abs_tol=1e-6)
        except Exception:
            return False
    return a == b
passed = 0
for t in tests:
    try:
        got = norm(f(*t["args"]))
        ok = same(got, t["expected"]) if not isinstance(t["expected"], list) else got == t["expected"] or (
            isinstance(got, list) and len(got) == len(t["expected"]) and all(same(x, y) for x, y in zip(got, t["expected"])))
    except Exception:
        ok = False
    passed += bool(ok)
print(json.dumps({{"passed": passed, "total": len(tests)}}))
"""


@scorer(metrics=[accuracy(), stderr()])
def hidden_tests_scorer(timeout: int = 60):
    async def score(state: TaskState, target: Target) -> Score:
        code = extract_code(state.output.completion)
        sb = get_sandbox()
        await sb.write_file("solution.py", code)
        await sb.write_file("tests.json", json.dumps(state.metadata["tests"]))
        await sb.write_file("run_tests.py", RUNNER.format(name=state.metadata["name"]))
        try:
            res = await sb.exec(["python", "run_tests.py"], timeout=timeout)
        except TimeoutError:
            return Score(value=INCORRECT, answer=code, explanation="timed out")
        try:
            r = json.loads(res.stdout.strip().splitlines()[-1])
        except Exception:
            return Score(value=INCORRECT, answer=code, explanation=f"could not run: {res.stderr[-400:]}")
        ok = r["passed"] == r["total"]
        return Score(value=CORRECT if ok else INCORRECT, answer=code, explanation=f"{r['passed']}/{r['total']} tests")

    return score


PROMPT = """Write a Python function for a game engine.

{sig}:
    \"\"\"{doc}\"\"\"

Return only the complete Python code for the function (standard library only), in one ```python block."""


@task
def gamedev_code(seed: int = 2027, sandbox: str = "docker") -> Task:
    """sandbox="local" runs the model's code directly on this machine (opt-in, see docs/extras.md)."""
    samples = [Sample(id=f"gdc-{p['name']}", input=PROMPT.format(sig=p["sig"], doc=p["doc"]), target=p["name"],
                      metadata={"name": p["name"], "tests": p["tests"]})
               for p in build_tests(seed)]
    return Task(dataset=MemoryDataset(samples), solver=[system_message("You write correct, tested Python."), generate()],
                scorer=hidden_tests_scorer(), sandbox=SANDBOX if sandbox == "docker" else sandbox)
