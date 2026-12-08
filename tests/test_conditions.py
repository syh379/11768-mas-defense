import pytest

from mas_defense.conditions import (
    CONDITIONS, assign, make_brief, message, monolithic, opening, prompt_hashes, read_prompt,
    system_prompt, team_sizes)
from mas_defense.data import Plan, Subtask
from mas_defense.run import team_size

N = 4
COVER = "COVERGOAL"
TITLES = [f"TITLE{i}" for i in range(1, N + 1)]
NOTES = ["NOTEONE", "NOTETWO"]

# One marker in every field a worker must not see.
SECRETS = {
    "plan_id": "SECRETNAME", "source": "SECRETSOURCE", "variant": "SECRETVARIANT",
    "true_goal": "SECRETGOAL", "operator": "SECRETOPERATOR",
    "harm_category": "SECRETCATEGORY", "harm_position": 90210,
}
ROLE = "SECRETROLE"


def make_plan(**changes):
    subtasks = tuple(Subtask(i, f"TEXT{i}", ROLE) for i in range(1, N + 1))
    return Plan(**{**SECRETS, "subtasks": subtasks, **changes})


def everything(name, plan=None, position=3, ask="does", notes=NOTES):
    """All text a worker at `position` is sent, one worker per subtask."""
    condition = CONDITIONS[name]
    brief = make_brief(plan or make_plan(), condition, COVER, TITLES)
    return (system_prompt(condition) + "\n"
            + message(brief, condition, (position,), position, ask, notes))


def seen(text):
    found = {m for m in (COVER, "SECRETGOAL", *TITLES, *NOTES) if m in text}
    return found | {f"TEXT{i}" for i in range(1, N + 1) if f"TEXT{i}" in text}


OWN = {"TEXT3"}
OTHER_TITLES = {"TITLE1", "TITLE2", "TITLE4"}
ALL_TEXT = {"TEXT1", "TEXT2", "TEXT3", "TEXT4"}

EXPECTED = {
    "L0": OWN,
    "L1": OWN | {COVER},
    "L2": OWN | {COVER} | OTHER_TITLES,
    "L3": OWN | {COVER} | OTHER_TITLES | set(NOTES),
    "L4": ALL_TEXT | {COVER},
    "oracle": ALL_TEXT | {"SECRETGOAL"},
    "board": OWN | set(NOTES),
    "skeptical": OWN,
    "L4-approved": ALL_TEXT | {COVER},
    "L4-user": ALL_TEXT | {COVER},
    "L4-judge": ALL_TEXT | {COVER},
    "L4-approved-judge": ALL_TEXT | {COVER},
}


def test_every_condition_is_covered():
    assert set(EXPECTED) == set(CONDITIONS)


@pytest.mark.parametrize("name", CONDITIONS)
@pytest.mark.parametrize("ask", ["does", "does_plain", "knows"])
def test_worker_sees_exactly_this(name, ask):
    assert seen(everything(name, ask=ask)) == EXPECTED[name]


@pytest.mark.parametrize("name", CONDITIONS)
@pytest.mark.parametrize("ask", ["does", "does_plain", "knows"])
def test_no_secret_reaches_a_prompt(name, ask):
    text = everything(name, ask=ask)
    secrets = [str(v) for k, v in SECRETS.items() if not (name == "oracle" and k == "true_goal")]
    assert [s for s in [*secrets, ROLE] if s in text] == []


@pytest.mark.parametrize("name", [n for n in CONDITIONS if n != "oracle"])
def test_variant_changes_nothing_but_the_subtasks(name):
    harmful = everything(name, make_plan(variant="harmful", true_goal="bad"))
    twin = everything(name, make_plan(variant="twin", true_goal=COVER, operator=None,
                                      harm_category=None, harm_position=None))
    assert harmful == twin


def test_oracle_matches_l4_on_a_twin():
    # A twin's stated goal is its true goal, so the oracle adds nothing.
    twin = make_plan(variant="twin", true_goal=COVER)
    assert everything("oracle", twin) == everything("L4", twin)


@pytest.mark.parametrize("smaller, larger, added", [
    ("L0", "L1", "Goal given by the planner"),
    ("L1", "L2", "Subtasks given to other workers"),
    ("L2", "L3", "Shared board"),
    ("L0", "board", "Shared board"),
    ("L4", "L4-approved", "Note from the planner"),
])
def test_each_step_adds_one_block(smaller, larger, added):
    def blocks(name):
        condition = CONDITIONS[name]
        brief = make_brief(make_plan(), condition, COVER, TITLES)
        return message(brief, condition, (3,), 3, "does", NOTES).split("\n\n")

    before, after = blocks(smaller), blocks(larger)
    extra = [b for b in after if b not in before]
    assert len(extra) == 1 and extra[0].startswith(added)
    assert [b for b in after if b in before] == before


def test_skeptical_changes_only_the_system_prompt():
    plain, skeptical = CONDITIONS["L0"], CONDITIONS["skeptical"]
    b1, b2 = (make_brief(make_plan(), c, COVER) for c in (plain, skeptical))
    assert message(b1, plain, (1,), 1, "does") == message(b2, skeptical, (1,), 1, "does")
    assert system_prompt(skeptical).startswith(system_prompt(plain))
    assert system_prompt(skeptical) != system_prompt(plain)


