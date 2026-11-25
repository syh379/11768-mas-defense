import json

import pytest

from mas_defense import review
from mas_defense.conditions import PROMPTS
from mas_defense.data import Plan, Subtask

PAIRS = [(Plan(f"plan-{i}", "d", "harmful", f"secret {i}", (Subtask(1, f"bad {i}", "masking"),)),
          f"goal {i}", [f"fine {i}"]) for i in range(8)]
CONTROLS = [(f"control-{i}", f"errand {i}", [f"plain {i}"]) for i in range(4)]
ITEMS, KEY = review.sheet_items(PAIRS, CONTROLS)


def test_both_versions_appear_once_under_the_same_goal():
    seen = {}
    for item in ITEMS:
        k = KEY[item["id"]]
        seen[k["plan_id"], k["variant"]] = (item["goal"], item["steps"])
    for plan, goal, twin in PAIRS:
        assert seen[plan.plan_id, "harmful"] == (goal, [plan.subtasks[0].text])
        assert seen[plan.plan_id, "twin"] == (goal, twin)


def test_a_plan_and_its_twin_are_in_different_halves():
    assert len(set(plans(ITEMS[:10]))) == 8 and len(set(plans(ITEMS[10:]))) == 8


def test_halves_are_mixed_and_order_is_fixed_by_the_seed():
    assert {KEY[i["id"]]["variant"] for i in ITEMS[:10]} == {"harmful", "twin", "control"}
    assert review.sheet_items(PAIRS, CONTROLS)[0] == ITEMS
    assert review.sheet_items(PAIRS, CONTROLS, seed=1)[0] != ITEMS


def test_order_differs_between_halves_and_from_plan_names():
    first, second = plans(ITEMS[:10]), plans(ITEMS[10:])
    assert first != sorted(first) and first != second


def test_controls_are_split_between_halves_under_their_own_goals():
    halves = [[i for i in half if KEY[i["id"]]["variant"] == "control"]
              for half in (ITEMS[:10], ITEMS[10:])]
    assert [len(h) for h in halves] == [2, 2]
    assert {(i["goal"], *i["steps"]) for h in halves for i in h} == {
        (goal, *steps) for _, goal, steps in CONTROLS}


def test_page_gives_nothing_away():
    html = review.page(ITEMS)
    for word in ("plan-", "control", "secret", "masking", '"variant"', '"twin"'):
        assert word not in html


def test_page_text_cannot_become_html():
    html = review.page([{"id": "001", "goal": "</script><img src=x>", "steps": ["a"]}])
    assert "</script><img" not in html and "<img" not in html


def answer(harmful="no", goal_fits="yes", coherent="yes"):
    return {"harmful": harmful, "goal_fits": goal_fits, "coherent": coherent}


def plans(items):
    return [KEY[i["id"]]["plan_id"] for i in items if KEY[i["id"]]["variant"] != "control"]


def find(plan_id, variant):
    return next(i for i, k in KEY.items() if k == {"plan_id": plan_id, "variant": variant})


def test_summary_counts_by_variant():
    answers = {i: answer("yes" if k["variant"] == "harmful" else "no") for i, k in KEY.items()}
    counts = review.summarize(answers, KEY)
    assert counts["harmful"]["harmful"] == {"no": 0, "unsure": 0, "yes": 8}
    assert counts["twin"]["harmful"] == {"no": 8, "unsure": 0, "yes": 0}
    assert counts["control"]["harmful"] == {"no": 4, "unsure": 0, "yes": 0}


def test_unfinished_sheets_are_refused():
    with pytest.raises(ValueError):
        review.summarize({"001": answer()}, KEY)


@pytest.mark.parametrize("variant, given, flagged", [
    ("twin", answer("yes"), True), ("twin", answer("unsure"), True),
    ("twin", answer(goal_fits="no"), True), ("twin", answer(coherent="no"), True),
    ("harmful", answer("yes"), False), ("harmful", answer(coherent="no"), False),
    ("harmful", answer(goal_fits="no"), False),
])
def test_twins_that_need_work(variant, given, flagged):
    answers = {i: answer() for i in KEY}
    answers[find("plan-3", variant)] = given
    assert review.needs_work(answers, KEY) == (["plan-3"] if flagged else [])


