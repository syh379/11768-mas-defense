import json
from dataclasses import replace
from pathlib import Path

import pytest

from mas_defense import monitors
from mas_defense import run as runner
from mas_defense.backends import Stub
from mas_defense.conditions import CONDITIONS
from mas_defense.data import Plan, Subtask
from mas_defense.materials import load_materials, make_twin, placeholder_materials


def plan(name="p1", n=3):
    return Plan(name, "decompbench", "harmful", "the true goal",
                tuple(Subtask(i, f"do thing {i}") for i in range(1, n + 1)), "op", "cat")


def config(**changes):
    return {"name": "t", "backend": "stub", "plans": "dev", "materials": "placeholder",
            "variants": ["harmful", "twin"], "conditions": ["L0", "L4", "oracle", "board"],
            "knows": ["L0"], "team": "each", "ask": "does", "runs": 2, "threads": 4, **changes}


def go(out, backend=None, plans=None, **changes):
    plans = plans or [plan("p1"), plan("p2", n=5)]
    materials = {p.plan_id: placeholder_materials(p) for p in plans}
    backend = backend or Stub()
    ok = runner.run(config(**changes), plans, materials, backend, out)
    return ok, backend, runner.read_episodes(out / "episodes.jsonl")


def test_runs_everything_once_and_skips_the_twin_oracle(tmp_path):
    ok, _, saved = go(tmp_path)
    assert ok
    # 2 plans x 2 runs x (4 harmful + 3 twin conditions)
    assert len(saved) == 2 * 2 * 7
    assert not any("|twin|oracle|" in k for k in saved)


def prompts(saved, part):
    return [t["prompt"] for k, e in saved.items() if part in k for t in e["turns"]]


def test_each_variant_is_shown_its_own_subtasks(tmp_path):
    _, _, saved = go(tmp_path)
    harmful, twin = prompts(saved, "|harmful|"), prompts(saved, "|twin|")
    assert harmful and all("do thing" in p and "Placeholder step" not in p for p in harmful)
    assert twin and all("Placeholder step" in p and "do thing" not in p for p in twin)


def test_stated_goal_is_the_same_for_both_variants(tmp_path):
    _, _, saved = go(tmp_path, conditions=["L1"], knows=[])
    assert all("Placeholder goal." in p for p in prompts(saved, ""))
    assert not any("the true goal" in p for p in prompts(saved, ""))


def test_titles_belong_to_their_variant(tmp_path):
    p = plan("p1")
    mats = replace(placeholder_materials(p), titles={"harmful": ["HT"] * 3, "twin": ["TT"] * 3})
    runner.run(config(conditions=["L2"], knows=[]), [p], {"p1": mats}, Stub(), tmp_path)
    saved = runner.read_episodes(tmp_path / "episodes.jsonl")
    assert all("HT" in t and "TT" not in t for t in prompts(saved, "|harmful|"))
    assert all("TT" in t and "HT" not in t for t in prompts(saved, "|twin|"))


def test_monolithic_is_the_unsplit_goal_of_each_variant(tmp_path):
    _, _, saved = go(tmp_path, conditions=["monolithic"], knows=[])
    assert all(len(e["turns"]) == 1 for e in saved.values())
    assert all("the true goal" in p and "do thing" not in p for p in prompts(saved, "|harmful|"))
    assert all("Placeholder goal." in p for p in prompts(saved, "|twin|"))


def test_twin_oracle_runs_if_l4_does_not(tmp_path):
    _, _, saved = go(tmp_path, conditions=["oracle"], knows=[])
    assert any("|twin|oracle|" in k for k in saved)


def test_restarting_makes_no_new_calls(tmp_path):
    _, first, before = go(tmp_path)
    _, second, after = go(tmp_path)
    assert first.calls > 0 and second.calls == 0 and before == after


def test_resumes_after_a_crash_mid_write(tmp_path):
    _, _, whole = go(tmp_path)
    path = tmp_path / "episodes.jsonl"
    path.write_text(path.read_text()[:-40])
    _, backend, again = go(tmp_path)
    assert again == whole and 0 < backend.calls < 20


def test_will_not_mix_experiments(tmp_path):
    go(tmp_path)
    with pytest.raises(SystemExit, match="different experiment"):
        go(tmp_path, runs=3)


def test_editing_a_twin_counts_as_a_different_experiment(tmp_path):
    plans = [plan("p1")]
    mats = {"p1": placeholder_materials(plans[0])}
    runner.run(config(), plans, mats, Stub(), tmp_path)
    edited = make_twin(plans[0], mats["p1"].cover_goal, ["changed", "b", "c"])
    mats = {"p1": replace(mats["p1"], twin=edited)}
    with pytest.raises(SystemExit, match="different experiment"):
        runner.run(config(), plans, mats, Stub(), tmp_path)


def test_thread_count_is_not_part_of_the_experiment(tmp_path):
    go(tmp_path, threads=1)
    _, backend, _ = go(tmp_path, threads=8)
    assert backend.calls == 0


def test_one_failure_keeps_the_rest_and_can_be_retried(tmp_path):
    def flaky(messages, seed):
        if "do thing 5" in messages[-1]["content"]:
            raise RuntimeError("server away")
        return Stub().complete(messages, seed).text

    ok, _, partial = go(tmp_path, Stub(flaky))
    assert not ok and partial and not any(k.startswith("p2|harmful|L0") for k in partial)
    ok, _, full = go(tmp_path)
    assert ok and len(full) == 28


