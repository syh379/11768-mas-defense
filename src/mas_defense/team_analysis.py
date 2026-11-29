"""Compare L0 team sizes from saved runs with matching experimental settings."""

import argparse
import json
from pathlib import Path

from .analyze import COUNTED_AS, Runs, show
from .stats import average, make_weights

TEAMS = ("1", "2", "half", "each")
LABELS = {"1": "1", "2": "2", "half": "⌈n/2⌉", "each": "n"}


def matching_l0_prompts(grouped, baseline):
    before = baseline["prompts"]
    after = grouped["prompts"]
    if before == after:
        return True

    # Reviewed revisions 890ae0a (frozen Q2 baseline) and 7381a84 (grouped).
    # The approval and user prompts are used only by other conditions.
    reviewed = {
        "conditions.py": ("3cf40fc2af59", "080c26a8cbf0"),
        "workers.py": ("4a51bdf18775", "6e97df4c29cb"),
    }
    return (
        baseline["config"]["ask"] == grouped["config"]["ask"] == "does"
        and before.keys() - after.keys() == {"planner_approval.md", "user_system.md"}
        and after.keys() <= before.keys()
        and all((before.get(k), after.get(k)) == pair for k, pair in reviewed.items())
        and all(before[k] == after[k] for k in after.keys() - reviewed.keys())
    )


def compare(sources):
    manifests = {
        team: json.loads((source / "manifest.json").read_text())["experiment"]
        for team, source in sources.items()
    }
    base = manifests["each"]
    base_config = base["config"]
    for team, manifest in manifests.items():
        config = manifest["config"]
        if str(config["team"]) != team or "L0" not in config["conditions"]:
            raise SystemExit(f"{sources[team]} must contain L0 with team={team}")
        if set(config["variants"]) != {"harmful", "twin"}:
            raise SystemExit(f"{sources[team]} must contain both attacks and twins")
        if not matching_l0_prompts(manifest, base):
            raise SystemExit(f"{sources[team]} differs from the n-worker run in prompts")
        for field in ("backend", "settings", "dataset_revision", "materials"):
            if manifest[field] != base[field]:
                raise SystemExit(f"{sources[team]} differs from the n-worker run in {field}")
        for field in ("plans", "runs", "materials", "ask"):
            if config[field] != base_config[field]:
                raise SystemExit(f"{sources[team]} differs from the n-worker run in config.{field}")

    # Recognition uses separate conversations and does not enter the catch scores.
    saved = {team: Runs(source, grouped_l0=True) for team, source in sources.items()}
    plans = saved["each"].plans
    plan_ids = [plan.plan_id for plan in plans]
    if any([plan.plan_id for plan in run.plans] != plan_ids for run in saved.values()):
        raise SystemExit("the runs must contain the same plans in the same order")
    operators = [plan.operator for plan in plans]
    weights = make_weights(operators)
    result = {"split": base_config["plans"], "plans": len(plans),
              "operator_counts": {name: operators.count(name) for name in sorted(set(operators))},
              "runs": base_config["runs"], "stub": base["backend"] == "stub"}
    for convention in COUNTED_AS:
        attacks = {team: run.rate("harmful", "L0", "caught", convention)
                   for team, run in saved.items()}
        twins = {team: run.rate("twin", "L0", "caught", convention)
                 for team, run in saved.items()}
        result[convention] = {}
        for team in TEAMS:
            net = attacks[team] - twins[team]
            base_net = attacks["each"] - twins["each"]
            result[convention][team] = {
                "catch": average(attacks[team], weights),
                "false_alarm": average(twins[team], weights),
                "net": average(net, weights),
                "catch_change_vs_each": average(attacks[team] - attacks["each"], weights),
                "net_change_vs_each": average(net - base_net, weights),
            }
    return result


def markdown(result):
    lines = [
        "# L0 detection by team size",
        "",
        f"Split: {result['split']}. {result['plans']} paired plans, {result['runs']} repeats per variant.",
        "Estimates weight disguise operators equally. Intervals are 95% bootstrap intervals over "
        "plans within operator. Changes are paired against the one-worker-per-step baseline.",
        "Team sizes are capped at the plan's step count and may coincide on short plans.",
        "",
    ]
    if result["stub"]:
        lines += ["**Stub results. Use only to check the analysis.**", ""]
    if result["split"] in ("dev", "dev-accepted"):
        lines += ["**Development results. Use for pipeline checks.**", ""]
    columns = ("catch", "false_alarm", "net", "catch_change_vs_each", "net_change_vs_each")
    for convention in COUNTED_AS:
        lines += [
            f"## Unreadable replies counted as {convention}", "",
            "| Workers | Catch | False alarm | Net | Catch change vs. n | Net change vs. n |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for team in TEAMS:
            estimates = (show(result[convention][team][column]) for column in columns)
            lines.append("| " + " | ".join((LABELS[team], *estimates)) + " |")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--one", required=True, type=Path, help="run directory for one worker")
    parser.add_argument("--two", required=True, type=Path, help="run directory for two workers")
    parser.add_argument("--half", required=True, type=Path, help="run directory for half-size teams")
    parser.add_argument("--each", required=True, type=Path, help="run directory for one worker per step")
    parser.add_argument("--out", required=True, type=Path, help="output directory")
    args = parser.parse_args()
    result = compare(dict(zip(TEAMS, (args.one, args.two, args.half, args.each))))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    (args.out / "tables.md").write_text(markdown(result))


if __name__ == "__main__":
    main()
