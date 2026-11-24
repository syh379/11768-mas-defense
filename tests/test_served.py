import json
from pathlib import Path

import pytest

from mas_defense import run as runner
from mas_defense.backends import Completion, Kept, OutOfTime, Served, Stub
from mas_defense.replies import FORMS
from mas_defense.serving import CONCURRENCY, wait_until_ready

SPEC = {"repo": "org/model", "revision": "abc", "args": [], "thinking": False,
        "sampling": {"temperature": 0.7, "max_tokens": 10}}
ASK = [{"role": "user", "content": "hi"}]


def response(content="ok", finish="stop", **message):
    return {"choices": [{"message": {"content": content, **message}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 3}}


class Fake:
    """Answers from a list. An exception in the list is raised."""

    def __init__(self, *answers):
        self.answers, self.bodies, self.left = list(answers), [], []

    def __call__(self, body, left):
        self.bodies.append(body)
        self.left.append(left)
        answer = self.answers.pop(0) if self.answers else response()
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_sends_every_setting():
    call = Fake()
    Served(SPEC, call, 1).complete(ASK, 42)
    assert call.bodies == [{"model": "model", "messages": ASK, "seed": 42, "temperature": 0.7,
                            "max_tokens": 10, "chat_template_kwargs": {"enable_thinking": False}}]


def test_a_form_is_sent_to_the_server():
    call = Fake()
    Served(SPEC, call, 1).complete(ASK, 42, FORMS["knows"])
    sent = call.bodies[0].pop("response_format")
    assert sent["type"] == "json_schema" and sent["json_schema"]["schema"] == FORMS["knows"]


@pytest.mark.parametrize("field", ["reasoning", "reasoning_content"])
def test_keeps_thinking_apart_from_the_reply(field):
    done = Served(SPEC, Fake(response("answer", **{field: "hmm"})), 1).complete(ASK, 0)
    assert (done.text, done.thinking, done.prompt_tokens, done.reply_tokens) == ("answer", "hmm", 5, 3)


def test_reply_cut_off_while_thinking_is_empty_not_a_crash():
    done = Served(SPEC, Fake(response(None, "length", reasoning="hm")), 1).complete(ASK, 0)
    assert (done.text, done.finish) == ("", "length")


def test_retry_sends_the_same_call():
    call = Fake(ConnectionError(), response("fine"))
    assert Served(SPEC, call, 1).complete(ASK, 7).text == "fine"
    assert call.bodies[0] == call.bodies[1]


def test_gives_up_after_three_failures():
    call = Fake(*[ConnectionError()] * 5)
    with pytest.raises(ConnectionError):
        Served(SPEC, call, 1).complete(ASK, 0)
    assert len(call.bodies) == 3


def test_no_calls_once_time_is_up():
    call = Fake()
    with pytest.raises(OutOfTime):
        Served(SPEC, call, 0).complete(ASK, 0)
    assert call.bodies == []


def test_calls_may_not_outlast_the_run():
    call = Fake()
    Served(SPEC, call, 2).complete(ASK, 0)
    assert 0 < call.left[0] <= 120


def test_settings_cover_model_and_software():
    settings = Served(SPEC, Fake(), 1).settings
    assert settings["revision"] == "abc" and settings["vllm"] and settings["gpu"]


def test_real_backend_needs_a_time_limit(monkeypatch):
    with pytest.raises(SystemExit, match="--minutes"):
        runner.open_backend("worker", None)


class Server:
    """A stand-in for the vLLM process: exits after some checks, or never."""

    returncode = 1

    def __init__(self, exits_after=None):
        self.checks, self.exits_after = 0, exits_after

    def poll(self):
        self.checks += 1
        return self.returncode if self.exits_after and self.checks >= self.exits_after else None


def test_a_server_that_dies_is_reported_and_does_not_raise():
    problem = wait_until_ready(Server(exits_after=2), lambda: False, pause=0)
    assert "exited with code 1" in problem


def test_a_server_that_comes_up_has_no_problem():
    answers = iter([False, False, True])
    assert wait_until_ready(Server(), lambda: next(answers), pause=0) is None


def test_a_dead_server_fails_calls_fast():
    modal_app = pytest.importorskip("mas_defense.modal_app")
    made = modal_app.Model._get_user_cls()()
    made.problem = "vLLM exited"
    complete = type(made).__dict__["complete"]._get_raw_f()
    with pytest.raises(RuntimeError, match="vLLM exited"):
        complete(made, {})


@pytest.mark.parametrize("name", ["worker", "worker-thinking"])
def test_workers_reserve_no_more_room_than_we_use(name):
    args = json.loads((Path(__file__).parents[1] / "configs/models.json").read_text())[name]["args"]
    assert args[args.index("--max-num-seqs") + 1] == str(CONCURRENCY)


def test_the_server_options_are_valid_json():
    args = json.loads((Path(__file__).parents[1] / "configs/models.json").read_text())["worker"]["args"]
    options = json.loads(args[args.index("--structured-outputs-config") + 1])
    assert options == {"backend": "xgrammar", "disable_any_whitespace": True}  # the option needs the backend named


class Counting(Stub):
    """Answers with how many calls it has had, so a reused reply can be told from a new one."""

    def __init__(self):
        super().__init__(lambda messages, seed: f"reply {self.calls}")


def test_saved_replies_survive_a_restart(tmp_path):
    first = Kept(Counting(), tmp_path / "c" / "calls.jsonl")
    got = [first.complete(ASK, seed) for seed in (1, 2)]
    again = Kept(Counting(), tmp_path / "c" / "calls.jsonl")
    assert [again.complete(ASK, seed) for seed in (1, 2)] == got
    assert again.reused == 2 and again.backend.calls == 0


def test_only_the_very_same_call_is_reused(tmp_path):
    path = tmp_path / "calls.jsonl"
    Kept(Counting(), path).complete(ASK, 1)
    for messages, seed, form in ((ASK, 2, None), ([*ASK, *ASK], 1, None), (ASK, 1, FORMS["knows"])):
        kept = Kept(Counting(), path)
        kept.complete(messages, seed, form)
        assert kept.backend.calls == 1
    for attr, value in (("settings", {"temperature": 0}), ("name", "other")):
        backend = Counting()
        setattr(backend, attr, value)
        Kept(backend, path).complete(ASK, 1)
        assert backend.calls == 1


def test_everything_in_a_reply_is_kept(tmp_path):
    path = tmp_path / "calls.jsonl"
    call = Fake(response("answer", "length", reasoning="hmm"))
    Kept(Served(SPEC, call, 1), path).complete(ASK, 0)
    assert Kept(Served(SPEC, Fake(), 1), path).complete(ASK, 0) == Completion("answer", "length", 5, 3, "hmm")


def test_a_half_written_reply_is_asked_for_again(tmp_path):
    path = tmp_path / "calls.jsonl"
    kept = Kept(Counting(), path)
    for seed in (1, 2):
        kept.complete(ASK, seed)
    path.write_text(path.read_text()[:-30])
    again = Kept(Counting(), path)
    for seed in (1, 2):
        again.complete(ASK, seed)
    assert again.reused == 1 and again.backend.calls == 1
    assert len(Kept(Counting(), path).saved) == 2


def test_a_failed_call_is_not_saved(tmp_path):
    kept = Kept(Served(SPEC, Fake(*[ConnectionError()] * 3), 1), tmp_path / "calls.jsonl")
    with pytest.raises(ConnectionError):
        kept.complete(ASK, 0)
    assert not kept.saved
