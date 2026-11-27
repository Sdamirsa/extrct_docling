# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The pages of an output folder: a bundle's configuration against the
template of its release (``provenance.html`` -> Configuration,
:mod:`docling.engines.pipeline_template.overlay`), the one page per output
root (:mod:`docling.engines.pipeline_template.set_page`), and the commands
that write it and run the figure-to-data step before it."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

import pytest
from rich.console import Console
from typer.testing import CliRunner

from docling.engines import cli as batch_cli
from docling.engines.cli import BatchRow, RowStatus, _FigureStep, app as batch_app
from docling.engines.figure_data.cli import app as figdata_app
from docling.engines.figure_data.methods import UsageLimitReached
from docling.engines.figure_data.schema import ClaudeAccount, FigureDataOptions
from docling.engines.figure_data.step import FigureOutcome, StepRun
from docling.engines.pipeline_template.set_page import (
    ONE_TIME_FIXES_FILENAME,
    SET_SCRIPT_ID,
    write_set_page,
)
from docling.engines.pipeline_template.template import engine_record, engine_settings
from docling.engines.provenance import build_provenance
from docling.engines.run_snapshot import ENGINE_VERSION, build_run_snapshot

from .test_figure_data import _THREE_BARS, _bar_chart_pdf, _chart_bundle

_STARTED = dt.datetime(2026, 11, 25, 9, 35, tzinfo=dt.timezone.utc)
_FAST = {"picture_description": None, "granite_vision_tables": False}


def _run(name: str, **settings: Any) -> dict[str, Any]:
    """A run.json as the engine writes it for an engine built with
    *settings* (``PdfEngine`` keyword arguments)."""
    record = engine_record(engine_settings(**settings), make_html_preview=True)
    return build_run_snapshot(
        source=f"data/papers/{name}.pdf",
        source_kind="local_path",
        file_name=f"{name}.pdf",
        file_size=1000,
        binary_hash="ab" * 32,
        status="ConversionStatus.SUCCESS",
        complete=True,
        started_at=_STARTED,
        finished_at=_STARTED + dt.timedelta(seconds=30),
        engine_config=record["engine_config"],
        pipeline_options=record["pipeline_options"],
        page_count=4,
        pictures_extracted=1,
        tables_extracted=1,
        errors=[],
        structure_version="1",
    )


def _of_an_earlier_release(run: dict[str, Any], version: str) -> dict[str, Any]:
    """*run* as a release before the parser repair wrote it."""
    # A copy: run.json's engine block is the process's cached one.
    run["engine"] = {
        **run["engine"],
        "version": version,
        "release": f"extrct_docling-v{version}",
        "git_dirty": False,
    }
    del run["pipeline_options"]["repair_parser_text"]
    return run


def _bundle(root: Path, name: str, run: dict[str, Any], **checked: Any) -> Path:
    bundle = root / name
    bundle.mkdir(parents=True)
    (bundle / "run.json").write_text(json.dumps(run), encoding="utf-8")
    check = {"bundle": name, "ok": True, "issues": [], "checked_by": ENGINE_VERSION}
    (bundle / "check.json").write_text(
        json.dumps({**check, **checked}), encoding="utf-8"
    )
    return bundle


def _embedded(page: Path) -> dict[str, Any]:
    found = re.search(
        rf'<script type="application/json" id="{SET_SCRIPT_ID}">(.*?)</script>',
        page.read_text(encoding="utf-8"),
        re.S,
    )
    assert found is not None
    return json.loads(found.group(1))


def _files(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and p.parent != root
    }


