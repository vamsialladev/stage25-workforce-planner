from __future__ import annotations

import shutil

import pytest

from meridian import paths
from meridian.core import scenario
from meridian.stages import shared


@pytest.fixture(scope="session")
def base():
    return scenario.load_baseline(paths.CONFIG / "baseline.json")


@pytest.fixture
def assumptions(base):
    return dict(base["assumptions"])


@pytest.fixture(scope="session")
def demo25_run(tmp_path_factory):
    """One full demo in a temporary folder: (summary, output folder, database path)."""
    from meridian.stages import s25_pipeline
    root = tmp_path_factory.mktemp("demo25")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("MERIDIAN_OUT", str(root))
        out = s25_pipeline.demo(root / "demo.db")
    return out, root, root / "demo.db"


@pytest.fixture
def demo25_copy(demo25_run, tmp_path, monkeypatch):
    """A writable copy of that demo's database and files."""
    root = tmp_path / "copy"
    shutil.copytree(demo25_run[1], root)
    monkeypatch.setenv("MERIDIAN_OUT", str(root))
    return root, root / "demo.db"


@pytest.fixture
def planner(tmp_path, monkeypatch):
    """Stage 25, seeded, with every service covered, and nothing adopted yet."""
    from meridian.stages import s25_pipeline
    from meridian.stages.s25_config import identify
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    p = s25_pipeline.open_planner(tmp_path / "t.db")
    s25_pipeline.seed(p.db)
    p.name_cover(identify("u-etec-ops"), "t:cover", "SVC-05", "POS-09", "POS-04")
    yield p
    p.db.close()


@pytest.fixture
def adopted(planner):
    from meridian.stages.s25_config import identify
    planner.adopt(identify("u-etec-director"), "t:adopt", planner.base_id())
    return planner


@pytest.fixture
def db(tmp_path):
    d = shared.open_store(tmp_path / "t.db")
    yield d
    d.close()
