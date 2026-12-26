"""The server's own rules and the commands."""

from __future__ import annotations

import json
import sqlite3

import pytest
from test_s25_api import V, app  # noqa: F401

from meridian import cli, paths
from meridian.web import snapshot


def test_unknown_identity_is_401(app):  # noqa: F811
    assert app(f"{V}/plan", user="u-nobody")[0] == 401
    assert app("/workforce", user="u-nobody")[0] == 401


def test_the_first_page_and_the_address_of_an_unknown_one(app):  # noqa: F811
    status, text = app("/")
    assert status == 200 and "Fund up to 39 seats" in text
    for path in ("/agents", "/compare", "/static/../server.py", "/workforce/none"):
        assert app(path)[0] == 404, path


def test_health(app):  # noqa: F811
    assert app("/api/v1/health")[1] == {"status": "ok", "version": "1.0.0", "plans": 1}


def test_an_error_page_hides_the_details(app, monkeypatch):  # noqa: F811
    monkeypatch.setattr("meridian.web.stage25.page", lambda *a: 1 / 0)
    status, text = app("/workforce")
    assert status == 500 and "Something went wrong here" in text
    assert "Traceback" not in text and "ZeroDivision" not in text


def test_commands_in_order(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setenv("MERIDIAN_DB", str(tmp_path / "x.db"))
    assert cli.main(["export"]) == 1 and "run `demo` first" in capsys.readouterr().out
    assert cli.main(["serve", "--port", "0"]) == 1 and "No data yet" in capsys.readouterr().out
    for command in ("setup", "demo", "demo", "scenarios", "export", "reset"):
        assert cli.main([command]) == 0, command
    text = capsys.readouterr().out
    assert "9 of 9 checks" in text and "3 of 3 passed" in text and "Hygiene scan clean" in text
    assert (paths.snapshot() / "index.html").exists() and not (tmp_path / "x.db").exists()


def test_demo_refuses_a_database_that_is_not_ours(tmp_path, monkeypatch, capsys):
    other = tmp_path / "payroll.db"
    c = sqlite3.connect(other)
    c.execute("CREATE TABLE people (n)")
    c.commit()
    c.close()
    before = other.read_bytes()
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    monkeypatch.setenv("MERIDIAN_DB", str(other))
    assert cli.main(["demo"]) == 1 and cli.main(["reset"]) == 1
    assert "Refused" in capsys.readouterr().out and other.read_bytes() == before


@pytest.mark.parametrize("bad", ["C:\\Users\\someone\\x", "I managed a team of 40", "ghp_" + "a" * 30])
def test_hygiene_scan_blocks_and_writes_nothing(demo25_copy, monkeypatch, bad):
    monkeypatch.setattr(snapshot, "build_25", lambda _: {"data/x.json": json.dumps({"note": bad})})
    assert snapshot.write(demo25_copy[1]) != []
    assert not paths.snapshot().exists()
