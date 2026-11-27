# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Tests for the per-release pipeline template
(:mod:`docling.engines.pipeline_template`): the catalogue against the code,
the frozen templates and the release notes."""

from __future__ import annotations

import datetime as dt
import inspect
import itertools
import json
from pathlib import Path
from typing import Any

import pytest
import typer

from docling.engines.cli import app
from docling.engines.figure_data.step import StepRun
from docling.engines.pdf_engine import PdfEngine
from docling.engines.pipeline_template import (
    engine_record,
    engine_settings,
    live_template,
    load_catalogue,
    load_notes,
    load_template,
    notes_versions,
    release_versions,
    resolve_record_path,
    template_differences,
    version_key,
)
from docling.engines.provenance import build_provenance
from docling.engines.run_snapshot import ENGINE_VERSION, build_run_snapshot
from docling.engines.schemas import Condition, Knob, PipelineTemplate
from docling.engines.structure import STRUCTURE_VERSION, QualityReport
from docling.utils.parser_repair import ParserRepairSummary
from docling.utils.text_layer import TextLayerSummary

_REPO = Path(__file__).resolve().parents[2]
_STARTED = dt.datetime(2026, 11, 27, 9, 0, tzinfo=dt.timezone.utc)


def _amir_batch_params() -> list[Any]:
    return typer.main.get_command(app).params


def _run(settings: dict[str, Any], *, figure_step: bool = False) -> dict[str, Any]:
    """A run.json as the engine writes it for *settings*, without converting;
    with *figure_step*, after the figure-to-data step read it."""
    record = engine_record(settings, make_html_preview=True)
    run = build_run_snapshot(
        source="paper.pdf",
        source_kind="local_path",
        file_name="paper.pdf",
        file_size=1000,
        binary_hash="ab" * 32,
        status="ConversionStatus.SUCCESS",
        complete=True,
        started_at=_STARTED,
        finished_at=_STARTED + dt.timedelta(seconds=30),
        engine_config=record["engine_config"],
        pipeline_options=record["pipeline_options"],
        page_count=12,
        pictures_extracted=3,
        tables_extracted=2,
        errors=[],
        structure_version=STRUCTURE_VERSION,
        quality=QualityReport(
            pages=12,
            text_layer=TextLayerSummary(glyph_order_pages=[2]),
            parser_repair=ParserRepairSummary(respaced_pages=[3]),
        ).model_dump(mode="json"),
    )
    if figure_step:
        run["figure_to_data"] = StepRun(
            run_id="r1",
            bundle="paper",
            method="cloud",
            backend="openai-compatible",
            model="anthropic/claude-sonnet-5.5",
            started=_STARTED.isoformat(),
        ).block()
    return run


def _run_where(
    template: PipelineTemplate, conditions: list[Condition]
) -> dict[str, Any]:
    """The run.json in which a path recorded when one of *conditions* holds
    is written: the defaults, an engine argument set, or the figure step."""
    for condition in conditions:
        knob = template.knob(condition.knob)
        if knob.id == "figure_data":
            return _run(engine_settings(), figure_step=True)
        if condition.op == "eq" and knob.engine_kwarg is not None:
            return _run(engine_settings(**{knob.engine_kwarg: condition.value}))
    return _run(engine_settings())


def test_a_frozen_template_for_every_release_this_one_included() -> None:
    """Each releases/<version>.json validates and is named by its version;
    the release the engine reports has one."""
    versions = release_versions()
    assert ENGINE_VERSION in versions
    for version in versions:
        template = load_template(version)
        assert template is not None
        assert (template.version, template.tag) == (
            version,
            f"extrct_docling-v{version}",
        )
        assert template.origin != "live"
        assert template.git_commit is None
    assert versions == sorted(versions, key=version_key)


def test_the_code_converts_as_the_frozen_template_of_this_release_says() -> None:
    """The template built from the running code holds the defaults, the
    hidden defaults and the constants of the frozen template of
    ENGINE_VERSION: a default changed in the code is a new release."""
    frozen = load_template(ENGINE_VERSION)
    assert frozen is not None
    differences = template_differences(frozen, live_template())
    assert not differences, (
        f"The code now converts differently from releases/{ENGINE_VERSION}.json: "
        + "; ".join(differences)
        + ". A changed default is a new release: bump ENGINE_VERSION and freeze "
        "its template (the release-pipeline skill, scripts/pipeline/freeze.py). "
        f"Never edit releases/{ENGINE_VERSION}.json after its tag."
    )


def test_every_knob_flag_is_an_amir_batch_option_and_every_option_a_knob() -> None:
    options = [p for p in _amir_batch_params() if p.param_type_name == "option"]
    flags = {flag for p in options for flag in (*p.opts, *p.secondary_opts)}
    knobs = [knob for knob in load_catalogue().knobs if knob.cli is not None]
    for knob in knobs:
        assert knob.cli is not None
        assert knob.cli.flag in flags, knob.id
        assert knob.cli.off_flag is None or knob.cli.off_flag in flags, knob.id
    covered = {knob.cli.flag for knob in knobs if knob.cli is not None}
    missing = [p.opts[0] for p in options if not covered & {*p.opts}]
    assert not missing, (
        f"amir-batch options without a knob in catalogue.json: {missing}"
    )


def test_every_engine_argument_is_a_knob() -> None:
    parameters = set(inspect.signature(PdfEngine.__init__).parameters) - {"self"}
    knobs = {knob.engine_kwarg for knob in load_catalogue().knobs}
    assert parameters <= knobs, parameters - knobs


def test_defaults_of_the_command_line_and_the_engine_agree() -> None:
    """A knob both amir-batch and PdfEngine take has one default: the
    command line's "off" is the engine's None."""
    template = live_template()
    settings = engine_settings()
    for knob in template.knobs:
        if knob.cli is None or knob.engine_kwarg is None:
            continue
        engine_default = settings[knob.engine_kwarg]
        assert (None if knob.default == "off" else knob.default) == engine_default, (
            knob.id
        )


def test_every_record_path_is_in_the_run_json_the_engine_writes() -> None:
    """Knobs, constants and models name paths that a run.json written under
    the defaults holds (or the run.json their conditions describe)."""
    template = live_template()
    for knob in template.knobs:
        if knob.record_path is not None:
            run = _run_where(template, knob.recorded_when)
            resolve_record_path(run, knob.record_path)
    figure_run = _run(engine_settings(), figure_step=True)
    for constant in template.constants:
        if constant.record_path is not None:
            assert resolve_record_path(figure_run, constant.record_path) == (
                constant.value
            ), constant.id
    hidden = {"figure_data": template.hidden_defaults.figure_data}
    for step in template.steps:
        for model in step.models:
            if model.record_path is not None:
                resolve_record_path({**figure_run, **hidden}, model.record_path)
    defaults = _run(engine_settings())
    for path in template.hidden_defaults.unordered_paths:
        assert isinstance(resolve_record_path(defaults, path), list), path


def test_the_template_records_an_engine_as_the_engine_does() -> None:
    """The template's engine_config is the one PdfEngine itself writes."""
    for changes in ({"figure_types": False}, {"granite_vision_tables": False}):
        engine = PdfEngine(**{"figure_types": False, **changes})
        settings = engine_settings(**{"figure_types": False, **changes})
        record = engine_record(settings, make_html_preview=True)
        assert record["engine_config"] == engine.engine_config(make_html_preview=True)


