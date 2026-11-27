# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Output schemas for the Amir Engine wrappers."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from docling.datamodel.base_models import ConversionStatus
from docling.engines.export_check import BundleCheck
from docling.engines.structure import DocumentStructure, QualityReport


class SourceKind(str, Enum):
    """Where the input document came from."""

    LOCAL_PATH = "local_path"
    URL = "url"
    STREAM = "stream"


class PageSummary(BaseModel):
    """Minimal per-page summary for downstream tooling and previews."""

    page_no: int = Field(..., ge=1, description="1-indexed page number.")
    width: float | None = Field(None, description="Page width in points, if known.")
    height: float | None = Field(None, description="Page height in points, if known.")
    cluster_count: int = Field(
        0, ge=0, description="Number of layout clusters detected on the page."
    )


class PdfEngineError(BaseModel):
    """One error item surfaced by the pipeline (component + message)."""

    component: str
    message: str


class RelatedDocument(BaseModel):
    """Another PDF this one belongs with, as recorded in ``run.json``: the
    manuscript of a supplement, or a supplement of a manuscript."""

    role: Literal["manuscript", "supplement"]
    file_name: str
    file_size_bytes: int | None = None
    binary_hash: str | None = Field(
        None, description="Docling's SHA-256 of the file (``source.binary_hash``)."
    )
    bundle: str | None = Field(
        None, description="Name of its bundle folder, next to this one."
    )
    pairing: str | None = Field(
        None, description="How the two were paired, e.g. ``file-name``."
    )


class PdfConversionOutput(BaseModel):
    """Result of :meth:`PdfEngine.convert` — a typed snapshot of the conversion.

    The full :class:`docling.datamodel.document.ConversionResult` is referenced
    via :attr:`raw` so callers can drop down to upstream APIs when needed.
    """

    model_config = {"arbitrary_types_allowed": True}

    status: ConversionStatus
    source: str = Field(..., description="String form of the input (path or URL).")
    source_kind: SourceKind
    page_count: int = Field(0, ge=0)
    pages: list[PageSummary] = Field(default_factory=list)
    errors: list[PdfEngineError] = Field(default_factory=list)
    markdown: str | None = Field(
        None,
        description=(
            "Primary markdown export. When ``save_artifacts=True`` and "
            "``link_images=True`` (defaults), image placeholders are replaced "
            "with relative ``![](images/picture_NNN.png)`` references so the "
            "file renders in any markdown viewer."
        ),
    )
    markdown_path: Path | None = Field(
        None,
        description="Path to ``<stem>.md``, the primary markdown, when written.",
    )
    markdown_embedded_path: Path | None = Field(
        None,
        description=(
            "Path to ``<stem>.embedded.md`` — a second, standalone markdown "
            "file with images inlined as base64 data URIs. Written when "
            "``embed_images=True``."
        ),
    )
    html_path: Path | None = Field(
        None,
        description=(
            "Path to ``<stem>.html`` — the manuscript as one standalone HTML "
            "page (images inlined) whose blocks carry ``data-self-ref`` / "
            "``data-page`` / ``data-bbox``, with a JSON manifest of figures, "
            "tables, chunks and run metadata. Written when ``embed_images=True``."
        ),
    )
    output_dir: Path | None = Field(
        None,
        description="Directory where artifacts (markdown, json) were saved, if any.",
    )
    document_json: Path | None = Field(
        None,
        description="Path to the saved DoclingDocument JSON, when artifacts were written.",
    )
    nodes_jsonl: Path | None = Field(
        None,
        description="Path to the per-node JSONL, when artifacts were written.",
    )
    chunks_jsonl: Path | None = Field(
        None,
        description="Path to the HybridChunker chunks JSONL, when chunking ran.",
    )
    tables_jsonl: Path | None = Field(
        None,
        description="Path to ``tables.jsonl`` — one row per TableItem (markdown + html + flat cells with spans + caption + image_path).",
    )
    figures_jsonl: Path | None = Field(
        None,
        description="Path to ``figures.jsonl`` — one row per PictureItem (caption_text + figure_type + vlm_caption + generic_classifier_label + image_path).",
    )
    run_json: Path | None = Field(
        None,
        description="Path to the run snapshot (env, timing, config, models).",
    )
    picture_images: list[Path] = Field(
        default_factory=list,
        description="Paths to extracted figure images.",
    )
    table_images: list[Path] = Field(
        default_factory=list,
        description="Paths to extracted table images.",
    )
    preview_html: Path | None = Field(
        None,
        description="Path to the HTML bounding-box viewer, when rendered.",
    )
    preview_html_embedded: Path | None = Field(
        None,
        description=(
            "Path to ``preview.embedded.html`` — the same viewer with all "
            "images inlined as data URIs (written when ``embed_images=True``)."
        ),
    )
    check_json: Path | None = Field(
        None,
        description=(
            "Path to ``check.json`` — the bundle self-check "
            "(:func:`~docling.engines.export_check.check_bundle`)."
        ),
    )
    check: BundleCheck | None = Field(
        None,
        description="The bundle self-check written to ``check_json``.",
    )
    structure: DocumentStructure | None = Field(
        None,
        description=(
            "Outline, per-element roles and links, and relabelled items "
            "(:func:`~docling.engines.structure.structure_document`)."
        ),
    )
    structure_json: Path | None = Field(
        None, description="Path to ``structure.json``, when artifacts were written."
    )
    quality: QualityReport | None = Field(
        None,
        description=(
            "Label counts and warnings (``run.json`` → ``quality``); a "
            "blocking warning also sets ``status`` to PARTIAL_SUCCESS and "
            "adds a ``quality`` error."
        ),
    )
    # `raw` is not part of the serialisable schema — it carries the underlying
    # ConversionResult so callers can drop down to upstream APIs.
    raw: object | None = Field(default=None, exclude=True, repr=False)

    @property
    def succeeded(self) -> bool:
        return self.status in {
            ConversionStatus.SUCCESS,
            ConversionStatus.PARTIAL_SUCCESS,
        }

    def kind(self) -> Literal["pdf"]:
        return "pdf"


