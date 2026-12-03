"""Only models/eval may read the ground truth (data/truth)."""

import re

from conftest import ROOT

TRUTH = re.compile(r"data/truth|account_truth")


def test_only_eval_models_read_truth():
    offenders = []
    for folder in ("models", "macros"):
        for path in (ROOT / folder).rglob("*"):
            if not path.is_file() or (ROOT / "models" / "eval") in path.parents:
                continue
            if TRUTH.search(path.read_text(encoding="utf-8", errors="ignore")):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
