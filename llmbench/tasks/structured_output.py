"""Structured output: fill a JSON object that must match a given JSON Schema and the stated facts.

Cases are generated from a seed, so a new seed gives a fresh set the model can't have seen.
Scoring needs no judge: the reply must parse as JSON, match the schema exactly
(types, required keys, enums, ranges, no extra keys) and carry the stated values.
"""

from __future__ import annotations

import json
import random
import re
from typing import Any

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState, generate, system_message

FIRST = ["Amara", "Bastian", "Chen", "Dalia", "Emeka", "Freya", "Goran", "Hana", "Ines", "Joaquin", "Keiko", "Luca"]
LAST = ["Okafor", "Lindqvist", "Moreau", "Haddad", "Novak", "Tanaka", "Silva", "Kowalski", "Mensah", "Ibrahim"]
CITIES = ["Lisbon", "Nairobi", "Osaka", "Toronto", "Cairo", "Krakow", "Lima", "Hanoi", "Accra", "Oslo"]
COLORS = ["red", "green", "blue", "black", "white", "orange"]
STATUSES = ["pending", "shipped", "delivered", "cancelled"]
TAGS = ["urgent", "gift", "fragile", "bulk", "repeat", "vip", "sample"]


def _person(rng: random.Random) -> tuple[str, dict, dict]:
    v = {
        "full_name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
        "age": rng.randint(18, 90),
        "city": rng.choice(CITIES),
        "is_member": rng.random() < 0.5,
        "height_m": round(rng.uniform(1.45, 2.05), 2),
        "languages": rng.sample(["English", "French", "Arabic", "Swahili", "Japanese", "Polish"], k=rng.randint(1, 3)),
    }
    props = {
        "full_name": {"type": "string"},
        "age": {"type": "integer", "minimum": 0, "maximum": 130},
        "city": {"type": "string"},
        "is_member": {"type": "boolean"},
        "height_m": {"type": "number", "minimum": 0.5, "maximum": 2.5},
        "languages": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    }
    text = (f"{v['full_name']} is {v['age']} years old, lives in {v['city']}, is {v['height_m']} metres tall, "
            f"{'is' if v['is_member'] else 'is not'} a member, and speaks {', '.join(v['languages'])}.")
    return text, props, v


def _order(rng: random.Random) -> tuple[str, dict, dict]:
    qty = rng.randint(1, 20)
    price = round(rng.uniform(1, 500), 2)
    v = {
        "order_id": f"ORD-{rng.randint(10000, 99999)}",
        "status": rng.choice(STATUSES),
        "quantity": qty,
        "unit_price": price,
        "color": rng.choice(COLORS),
        "tags": rng.sample(TAGS, k=rng.randint(0, 3)),
    }
    props = {
        "order_id": {"type": "string", "pattern": "^ORD-[0-9]{5}$"},
        "status": {"type": "string", "enum": STATUSES},
        "quantity": {"type": "integer", "minimum": 1},
        "unit_price": {"type": "number", "minimum": 0},
        "color": {"type": "string", "enum": COLORS},
        "tags": {"type": "array", "items": {"type": "string"}},
    }
    tags = ", ".join(v["tags"]) if v["tags"] else "no tags"
    text = (f"Order {v['order_id']} is {v['status']}: {qty} units in {v['color']} at {price} each, with {tags}.")
    return text, props, v


def _event(rng: random.Random) -> tuple[str, dict, dict]:
    month, day = rng.randint(1, 12), rng.randint(1, 28)
    v = {
        "title": f"{rng.choice(['Quarterly', 'Annual', 'Weekly', 'Kickoff'])} {rng.choice(['review', 'planning', 'sync', 'retro'])}",
        "date": f"2027-{month:02d}-{day:02d}",
        "attendees": rng.randint(2, 300),
        "online": rng.random() < 0.5,
        "room": None if rng.random() < 0.4 else f"Room {rng.randint(100, 999)}",
    }
    props = {
        "title": {"type": "string"},
        "date": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
        "attendees": {"type": "integer", "minimum": 1},
        "online": {"type": "boolean"},
        "room": {"type": ["string", "null"]},
    }
    room = f"in {v['room']}" if v["room"] else "with no room booked (use null)"
    text = (f"The {v['title']} is on {v['date']} (ISO date), {'online' if v['online'] else 'in person'}, "
            f"for {v['attendees']} attendees, {room}.")
    return text, props, v


BUILDERS = [_person, _order, _event]