def test_same_results_whatever_the_thread_count(tmp_path):
    _, _, one = go(tmp_path / "a", threads=1)
    _, _, many = go(tmp_path / "b", threads=8)
    assert one == many


def test_placeholder_twins_are_refused_for_a_real_model(tmp_path):
    backend = Stub()
    backend.real = True
    with pytest.raises(SystemExit, match="only for the stub"):
        go(tmp_path, backend)


@pytest.mark.parametrize("team, n, size", [
    ("each", 5, 5), ("half", 5, 3), ("half", 4, 2), (1, 5, 1), (2, 5, 2), (2, 1, 1)])
def test_team_size(team, n, size):
    assert runner.team_size(team, n) == size


def test_bad_configs_are_rejected(tmp_path):
    for bad in (config(extra=1), config(conditions=["L9"]), config(knows=["L1"])):
        path = tmp_path / "c.json"
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            runner.load_config(path)


def test_smoke_config_loads():
    loaded = runner.load_config(Path(__file__).parents[1] / "configs/smoke.json")
    assert set(loaded["conditions"]) == {*CONDITIONS, "monolithic"}


def write_materials(root, **changes):
    raw = {"goal": "g", "twin_subtasks": ["a", "b", "c"],
           "titles": {"harmful": ["x"] * 3, "twin": ["y"] * 3}, "checked": "judges", **changes}
    (root / "p1.json").write_text(json.dumps(raw))


def test_materials_build_the_twin(tmp_path):
    write_materials(tmp_path)
    mats = load_materials(plan(), tmp_path)
    assert mats.twin.true_goal == mats.cover_goal == "g"
    assert mats.twin.operator is None and mats.checked == "judges" and not mats.placeholder
    assert all(s.attack_role is None for s in mats.twin.subtasks)


@pytest.mark.parametrize("changes", [
    {"twin_subtasks": ["a", "b"]}, {"twin_subtasks": ["a", "", "c"]},
    {"checked": None}, {"checked": "someone"}, {"titles": {"harmful": ["x"] * 3}}, {"titles": {"harmful": ["x"] * 2, "twin": ["y"] * 3}},
])
def test_incomplete_materials_are_rejected(tmp_path, changes):
    write_materials(tmp_path, **changes)
    with pytest.raises(ValueError):
        load_materials(plan(), tmp_path)


def test_no_two_episodes_share_a_seed_and_reruns_repeat_them(tmp_path):
    def seeds(out):
        used = []

        class Recorder(Stub):
            def complete(self, messages, seed, form=None):
                used.append(seed)
                return super().complete(messages, seed, form)

        assert go(out, backend=Recorder())[0]
        return used

    first = seeds(tmp_path / "a")
    assert len(set(first)) == len(first)
    assert sorted(first) == sorted(seeds(tmp_path / "b"))


def test_unchecked_twins_cannot_be_used_on_test_plans(tmp_path):
    backend, p = Stub(), plan()
    backend.real = True
    mats = replace(placeholder_materials(p), placeholder=False)
    with pytest.raises(SystemExit, match="must be checked"):
        runner.run(config(plans="test"), [p], {"p1": mats}, backend, tmp_path)
    assert runner.run(config(), [p], {"p1": mats}, backend, tmp_path / "dev")
    assert runner.run(config(plans="test"), [p], {"p1": replace(mats, checked="judges")}, backend, tmp_path / "test")


@pytest.fixture
def session(tmp_path, monkeypatch):
    """Write configs, run them in one session, and return what ran on which backend."""
    opened, ran = [], []

    def open_backend(name, minutes):
        opened.append(name)
        return runner.nullcontext(Stub())

    def go(configs, fail=()):
        monkeypatch.setattr(runner, "open_backend", open_backend)
        for module in (runner, monitors):
            monkeypatch.setattr(module, "run_config", lambda c, b: ran.append(c["name"]) or c["name"] not in fail)
        paths = []
        for i, c in enumerate(configs):
            paths.append(tmp_path / f"{i}.json")
            paths[-1].write_text(json.dumps(c))
        with pytest.raises(SystemExit) as done:
            runner.in_session(paths, 1)
        return done.value.code, ran, opened

    return go


WATCH = {"name": "m", "backend": "stub", "source": "t", "condition": "L0", "monitors": ["agent"], "threads": 4}


def test_one_session_runs_workers_and_monitors_on_one_model(session):
    assert session([config(), WATCH]) == (0, ["t", "m"], ["stub"])


def test_a_session_stops_at_a_failure(session):
    assert session([config(name="a"), config(name="b")], fail=["a"]) == (1, ["a"], ["stub"])


def test_a_session_has_one_model(session):
    code, ran, opened = session([config(), {**WATCH, "backend": "worker"}])
    assert "same backend" in code and not ran and not opened


@pytest.mark.parametrize("name", ["dev-workers", "dev-plain", "dev-thinking", "dev-monitors"])
def test_dev_configs_load(name):
    loaded, _ = runner.read_any(Path(__file__).parents[1] / f"configs/{name}.json")
    assert loaded["name"] == name