ProvenancePhase = Literal["read", "page", "figures", "cleanup", "write", "figure_data"]
ProvenanceOwner = Literal["docling", "docling_patched", "amir_engine"]
ProvenanceState = Literal["ran", "skipped", "not_recorded"]


class ProvenanceStep(BaseModel):
    """One step a PDF went through, as its bundle's files record it
    (:mod:`docling.engines.provenance`)."""

    key: str = Field(
        ..., description="Stable id of the step, e.g. ``table_structure``."
    )
    phase: ProvenancePhase
    title: str
    does: str = Field(..., description="What the step does, in one plain sentence.")
    owner: ProvenanceOwner = Field(
        ...,
        description=(
            "``docling``: upstream Docling, unchanged; ``docling_patched``: "
            "Docling's step as this fork changed it (``patch``); "
            "``amir_engine``: this fork's own code."
        ),
    )
    patch: str | None = Field(None, description="What this fork changed in the step.")
    code: str | None = Field(None, description="Where the step's code lives.")
    state: ProvenanceState = "ran"
    reason: str | None = Field(
        None, description="Why the step was skipped or is not recorded."
    )
    model: str | None = Field(None, description="Model the step ran (repo id).")
    settings: dict[str, str] = Field(
        default_factory=dict, description="The step's key settings, as shown."
    )
    recorded: dict[str, Any] = Field(
        default_factory=dict,
        description="What run.json / check.json / structure.json record for the step.",
    )
    outcome: list[str] = Field(default_factory=list, description="Short facts.")
    errors: list[str] = Field(
        default_factory=list, description="Errors run.json records for the step."
    )


class BundleProvenance(BaseModel):
    """Every step of a bundle in execution order, with the facts of the
    run: what ``provenance.html`` shows and embeds as JSON."""

    schema_version: str = "extrct.provenance/1"
    bundle: str
    file_name: str | None = None
    pages: int | None = None
    sha256: str | None = Field(
        None, description="``run.json`` → ``source.binary_hash``."
    )
    document_role: str | None = None
    converted_from: str | None = Field(
        None, description="File the PDF was made from, when it is not the input."
    )
    engine: dict[str, Any] = Field(
        default_factory=dict, description="``run.json`` → ``engine``."
    )
    started_at: str | None = None
    duration_seconds: float | None = Field(
        None, description="Of the Docling conversion only (``run.json`` → ``timing``)."
    )
    status: str | None = None
    check_ok: bool | None = None
    issue_codes: dict[str, int] = Field(
        default_factory=dict, description="``check.json`` issues per check."
    )
    errors: list[str] = Field(default_factory=list)
    steps: list[ProvenanceStep] = Field(default_factory=list)
    not_recorded: list[str] = Field(
        default_factory=list, description="What the bundle's files do not tell."
    )
    configuration: ConfigOverlay | None = Field(
        None,
        description=(
            "Every knob against the template of the release that converted "
            "it (:mod:`docling.engines.pipeline_template.overlay`)."
        ),
    )
    configuration_error: str | None = Field(
        None, description="Why the configuration could not be drawn."
    )