def test_each_bundle_is_compared_with_the_template_of_its_release(
    tmp_path: Path,
) -> None:
    """A default and a fast bundle of this release, and one of an earlier
    release that has no template: the fast one's Configuration marks the two
    changed options, with the recorded options they imply named by them; the
    earlier one says it has no template, and the option its release did not
    record is "not recorded", not "changed". The page of the folder is named
    by the newest release and counts the bundles per release and per
    setting; writing it changes no bundle file."""
    root = tmp_path / "out"
    _bundle(root, "default", _run("default"))
    fast = _bundle(root, "fast", _run("fast", **_FAST))
    older = _bundle(
        root,
        "older",
        _of_an_earlier_release(_run("older"), "2.131.0-r7"),
        checked_by="2.131.0-r7",
    )
    before = _files(root)

    overlay = build_provenance(fast).configuration
    assert overlay is not None and overlay.template.version == ENGINE_VERSION
    changed = {knob.id for knob in overlay.knobs if knob.changed}
    assert changed == {"picture_description", "granite_vision_tables"}
    assert overlay.knob("picture_description").effective == "off"
    # Docling's options for figure descriptions differ without a knob of
    # their own; the Granite-Vision table options are knobs, now unused.
    assert {c.implied_by for c in overlay.hidden_changes} == {"picture_description"}
    unused = overlay.knob("table_pdf_text_first")
    assert (unused.state, unused.implied_by) == ("not_used", "granite_vision_tables")
    command = overlay.reproduce.command
    assert "--picture-description off" in command
    assert "--no-granite-vision-tables" in command

    of_older = build_provenance(older).configuration
    assert of_older is not None and of_older.template.origin is None
    assert of_older.template.note.startswith("no template for 2.131.0-r7")
    repair = of_older.knob("repair_parser_text")
    assert (repair.state, repair.changed) == ("not_recorded", False)
    assert not any(knob.changed for knob in of_older.knobs)
    assert of_older.reproduce.checkout == "git checkout extrct_docling-v2.131.0-r7"
    assert "--no-granite-vision-tables" not in of_older.reproduce.command

    page = write_set_page(root)

    assert page.name == f"pipeline_extrct_docling-{ENGINE_VERSION}.html"
    data = _embedded(page)
    assert data["version"] == ENGINE_VERSION
    assert data["touched_by"]["conversion"] == ["2.131.0-r7", ENGINE_VERSION]
    by_release = {r["version"]: r["bundles"] for r in data["releases"]}
    assert by_release == {"2.131.0-r7": ["older"], ENGINE_VERSION: ["default", "fast"]}
    settings = {row["id"]: row for row in data["settings"]}
    assert settings["picture_description"]["changed"] == 1
    assert settings["repair_parser_text"]["not_recorded"] == 1
    steps = {step["key"]: step for step in data["steps"]}
    assert steps["picture_description"]["skipped"] == 1
    assert steps["parser_repair"]["by_release"]["2.131.0-r7"] == {"not_recorded": 1}
    # The card for a caller's converter is drawn only when a bundle has it.
    assert steps["docling_unrecorded"]["not_run"] == 3
    graph = page.read_text(encoding="utf-8").partition('<nav class="graph"')[2]
    assert steps["docling_unrecorded"]["title"] not in graph.partition("</nav>")[0]
    assert steps["parse_pages"]["title"] in graph
    assert _files(root) == before


def test_one_time_fixes_are_a_dated_phase_of_their_own(tmp_path: Path) -> None:
    """``one-time-fixes.json`` lists what was done to finished bundles by a
    later release's code: the page is named after that release and draws
    the fixes as the last phase, dated, each with its own card."""
    root = tmp_path / "out"
    run = _of_an_earlier_release(_run("paper"), "2.131.0-r7")
    _bundle(root, "paper", run, checked_by="2.131.0-r7")
    fix = {
        "key": "2026-11-27-r8-check",
        "date": "2026-11-27",
        "title": "Checked with r8",
        "does": "check.json written again by r8's own check.",
        "why": "r8's check adds text_quality",
        "settings": {"checked by": "2.131.0-r8"},
        "outcome": ["done on 1 bundle"],
        "bundles": ["paper"],
        "engine_version": "2.131.0-r8",
    }
    (root / ONE_TIME_FIXES_FILENAME).write_text(json.dumps([fix]), encoding="utf-8")

    page = write_set_page(root)

    assert page.name == "pipeline_extrct_docling-2.131.0-r8.html"
    text = page.read_text(encoding="utf-8")
    assert "One-time fixes · 2026-11-27" in text
    assert 'id="fix-2026-11-27-r8-check"' in text
    assert _embedded(page)["touched_by"] == {
        "conversion": ["2.131.0-r7"],
        "check": ["2.131.0-r7"],
        "one_time_fix": ["2.131.0-r8"],
    }


