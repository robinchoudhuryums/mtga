"""The G-88 repo-data guard under pytest-xdist (2026-12-27).

The suite now runs across workers, and the guard was written for one process. Pinned with a
real pytest subprocess on a synthetic repo, like test_conftest_no_skips.py: the guard's only
effect is the run's exit status, which nothing inside the session can observe."""
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))

_WRITER = ('import os\n'
           'LIB = os.path.join(os.path.dirname(__file__), "..", "card-library.csv")\n'
           'def test_writes():\n'
           '    open(LIB, "a").write("x\\n")\n')
_CLEAN = "import pytest\n@pytest.mark.parametrize('i', range(4))\ndef test_ok(i):\n    assert True\n"


def _run(tmp_path, args, writer):
    tests = tmp_path / "tests"
    tests.mkdir()
    shutil.copy(os.path.join(HERE, "conftest.py"), tests / "conftest.py")
    (tmp_path / "card-library.csv").write_text("Card Name\n", encoding="utf-8")
    # Files on both sides of the writer, so a second worker is running when it writes.
    (tests / "test_a.py").write_text(_CLEAN, encoding="utf-8")
    (tests / "test_z.py").write_text(_CLEAN, encoding="utf-8")
    if writer:
        (tests / "test_m.py").write_text(_WRITER, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           *args], cwd=str(tmp_path), env=env, capture_output=True, text=True,
                          timeout=120)


@pytest.mark.parametrize("args", [(), ("-n", "2", "--dist", "loadfile")],
                         ids=["one-process", "two-workers"])
def test_a_write_fails_the_run_and_is_reported_once(tmp_path, args):
    r = _run(tmp_path, args, writer=True)
    out = r.stdout + r.stderr
    assert "9 passed" in out, out            # every test passed; only the guard objects
    assert r.returncode != 0, out
    assert out.count("REPO DATA CHANGED DURING THE TEST RUN") == 1, out
    assert "card-library.csv" in out


def test_a_clean_parallel_run_is_not_blamed(tmp_path):
    r = _run(tmp_path, ("-n", "2", "--dist", "loadfile"), writer=False)
    assert r.returncode == 0 and "8 passed" in r.stdout, r.stdout + r.stderr


def test_a_skip_still_fails_under_the_flag_in_a_worker(tmp_path):
    """The two PYTEST_NO_SKIPS hooks run in the WORKER and their reports are serialized."""
    tests = tmp_path / "tests"
    tests.mkdir()
    shutil.copy(os.path.join(HERE, "conftest.py"), tests / "conftest.py")
    (tests / "test_s.py").write_text("import pytest\ndef test_s():\n    pytest.skip('x')\n",
                                     encoding="utf-8")
    (tests / "test_mod.py").write_text(
        "import pytest\npytest.importorskip('no_such_module_xyz')\ndef test_x():\n    pass\n",
        encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    env["PYTEST_NO_SKIPS"] = "1"
    for target, cue in (("tests/test_s.py", "SKIPPED with PYTEST_NO_SKIPS"),
                        ("tests/test_mod.py", "SKIPPED at collection")):
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "-n", "2", target], cwd=str(tmp_path), env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode != 0 and cue in r.stdout + r.stderr, r.stdout + r.stderr
