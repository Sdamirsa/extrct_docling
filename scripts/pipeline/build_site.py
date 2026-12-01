# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Build the pipeline site: ``website/index.html``, one self-contained page
with every release's pipeline template and release notes, and
``website/pipelines/*.json`` for machines.

    uv run --no-sync python scripts/pipeline/build_site.py          # write website/
    uv run --no-sync python scripts/pipeline/build_site.py --check  # exit 1 if stale

The page is ``site_src/page.html`` with ``site.css``, ``site.js`` and the
data inlined (no build step, no external fetch: it opens from ``file://``).
The data is the frozen templates (``pipeline_template/releases/``) and the
release notes (``pipeline_template/notes/``), plus what this script derives
from them for the page: links to GitHub at each release's tag, the GPU
picker's command pieces, the "resolved in" back-links of the notes and what
changed between two templates. The picker's command is concatenated by the
page from the argument lists here (:func:`command_args` does the same in
Python), so the tests can parse every one through ``amir-batch``.

A repository path is linked at the release's tag; a path the tag does not
hold (a note written after the release) is linked on the ``main`` branch.
Built locally, not in CI: importing the engine needs the full stack.

The showcase section is the maintainer's paper converted with each config
(``showcase/<folder>/Public-test-manuscript/``): every number on a card is
read from that bundle's ``run.json``, and the viewers it links
(``preview.embedded.html``, one self-contained file each) are copied to
``website/showcase/<folder>/``, so the site serves them; git stores the
identical files once. A folder not converted yet is left out with a warning.
"""

from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from pydantic.json_schema import models_json_schema

from docling.engines.pipeline_template import (
    load_notes,
    load_template,
    notes_versions,
    release_versions,
    template_differences,
    template_json,
    version_key,
)
from docling.engines.schemas import (
    Evidence,
    GpuPreset,
    Knob,
    NoteItem,
    PipelineTemplate,
    ReleaseNotes,
)

REPO = Path(__file__).resolve().parents[2]
SITE = REPO / "website"
SOURCES = Path(__file__).resolve().parent / "site_src"
RELEASE_SET = REPO / "data" / "test" / "release-set" / "conversions"
SHOWCASE = REPO / "showcase"
SHOWCASE_BUNDLE = "Public-test-manuscript"
SHOWCASE_VIEWER = "preview.embedded.html"
REPO_URL = "https://github.com/Sdamirsa/extrct_docling"
BRANCH = "main"
SITE_SCHEMA = "extrct.pipeline-site/1"
MAX_PAGE_BYTES = 5 * 1024 * 1024
COMMAND = ["uv", "run", "amir-batch"]
OUTPUT = ["-o", "out"]
# The kinds of amir-batch options the picker shows, by knob type.
PickerKind = Literal["bool", "choice", "number"]
_PICKED_TYPES: dict[str, PickerKind] = {
    "bool": "bool",
    "choice": "choice",
    "float": "number",
    "int": "number",
}
# A mode rather than a setting: it converts nothing.
_NOT_PICKED = frozenset({"check_only"})
# Preset knobs the figure-to-data choice stands for.
_FIGURE_DATA_KNOBS = frozenset({"figure_data", "figure_data_config"})
# Readings whose model runs on this machine's GPU, after the conversion.
_LOCAL_READINGS = frozenset({"ollama"})
NO_FIGURE_DATA = "none"
# Provenance's card for old bundles whose run.json does not record Docling's
# steps (provenance.py _docling_unrecorded), not a step of the pipeline: kept
# in the template data, left out of the graph.
NOT_DRAWN = ["docling_unrecorded"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Link(_Model):
    label: str
    url: str


class NoteRef(_Model):
    version: str
    id: str


class NoteView(_Model):
    id: str
    text: str
    steps: list[str]
    evidence: list[Link]
    resolves: list[NoteRef]
    resolved_by: list[NoteRef]
    open_since: str | None
    still_open_in: str | None


class NotesView(_Model):
    written: str
    headline: str
    reconvert: str | None
    faced: list[NoteView]
    solved: list[NoteView]
    unsolved: list[NoteView]


class PickerOption(_Model):
    value: Any
    label: str
    args: list[str]


class PickerKnob(_Model):
    """A setting of the picker. ``bool`` and ``choice`` knobs carry the
    arguments of each value (none for the default); a ``number`` knob adds
    ``[flag, value]`` when its value is not the default."""

    id: str
    title: str
    does: str
    step: str | None
    group: Literal["conversion", "batch"]
    kind: PickerKind
    default: Any
    options: list[PickerOption]
    flag: str | None
    integer: bool


class FigureDataChoice(_Model):
    id: str
    title: str
    needs: str
    path: str | None
    url: str | None
    args: list[str]
    evidence: list[Link]


class MeasuredView(_Model):
    peak_gib: float
    peak_measured: str
    machine: str
    minutes: float
    minutes_release: str
    minutes_note: str | None
    pages: int
    evidence: list[Link]


class PresetView(_Model):
    id: str
    title: str
    min_gpu_gb: int
    values: dict[str, Any]
    figure_data: str
    args: list[str]
    status: str
    tested_on_discrete_card: bool
    figure_data_note: str | None
    measured: MeasuredView | None


class Picker(_Model):
    command: list[str]
    output: list[str]
    knobs: list[PickerKnob]
    figure_data: list[FigureDataChoice]
    presets: list[PresetView]
    config_note: str | None


class Changes(_Model):
    previous: str
    lines: list[str]


class VersionView(_Model):
    version: str
    tag: str
    date: str
    docling_base: str
    headline: str | None
    tag_url: str
    template: bool
    notes: NotesView | None
    links: list[Link]
    code_links: dict[str, list[Link]]
    step_titles: dict[str, str]
    not_drawn: list[str]
    picker: Picker | None
    changes: Changes | None


class Citation(_Model):
    authors: str
    title: str
    journal: str
    doi: str
    doi_url: str
    arxiv: str
    arxiv_url: str


class ShowcaseTier(_Model):
    id: str
    title: str
    min_gpu_gb: int
    peak_gib: float | None


class ShowcaseReading(_Model):
    """The figure-to-data step on a showcase bundle (``run.json`` ->
    ``figure_to_data``)."""

    method: str
    model: str | None
    seconds: int
    minutes: float
    figures: int
    figures_read: int
    values: int
    cost_usd: float | None


class ShowcaseCard(_Model):
    """One folder of ``showcase/``: how it was made, and what its bundle's
    ``run.json`` records."""

    folder: str
    title: str
    about: str
    commands: list[str]
    release: str
    release_url: str
    tier: ShowcaseTier | None
    pages: int
    pictures: int
    tables: int
    seconds: int
    minutes: float
    picture_description: str
    granite_vision_tables: bool
    reading: ShowcaseReading | None
    viewer: str | None
    viewer_mb: float | None
    folder_url: str


class Showcase(_Model):
    paper: Citation
    licence: str
    licence_url: str
    licence_file_url: str
    pdf_url: str
    readme_url: str
    redaction: str
    cards: list[ShowcaseCard]


class SiteData(_Model):
    """What the page reads beside the templates and notes."""

    schema_version: Literal["extrct.pipeline-site/1"] = SITE_SCHEMA
    repo: str
    branch: str
    latest: str
    versions: list[VersionView]
    showcase: Showcase | None = None


class IndexEntry(_Model):
    version: str
    tag: str
    date: str
    headline: str | None
    template: str | None
    notes: str | None


class SiteIndex(_Model):
    """``website/pipelines/index.json``: every version, newest first."""

    schema_version: Literal["extrct.pipeline-site/1"] = SITE_SCHEMA
    repo: str
    latest: str
    versions: list[IndexEntry]


# --- links --------------------------------------------------------------------


@functools.cache
def tag_paths(tag: str) -> frozenset[str] | None:
    """The files and folders of *tag*; None when git does not know it."""
    try:
        listed = subprocess.run(
            ["git", "ls-tree", "-r", "-z", "--name-only", tag],
            cwd=REPO,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        return None
    if listed.returncode != 0:
        return None
    files = [name for name in listed.stdout.decode().split("\0") if name]
    found = set(files)
    for name in files:
        found.update(str(parent) for parent in PurePosixPath(name).parents)
    return frozenset(found)


def repo_url(tag: str, path: str) -> str:
    """*path* (``#anchor`` allowed, a folder ends in ``/``) on GitHub at
    *tag*, or on the branch when the tag does not hold it."""
    location, _, anchor = path.partition("#")
    known = tag_paths(tag)
    ref = tag if known is None or location.rstrip("/") in known else BRANCH
    kind = "tree" if location.endswith("/") else "blob"
    url = f"{REPO_URL}/{kind}/{ref}/{location}"
    return f"{url}#{anchor}" if anchor else url


def evidence_link(tag: str, evidence: Evidence) -> Link:
    if evidence.url is not None:
        return Link(label=evidence.label, url=evidence.url)
    assert evidence.path is not None
    return Link(label=evidence.label, url=repo_url(tag, evidence.path))


def code_links(tag: str, code: str) -> list[Link]:
    """``<path>[:<name>]`` of a step, knob or constant as links; a
    ``"a/, b/"`` list names folders beside the first."""
    location = code.partition(":")[0]
    parts = [part.strip() for part in location.split(",") if part.strip()]
    first = PurePosixPath(parts[0])
    links: list[Link] = []
    for index, part in enumerate(parts):
        path = part
        if index and not part.startswith(f"{first.parts[0]}/"):
            path = f"{first.parent / part.rstrip('/')}" + (
                "/" if part.endswith("/") else ""
            )
        links.append(Link(label=path, url=repo_url(tag, path)))
    return links


# --- the GPU picker -------------------------------------------------------------


def _pickable(knob: Knob) -> bool:
    if knob.exposure != "cli" or knob.cli is None or knob.id in _NOT_PICKED:
        return False
    if knob.step == "figure_to_data" or knob.type not in _PICKED_TYPES:
        return False
    # A flag with no "off" form cannot turn off what is on by default.
    return not (knob.type == "bool" and knob.cli.off_flag is None and knob.default)


def _value_label(value: Any) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    return "none" if value is None else str(value)


def _picker_knob(knob: Knob) -> PickerKnob:
    assert knob.cli is not None
    kind = _PICKED_TYPES[knob.type or ""]
    options: list[PickerOption] = []
    if kind == "bool":
        for value in (True, False):
            flag = knob.cli.flag if value else knob.cli.off_flag
            args = [] if value == knob.default or flag is None else [flag]
            options.append(
                PickerOption(value=value, label=_value_label(value), args=args)
            )
    elif kind == "choice":
        for value in knob.choices or []:
            args = [] if value == knob.default else [knob.cli.flag, str(value)]
            options.append(
                PickerOption(value=value, label=_value_label(value), args=args)
            )
    return PickerKnob(
        id=knob.id,
        title=knob.title,
        does=knob.does,
        step=knob.step,
        group="conversion" if knob.step is not None else "batch",
        kind=kind,
        default=knob.default,
        options=options,
        flag=knob.cli.flag if kind == "number" else None,
        integer=knob.type == "int",
    )


def knob_args(knob: PickerKnob, value: Any) -> list[str]:
    """The ``amir-batch`` arguments of *knob* at *value*, as the page makes
    them."""
    if value == knob.default:
        return []
    if knob.kind == "number":
        assert knob.flag is not None
        return [knob.flag, str(value)]
    for option in knob.options:
        if option.value == value:
            return option.args
    raise ValueError(f"{knob.id}: no option {value!r}")


def command_args(
    picker: Picker, values: Mapping[str, Any], figure_data: str
) -> list[str]:
    """The options of the command for *values* (knob id -> value, the rest at
    their defaults) and the figure-to-data choice *figure_data*: the picker's
    knobs in order, then the choice's arguments, as the page concatenates
    them."""
    args: list[str] = []
    for knob in picker.knobs:
        args += knob_args(knob, values.get(knob.id, knob.default))
    [choice] = [c for c in picker.figure_data if c.id == figure_data]
    return args + choice.args


def _ordered_knobs(template: PipelineTemplate) -> list[Knob]:
    """The picked knobs: those the presets set first, in the presets' order
    (so a tier's command reads like the README's table), then the rest."""
    picked = [knob for knob in template.knobs if _pickable(knob)]
    first: list[str] = []
    for preset in template.presets:
        first += [k for k in preset.knob_values if k not in first]
    rank = {knob_id: index for index, knob_id in enumerate(first)}
    return sorted(picked, key=lambda knob: rank.get(knob.id, len(rank)))


def _figure_data_choices(template: PipelineTemplate) -> list[FigureDataChoice]:
    used = {preset.knob_values.get("figure_data_config") for preset in template.presets}
    configs = [c for c in template.recommended_configs if c.kind == "figure_data"]
    configs.sort(key=lambda config: config.path not in used)
    choices = [
        FigureDataChoice(
            id=NO_FIGURE_DATA,
            title="None: no figure reading",
            needs=(
                "The conversion only. It runs on this machine and sends nothing "
                "out; its models download from Hugging Face on the first run."
            ),
            path=None,
            url=None,
            args=[],
            evidence=[],
        )
    ]
    choices += [
        FigureDataChoice(
            id=config.id,
            title=config.title,
            needs=config.needs,
            path=config.path,
            url=repo_url(template.tag, config.path),
            args=list(config.flags),
            evidence=[evidence_link(template.tag, e) for e in config.evidence],
        )
        for config in configs
    ]
    return choices


def _preset_view(
    template: PipelineTemplate,
    preset: GpuPreset,
    knobs: list[PickerKnob],
    choices: list[FigureDataChoice],
) -> PresetView:
    values = {knob.id: knob.default for knob in knobs}
    figure_data = NO_FIGURE_DATA
    for knob_id, value in preset.knob_values.items():
        if knob_id in values:
            values[knob_id] = value
        elif knob_id == "figure_data_config":
            matches = [c.id for c in choices if c.path == value]
            if not matches:
                raise ValueError(
                    f"preset {preset.id}: {value} is no recommended config"
                )
            figure_data = matches[0]
        elif knob_id not in _FIGURE_DATA_KNOBS:
            raise ValueError(f"preset {preset.id}: knob {knob_id} is not on the page")
    if (
        preset.knob_values.get("figure_data", "off") != "off"
        and figure_data == NO_FIGURE_DATA
    ):
        raise ValueError(f"preset {preset.id}: a figure-data method without a config")
    measured = None
    if preset.measured is not None:
        run = preset.measured
        measured = MeasuredView(
            **run.model_dump(exclude={"evidence"}),
            evidence=[evidence_link(template.tag, e) for e in run.evidence],
        )
    return PresetView(
        id=preset.id,
        title=preset.title,
        min_gpu_gb=preset.min_gpu_gb,
        values=values,
        figure_data=figure_data,
        args=[],
        status=preset.status,
        tested_on_discrete_card=preset.tested_on_discrete_card,
        figure_data_note=preset.figure_data_note,
        measured=measured,
    )


def build_picker(template: PipelineTemplate) -> Picker:
    knobs = [_picker_knob(knob) for knob in _ordered_knobs(template)]
    choices = _figure_data_choices(template)
    presets = [_preset_view(template, p, knobs, choices) for p in template.presets]
    config_knob = next(
        (k for k in template.knobs if k.id == "figure_data_config"), None
    )
    picker = Picker(
        command=COMMAND,
        output=OUTPUT,
        knobs=knobs,
        figure_data=choices,
        presets=presets,
        config_note=config_knob.does if config_knob is not None else None,
    )
    for preset in picker.presets:
        preset.args = command_args(picker, preset.values, preset.figure_data)
    return picker


# --- release notes --------------------------------------------------------------


def notes_views(notes: Mapping[str, ReleaseNotes]) -> dict[str, NotesView]:
    """Each release's notes with links, and for every item the later items
    that resolve it: directly, or once it was carried as unsolved into the
    releases after it."""
    order = sorted(notes, key=version_key)
    resolvers: dict[str, list[NoteRef]] = {}
    for version in order:
        for item in notes[version].items:
            for ref in item.resolves:
                resolvers.setdefault(ref, []).append(
                    NoteRef(version=version, id=item.id)
                )
    unsolved = {v: {item.id for item in notes[v].unsolved} for v in order}

    def view(version: str, item: NoteItem, is_unsolved: bool) -> NoteView:
        index = order.index(version)
        resolved_by = resolvers.get(f"{version}:{item.id}", [])
        open_since = still_open_in = None
        if is_unsolved:
            last = index
            while not resolved_by and last + 1 < len(order):
                if item.id not in unsolved[order[last + 1]]:
                    break
                last += 1
                resolved_by = resolvers.get(f"{order[last]}:{item.id}", [])
            if not resolved_by and last == len(order) - 1:
                still_open_in = order[last]
            first = index
            while first > 0 and item.id in unsolved[order[first - 1]]:
                first -= 1
            open_since = order[first] if first < index else None
        tag = notes[version].tag
        return NoteView(
            id=item.id,
            text=item.text,
            steps=list(item.steps),
            evidence=[evidence_link(tag, e) for e in item.evidence],
            resolves=[
                NoteRef(version=ref.partition(":")[0], id=ref.partition(":")[2])
                for ref in item.resolves
            ],
            resolved_by=resolved_by,
            open_since=open_since,
            still_open_in=still_open_in,
        )

    return {
        version: NotesView(
            written=notes[version].written,
            headline=notes[version].headline,
            reconvert=notes[version].reconvert,
            faced=[view(version, item, False) for item in notes[version].faced],
            solved=[view(version, item, False) for item in notes[version].solved],
            unsolved=[view(version, item, True) for item in notes[version].unsolved],
        )
        for version in order
    }


# --- the showcase ---------------------------------------------------------------


@dataclass(frozen=True)
class ShowcaseFolder:
    """A folder of ``showcase/`` and how it was made; its numbers are read
    from its bundle's ``run.json``."""

    path: str
    title: str
    about: str
    commands: tuple[str, ...]
    viewer: bool = False
    reading: bool = False


SHOWCASE_FOLDERS = (
    ShowcaseFolder(
        "fast",
        "Fast",
        "The quickest: no vision-language model.",
        ("amir-batch paper.pdf --picture-description off --no-granite-vision-tables",),
    ),
    ShowcaseFolder(
        "figures-vlm",
        "Figure descriptions",
        "Adds a vision-language description of each figure.",
        ("amir-batch paper.pdf --no-granite-vision-tables",),
    ),
    ShowcaseFolder(
        "default",
        "The defaults",
        "What amir-batch does with no options.",
        ("amir-batch paper.pdf",),
        viewer=True,
    ),
    ShowcaseFolder(
        "figure-to-data/cloud",
        "Defaults, then figure to data (cloud)",
        "The default bundle, then the numbers behind its charts read through "
        "an API endpoint: the figure images go to OpenRouter.",
        (
            "amir-batch paper.pdf",
            "amir-figdata step <bundle> --config configs/figure-to-data/recommended-cloud.toml",
        ),
        viewer=True,
        reading=True,
    ),
    ShowcaseFolder(
        "figure-to-data/ollama",
        "Defaults, then figure to data (local)",
        "The default bundle, then the numbers behind its charts read on this "
        "machine by Gemma 4 26B (4-bit) in Ollama: nothing leaves the machine.",
        (
            "amir-batch paper.pdf",
            "amir-figdata step <bundle> --config configs/figure-to-data/recommended-local.toml",
        ),
        viewer=True,
        reading=True,
    ),
)
SHOWCASE_PAPER = Citation(
    authors="Safavi-Naini SAA et al.",
    title=(
        "Vision-Language and Large Language Model Performance in "
        "Gastroenterology: GPT, Claude, Llama, Phi, Mistral, Gemma, and "
        "Quantized Models"
    ),
    journal="npj Digital Medicine 8, 797 (2025)",
    doi="10.1038/s41746-025-02174-0",
    doi_url="https://doi.org/10.1038/s41746-025-02174-0",
    arxiv="arXiv:2409.00084",
    arxiv_url="https://arxiv.org/abs/2409.00084",
)
SHOWCASE_LICENCE = "CC BY-NC-ND 4.0"
SHOWCASE_LICENCE_URL = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
SHOWCASE_REDACTION = (
    "This copy omits page 2 of the manuscript (the author-details table) and "
    "has the two correspondence email addresses on pages 1 and 34 redacted, "
    "so it holds no one's email."
)


class _Read(BaseModel):
    """The fields used here of a file another program writes."""

    model_config = ConfigDict(extra="ignore")


class _RunEngine(_Read):
    release: str


class _RunTiming(_Read):
    duration_seconds: float


class _RunSummary(_Read):
    page_count: int
    pictures_extracted: int
    tables_extracted: int


class _RunEngineConfig(_Read):
    """``run.json`` -> ``engine_config``: the conversion settings the GPU
    tiers set, by their record name."""

    picture_description: str | None
    granite_vision_tables: bool


class _RunReading(_Read):
    method: str
    model: str | None = None
    seconds: float
    figures: dict[str, int]
    values: int
    cost_usd: float | None = None


class ShowcaseRun(_Read):
    """What a showcase card shows of its bundle's ``run.json``."""

    engine: _RunEngine
    timing: _RunTiming
    output_summary: _RunSummary
    engine_config: _RunEngineConfig
    figure_to_data: _RunReading | None = None


def _recorded(knob: Knob, value: Any) -> Any:
    """*value* of *knob* as ``run.json`` writes it."""
    for written in knob.recorded_values:
        if written.value == value:
            return written.recorded
    return value


def fitting_tier(
    template: PipelineTemplate,
    config: _RunEngineConfig,
    reading_method: str | None = None,
) -> GpuPreset | None:
    """The smallest GPU tier of *template* whose conversion settings are the
    ones *config* records. A reading on this machine (*reading_method*
    ``ollama``) also takes a tier that reads that way, its model needing
    the GPU too; a cloud or agent reading runs on its endpoint, so the
    figure-to-data settings are left out for it."""
    recorded = config.model_dump()
    knob_ids = sorted(
        {k for p in template.presets for k in p.knob_values} - _FIGURE_DATA_KNOBS
    )
    fields: dict[str, str] = {}
    for knob_id in knob_ids:
        path = template.knob(knob_id).record_path or ""
        field = path.removeprefix("engine_config.")
        if field == path or field not in recorded:
            raise ValueError(f"knob {knob_id}: the showcase does not read {path!r}")
        fields[knob_id] = field

    figure_data = template.knob("figure_data")

    def fits(preset: GpuPreset) -> bool:
        if reading_method in _LOCAL_READINGS and (
            preset.knob_values.get(figure_data.id, figure_data.default)
            != reading_method
        ):
            return False
        return all(
            recorded[fields[knob_id]]
            == _recorded(
                template.knob(knob_id),
                preset.knob_values.get(knob_id, template.knob(knob_id).default),
            )
            for knob_id in knob_ids
        )

    matches = [preset for preset in template.presets if fits(preset)]
    return min(matches, key=lambda preset: preset.min_gpu_gb, default=None)


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def _reading(record: _RunReading) -> ShowcaseReading:
    return ShowcaseReading(
        method=record.method,
        model=record.model,
        seconds=round(record.seconds),
        minutes=round(record.seconds / 60, 1),
        figures=sum(record.figures.values()),
        figures_read=record.figures.get("read", 0),
        values=record.values,
        cost_usd=record.cost_usd,
    )


def build_showcase(
    root: Path, templates: Mapping[str, PipelineTemplate]
) -> tuple[Showcase, dict[str, Path]]:
    """The showcase section from the bundles under *root*, and the viewers
    the site serves (site path -> source). A folder without ``run.json``
    (or, for a reading, without its ``figure_to_data`` block) is left out
    with a warning, as is a missing viewer."""
    latest = templates[max(templates, key=version_key)] if templates else None
    cards: list[ShowcaseCard] = []
    copies: dict[str, Path] = {}
    for folder in SHOWCASE_FOLDERS:
        bundle = root / folder.path / SHOWCASE_BUNDLE
        shown = f"{root.name}/{folder.path}/{SHOWCASE_BUNDLE}"
        if not (bundle / "run.json").is_file():
            _warn(f"{shown}/run.json is missing: the {folder.path} card is left out")
            continue
        run = ShowcaseRun.model_validate_json(
            (bundle / "run.json").read_text(encoding="utf-8")
        )
        if folder.reading and run.figure_to_data is None:
            _warn(
                f"{shown}/run.json has no figure_to_data block: "
                f"the {folder.path} card is left out"
            )
            continue
        template = next(
            (t for t in templates.values() if t.tag == run.engine.release), latest
        )
        tier = (
            fitting_tier(
                template,
                run.engine_config,
                run.figure_to_data.method if run.figure_to_data else None,
            )
            if template
            else None
        )
        viewer = viewer_mb = None
        if folder.viewer:
            source = bundle / SHOWCASE_VIEWER
            if source.is_file():
                viewer = f"showcase/{folder.path}/{SHOWCASE_VIEWER}"
                copies[viewer] = source
                viewer_mb = round(source.stat().st_size / 1e6, 1)
            else:
                _warn(f"{shown}/{SHOWCASE_VIEWER} is missing: no viewer link")
        seconds = run.timing.duration_seconds
        cards.append(
            ShowcaseCard(
                folder=folder.path,
                title=folder.title,
                about=folder.about,
                commands=list(folder.commands),
                release=run.engine.release,
                release_url=f"{REPO_URL}/tree/{run.engine.release}",
                tier=ShowcaseTier(
                    id=tier.id,
                    title=tier.title,
                    min_gpu_gb=tier.min_gpu_gb,
                    peak_gib=tier.measured.peak_gib if tier.measured else None,
                )
                if tier is not None
                else None,
                pages=run.output_summary.page_count,
                pictures=run.output_summary.pictures_extracted,
                tables=run.output_summary.tables_extracted,
                seconds=round(seconds),
                minutes=round(seconds / 60, 1),
                # run.json writes "off" as null.
                picture_description=run.engine_config.picture_description or "off",
                granite_vision_tables=run.engine_config.granite_vision_tables,
                reading=_reading(run.figure_to_data)
                if run.figure_to_data is not None
                else None,
                viewer=viewer,
                viewer_mb=viewer_mb,
                folder_url=f"{REPO_URL}/tree/{BRANCH}/showcase/{folder.path}/{SHOWCASE_BUNDLE}",
            )
        )
    showcase = Showcase(
        paper=SHOWCASE_PAPER,
        licence=SHOWCASE_LICENCE,
        licence_url=SHOWCASE_LICENCE_URL,
        licence_file_url=f"{REPO_URL}/blob/{BRANCH}/showcase/LICENSE",
        pdf_url=f"{REPO_URL}/blob/{BRANCH}/showcase/{SHOWCASE_BUNDLE}.pdf",
        readme_url=f"{REPO_URL}/blob/{BRANCH}/showcase/README.md",
        redaction=SHOWCASE_REDACTION,
        cards=cards,
    )
    return showcase, copies


# --- the site -------------------------------------------------------------------


def _changes(previous: PipelineTemplate, current: PipelineTemplate) -> Changes:
    lines: list[str] = []
    before = {step.key: step for step in previous.steps}
    after = {step.key: step for step in current.steps}
    lines += [f"step added: {after[k].title} ({k})" for k in after if k not in before]
    lines += [f"step gone: {before[k].title} ({k})" for k in before if k not in after]
    old_knobs = {knob.id for knob in previous.knobs}
    new_knobs = {knob.id for knob in current.knobs}
    lines += [f"knob added: {k}" for k in sorted(new_knobs - old_knobs)]
    lines += template_differences(previous, current)
    return Changes(previous=previous.version, lines=lines)


def _links(version: str, tag: str, template: PipelineTemplate | None) -> list[Link]:
    links = [Link(label=f"The code at {tag}", url=f"{REPO_URL}/tree/{tag}")]
    links.append(Link(label="How to run it (RUN.md)", url=repo_url(tag, "RUN.md")))
    if template is not None:
        links += [
            Link(
                label=f"Recommended config: {config.title}",
                url=repo_url(tag, config.path),
            )
            for config in template.recommended_configs
        ]
        links.append(
            Link(label="This template as JSON", url=f"pipelines/{version}.json")
        )
    if (RELEASE_SET / version).is_dir():
        links.append(
            Link(
                label=f"The release set converted by {version}",
                url=f"{REPO_URL}/tree/{BRANCH}/data/test/release-set/conversions/{version}",
            )
        )
    links.append(
        Link(label="These release notes as JSON", url=f"pipelines/{version}.notes.json")
    )
    links.append(Link(label="The repository", url=REPO_URL))
    return links


def load_all() -> tuple[dict[str, PipelineTemplate], dict[str, ReleaseNotes]]:
    templates = {
        v: t for v in release_versions() if (t := load_template(v)) is not None
    }
    notes = {v: n for v in notes_versions() if (n := load_notes(v)) is not None}
    return templates, notes


def build_site_data(
    templates: Mapping[str, PipelineTemplate],
    notes: Mapping[str, ReleaseNotes],
    showcase: Showcase | None = None,
) -> SiteData:
    versions = sorted(set(templates) | set(notes), key=version_key, reverse=True)
    if not versions:
        raise SystemExit("no pipeline template and no release notes to show")
    latest_template = templates[max(templates, key=version_key)] if templates else None
    views = notes_views(notes)
    framed = sorted(templates, key=version_key)
    entries: list[VersionView] = []
    for version in versions:
        template, note = templates.get(version), notes.get(version)
        meta = template or note
        assert meta is not None
        titles_from = template or latest_template
        codes: dict[str, list[Link]] = {}
        changes = None
        if template is not None:
            items = [*template.steps, *template.knobs, *template.constants]
            for item in items:
                if item.code is not None and item.code not in codes:
                    codes[item.code] = code_links(template.tag, item.code)
            index = framed.index(version)
            if index:
                changes = _changes(templates[framed[index - 1]], template)
        entries.append(
            VersionView(
                version=version,
                tag=meta.tag,
                date=meta.date,
                docling_base=meta.docling_base,
                headline=note.headline if note is not None else None,
                tag_url=f"{REPO_URL}/tree/{meta.tag}",
                template=template is not None,
                notes=views.get(version),
                links=_links(version, meta.tag, template),
                code_links=codes,
                step_titles={s.key: s.title for s in titles_from.steps}
                if titles_from
                else {},
                not_drawn=NOT_DRAWN,
                picker=build_picker(template) if template is not None else None,
                changes=changes,
            )
        )
    return SiteData(
        repo=REPO_URL,
        branch=BRANCH,
        latest=versions[0],
        versions=entries,
        showcase=showcase,
    )


def _embedded(data: Any) -> str:
    """*data* as JSON that cannot close its ``<script>`` element."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _pretty(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def render_page(
    site: SiteData,
    templates: Mapping[str, PipelineTemplate],
    notes: Mapping[str, ReleaseNotes],
) -> str:
    page = (SOURCES / "page.html").read_text(encoding="utf-8")
    parts = {
        "{{css}}": (SOURCES / "site.css").read_text(encoding="utf-8").strip(),
        "{{js}}": (SOURCES / "site.js").read_text(encoding="utf-8").strip(),
        "{{site_data}}": _embedded(site.model_dump(mode="json")),
        "{{templates}}": _embedded(
            {v: t.model_dump(mode="json") for v, t in templates.items()}
        ),
        "{{notes}}": _embedded(
            {v: n.model_dump(mode="json") for v, n in notes.items()}
        ),
    }
    for placeholder, text in parts.items():
        if page.count(placeholder) != 1:
            raise ValueError(f"page.html must hold {placeholder} once")
        page = page.replace(placeholder, text)
    return page


def site_schema() -> dict[str, Any]:
    _, schema = models_json_schema(
        [
            (PipelineTemplate, "validation"),
            (ReleaseNotes, "validation"),
            (SiteIndex, "validation"),
        ],
        title="extrct_docling pipeline site",
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "description": (
            "pipelines/<version>.json is a PipelineTemplate, "
            "pipelines/<version>.notes.json a ReleaseNotes, pipelines/index.json "
            "a SiteIndex."
        ),
        "anyOf": [
            {"$ref": "#/$defs/PipelineTemplate"},
            {"$ref": "#/$defs/ReleaseNotes"},
            {"$ref": "#/$defs/SiteIndex"},
        ],
        **schema,
    }


@dataclass(frozen=True)
class SiteFiles:
    """Every file of ``website/``, by its path there: the ones written
    (-> text) and the ones copied (-> source)."""

    texts: dict[str, str]
    copies: dict[str, Path]

    @property
    def names(self) -> set[str]:
        return set(self.texts) | set(self.copies)


def build(showcase_root: Path = SHOWCASE) -> SiteFiles:
    templates, notes = load_all()
    showcase, copies = build_showcase(showcase_root, templates)
    site = build_site_data(templates, notes, showcase)
    files = {"index.html": render_page(site, templates, notes)}
    size = len(files["index.html"].encode("utf-8"))
    if size > MAX_PAGE_BYTES:
        raise SystemExit(f"website/index.html would be {size:,} bytes, over 5 MB")
    index = SiteIndex(
        repo=REPO_URL,
        latest=site.latest,
        versions=[
            IndexEntry(
                version=view.version,
                tag=view.tag,
                date=view.date,
                headline=view.headline,
                template=f"{view.version}.json" if view.template else None,
                notes=f"{view.version}.notes.json" if view.notes else None,
            )
            for view in site.versions
        ],
    )
    files["pipelines/index.json"] = _pretty(index.model_dump(mode="json"))
    files["pipelines/schema.json"] = _pretty(site_schema())
    for version, template in templates.items():
        files[f"pipelines/{version}.json"] = template_json(template)
    for version, note in notes.items():
        files[f"pipelines/{version}.notes.json"] = _pretty(note.model_dump(mode="json"))
    return SiteFiles(texts=files, copies=copies)


def _on_disk(root: Path) -> set[str]:
    if not root.is_dir():
        return set()
    return {
        path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
    }


def _same_bytes(source: Path, target: Path) -> bool:
    return (
        target.is_file()
        and target.stat().st_size == source.stat().st_size
        and target.read_bytes() == source.read_bytes()
    )


def stale(files: SiteFiles, root: Path = SITE) -> list[str]:
    """The files of *root* that differ from *files* (a copy from its
    source), are missing or are left over."""
    found = [
        name
        for name, text in files.texts.items()
        if not (root / name).is_file()
        or (root / name).read_text(encoding="utf-8") != text
    ]
    found += [
        name
        for name, source in files.copies.items()
        if not _same_bytes(source, root / name)
    ]
    return sorted(found) + sorted(_on_disk(root) - files.names)


def main(
    argv: list[str] | None = None,
    site_root: Path = SITE,
    showcase_root: Path = SHOWCASE,
) -> int:
    parser = argparse.ArgumentParser(description="Build the pipeline site in website/.")
    parser.add_argument(
        "--check", action="store_true", help="exit 1 when website/ is stale"
    )
    args = parser.parse_args(argv)
    files = build(showcase_root)
    differing = stale(files, site_root)
    if args.check:
        for name in differing:
            print(f"website/{name}: stale")
        print("website/: " + ("stale; run build_site.py" if differing else "current"))
        return 1 if differing else 0
    for name in sorted(_on_disk(site_root) - files.names):
        target = site_root / name
        target.unlink()
        print(f"website/{name}: removed")
        folder = target.parent
        while folder != site_root and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    for name, text in files.texts.items():
        target = site_root / name
        if target.is_file() and target.read_text(encoding="utf-8") == text:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"website/{name}: written ({len(text.encode('utf-8')):,} bytes)")
    for name, source in files.copies.items():
        target = site_root / name
        if _same_bytes(source, target):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        print(f"website/{name}: copied ({target.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