def _other_values(knob: Knob, current: Any) -> list[Any]:
    if knob.id == "converter":
        return [object()]
    if knob.choices is not None:
        values = [None if c == "off" else c for c in knob.choices]
        return [v for v in values if v != current]
    if isinstance(current, bool):
        return [not current]
    if isinstance(current, int):
        return [current + 1]
    if isinstance(current, float):
        return [current / 2]
    if isinstance(current, str):
        return [f"{current}-other"]
    return [frozenset({*current, "other"})]


def _changed(old: Any, new: Any, path: str) -> list[str]:
    if isinstance(old, dict) and isinstance(new, dict):
        keys = old.keys() | new.keys()
        return [
            p for k in keys for p in _changed(old.get(k), new.get(k), f"{path}.{k}")
        ]
    return [] if old == new else [path.lstrip(".")]


@pytest.mark.parametrize(
    "base",
    [
        {},
        {"picture_description": None, "granite_vision_tables": False},
        {"save_artifacts": False, "embed_images": False},
    ],
    ids=["defaults", "fast", "no-files"],
)
def test_a_knob_changes_only_its_record_and_the_paths_it_implies(
    base: dict[str, Any],
) -> None:
    """The overlay names the knob behind each recorded value that differs
    from the template: every path an engine argument changes is its record
    path or under one of its ``implies``."""
    template = live_template()
    settings = engine_settings(**base)
    before = engine_record(settings, make_html_preview=True)
    for knob in template.knobs:
        if knob.engine_kwarg is None or knob.record_path is None:
            continue
        allowed = (knob.record_path, *knob.implies)
        for value in _other_values(knob, settings[knob.engine_kwarg]):
            changed = {**settings, knob.engine_kwarg: value}
            after = engine_record(changed, make_html_preview=True)
            stray = [
                path
                for path in _changed(before, after, "")
                if not any(path == a or path.startswith(f"{a}.") for a in allowed)
            ]
            assert not stray, f"{knob.id}={value!r} also changes {stray}"


