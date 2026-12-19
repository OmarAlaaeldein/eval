import json
from collections import Counter
from pathlib import Path

import pytest

from llmbench.classes import load_taxonomy, read_index, write_index
from llmbench.config import TaskSpec, load_tasks
from llmbench.index import build_rows
from llmbench.sampler import quotas, sample

ROOT = Path(__file__).resolve().parent.parent


def test_every_task_has_classes_and_mapping_is_sane():
    tax = load_taxonomy()
    for s in load_tasks():
        assert s.id in tax.tasks, f"{s.id} missing from config/classes.yaml"
        assert tax.classify(s.id), s.id
    assert tax.classify("mmlu_redux", "mmlu_redux_abstract_algebra_generative") == ["math"]
    assert tax.classify("hle", "Humanities/Social Science") == ["knowledge_humanities"]
    assert tax.classify("gpqa_diamond", "Physics") == ["science"]
    assert "math" in tax.classify("bbh", "multistep_arithmetic_two")
    assert tax.classify("mgsm", "sw") == ["multilingual", "math"]


def test_checked_in_csvs_cover_every_task():
    import csv

    rows = list(csv.DictReader(open(ROOT / "data" / "task_classes.csv")))
    assert {r["task_id"] for r in rows} == {s.id for s in load_tasks()}
    subj = list(csv.DictReader(open(ROOT / "data" / "subject_classes.csv")))
    assert len(subj) > 100 and all(r["classes"] for r in subj)


def _index():
    rows = []
    for i in range(300):
        rows.append({"task_id": "big_math", "sample_id": str(i), "classes": ["math"]})
    for i in range(40):
        rows.append({"task_id": "small_math", "sample_id": str(i), "classes": ["math", "multilingual"]})
    for i in range(30):
        rows.append({"task_id": "code", "sample_id": str(i), "classes": ["programming"]})
    for i in range(200):
        rows.append({"task_id": "facts", "sample_id": str(i), "classes": ["knowledge_humanities"]})
    return rows


def test_quotas_respect_weights_minimum_and_total():
    q = quotas({"math": 3, "programming": 1, "safety": 0}, 100, 10)
    assert sum(q.values()) == 100 and "safety" not in q
    assert q["programming"] >= 10 and q["math"] > q["programming"]
    with pytest.raises(ValueError):
        quotas({"a": 1, "b": 1}, 10, 6)


def test_sample_is_reproducible_and_never_double_counts():
    w = {"math": 2, "programming": 1, "multilingual": 1, "knowledge_humanities": 1}
    a = sample(_index(), w, 100, minimum=5, seed=7)
    b = sample(_index(), w, 100, minimum=5, seed=7)
    c = sample(_index(), w, 100, minimum=5, seed=8)
    assert a["items"] == b["items"] and a["items"] != c["items"]
    keys = [(i["task_id"], i["sample_id"]) for i in a["items"]]
    assert len(keys) == len(set(keys)) == 100
    assert sum(a["counts"].values()) == 100


def test_balance_tasks_spreads_a_class_across_tasks():
    m = sample(_index(), {"math": 1}, 60, seed=1, balance_tasks=True)
    per = Counter(i["task_id"] for i in m["items"])
    assert per["small_math"] == 30 and per["big_math"] == 30
    m2 = sample(_index(), {"math": 1}, 60, seed=1, balance_tasks=False)
    assert Counter(i["task_id"] for i in m2["items"])["big_math"] > 40


def test_shortfall_is_reported_and_refilled():
    m = sample(_index(), {"programming": 1, "knowledge_humanities": 1}, 100, seed=3)
    assert m["shortfall"] == {"programming": 20}
    assert len(m["items"]) == 100
    assert m["counts"]["programming"] == 30
    m2 = sample(_index(), {"programming": 1, "knowledge_humanities": 1}, 100, seed=3, refill=False)
    assert len(m2["items"]) == 80


def test_index_rows_from_a_real_offline_task(tmp_path):
    tax = load_taxonomy()
    spec = next(s for s in load_tasks() if s.id == "structured_output")
    rows = build_rows(spec, tax)
    assert len(rows) == 60 and rows[0]["classes"] == ["structured_output", "instruction_following"]
    write_index(rows, tmp_path / "idx.csv")
    back = read_index(tmp_path / "idx.csv")
    assert back[0]["classes"] == rows[0]["classes"] and back[5]["sample_id"] == rows[5]["sample_id"]


def test_index_rows_use_subject_field_and_subtask():
    tax = load_taxonomy()
    spec = TaskSpec(id="mmlu_pro", area="knowledge", engine="inspect", task="x", metric="accuracy")
    rows = build_rows(spec, tax, loader=lambda s: [("1", {"subject": "math"}, ""), ("2", {"subject": "law"}, "")])
    assert [r["classes"] for r in rows] == [["math"], ["knowledge_humanities"]]
    spec2 = TaskSpec(id="mmlu_redux", area="knowledge", engine="lmeval", task="x", metric="m")
    rows2 = build_rows(spec2, tax, loader=lambda s: [("mmlu_redux_virology_generative:0", {}, "mmlu_redux_virology_generative")])
    assert rows2[0]["classes"] == ["science"]
