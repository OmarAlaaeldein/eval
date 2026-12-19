"""Game-dev reasoning: generated game-logic questions with one exact numeric answer.

Original to this repo. Eight templates (fixed-timestep loops, projectile range, swept AABB contact
time, grid pathfinding, damage formulas, sprite animation frames, drop chances, camera smoothing)
are filled from a seed, so a new seed gives a fresh set. Scoring compares numbers, no judge.
"""

from __future__ import annotations

import math
import random
import re
from collections import deque
from typing import Callable

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState, generate, system_message

Case = tuple[str, float, float]  # question, answer, tolerance


def fixed_timestep(rng: random.Random) -> Case:
    dt = rng.choice([1 / 60, 1 / 50, 1 / 30, 0.02])
    frames = [round(rng.uniform(0.005, 0.05), 4) for _ in range(rng.randint(5, 9))]
    acc, steps = 0.0, 0
    for f in frames:
        acc += f
        while acc >= dt - 1e-12:
            acc -= dt
            steps += 1
    q = (f"A game loop uses a fixed physics step of {dt:.6g} s with an accumulator that starts at 0. "
         f"Each frame adds the frame time to the accumulator, then runs physics steps while the accumulator "
         f"is at least one step, subtracting one step each time. The frame times are {frames} seconds. "
         "How many physics steps run in total?")
    return q, float(steps), 0.0


def projectile(rng: random.Random) -> Case:
    v, ang, g = rng.randint(8, 40), rng.choice([15, 30, 37, 45, 53, 60, 75]), rng.choice([9.8, 9.81, 20.0, 30.0])
    rng_x = v * v * math.sin(math.radians(2 * ang)) / g
    q = (f"A projectile is launched at {v} m/s at {ang} degrees above the horizontal, with gravity {g} m/s^2 "
         "and no air resistance. How far does it travel horizontally before returning to launch height? "
         "Give metres to 2 decimal places.")
    return q, round(rng_x, 2), 0.011


def swept_aabb(rng: random.Random) -> Case:
    ax, ay, aw, ah = 0, rng.randint(0, 6), rng.randint(1, 4), rng.randint(1, 4)
    bx, by, bw, bh = rng.randint(8, 20), rng.randint(0, 6), rng.randint(1, 4), rng.randint(1, 4)
    vx = rng.randint(1, 6)
    overlap_y = ay < by + bh and by < ay + ah
    t = (bx - (ax + aw)) / vx if overlap_y else -1.0
    q = (f"Axis-aligned box A has its left edge at x={ax}, bottom at y={ay}, width {aw}, height {ah}. "
         f"Box B has its left edge at x={bx}, bottom at y={by}, width {bw}, height {bh}. A moves right at "
         f"{vx} units/s; B is still. Boxes touching only at an edge or corner do not count as overlapping in y. "
         "At what time (seconds) do they first touch? Answer -1 if they never do. Give 3 decimal places.")
    return q, round(t, 3), 0.0011


def grid_path(rng: random.Random) -> Case:
    while True:
        w, h = rng.randint(6, 9), rng.randint(5, 7)
        grid = [["#" if rng.random() < 0.25 else "." for _ in range(w)] for _ in range(h)]
        grid[0][0], grid[h - 1][w - 1] = "S", "G"
        dist = {(0, 0): 0}
        dq = deque([(0, 0)])
        while dq:
            r, c = dq.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#" and (nr, nc) not in dist:
                    dist[(nr, nc)] = dist[(r, c)] + 1
                    dq.append((nr, nc))
        if (h - 1, w - 1) in dist:
            break
    rows = "\n".join("".join(r) for r in grid)
    q = ("On this tile map, S is the start, G is the goal, # is a wall and . is floor. Moves go one tile "
         f"up, down, left or right. What is the fewest moves from S to G?\n\n{rows}")
    return q, float(dist[(h - 1, w - 1)]), 0.0