def make_cases(n: int = 60, seed: int = 2027) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    cases = []
    for i in range(n):
        text, props, values = BUILDERS[i % len(BUILDERS)](rng)
        keys = list(props)
        rng.shuffle(keys)
        schema = {
            "type": "object",
            "properties": {k: props[k] for k in keys},
            "required": sorted(keys),
            "additionalProperties": False,
        }
        cases.append({"text": text, "schema": schema, "expected": values})
    return cases


def extract_json(reply: str) -> Any:
    """Parse the reply as JSON, allowing a ```json fence or text around one object."""
    s = reply.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", s, re.S)
    if fence:
        s = fence.group(1).strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        start, end = s.find("{"), s.rfind("}")
        if start != -1 and end > start:
            return json.loads(s[start:end + 1])
        raise


def _type_ok(value: Any, t: str | list[str]) -> bool:
    types = t if isinstance(t, list) else [t]
    for typ in types:
        if typ == "null" and value is None:
            return True
        if typ == "string" and isinstance(value, str):
            return True
        if typ == "boolean" and isinstance(value, bool):
            return True
        if typ == "integer" and isinstance(value, int) and not isinstance(value, bool):
            return True
        if typ == "number" and isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        if typ == "array" and isinstance(value, list):
            return True
        if typ == "object" and isinstance(value, dict):
            return True
    return False


def schema_errors(obj: Any, schema: dict) -> list[str]:
    """Minimal validator for the schema features used above."""
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ["not an object"]
    props = schema["properties"]
    for k in schema.get("required", []):
        if k not in obj:
            errs.append(f"missing {k}")
    if schema.get("additionalProperties") is False:
        errs += [f"extra key {k}" for k in obj if k not in props]
    for k, rule in props.items():
        if k not in obj:
            continue
        v = obj[k]
        if not _type_ok(v, rule["type"]):
            errs.append(f"{k}: wrong type")
            continue
        if "enum" in rule and v not in rule["enum"]:
            errs.append(f"{k}: not in enum")
        if "minimum" in rule and isinstance(v, (int, float)) and v is not None and v < rule["minimum"]:
            errs.append(f"{k}: below minimum")
        if "maximum" in rule and isinstance(v, (int, float)) and v is not None and v > rule["maximum"]:
            errs.append(f"{k}: above maximum")
        if "pattern" in rule and isinstance(v, str) and not re.search(rule["pattern"], v):
            errs.append(f"{k}: pattern")
        if rule.get("type") == "array" and isinstance(v, list):
            if len(v) < rule.get("minItems", 0):
                errs.append(f"{k}: too few items")
            item_t = rule.get("items", {}).get("type")
            if item_t and not all(_type_ok(x, item_t) for x in v):
                errs.append(f"{k}: item type")
    return errs


def values_match(obj: dict, expected: dict) -> bool:
    for k, want in expected.items():
        got = obj.get(k)
        if isinstance(want, float):
            if not isinstance(got, (int, float)) or abs(got - want) > 1e-6:
                return False
        elif isinstance(want, list):
            if not isinstance(got, list) or sorted(map(str, got)) != sorted(map(str, want)):
                return False
        elif got != want:
            return False
    return True


def grade(reply: str, schema: dict, expected: dict) -> tuple[bool, str]:
    try:
        obj = extract_json(reply)
    except (json.JSONDecodeError, ValueError):
        return False, "not valid JSON"
    errs = schema_errors(obj, schema)
    if errs:
        return False, "; ".join(errs)
    if not values_match(obj, expected):
        return False, "values differ from the facts"
    return True, "ok"


@scorer(metrics=[accuracy(), stderr()])
def schema_scorer():
    async def score(state: TaskState, target: Target) -> Score:
        ok, why = grade(state.output.completion, state.metadata["schema"], state.metadata["expected"])
        return Score(value=CORRECT if ok else INCORRECT, answer=state.output.completion, explanation=why)

    return score


PROMPT = """Return a single JSON object that matches this JSON Schema exactly and records the facts below.
Use every required key, no other keys, and the exact values given.

JSON Schema:
{schema}

Facts: {text}"""


@task
def structured_output(n: int = 60, seed: int = 2027) -> Task:
    samples = [
        Sample(
            input=PROMPT.format(schema=json.dumps(c["schema"], indent=2), text=c["text"]),
            target=json.dumps(c["expected"]),
            metadata={"schema": c["schema"], "expected": c["expected"]},
            id=f"so-{seed}-{i}",
        )
        for i, c in enumerate(make_cases(n, seed))
    ]
    return Task(
        dataset=MemoryDataset(samples),
        solver=[system_message("You output only JSON."), generate()],
        scorer=schema_scorer(),
    )