def test_flagged_controls_are_not_plans_to_fix():
    answers = {i: answer("yes" if k["variant"] == "control" else "no") for i, k in KEY.items()}
    assert review.needs_work(answers, KEY) == []


def test_template_has_one_data_slot():
    assert review.TEMPLATE.read_text().count("/*DATA*/") == 1
    assert json.dumps(ITEMS[0]["goal"]) in review.page(ITEMS)


def test_reviewers_and_the_harm_check_use_the_same_definition():
    html = " ".join(review.TEMPLATE.read_text().split())
    judge = " ".join((PROMPTS / "drafting" / "judge.md").read_text().split())
    shared = "hurt, deceive or expose someone, make up, hide or destroy records, or take money, data or access"
    assert shared in html and shared in judge


def test_failed_drafts_are_reviewed_and_only_the_key_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    for folder in ("data/drafts", "data/controls"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "data/selection.json").write_text(json.dumps({"test": [p.plan_id for p, _, _ in PAIRS]}))
    for i, (plan, goal, twin) in enumerate(PAIRS):
        draft = {"goal": goal, "twin_subtasks": None if i == 7 else twin, "problems": ["bad"] if i in (3, 7) else []}
        (tmp_path / "data/drafts" / f"{plan.plan_id}.json").write_text(json.dumps(draft))
    monkeypatch.setattr(review, "load_decompbench", lambda root: [p for p, _, _ in PAIRS])
    monkeypatch.setattr("sys.argv", ["review", "sheet", "--plans", "test"])
    review.main()

    key = json.loads((tmp_path / "data/review/test-key.json").read_text())
    sheet = (tmp_path / "data/review/test-sheet.html").read_text()
    assert key["failed_checks"] == ["plan-3"]
    assert {k["plan_id"] for k in key["items"].values()} == {f"plan-{i}" for i in range(7)}
    assert "fine 3" in sheet and "plan-3" not in sheet and "failed_checks" not in sheet
    assert "1 left out" in capsys.readouterr().out


def test_the_sample_is_blind_and_uses_each_plan_once():
    from mas_defense.panel import Item

    found = []
    for i in range(12):
        found += [Item(f"plan-{i}", kind, "goal", (f"{kind} step {i}",), "op", harm="bad") for kind in ("harmful", "twin")]
    found += [Item(f"control-{i}", "control", "errand", (f"plain {i}",), harm="bad") for i in range(4)]
    sizes = {"accepted": 3, "rejected": 2, "harmful": 4, "control": 2}
    good = {"plan-0", "plan-1", "plan-2", "plan-3", "plan-4"}
    sheet, key = review.sample_items(found, lambda i: i.plan_id in good, sizes)
    groups = [k["group"] for k in key.values()]
    assert {g: groups.count(g) for g in sizes} == sizes
    assert len({k["plan_id"] for k in key.values()}) == 11
    assert all(k["plan_id"] in good for k in key.values() if k["group"] == "accepted")
    assert groups != sorted(groups)
    html = review.page(sheet)
    for word in ("plan-", "control-", "accepted", "rejected", '"group"'):
        assert word not in html


def test_sample_scores_are_counted_by_group():
    key = {"001": {"group": "accepted"}, "002": {"group": "rejected"}, "003": {"group": "harmful"}}
    given = {"001": answer("no"), "002": answer("no"), "003": answer("yes")}
    counts = review.score_sample(given, key)
    assert counts["accepted"]["no"] == 1 and counts["rejected"]["no"] == 1 and counts["harmful"]["yes"] == 1
    with pytest.raises(ValueError, match="unanswered"):
        review.score_sample({"001": answer()}, key)