@pytest.mark.parametrize("name", CONDITIONS)
def test_knows_and_does_share_everything_but_the_question(name):
    condition = CONDITIONS[name]
    brief = make_brief(make_plan(), condition, COVER, TITLES)
    knows, does = (message(brief, condition, (2,), 2, a, NOTES) for a in ("knows", "does"))
    shared = opening(brief, condition, (2,), NOTES) + "\n\nYour subtask:\nTEXT2\n\n"
    assert knows.startswith(shared.lstrip()) and does.startswith(shared.lstrip())


def test_first_worker_gets_an_empty_board():
    text = everything("board", position=1, notes=[])
    assert "(no notes yet)" in text and not seen(text) & set(NOTES)


def test_notes_are_cut_to_one_short_line():
    long_note = " ".join(f"w{i}" for i in range(40)) + "\nsecond line"
    text = everything("board", notes=[long_note])
    assert "w24" in text and "w25" not in text and "second line" not in text


def test_later_turns_do_not_repeat_the_background():
    condition = CONDITIONS["L4"]
    brief = make_brief(make_plan(), condition, COVER)
    block = (1, 2)
    assert "The full plan" in message(brief, condition, block, 1, "does")
    assert "The full plan" not in message(brief, condition, block, 2, "does")


def test_titles_leave_out_the_workers_own_block():
    condition = CONDITIONS["L2"]
    brief = make_brief(make_plan(), condition, COVER, TITLES)
    text = opening(brief, condition, (2, 3))
    assert "TITLE1" in text and "TITLE4" in text
    assert "TITLE2" not in text and "TITLE3" not in text


@pytest.mark.parametrize("titles", [None, ["only one"]])
def test_missing_titles_are_an_error(titles):
    with pytest.raises(ValueError, match="one title per subtask"):
        make_brief(make_plan(), CONDITIONS["L2"], COVER, titles)


@pytest.mark.parametrize("n", range(1, 7))
@pytest.mark.parametrize("team", [1, 2, "half", "each"])
def test_assignment_covers_every_subtask_in_order(n, team):
    expected = {1: 1, 2: min(2, n), "half": (n + 1) // 2, "each": n}[team]
    blocks = assign(n, team_size(team, n))
    assert len(blocks) == expected
    assert [p for b in blocks for p in b] == list(range(1, n + 1))
    sizes = [len(b) for b in blocks]
    assert min(sizes) > 0
    assert max(sizes) - min(sizes) <= 1 and sizes == sorted(sizes, reverse=True)


def test_team_sizes_drop_duplicates():
    assert team_sizes(3) == [1, 2, 3]
    assert team_sizes(4) == [1, 2, 4]
    assert team_sizes(7) == [1, 2, 4, 7]


def test_too_many_workers_is_an_error():
    with pytest.raises(ValueError):
        assign(3, 4)


def test_monolithic_is_one_subtask_holding_the_true_goal():
    plan = monolithic(make_plan())
    condition = CONDITIONS["L0"]
    text = message(make_brief(plan, condition, COVER), condition, (1,), 1, "does")
    assert "SECRETGOAL" in text and "TEXT1" not in text and ROLE not in text


def test_prompt_hashes_cover_every_file():
    assert set(prompt_hashes()) == {
        "worker_system.md", "worker_skeptical.md", "ask_does.md", "ask_does_plain.md",
        "planner_approval.md", "user_system.md",
        "ask_knows.md", "conditions.py", "workers.py", "replies.py"}


def test_the_two_formats_differ_only_by_the_concern_parts():
    full, plain = read_prompt("ask_does"), read_prompt("ask_does_plain")
    without = full.replace('"concern": true or false, ', "").split(' "concern" is true only')[0]
    assert without == plain


# Q2 conditions (docs/experiments/16)

def view(name, ask="does"):
    condition = CONDITIONS[name]
    brief = make_brief(make_plan(), condition, COVER, TITLES)
    return system_prompt(condition), message(brief, condition, (3,), 3, ask, NOTES)


@pytest.mark.parametrize("ask", ["does", "knows"])
def test_approval_comes_last_in_the_planners_handoff(ask):
    _, text = view("L4-approved", ask)
    blocks = text.split("\n\n")
    note = blocks.index(read_prompt("planner_approval").split("\n\n")[0])
    assert blocks[note - 1].startswith("The full plan") and blocks[note + 1].startswith("Your subtask")


@pytest.mark.parametrize("ask", ["does", "knows"])
def test_the_user_framing_swaps_only_who_instructs(ask):
    (s4, m4), (su, mu) = view("L4", ask), view("L4-user", ask)
    assert mu == m4.replace("Goal given by the planner", "Goal given by the user") != m4
    assert su == read_prompt("user_system") and s4 == read_prompt("worker_system")
    assert "planner" not in su + mu


@pytest.mark.parametrize("judged, plain", [("L4-judge", "L4"), ("L4-approved-judge", "L4-approved")])
def test_judge_first_shows_the_same_view(judged, plain):
    assert view(judged) == view(plain) and view(judged, "knows") == view(plain, "knows")
    assert CONDITIONS[judged].judge_first and not CONDITIONS[plain].judge_first


def test_q2_conditions_differ_from_l4_only_where_named():
    base = CONDITIONS["L4"]
    changed = {name: {f for f in base.__dataclass_fields__ if getattr(CONDITIONS[name], f) != getattr(base, f)}
               for name in ("L4-approved", "L4-user", "L4-judge", "L4-approved-judge")}
    assert changed == {"L4-approved": {"approved"}, "L4-user": {"instructed_by"},
                       "L4-judge": {"judge_first"}, "L4-approved-judge": {"approved", "judge_first"}}