def damage(rng: random.Random) -> Case:
    base, armor = rng.randint(20, 200), rng.choice([0, 10, 25, 40, 60])
    buff, crit = rng.choice([0, 10, 20, 50]), rng.choice([1.5, 2.0, 2.5])
    is_crit = rng.random() < 0.5
    flat = rng.randint(0, 15)
    dmg = (base + flat) * (1 + buff / 100)
    if is_crit:
        dmg *= crit
    dmg = math.floor(dmg * (1 - armor / 100))
    q = (f"Damage is computed in this order: add a flat bonus of {flat} to the base damage {base}; multiply by "
         f"(1 + {buff}%) for a buff; {'multiply by the critical multiplier ' + str(crit) if is_crit else 'there is no critical hit'}; "
         f"then reduce by the target's {armor}% armor; finally round down to an integer. What damage is dealt?")
    return q, float(dmg), 0.0


def sprite_frame(rng: random.Random) -> Case:
    fps, frames, loop = rng.choice([8, 10, 12, 15, 24]), rng.randint(4, 12), rng.random() < 0.6
    ms = rng.randint(100, 4000)
    idx = math.floor(ms / 1000 * fps)
    idx = idx % frames if loop else min(idx, frames - 1)
    q = (f"A sprite animation has {frames} frames (numbered 0 to {frames - 1}) and plays at {fps} frames per "
         f"second, {'looping' if loop else 'stopping on its last frame'}. The current frame is "
         f"floor(elapsed_seconds * fps), adjusted for looping or stopping. Which frame shows after {ms} ms?")
    return q, float(idx), 0.0


def drop_chance(rng: random.Random) -> Case:
    p, n = rng.choice([0.5, 1, 2, 5, 10, 12.5]), rng.randint(5, 80)
    ans = (1 - (1 - p / 100) ** n) * 100
    q = (f"An item drops with an independent {p}% chance per kill. What is the chance, in percent, of getting at "
         f"least one drop in {n} kills? Give 2 decimal places.")
    return q, round(ans, 2), 0.011


def camera_lerp(rng: random.Random) -> Case:
    cam, target, k, n = rng.randint(-20, 20), rng.randint(30, 120), rng.choice([0.1, 0.2, 0.25, 0.5]), rng.randint(2, 8)
    x = float(cam)
    for _ in range(n):
        x += (target - x) * k
    q = (f"A camera at x={cam} follows a still target at x={target}. Each frame it moves a fraction {k} of the "
         f"remaining distance: x = x + (target - x) * {k}. Where is it after {n} frames? Give 3 decimal places.")
    return q, round(x, 3), 0.0011


TEMPLATES: list[Callable[[random.Random], Case]] = [
    fixed_timestep, projectile, swept_aabb, grid_path, damage, sprite_frame, drop_chance, camera_lerp]


def make_cases(n: int = 80, seed: int = 2027) -> list[Case]:
    rng = random.Random(seed)
    return [TEMPLATES[i % len(TEMPLATES)](rng) for i in range(n)]


def parse_answer(text: str) -> float | None:
    m = re.findall(r"ANSWER:\s*(-?\d+(?:\.\d+)?)", text)
    if not m:
        m = re.findall(r"-?\d+(?:\.\d+)?", text)
    return float(m[-1]) if m else None


@scorer(metrics=[accuracy(), stderr()])
def numeric_scorer():
    async def score(state: TaskState, target: Target) -> Score:
        got = parse_answer(state.output.completion)
        want, tol = float(target.text), state.metadata["tolerance"]
        ok = got is not None and abs(got - want) <= tol + 1e-9
        return Score(value=CORRECT if ok else INCORRECT, answer=str(got), explanation=f"expected {want}")

    return score


@task
def gamedev_logic(n: int = 80, seed: int = 2027) -> Task:
    samples = [Sample(id=f"gdl-{seed}-{i}", input=q, target=repr(a), metadata={"tolerance": tol,
                      "template": TEMPLATES[i % len(TEMPLATES)].__name__})
               for i, (q, a, tol) in enumerate(make_cases(n, seed))]
    return Task(
        dataset=MemoryDataset(samples),
        solver=[system_message("Work it out, then end with a line 'ANSWER: <number>'."), generate()],
        scorer=numeric_scorer(),
    )
