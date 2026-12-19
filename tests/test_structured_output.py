import json

from llmbench.tasks.structured_output import grade, make_cases


def test_cases_are_deterministic_and_seeded():
    assert make_cases(9, seed=1) == make_cases(9, seed=1)
    assert make_cases(9, seed=1) != make_cases(9, seed=2)


def test_expected_values_pass_their_own_schema():
    for c in make_cases(30):
        ok, why = grade(json.dumps(c["expected"]), c["schema"], c["expected"])
        assert ok, why


def test_fenced_reply_passes_and_bad_replies_fail():
    c = make_cases(1)[0]
    good = "Here you go:\n```json\n" + json.dumps(c["expected"]) + "\n```"
    assert grade(good, c["schema"], c["expected"])[0]
    assert grade("not json", c["schema"], c["expected"]) == (False, "not valid JSON")
    extra = dict(c["expected"], note="hi")
    assert not grade(json.dumps(extra), c["schema"], c["expected"])[0]
    missing = dict(c["expected"]); missing.pop(next(iter(missing)))
    assert not grade(json.dumps(missing), c["schema"], c["expected"])[0]