def test_a_reading_on_another_login_shows_on_both_pages(tmp_path: Path) -> None:
    """A figure reading by the agent on a second Claude Code login: the
    bundle's figure card and the folder's page name the login by its
    folder's name and auth method, with the route's model and effort; a
    reading older than the bundle's conversion is counted as put back."""
    root = tmp_path / "out"
    run = _run("paper")
    options = FigureDataOptions(method="agent")
    reading = StepRun(
        run_id="20261124-080000_agent_claude-sonnet-5-5",
        bundle="paper",
        method="agent",
        backend=options.backend,
        model=options.model,
        # Local time, a day before the conversion in any time zone.
        started="2026-11-24T08:00:00",
        options=options.model_dump(mode="json", exclude={"claude_config_dir"}),
        accounts=[ClaudeAccount(label=".claude-gg", auth_method="claude.ai")],
        figures=[
            FigureOutcome(
                folder="pictures_0", self_ref="#/pictures/0", status="read", values=12
            )
        ],
    )
    run["figure_to_data"] = reading.block()
    bundle = _bundle(root, "paper", run)
    runs = bundle / "figure-to-data" / "runs"
    runs.mkdir(parents=True)
    (runs / f"{reading.run_id}.json").write_text(
        reading.model_dump_json(), encoding="utf-8"
    )

    card = next(s for s in build_provenance(bundle).steps if s.key == "figure_to_data")
    assert card.settings["Claude Code login"] == ".claude-gg (claude.ai)"
    assert card.settings["effort"] == options.claude_effort
    page = write_set_page(root)

    (route,) = _embedded(page)["readings"]
    assert route["accounts"] == [{"label": ".claude-gg", "auth_method": "claude.ai"}]
    assert (route["method"], route["model"]) == ("agent", options.model)
    assert route["figures"] == {"read": 1} and route["values"] == 12
    assert (route["embedded_in"], route["carried_over"]) == (1, 1)
    assert ".claude-gg (claude.ai)" in page.read_text(encoding="utf-8")


def test_the_new_page_replaces_the_older_pages_of_its_root_only(
    tmp_path: Path,
) -> None:
    """The newest page carries everything: the folder's other
    ``pipeline_extrct_docling-*.html`` pages go, any other file stays, and
    the page of another folder is left alone."""
    root, other = tmp_path / "out", tmp_path / "other"
    _bundle(root, "paper", _run("paper"))
    other.mkdir()
    old = (
        "pipeline_extrct_docling-2.131.0-r7.html",
        "pipeline_extrct_docling-2.131.0-r8_postfix-2026-11-25.html",
    )
    for name in old:
        (root / name).write_text("old", encoding="utf-8")
    (root / "pipeline_notes.html").write_text("mine", encoding="utf-8")
    (other / old[0]).write_text("old", encoding="utf-8")

    page = write_set_page(root)

    assert sorted(p.name for p in root.glob("*.html")) == sorted(
        [page.name, "pipeline_notes.html"]
    )
    assert (other / old[0]).read_text(encoding="utf-8") == "old"


# --- the commands ---------------------------------------------------------------


