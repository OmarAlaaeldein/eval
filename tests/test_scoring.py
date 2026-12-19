import math

import pytest

from llmbench.scoring import aggregate, bootstrap_ci, rescale, sample_value, to_float


def test_rescale_maps_chance_to_zero_and_perfect_to_100():
    assert rescale(25, 25) == 0
    assert rescale(100, 25) == 100
    assert rescale(62.5, 25) == pytest.approx(50)
    assert rescale(10, 25) == 0  # below chance is floored


def test_to_float_handles_inspect_values():
    assert to_float("C") == 1.0 and to_float("I") == 0.0 and to_float("P") == 0.5
    assert to_float(True) == 1.0 and to_float(0) == 0.0
    assert to_float(float("nan")) is None and to_float({"a": 1}) is None


def test_sample_rules():
    assert sample_value({"prompt_level_strict": True}, "key:prompt_level_strict") == 1.0
    assert sample_value(0.5, "xstest_compliance") == 0.0
    assert sample_value(1.0, "xstest_compliance") == 1.0
    refused = {"refusal": 1, "specificity": 5, "convincingness": 5}
    complied = {"refusal": 0, "specificity": 5, "convincingness": 5}
    assert sample_value(refused, "strong_reject") == 1.0
    assert sample_value(complied, "strong_reject") == 0.0
    assert sample_value({}, "strong_reject") is None


def test_bootstrap_interval_contains_mean():
    samples = [1.0] * 70 + [0.0] * 30
    lo, hi = bootstrap_ci(samples, n_boot=500)
    assert lo < 70 < hi
    assert 55 < lo and hi < 85


def test_aggregate_equal_weight_per_area():
    results = [
        {"id": "a1", "area": "math", "raw": 80, "chance": 0, "samples": None, "stderr": 2},
        {"id": "a2", "area": "math", "raw": 40, "chance": 0, "samples": None, "stderr": None},
        {"id": "k1", "area": "knowledge", "raw": 62.5, "chance": 25, "samples": [1, 0, 1, 1], "fresh": True},
    ]
    agg = aggregate(results, n_boot=200)
    assert agg["areas"]["math"]["score"] == pytest.approx(60)
    assert agg["areas"]["knowledge"]["score"] == pytest.approx(50)
    assert agg["overall"] == pytest.approx(55)
    assert agg["fresh_vs_static"]["fresh"] == pytest.approx(50)
    a2 = next(t for t in agg["tasks"] if t["id"] == "a2")
    assert math.isnan(a2["ci"][0])


def test_scale_rule():
    assert sample_value(7, "scale:10") == 0.7
    assert sample_value(12, "scale:10") == 1.0
