"""Two runs with the same seed give the same files, and data/ is exactly that output."""

import hashlib
import subprocess
import sys

from conftest import DATA, ROOT

SEED = "20261202"


def generate(out):
    subprocess.run([sys.executable, "-m", "generator", "--out", str(out), "--seed", SEED],
                   cwd=ROOT, check=True, capture_output=True)
    return (out / "MANIFEST.sha256").read_text(encoding="utf-8")


def test_two_runs_give_same_sha256(tmp_path):
    first, second = generate(tmp_path / "a"), generate(tmp_path / "b")
    assert first == second
    assert len(first.splitlines()) == 14  # 6 raw files + 1 truth file, per snapshot


def test_committed_data_matches_generator(tmp_path):
    assert generate(tmp_path / "c") == (DATA / "MANIFEST.sha256").read_text(encoding="utf-8")


def test_manifest_matches_files_on_disk():
    for line in (DATA / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ")
        assert hashlib.sha256((DATA / path).read_bytes()).hexdigest() == digest, path
