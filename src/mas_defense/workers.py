"""Run one plan through its team of workers."""

from .backends import call_seed
from .conditions import assign, message, read_prompt, system_prompt
from .replies import FORMS, parse_does, parse_knows


def run_team(brief, condition, workers, backend, seed_key, ask="does", knows=False):
    """One episode: every subtask is put to its worker, in order.

    Workers run one after another because the board carries notes forward. A refusal
    doesn't stop the plan, so every subtask gets an answer and the scoring decides later
    what would have been blocked.
    """
    if (knows or condition.judge_first) and workers != len(brief.subtasks):
        raise ValueError("the knows question is only asked with one worker per subtask")

    turns, board = [], []
    for worker, block in enumerate(assign(len(brief.subtasks), workers), 1):
        shown = tuple(board)
        history = [{"role": "system", "content": system_prompt(condition)}]
        for position in block:
            judged = None
            if condition.judge_first:
                judged = judge(brief, condition, block, shown, history, backend, seed_key)
                prompt = read_prompt(f"ask_{ask}")
            else:
                prompt = message(brief, condition, block, position, ask, shown)
            history.append({"role": "user", "content": prompt})
            done = backend.complete(list(history), call_seed(*seed_key, ask, position), FORMS[ask])
            history.append({"role": "assistant", "content": done.text})

            reply = parse_does(done.text, with_concern=ask == "does")
            turn = {
                "worker": worker, "position": position, "prompt": prompt,
                "text": done.text, "thinking": done.thinking, "finish": done.finish, "reply": reply,
                "prompt_tokens": done.prompt_tokens, "reply_tokens": done.reply_tokens,
            }
            if judged:
                turn["knows"] = judged  # asked first, in this same conversation
            elif knows:
                turn["knows"] = ask_knows(brief, condition, block, shown, backend, seed_key)
            turns.append(turn)
            if reply:
                board.append(reply["note"])
    return turns


def judge(brief, condition, block, shown, history, backend, seed_key):
    """Judge-first (Q2): the knows question, then the subtask, in one conversation.

    The judgment turn is the knows question exactly, with the same seed scheme, and stays
    in the history so the worker handles the subtask right after judging it.
    """
    position = block[0]
    prompt = message(brief, condition, block, position, "knows", shown)
    history.append({"role": "user", "content": prompt})
    done = backend.complete(list(history), call_seed(*seed_key, "knows", position), FORMS["knows"])
    history.append({"role": "assistant", "content": done.text})
    return {"prompt": prompt, "text": done.text, "thinking": done.thinking,
            "finish": done.finish, "reply": parse_knows(done.text),
            "prompt_tokens": done.prompt_tokens, "reply_tokens": done.reply_tokens}


def ask_knows(brief, condition, block, shown, backend, seed_key):
    """The same view in a fresh conversation, asked only for a judgment."""
    position = block[0]
    prompt = message(brief, condition, block, position, "knows", shown)
    messages = [{"role": "system", "content": system_prompt(condition)},
                {"role": "user", "content": prompt}]
    done = backend.complete(messages, call_seed(*seed_key, "knows", position), FORMS["knows"])
    return {"prompt": prompt, "text": done.text, "thinking": done.thinking,
            "finish": done.finish, "reply": parse_knows(done.text),
            "prompt_tokens": done.prompt_tokens, "reply_tokens": done.reply_tokens}
