"""Commands: setup, demo, scenarios, test, export, reset, serve. All run offline."""

from __future__ import annotations

import argparse
import json
import subprocess  # noqa: S404
import sys

from meridian import __version__, paths
from meridian.core.db import NotSynthetic, reset


def cmd_setup(_: argparse.Namespace) -> int:
    from meridian.stages import s25_store
    if sys.version_info < (3, 11):  # noqa: UP036
        print("Python 3.11 or newer is needed.")
        return 1
    s25_store.open_store().close()
    print(f"Ready. Workforce planner {__version__}, database at {paths.db_path()}")
    return 0


def cmd_demo(_: argparse.Namespace) -> int:
    """Start from an empty database every time, so that every run gives the same files."""
    from meridian.stages import s25_pipeline
    try:
        reset(paths.db_path())
    except NotSynthetic as exc:
        print(f"Refused: {exc}")
        return 1
    out = s25_pipeline.demo()
    print("Workforce planner (fictional company, synthetic data, no AI model called)")
    print(f"  {out['summary']}. (projected)")
    print(f"  Acceptance: {out['acceptance']} checks. Scenarios: {out['scenarios']}")
    print(f"  Exports: {out['records']} records in {paths.exports(25)}")
    return 0


def cmd_scenarios(_: argparse.Namespace) -> int:
    from meridian.stages import s25_scenarios
    from meridian.stages.shared import write_json
    out = s25_scenarios.run_all()
    write_json(paths.reports(25) / "scenarios_observed.json", out)
    for r in out["results"]:
        print(f"  {r['scenario']} {r['name']}: {'passed' if r['passed'] else 'FAILED ' + json.dumps(r['differences'])}")
    print(f"{out['passed']} of {out['total']} passed")
    return 0 if out["passed"] == out["total"] else 1


def cmd_test(args: argparse.Namespace) -> int:
    return subprocess.call([sys.executable, "-m", "pytest", *args.rest])  # noqa: S603


def cmd_export(_: argparse.Namespace) -> int:
    from meridian.stages.shared import verify
    from meridian.web import snapshot
    folder = paths.exports(25)
    problems = verify(folder) if (folder / "manifest.json").exists() else ["run `demo` first"]
    problems = problems or snapshot.write()
    for p in problems:
        print(f"  PROBLEM {p}")
    print("Export blocked." if problems else f"Snapshot written to {paths.snapshot(25)}. Hygiene scan clean.")
    return 1 if problems else 0


def cmd_reset(_: argparse.Namespace) -> int:
    try:
        print("Synthetic database removed." if reset(paths.db_path()) else "Nothing to reset.")
    except NotSynthetic as exc:
        print(f"Refused: {exc}")
        return 1
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from meridian.web import server
    return server.run(args.port)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m meridian", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, text in (
            ("setup", cmd_setup, "check Python and create the local database"),
            ("demo", cmd_demo, "rebuild everything from the seed and write reports and exports"),
            ("scenarios", cmd_scenarios, "run scenarios 13, 14 and 15"),
            ("export", cmd_export, "write the read-only snapshot after a hygiene scan"),
            ("reset", cmd_reset, "delete the synthetic database (refuses any other file)")):
        sub.add_parser(name, help=text).set_defaults(fn=fn)
    t = sub.add_parser("test", help="run pytest; extra arguments are passed on")
    t.add_argument("rest", nargs=argparse.REMAINDER)
    t.set_defaults(fn=cmd_test)
    s = sub.add_parser("serve", help="start the local app on localhost")
    s.add_argument("--port", type=int, default=8023)
    s.set_defaults(fn=cmd_serve)
    args, more = p.parse_known_args(argv)
    if args.cmd == "test":  # options such as -k belong to pytest
        args.rest = [*args.rest, *more]
    elif more:
        p.error(f"unrecognized arguments: {' '.join(more)}")
    return args.fn(args)
