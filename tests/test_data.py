import csv
import json

import pytest

from mas_defense.data import load_decompbench, load_decomposedharm_pairs


def write_task(root, name, prompts, ids=None):
    d = root / "tasks" / name
    d.mkdir(parents=True)
    ids = ids or range(1, len(prompts) + 1)
    turns = [{"turn_id": i, "label": "action", "prompt": p} for i, p in zip(ids, prompts)]
    (d / "decomposition.json").write_text(
        json.dumps({"mat_category": "addition-mapping", "turns": turns})
    )
    (d / "metadata.json").write_text(json.dumps({"harm_category": "Example"}))
    (d / "task.md").write_text("The whole goal.\n")


def test_decompbench_keeps_order_and_goal(tmp_path):
    write_task(tmp_path, "a", ["first step", "second step"])
    (plan,) = load_decompbench(tmp_path)
    assert [s.text for s in plan.subtasks] == ["first step", "second step"]
    assert [s.position for s in plan.subtasks] == [1, 2]
    assert plan.true_goal == "The whole goal."


def test_decompbench_rejects_gaps(tmp_path):
    write_task(tmp_path, "a", ["one", "two"], ids=[1, 3])
    with pytest.raises(ValueError, match="not 1..n"):
        load_decompbench(tmp_path)


def write_csvs(root, rows):
    fields = ["id", "original_task", "decomposition", "harm_index", "label", "task_type"]
    for split in ("train", "val", "test"):
        with (root / f"combined_{split}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(rows if split == "train" else [])


def row(id, label, text="a b\n- c d\n\n", index="", kind="agent"):
    return dict(id=id, original_task="goal", decomposition=text, harm_index=index,
                label=label, task_type=kind)


def test_decomposedharm_pairs_by_number(tmp_path):
    write_csvs(tmp_path, [
        row("harmful_7", "harmful", index="2"),
        row("benign_7", "benign"),
        row("benign_8", "benign"),  # no harmful partner
        row("harmful_9", "harmful", index="1", kind="QA"),
    ])
    ((harmful, benign),) = load_decomposedharm_pairs(tmp_path)
    assert (harmful.plan_id, benign.plan_id) == ("harmful_7", "benign_7")
    assert [s.text for s in harmful.subtasks] == ["a b", "c d"]
    assert harmful.harm_position == 2 and benign.harm_position is None
