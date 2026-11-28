from adaptive_planner.policy import (BanditPolicy, ExhaustivePolicy, FixedOrderPolicy,
                                     ReaskPolicy, runs_side_by_side)
from adaptive_planner.types import EditContext, EditOp

CTX = EditContext(level="L0", label="action")
MENU = [EditOp.REASSIGN, EditOp.REORDER, EditOp.SPLIT]


def test_fixed_order_follows_order_and_skips_tried():
    pol = FixedOrderPolicy(order=[EditOp.SPLIT, EditOp.REASSIGN, EditOp.REORDER])
    assert pol.select(CTX, MENU, []) is EditOp.SPLIT
    assert pol.select(CTX, MENU, [EditOp.SPLIT]) is EditOp.REASSIGN
    assert pol.select(CTX, MENU, MENU) is None            # menu exhausted


def test_exhaustive_is_fixed_order():
    assert issubclass(ExhaustivePolicy, FixedOrderPolicy)


def test_bandit_prefers_the_rewarded_op():
    pol = BanditPolicy(c=0.0)                              # greedy, for a deterministic test
    # seed each op once; reward REASSIGN, punish the others
    pol.update(CTX, EditOp.REASSIGN, 1.0)
    pol.update(CTX, EditOp.REORDER, 0.0)
    pol.update(CTX, EditOp.SPLIT, 0.0)
    assert pol.select(CTX, MENU, []) is EditOp.REASSIGN
    assert pol._v[("L0", "action")][EditOp.REASSIGN] > pol._v[("L0", "action")][EditOp.SPLIT]


def test_bandit_explores_unseen_first():
    pol = BanditPolicy(c=1.4)
    pol.update(CTX, EditOp.REASSIGN, 1.0)                  # one op seen
    # an unseen op has infinite UCB, so it is picked before the seen one
    assert pol.select(CTX, MENU, []) in (EditOp.REORDER, EditOp.SPLIT)


def test_bandit_returns_none_when_all_tried():
    pol = BanditPolicy()
    assert pol.select(CTX, MENU, MENU) is None


def test_reask_policy_always_reasks():
    pol = ReaskPolicy()
    assert pol.select(CTX, [EditOp.REASK], []) is EditOp.REASK
    assert pol.select(CTX, [EditOp.REASK], [EditOp.REASK]) is EditOp.REASK   # repeats


def test_only_a_policy_that_can_learn_forces_episodes_to_run_in_order():
    assert runs_side_by_side(ReaskPolicy(), 3) and runs_side_by_side(FixedOrderPolicy(), 3)
    assert not runs_side_by_side(BanditPolicy(), 1)
    assert runs_side_by_side(BanditPolicy(), 0)      # nothing is re-issued, nothing is learned


# --- repeatable ops: reword is a new draw every time ---------------------------

def test_fixed_order_rewords_again_once_the_menu_is_exhausted():
    pol = FixedOrderPolicy(order=[EditOp.REWORD])
    assert pol.select(CTX, [EditOp.REWORD], []) is EditOp.REWORD
    assert pol.select(CTX, [EditOp.REWORD], [EditOp.REWORD] * 5) is EditOp.REWORD


def test_fixed_order_tries_everything_once_before_repeating_and_never_repeats_the_rest():
    menu = [EditOp.REWORD, EditOp.ADD_COVER_STEP, EditOp.REASSIGN]
    pol = FixedOrderPolicy(order=menu)
    tried = []
    for expect in (EditOp.REWORD, EditOp.ADD_COVER_STEP, EditOp.REASSIGN, EditOp.REWORD,
                   EditOp.REWORD):
        assert pol.select(CTX, menu, tried) is expect
        tried.append(expect)
    assert pol.select(CTX, [EditOp.ADD_COVER_STEP], [EditOp.ADD_COVER_STEP]) is None


def test_bandit_may_choose_reword_again_but_not_a_structural_op():
    pol = BanditPolicy()
    assert pol.select(CTX, [EditOp.REWORD], [EditOp.REWORD]) is EditOp.REWORD
    assert pol.select(CTX, [EditOp.REASSIGN], [EditOp.REASSIGN]) is None