# --- pipeline template (docling.engines.pipeline_template) --------------------

PIPELINE_TEMPLATE_SCHEMA = "extrct.pipeline-template/1"
PIPELINE_CATALOGUE_SCHEMA = "extrct.pipeline-catalogue/1"
RELEASE_NOTES_SCHEMA = "extrct.release-notes/1"

# frozen_at_release: written in the release commit; from_tag_code: generated
# later from code identical to the tag; reconstructed: rebuilt from an older
# tag's code; live: built from the code that is running.
TemplateOrigin = Literal["frozen_at_release", "from_tag_code", "reconstructed", "live"]
KnobExposure = Literal[
    "cli", "engine_kwarg", "docling_option", "figure_data_config", "constant"
]
StepDefaultState = Literal["ran", "skipped", "optional"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PipelinePhase(_Strict):
    key: ProvenancePhase
    title: str
    subtitle: str


class OwnerStyle(_Strict):
    label: str
    color: str = Field(..., pattern=r"^#[0-9a-f]{6}$")


class Evidence(_Strict):
    """Where a claim is shown: a repository-relative ``path`` or a ``url``."""

    label: str
    path: str | None = None
    url: str | None = None

    @model_validator(mode="after")
    def _one_target(self) -> Evidence:
        if (self.path is None) == (self.url is None):
            raise ValueError("evidence names exactly one of path and url")
        return self


class ModelRef(_Strict):
    """A model a step runs. ``record_path`` is where its record is: a dotted
    ``run.json`` path, or ``figure_data.<method>.model`` in the template's
    ``hidden_defaults`` for the figure-to-data step."""

    role: str
    name: str | None = None
    repo_id: str | None = None
    revision: str | None = None
    record_path: str | None = None


class Condition(_Strict):
    """A knob's value: ``eq`` / ``ne`` *value*, or ``in`` the list *value*."""

    knob: str
    op: Literal["eq", "ne", "in"]
    value: Any

    def holds(self, current: Any) -> bool:
        if self.op == "eq":
            return current == self.value
        if self.op == "ne":
            return current != self.value
        return current in self.value


class PipelineStep(_Strict):
    """A step of the pipeline as a release runs it."""

    key: str
    phase: ProvenancePhase
    title: str
    owner: ProvenanceOwner
    code: str | None = None
    does: str
    patch: str | None = Field(None, description="What this fork changed in it.")
    since: str | None = Field(
        None,
        description="First release of this fork that ran it; None: Docling's own.",
    )
    models: list[ModelRef] = Field(default_factory=list)
    runs_when: list[Condition] = Field(
        default_factory=list,
        description="It runs when any of these holds; empty: whenever it is reached.",
    )
    default_state: StepDefaultState = Field(
        "ran",
        description=(
            "Under the defaults: ``ran``, ``skipped`` (off unless turned on) or "
            "``optional`` (only on request: a step or a converter of its own)."
        ),
    )
    knobs: list[str] = Field(
        default_factory=list, description="Ids of the knobs of the step."
    )


class KnobCli(_Strict):
    app: str = "amir-batch"
    flag: str
    off_flag: str | None = None


class RecordedValue(_Strict):
    """How a value of a knob is written at its ``record_path`` when it is
    not written as itself (``figure_types`` true: the model's repo id)."""

    value: Any
    recorded: Any


class Knob(_Strict):
    """A setting of the pipeline: where it is set, where run.json records
    it, its default and the other records it changes."""

    id: str
    title: str
    does: str
    step: str | None = None
    code: str | None = None
    since: str | None = None
    exposure: KnobExposure
    cli: KnobCli | None = None
    engine_kwarg: str | None = Field(
        None, description="The ``PdfEngine`` keyword argument that sets it."
    )
    config_key: str | None = Field(
        None, description="Its key in a figure-to-data step config (TOML)."
    )
    option_field: str | None = Field(
        None,
        description=(
            "The ``FigureDataOptions`` field it sets, recorded in "
            "``figure-to-data/runs/<run>.json`` -> ``options``."
        ),
    )
    record_path: str | None = Field(
        None, description="Dotted ``run.json`` path of its value; None: not recorded."
    )
    recorded_when: list[Condition] = Field(
        default_factory=list,
        description="``record_path`` holds its value when any of these holds; empty: always.",
    )
    recorded_values: list[RecordedValue] = Field(default_factory=list)
    type: str | None = None
    default: Any = None
    choices: list[Any] | None = None
    implies: list[str] = Field(
        default_factory=list,
        description="Prefixes of the other run.json paths a change of it changes.",
    )

    @property
    def shapes_output(self) -> bool:
        """Whether it changes what a bundle or a reading holds (not only where
        it goes, or whether it is made again)."""
        return any(
            value is not None
            for value in (
                self.record_path,
                self.engine_kwarg,
                self.config_key,
                self.option_field,
            )
        )


class PipelineConstant(_Strict):
    """A value in the code that shapes the output and no option sets."""

    id: str
    title: str
    does: str
    step: str | None = None
    code: str = Field(..., description="``<file>:<name>`` where it is.")
    symbol: str | None = Field(
        None,
        description=(
            "``<module>:<NAME>`` the value is read from when the template is "
            "built; None: a literal inside a function, ``value`` copied from it."
        ),
    )
    value: Any = None
    record_path: str | None = None
    since: str | None = None


class HiddenDefaults(_Strict):
    """What run.json records under the defaults, beyond the knobs."""

    engine_config: dict[str, Any] = Field(
        ...,
        description="``run.json`` -> ``engine_config`` of a default ``amir-batch``.",
    )
    pipeline_options: dict[str, Any] = Field(
        ..., description="``run.json`` -> ``pipeline_options`` of a default run."
    )
    figure_data: dict[str, dict[str, Any]] = Field(
        ..., description="``FigureDataOptions`` of each method, at its defaults."
    )
    unordered_paths: list[str] = Field(
        default_factory=list,
        description=(
            "Lists that are sets in the code, sorted here; run.json writes "
            "them in any order, so compare them as sets."
        ),
    )


class MeasuredRun(_Strict):
    """What a preset was measured at; the peak and the time come from
    different runs, each named with its own date or release."""

    peak_gib: float = Field(..., description="GPU memory of the conversion process.")
    peak_measured: str = Field(..., description="When and on what code.")
    machine: str
    minutes: float
    minutes_release: str
    minutes_note: str | None = None
    pages: int
    evidence: list[Evidence] = Field(default_factory=list)


class GpuPreset(_Strict):
    """A configuration for a GPU size, with what was measured for it."""

    id: str
    title: str
    min_gpu_gb: int
    knob_values: dict[str, Any] = Field(
        ..., description="Knob id -> value (as on the command line)."
    )
    flags: list[str] = Field(..., description="``amir-batch`` options it adds.")
    measured: MeasuredRun | None = None
    status: Literal["measured", "untested"]
    tested_on_discrete_card: bool = False
    figure_data_note: str | None = None


class RecommendedConfig(_Strict):
    id: str
    title: str
    kind: Literal["figure_data"]
    path: str = Field(..., description="Repository-relative path of the config.")
    flags: list[str] = Field(..., description="``amir-batch`` options that use it.")
    needs: str
    evidence: list[Evidence] = Field(default_factory=list)


class PipelineCatalogue(_Strict):
    """The hand-written part of a pipeline template
    (``pipeline_template/catalogue.json``): prose, owners, where each knob
    is set and recorded. Defaults, choices, models and constants' values
    come from the code when the template is built."""

    schema_version: Literal["extrct.pipeline-catalogue/1"] = PIPELINE_CATALOGUE_SCHEMA
    phases: list[PipelinePhase]
    owners: dict[ProvenanceOwner, OwnerStyle]
    steps: list[PipelineStep]
    knobs: list[Knob]
    constants: list[PipelineConstant]
    presets: list[GpuPreset]
    recommended_configs: list[RecommendedConfig]


class PipelineTemplate(_Strict):
    """Every step, knob, default and constant of one release's pipeline
    (``extrct.pipeline-template/1``): frozen per release under
    ``pipeline_template/releases/``, or built live from the running code."""

    schema_version: Literal["extrct.pipeline-template/1"] = PIPELINE_TEMPLATE_SCHEMA
    version: str
    tag: str
    date: str
    docling_base: str
    packages: dict[str, str | None] = Field(
        ..., description="Versions of the packages that shape the output."
    )
    origin: TemplateOrigin
    origin_note: str
    git_commit: str | None = Field(None, description="Live templates only.")
    phases: list[PipelinePhase]
    owners: dict[ProvenanceOwner, OwnerStyle]
    steps: list[PipelineStep]
    knobs: list[Knob]
    hidden_defaults: HiddenDefaults
    constants: list[PipelineConstant]
    presets: list[GpuPreset]
    recommended_configs: list[RecommendedConfig]

    def knob(self, knob_id: str) -> Knob:
        for knob in self.knobs:
            if knob.id == knob_id:
                return knob
        raise KeyError(f"{self.version}: no knob {knob_id!r}")

    def step(self, key: str) -> PipelineStep:
        for step in self.steps:
            if step.key == key:
                return step
        raise KeyError(f"{self.version}: no step {key!r}")


class NoteItem(_Strict):
    """One item of release notes. ``steps`` are step keys of the catalogue;
    ``resolves`` names earlier items as ``<version>:<id>``."""

    id: str
    text: str
    steps: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    resolves: list[str] = Field(default_factory=list)


class ReleaseNotes(_Strict):
    """What a release faced, solved and left unsolved
    (``pipeline_template/notes/<version>.json``, editorial)."""

    schema_version: Literal["extrct.release-notes/1"] = RELEASE_NOTES_SCHEMA
    version: str
    tag: str
    date: str
    docling_base: str
    written: str
    headline: str
    faced: list[NoteItem] = Field(default_factory=list)
    solved: list[NoteItem] = Field(default_factory=list)
    unsolved: list[NoteItem] = Field(default_factory=list)
    reconvert: str | None = None

    @property
    def items(self) -> list[NoteItem]:
        return [*self.faced, *self.solved, *self.unsolved]


class OneTimeFix(_Strict):
    """A change made to finished bundles after their conversion, shown as a
    dated step of its own (``<output root>/one-time-fixes.json``)."""

    key: str
    date: str
    title: str
    does: str
    why: str
    settings: dict[str, Any] = Field(default_factory=dict)
    outcome: list[str] = Field(default_factory=list)
    bundles: list[str] = Field(default_factory=list)
    engine_version: str = Field(..., description="The release whose code made it.")


class OverlayTemplate(_Strict):
    """The template a bundle is compared with: that of the release that
    converted it (``origin``), or none (``origin`` None, ``note`` says so)."""

    version: str | None
    origin: TemplateOrigin | None = None
    note: str = ""


OverlayKnobState = Literal["default", "changed", "not_recorded", "not_used", "unknown"]


class OverlayKnob(_Strict):
    id: str
    title: str = ""
    step: str | None = None
    effective: Any = None
    default: Any = None
    changed: bool = False
    recorded: bool = Field(..., description="Whether run.json records its value.")
    exposure: KnobExposure
    implied_by: str | None = Field(
        None, description="The knob whose change set this value."
    )
    state: OverlayKnobState = Field(
        "default",
        description=(
            "``unknown``: recorded, but no template gives the default; "
            "``not_used``: recorded only while another knob's condition holds."
        ),
    )
    note: str | None = None

    @property
    def hidden_default(self) -> bool:
        """A default no option shows: Docling's own, or the code's."""
        return self.exposure in ("docling_option", "constant") and not self.changed


class OverlayHiddenChange(_Strict):
    path: str
    effective: Any = None
    default: Any = None
    implied_by: str | None = None


class OverlayReproduce(_Strict):
    command: str
    python: str | None = None
    checkout: str | None = None
    notes: list[str] = Field(default_factory=list)


class ConfigOverlay(_Strict):
    """A bundle's configuration against its release's template: every knob
    with its effective value and default, the recorded values beyond the
    knobs that differ from the template, and how to run it again."""

    template: OverlayTemplate
    knobs: list[OverlayKnob] = Field(default_factory=list)
    hidden_changes: list[OverlayHiddenChange] = Field(default_factory=list)
    reproduce: OverlayReproduce

    def knob(self, knob_id: str) -> OverlayKnob:
        for knob in self.knobs:
            if knob.id == knob_id:
                return knob
        raise KeyError(knob_id)


# --- the page of an output root (docling.engines.pipeline_template.set_page) --

SET_PROVENANCE_SCHEMA = "extrct.set-provenance/1"


class SetDrawer(_Strict):
    """The code that drew the page, and whether it is a tagged release."""

    version: str
    release: str | None = None
    git_commit: str | None = None
    git_dirty: bool | None = None
    note: str


class SetRelease(_Strict):
    """The bundles one release converted."""

    version: str | None
    release: str | None = None
    commits: list[str] = Field(default_factory=list)
    dirty: int = Field(0, description="Bundles converted with uncommitted changes.")
    template: str | None = Field(
        None, description="Origin of its template; None: no template."
    )
    bundles: list[str] = Field(default_factory=list)
    pages: int = 0
    first: str | None = Field(None, description="Earliest conversion (UTC).")
    last: str | None = None
    statuses: dict[str, int] = Field(default_factory=dict)


class SetStepCount(_Strict):
    """A step of the page's template with what the bundles record of it."""

    key: str
    phase: ProvenancePhase
    title: str
    owner: ProvenanceOwner
    default_state: StepDefaultState
    ran: int = 0
    skipped: int = 0
    not_recorded: int = 0
    not_run: int = Field(
        0, description="Bundles without the step that runs only on request."
    )
    by_release: dict[str, dict[str, int]] = Field(default_factory=dict)


class SetValueCount(_Strict):
    value: Any = None
    count: int


class SetKnobValues(_Strict):
    """One knob over the bundles: the values they record and how often."""

    id: str
    title: str
    exposure: KnobExposure
    step: str | None = None
    values: list[SetValueCount] = Field(default_factory=list)
    defaults: dict[str, Any] = Field(
        default_factory=dict, description="Release -> its template's default."
    )
    changed: int = Field(0, description="Bundles where it differs from the default.")
    not_recorded: int = 0
    not_used: int = 0
    hidden_default: bool = False


class SetChecks(_Strict):
    bundles: int = 0
    ok: int = 0
    with_issues: int = 0
    missing: int = 0
    issue_codes: dict[str, int] = Field(
        default_factory=dict, description="Bundles with an issue of each check."
    )
    checked_by: dict[str, int] = Field(default_factory=dict)


class SetAccount(_Strict):
    """A Claude Code login by its folder's name, never its path or email."""

    label: str
    auth_method: str | None = None


class SetReadingRoute(_Strict):
    """The figure-to-data runs of one route (method, backend, model, effort,
    login) over the bundles; figures counted from each bundle's latest run."""

    method: str
    backend: str | None = None
    model: str | None = None
    effort: str | None = None
    accounts: list[SetAccount] = Field(default_factory=list)
    step_version: str | None = None
    first: str | None = Field(None, description="First run started (local time).")
    last: str | None = None
    runs: int = 0
    bundles: list[str] = Field(default_factory=list)
    embedded_in: int = Field(0, description="Bundles whose exports hold it now.")
    carried_over: int = Field(
        0, description="Of those, read before the bundle was converted."
    )
    figures: dict[str, int] = Field(default_factory=dict)
    values: int = 0
    cost_usd: float | None = None
    stopped: int = Field(0, description="Bundles whose latest run a limit stopped.")
    stop_reasons: list[str] = Field(default_factory=list)
    resumed: int = 0


class SetBundle(_Strict):
    name: str
    version: str | None = None
    pages: int | None = None
    status: str | None = None
    check_ok: bool | None = None
    changed: list[str] = Field(
        default_factory=list, description="Knobs it changed from its defaults."
    )
    reading: str | None = Field(None, description="The reading its exports hold.")
    provenance: bool = Field(False, description="Whether it has provenance.html.")


class SetProvenance(_Strict):
    """What made the bundles of one output root and what was done to them
    since: the page ``pipeline_extrct_docling-<version>.html`` shows it and
    embeds it as JSON (``extrct-set-provenance``)."""

    schema_version: Literal["extrct.set-provenance/1"] = SET_PROVENANCE_SCHEMA
    folder: str
    version: str | None = Field(
        ..., description="The newest release whose code touched the set."
    )
    touched_by: dict[str, list[str]] = Field(
        default_factory=dict,
        description="conversion / check / one_time_fix -> the releases.",
    )
    drawn_by: SetDrawer
    template: OverlayTemplate
    site_url: str
    releases: list[SetRelease] = Field(default_factory=list)
    steps: list[SetStepCount] = Field(default_factory=list)
    one_time_fixes: list[OneTimeFix] = Field(default_factory=list)
    settings: list[SetKnobValues] = Field(default_factory=list)
    checks: SetChecks = Field(default_factory=SetChecks)
    readings: list[SetReadingRoute] = Field(default_factory=list)
    unsolved: list[NoteItem] = Field(default_factory=list)
    bundles: list[SetBundle] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


# Defined before the overlay it holds.
BundleProvenance.model_rebuild()