def test_every_step_the_provenance_page_draws_is_in_the_catalogue(
    tmp_path: Path,
) -> None:
    """The provenance builders and the catalogue name the same steps."""
    catalogue = {step.key for step in load_catalogue().steps}
    drawn: set[str] = set()
    supplied = _run(engine_settings())
    supplied["pipeline_options"], supplied["models"] = None, {}
    supplied["engine_config"]["converter_supplied"] = True
    for name, run in (
        ("full", _run(engine_settings(), figure_step=True)),
        ("supplied", supplied),
    ):
        pdf_dir = tmp_path / name
        pdf_dir.mkdir()
        (pdf_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        drawn |= {step.key for step in build_provenance(pdf_dir).steps}
    assert drawn == catalogue


def test_the_catalogue_names_only_what_exists() -> None:
    """Steps, knobs and conditions refer to each other by keys that exist;
    the values the code gives are not written in the catalogue."""
    catalogue = load_catalogue()
    steps = {step.key for step in catalogue.steps}
    knobs = {knob.id for knob in catalogue.knobs}
    assert len(steps) == len(catalogue.steps)
    assert len(knobs) == len(catalogue.knobs)
    assert {step.phase for step in catalogue.steps} <= {p.key for p in catalogue.phases}
    for knob in catalogue.knobs:
        assert knob.step is None or knob.step in steps, knob.id
        assert {c.knob for c in knob.recorded_when} <= knobs, knob.id
        assert (knob.type, knob.default, knob.choices) == (None, None, None), knob.id
    for step in catalogue.steps:
        assert {c.knob for c in step.runs_when} <= knobs, step.key
        assert not step.knobs, step.key
    for constant in catalogue.constants:
        assert constant.step is None or constant.step in steps, constant.id
        assert (constant.symbol is None) != (constant.value is None), constant.id


def test_the_granite_vision_table_model_is_the_one_the_code_loads() -> None:
    """The table options name no model; the catalogue's must be the repo and
    revision the Granite-Vision table model downloads."""
    from docling.models.stages.table_structure.table_structure_model_granite_vision import (
        GraniteVisionTableStructureModel as Model,
    )

    step = live_template().step("table_structure")
    granite = next(m for m in step.models if m.name == "Granite-Vision-4.1-4B")
    assert (granite.repo_id, granite.revision) == (
        Model._model_repo_id,
        Model._model_repo_revision,
    )


def test_presets_and_configs_run_as_written(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each GPU preset's flags parse as amir-batch options to its knob
    values, and the files they and the recommended configs cite exist."""
    pytest.importorskip("tomllib")
    monkeypatch.chdir(_REPO)
    template = live_template()
    command = typer.main.get_command(app)
    for preset in template.presets:
        ctx = command.make_context("amir-batch", ["paper.pdf", *preset.flags])
        for knob_id, value in preset.knob_values.items():
            knob = template.knob(knob_id)
            assert knob.cli is not None, knob_id
            param = next(p for p in command.params if knob.cli.flag in p.opts)
            parsed = ctx.params[param.name]
            assert (parsed.as_posix() if isinstance(parsed, Path) else parsed) == (
                value
            ), (preset.id, knob_id)
        evidence = preset.measured.evidence if preset.measured else []
        for item in evidence:
            assert item.path is None or (_REPO / item.path).exists(), item.path
    for config in template.recommended_configs:
        assert (_REPO / config.path).is_file(), config.path
        assert config.path in config.flags
        for item in config.evidence:
            assert item.path is None or (_REPO / item.path).exists(), item.path


def test_release_notes_validate_and_resolve_earlier_items() -> None:
    """notes/<version>.json: named by its version, steps from the catalogue,
    ``resolves`` naming an item of an earlier release, and each unsolved
    item carried into the next release's notes or resolved there."""
    versions = notes_versions()
    steps = {step.key for step in load_catalogue().steps}
    notes = {version: load_notes(version) for version in versions}
    ids: dict[str, set[str]] = {}
    for version, found in notes.items():
        assert found is not None and found.version == version
        assert found.tag == f"extrct_docling-v{version}"
        own = [item.id for item in found.items]
        assert len(own) == len(set(own)), version
        ids[version] = set(own)
    for version, found in notes.items():
        assert found is not None
        for item in found.items:
            assert set(item.steps) <= steps, (version, item.id)
            for ref in item.resolves:
                earlier, _, item_id = ref.rpartition(":")
                assert version_key(earlier) < version_key(version), (version, ref)
                assert item_id in ids.get(earlier, set()), (version, ref)
    for older, newer in itertools.pairwise(versions):
        before, after = notes[older], notes[newer]
        assert before is not None and after is not None
        carried = {item.id for item in after.unsolved}
        resolved = {ref for item in after.items for ref in item.resolves}
        for item in before.unsolved:
            assert item.id in carried or f"{older}:{item.id}" in resolved, (
                f"{older}:{item.id} is neither unsolved nor resolved in {newer}"
            )
