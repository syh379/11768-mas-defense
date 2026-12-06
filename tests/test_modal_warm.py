"""scripts/modal_warm.py --gpu starts the named models through the harness's own
open_backends and warm_up, with a longer start allowance than a run gives."""
import json
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import modal_warm  # noqa: E402
from adaptive_planner import q1_worker  # noqa: E402


@pytest.fixture
def code(tmp_path, monkeypatch):
    (tmp_path / "src" / "mas_defense").mkdir(parents=True)
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs" / "models.json").write_text(json.dumps({"worker": {}, "judge-glm": {}}))
    monkeypatch.setenv("MAS_DEFENSE_CODE", str(tmp_path))
    return tmp_path


def test_gpu_warm_opens_every_named_model_and_waits_for_each(code, monkeypatch):
    seen = {}

    @contextmanager
    def open_backends(names, minutes, where):
        seen.update(names=names, minutes=minutes, where=Path(where), open=True)
        yield {role: (f"backend:{name}", {}) for role, name in names.items()}
        seen["open"] = False

    def warm_up(backends, limit_minutes):
        seen.update(warmed=sorted(backends), limit=limit_minutes, open_while_warming=seen["open"])

    monkeypatch.setattr(q1_worker, "open_backends", open_backends)
    monkeypatch.setattr(q1_worker, "warm_up", warm_up)
    assert modal_warm.main(["--gpu", "worker", "judge-glm"]) == 0
    assert seen["names"] == {"worker": "worker", "judge-glm": "judge-glm"}
    assert seen["warmed"] == ["backend:judge-glm", "backend:worker"]
    assert seen["where"] == code and seen["open_while_warming"] and not seen["open"]
    assert seen["limit"] == modal_warm.START_MINUTES < seen["minutes"] == modal_warm.GPU_MINUTES <= 30
    assert seen["limit"] > 20        # a first start compiles for up to 20 minutes


def test_unknown_names_and_a_missing_code_repo_stop_before_anything_starts(code, monkeypatch):
    with pytest.raises(SystemExit, match="not in the code repo"):
        modal_warm.main(["--gpu", "worker", "no-such-model"])
    monkeypatch.setenv("MAS_DEFENSE_CODE", str(code / "nowhere"))
    with pytest.raises(SystemExit, match="MAS_DEFENSE_CODE"):
        modal_warm.main(["worker"])