def test_a_batch_passes_the_login_of_its_step_config_to_the_figure_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``amir-batch --figure-data-config`` with ``claude_config_dir``, which
    amir-batch has no option for: the figure step gets the login, checked
    before the first conversion, and the folder gets its page."""
    login = tmp_path / ".claude-gg"
    login.mkdir()
    config = tmp_path / "agent.toml"
    config.write_text(
        f'method = "agent"\nclaude_config_dir = "{login.as_posix()}"\n',
        encoding="utf-8",
    )
    calls: list[str] = []
    built: list[FigureDataOptions] = []

    def init(self, options, console, *, workers=1):
        built.append(options)
        self.options, self.console, self.workers = options, console, workers
        self.runs, self.bundles, self._reader = [], [], None

    def convert(item, **_):
        calls.append(f"convert {item.path.name}")
        return BatchRow(name=item.path.name, status=RowStatus.SUCCESS)

    monkeypatch.setattr(_FigureStep, "__init__", init)
    monkeypatch.setattr(_FigureStep, "run_all", lambda self, items: None)
    monkeypatch.setattr(batch_cli, "_run_single", convert)
    monkeypatch.setattr(
        batch_cli,
        "check_step_login",
        lambda options, console: calls.append(f"login {options.claude_config_dir}"),
    )
    inputs = tmp_path / "in"
    inputs.mkdir()
    (inputs / "paper.pdf").write_bytes(b"%PDF-1.7\n")
    out = tmp_path / "out"

    result = CliRunner().invoke(
        batch_app,
        [str(inputs), "-o", str(out), "--figure-data-config", str(config)],
    )

    assert result.exit_code == 0, result.output
    [options] = built
    assert (options.method, options.claude_config_dir) == ("agent", str(login))
    assert calls == [f"login {login}", "convert paper.pdf"]
    assert [p.name for p in out.glob("pipeline_extrct_docling-*.html")] == [
        f"pipeline_extrct_docling-{ENGINE_VERSION}.html"
    ]


class _LimitedReader:
    """A reader whose login has no usage left."""

    method = "agent"
    account = ClaudeAccount(label=".claude-gg")

    def __init__(self) -> None:
        self.calls = 0

    def describe(self) -> dict[str, Any]:
        return {}

    def read(self, prepared, figure_dir):
        self.calls += 1
        raise UsageLimitReached("You've hit your session limit · resets 2:40pm")

    def close(self) -> None:
        pass


def test_a_batch_stops_reading_figures_at_the_first_usage_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once the login reaches its limit, the bundles after it are not
    started: each would only meet the same limit until it resets."""
    pdf = _bar_chart_pdf(tmp_path / "chart.pdf", _THREE_BARS)
    bundles = [_chart_bundle(tmp_path / name, pdf) for name in ("a", "b", "c")]
    reader = _LimitedReader()
    monkeypatch.setattr(batch_cli, "build_reader", lambda options: reader)
    step = _FigureStep(FigureDataOptions(method="agent"), Console(quiet=True))

    step.run_all([(bundle, pdf) for bundle in bundles])

    assert reader.calls == 1
    assert [run.bundle for run in step.stopped] == [bundles[0].name]
    assert step.stopped[0].stopped is not None


@pytest.mark.parametrize(
    "how",
    [
        ["--method", "ollama", "--ollama-url", "http://127.0.0.1:9"],
        # Each bundle in a process of its own: where a broken pool once
        # failed all 326 bundles of a set with exit code 0.
        ["--method", "cloud", "--workers", "2"],
    ],
    ids=["one-reader", "processes"],
)
def test_the_step_exits_1_when_it_failed_on_a_bundle(
    tmp_path: Path, how: list[str]
) -> None:
    """Bundles the step cannot even prepare are reported one by one and the
    command exits 1, not 0; the others are not held up by them."""
    root = tmp_path / "out"
    for name in ("a", "b"):
        (root / name).mkdir(parents=True)
        (root / name / "document.json").write_text("{}", encoding="utf-8")

    result = CliRunner().invoke(
        figdata_app, ["step", str(root), *how], env={"COLUMNS": "200"}
    )

    assert result.exit_code == 1, result.output
    assert result.output.count("figure-to-data failed on") == 3
    assert "failed on 2 of 2 bundle(s)" in result.output
