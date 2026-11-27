# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The pipeline template of a release (``extrct.pipeline-template/1``).

One template per release holds every step, knob, default and constant of
the pipeline. It is made of two parts:

- the catalogue (``catalogue.json``, hand-written): phases, owners, the
  prose of each step, where each knob is set and where ``run.json`` records
  it, the GPU presets and the recommended configs;
- the values, from the code: defaults from ``PdfEngine.__init__``'s
  signature and ``amir-batch``'s options, choices from their types, and
  ``hidden_defaults`` from :func:`~docling.engines.pdf_engine.build_engine_config`
  and :func:`~docling.engines.pdf_engine.build_pipeline_options`, which the
  engine itself calls. Nothing is converted, no model is loaded.

``releases/<version>.json`` is a release's template, frozen in its release
commit and never edited after the tag; :func:`live_template` is built from
the running code (the current release plus unreleased changes). Release
notes are ``notes/<version>.json``. :func:`template_for` gives the template
of the release that wrote a bundle.

The engine modules are imported inside the functions: ``provenance`` reads
the catalogue at import time, and ``pdf_engine`` imports ``provenance``.
"""

from __future__ import annotations

import datetime as dt
import functools
import inspect
import json
import types
import typing
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version as installed_version
from importlib.resources import files
from pathlib import Path, PurePath
from typing import TYPE_CHECKING, Any, Literal, cast

from docling.engines.run_snapshot import ENGINE_NAME, ENGINE_VERSION, engine_provenance
from docling.engines.schemas import (
    Condition,
    HiddenDefaults,
    Knob,
    ModelRef,
    PipelineCatalogue,
    PipelineConstant,
    PipelineStep,
    PipelineTemplate,
    RecordedValue,
    ReleaseNotes,
    TemplateOrigin,
)

if TYPE_CHECKING:
    # importlib.resources.abc from Python 3.11 on.
    from importlib.abc import Traversable

CATALOGUE_FILENAME = "catalogue.json"
RELEASES_DIRNAME = "releases"
NOTES_DIRNAME = "notes"
CLI_APP = "amir-batch"
# The packages whose versions shape a bundle (run.json -> environment).
TEMPLATE_PACKAGES = (
    "docling-slim",
    "docling-core",
    "docling-ibm-models",
    "docling-parse",
    "pypdfium2",
    "torch",
    "transformers",
    "open-clip-torch",
    "onnxruntime",
    "onnxruntime-gpu",
    "rapidocr",
)
# The command line's word for an engine argument of None.
_OFF = "off"
_ABSENT = object()
_COMPARED_KNOB_FIELDS = frozenset({"default", "record_path", "recorded_values"})
_WIDTH = 100
_PACKAGE = "docling.engines.pipeline_template"


# --- loading ------------------------------------------------------------------


def _data(*parts: str) -> Traversable:
    found = files(_PACKAGE)
    for part in parts:
        found = found / part
    return found


@functools.cache
def load_catalogue() -> PipelineCatalogue:
    """The hand-written catalogue of steps, knobs, presets and configs."""
    text = _data(CATALOGUE_FILENAME).read_text(encoding="utf-8")
    return PipelineCatalogue.model_validate_json(text)


def version_key(version: str) -> tuple[tuple[int, ...], int]:
    """Sort key of ``<docling base>-r<n>`` versions."""
    base, _, revision = version.rpartition("-r")
    return tuple(int(part) for part in base.split(".")), int(revision)


def _versions(folder: str) -> list[str]:
    found = _data(folder)
    if not found.is_dir():
        return []
    names = [
        PurePath(entry.name).stem
        for entry in found.iterdir()
        if entry.name.endswith(".json")
    ]
    return sorted(names, key=version_key)


def release_versions() -> list[str]:
    """The versions with a frozen template, oldest first."""
    return _versions(RELEASES_DIRNAME)


def notes_versions() -> list[str]:
    """The versions with release notes, oldest first."""
    return _versions(NOTES_DIRNAME)


def load_template(version: str) -> PipelineTemplate | None:
    """The frozen template of *version*, or None without one."""
    found = _data(RELEASES_DIRNAME, f"{version}.json")
    if not found.is_file():
        return None
    return PipelineTemplate.model_validate_json(found.read_text(encoding="utf-8"))


def load_notes(version: str) -> ReleaseNotes | None:
    """The release notes of *version*, or None without them."""
    found = _data(NOTES_DIRNAME, f"{version}.json")
    if not found.is_file():
        return None
    return ReleaseNotes.model_validate_json(found.read_text(encoding="utf-8"))


@functools.cache
def live_template() -> PipelineTemplate:
    """The template of the running code, built once per process."""
    return build_live_template()


def template_for(engine_version: str | None) -> PipelineTemplate | None:
    """The template of the release that wrote a bundle (``run.json`` ->
    ``engine.version``): the live one for this release, else its frozen
    file, else None."""
    if engine_version is None:
        return None
    if engine_version == ENGINE_VERSION:
        return live_template()
    return load_template(engine_version)


def release_path(version: str) -> Path:
    """Where the frozen template of *version* belongs in a source checkout."""
    return Path(__file__).parent / RELEASES_DIRNAME / f"{version}.json"


# --- values from the code -----------------------------------------------------


def engine_settings(**changes: Any) -> dict[str, Any]:
    """``PdfEngine``'s keyword arguments at their defaults (its signature),
    with *changes*."""
    from docling.engines.pdf_engine import PdfEngine

    parameters = inspect.signature(PdfEngine.__init__).parameters
    settings = {name: p.default for name, p in parameters.items() if name != "self"}
    unknown = set(changes) - set(settings)
    if unknown:
        raise TypeError(f"PdfEngine takes no {', '.join(sorted(unknown))}")
    return {**settings, **changes}


def _call(builder: Callable[..., Any], settings: Mapping[str, Any]) -> Any:
    names = inspect.signature(builder).parameters
    return builder(**{k: v for k, v in settings.items() if k in names})


def engine_record(
    settings: Mapping[str, Any], *, make_html_preview: bool
) -> dict[str, Any]:
    """``engine_config`` and ``pipeline_options`` as ``run.json`` records them
    for an engine built with *settings* (see :func:`engine_settings`), with
    the lists that are sets in Docling's options sorted
    (:func:`unordered_paths`)."""
    from docling.engines.pdf_engine import build_engine_config

    values = dict(settings)
    converter = values.pop("converter", None)
    config = _call(
        build_engine_config, {**values, "converter_supplied": converter is not None}
    )
    return {
        "engine_config": _plain({**config, "make_html_preview": make_html_preview}),
        "pipeline_options": None if converter is not None else _options_dump(values)[0],
    }


def unordered_paths(settings: Mapping[str, Any]) -> list[str]:
    """The ``pipeline_options`` lists that are sets in Docling's options of an
    engine built with *settings*: ``run.json`` writes them in hash order."""
    values = {k: v for k, v in settings.items() if k != "converter"}
    return _options_dump(values)[1]


def _options_dump(settings: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    from docling.engines.pdf_engine import build_pipeline_options

    options = _call(build_pipeline_options, settings)
    as_json = options.model_dump(mode="json", serialize_as_any=True)
    as_python = options.model_dump(serialize_as_any=True)
    unordered: list[str] = []

    def walk(python: Any, dumped: Any, path: str) -> Any:
        if isinstance(python, (set, frozenset)) and isinstance(dumped, list):
            unordered.append(path)
            return sorted(dumped, key=_compact)
        if isinstance(python, Mapping) and isinstance(dumped, dict):
            return {
                key: walk(python.get(key), value, f"{path}.{key}")
                for key, value in dumped.items()
            }
        return dumped

    return walk(as_python, as_json, "pipeline_options"), unordered


def figure_data_defaults() -> dict[str, dict[str, Any]]:
    """``FigureDataOptions`` of each figure-to-data method at its defaults."""
    from docling.engines.figure_data.schema import FigureDataOptions, FigureMethod

    return {
        method: FigureDataOptions(method=method).model_dump(mode="json")
        for method in typing.get_args(FigureMethod)
    }


@dataclass(frozen=True)
class CliOption:
    """An option of ``amir-batch`` as Click parses it."""

    name: str
    flags: tuple[str, ...]
    default: Any
    type: str
    choices: tuple[Any, ...] | None
    multiple: bool


# Click's names of its parameter types, as knob types.
_CLICK_TYPES = {
    "boolean": "bool",
    "integer": "int",
    "integer range": "int",
    "float": "float",
    "float range": "float",
    "text": "str",
    "choice": "choice",
    "path": "path",
    "file": "path",
}


def cli_options() -> dict[str, CliOption]:
    """``amir-batch``'s options by each of their flags."""
    import typer

    from docling.engines.cli import app

    found: dict[str, CliOption] = {}
    for param in typer.main.get_command(app).params:
        if param.param_type_name != "option":
            continue
        kind = param.type
        # Typer ships its own copy of Click, whose type classes are not
        # importable; a Choice is known by its name and holds ``choices``.
        choices = tuple(cast(Any, kind).choices) if kind.name == "choice" else None
        option = CliOption(
            name=param.name or "",
            flags=(*param.opts, *param.secondary_opts),
            default=param.default,
            type=_CLICK_TYPES.get(kind.name, "str"),
            choices=choices,
            multiple=param.multiple,
        )
        for flag in option.flags:
            found[flag] = option
    return found


def resolve_record_path(record: Mapping[str, Any], path: str) -> Any:
    """The value at the dotted *path* of *record*; KeyError where it stops."""
    value: Any = record
    for key in path.split("."):
        if not isinstance(value, Mapping) or key not in value:
            raise KeyError(path)
        value = value[key]
    return value


def installed_packages() -> dict[str, str | None]:
    """The installed versions of :data:`TEMPLATE_PACKAGES`."""
    found: dict[str, str | None] = {}
    for name in TEMPLATE_PACKAGES:
        try:
            found[name] = installed_version(name)
        except PackageNotFoundError:
            found[name] = None
    return found


def locked_packages(uv_lock: str) -> dict[str, str | None]:
    """The versions of :data:`TEMPLATE_PACKAGES` a ``uv.lock`` pins; a package
    pinned once per platform or Python version lists each, " / " between."""
    try:
        import tomllib
    except ImportError:  # Python 3.10
        raise RuntimeError("reading uv.lock needs Python 3.11 or later") from None
    pins: dict[str, list[str]] = {name: [] for name in TEMPLATE_PACKAGES}
    for package in tomllib.loads(uv_lock).get("package", []):
        name = package.get("name")
        if name in pins and package.get("version") not in pins[name]:
            pins[name].append(package["version"])
    return {name: " / ".join(found) or None for name, found in pins.items()}


def _plain(value: Any) -> Any:
    """*value* as JSON gives it back: sets sorted, paths as text."""

    def encode(item: Any) -> Any:
        if isinstance(item, (set, frozenset)):
            return sorted(item)
        if isinstance(item, PurePath):
            return item.as_posix()
        raise TypeError(f"{type(item).__name__} is not JSON")

    return json.loads(json.dumps(value, default=encode))


def _hint_type(hint: Any) -> tuple[str, list[Any] | None]:
    """A type name and the choices of a type hint."""
    origin, args = typing.get_origin(hint), typing.get_args(hint)
    if origin in (typing.Union, types.UnionType):
        rest = [arg for arg in args if arg is not type(None)]
        if len(rest) != 1:
            return "object", None
        name, choices = _hint_type(rest[0])
        return name, [*choices, None] if choices is not None else None
    if origin is Literal:
        return "choice", list(args)
    if origin in (frozenset, set, list, tuple):
        inner = _hint_type(args[0])[0] if args else "object"
        return f"list[{inner}]", None
    if hint in (bool, int, float, str):
        return hint.__name__, None
    return "object", None


def _option_type(option: CliOption) -> tuple[str, list[Any] | None]:
    name = f"list[{option.type}]" if option.multiple else option.type
    return name, list(option.choices) if option.choices is not None else None


def _value_type(value: Any) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float, str)):
        return type(value).__name__
    if isinstance(value, list):
        return "list"
    return "object" if value is not None else "null"


# --- the template ---------------------------------------------------------------


class _Values:
    """The code's values the catalogue is filled with."""

    def __init__(self, catalogue: PipelineCatalogue) -> None:
        from docling.engines.pdf_engine import PdfEngine

        self.knobs = {knob.id: knob for knob in catalogue.knobs}
        self.settings = engine_settings()
        self.hints = typing.get_type_hints(PdfEngine.__init__)
        self.options = cli_options()
        self.preview = bool(self.options["--preview"].default)
        self.default_record = self.record(self.settings)
        self.figure_data = figure_data_defaults()

    def record(self, settings: Mapping[str, Any]) -> dict[str, Any]:
        return engine_record(settings, make_html_preview=self.preview)

    def engine_value(self, knob: Knob, value: Any) -> Any:
        """*value* of *knob* as the engine takes it: the command line's
        "off" is None where the engine has no "off"."""
        if knob.engine_kwarg is None or value != _OFF:
            return value
        choices = _hint_type(self.hints[knob.engine_kwarg])[1] or []
        return value if _OFF in choices else None

    def record_where(self, conditions: Iterable[Condition]) -> dict[str, Any]:
        """The default record, or one with an engine argument changed so that
        one of *conditions* holds."""
        for condition in conditions:
            knob = self.knobs[condition.knob]
            if knob.engine_kwarg is None:
                continue
            current = self.settings[knob.engine_kwarg]
            if condition.holds(self.knob_default(knob)):
                return self.default_record
            if condition.op == "eq":
                wanted = condition.value
            elif condition.op == "in":
                wanted = condition.value[0]
            else:
                wanted = not current if isinstance(current, bool) else None
            changed = {knob.engine_kwarg: self.engine_value(knob, wanted)}
            return self.record({**self.settings, **changed})
        return self.default_record

    def knob_default(self, knob: Knob) -> Any:
        if knob.cli is not None:
            return _plain(self.option(knob).default)
        if knob.engine_kwarg is not None:
            return _plain(self.settings[knob.engine_kwarg])
        if knob.record_path is not None:
            record = self.record_where(knob.recorded_when)
            return resolve_record_path(record, knob.record_path)
        return None

    def option(self, knob: Knob) -> CliOption:
        assert knob.cli is not None
        flags = [knob.cli.flag, *([knob.cli.off_flag] if knob.cli.off_flag else [])]
        for flag in flags:
            if flag not in self.options:
                raise ValueError(f"knob {knob.id}: {CLI_APP} has no option {flag}")
        return self.options[knob.cli.flag]

    def knob(self, knob: Knob) -> Knob:
        if knob.cli is not None:
            kind, choices = _option_type(self.option(knob))
        elif knob.engine_kwarg is not None:
            kind, choices = _hint_type(self.hints[knob.engine_kwarg])
        else:
            kind, choices = _value_type(self.knob_default(knob)), None
        filled = knob.model_copy(
            update={
                "type": kind,
                "default": self.knob_default(knob),
                "choices": choices,
            }
        )
        if filled.engine_kwarg is not None and filled.record_path is not None:
            filled.recorded_values = self.recorded_values(filled)
        return filled

    def recorded_values(self, knob: Knob) -> list[RecordedValue]:
        assert knob.engine_kwarg is not None and knob.record_path is not None
        if knob.choices is not None:
            values = list(knob.choices)
        elif knob.type == "bool":
            values = [True, False]
        else:
            values = [knob.default]
        found: list[RecordedValue] = []
        for value in values:
            changed = {knob.engine_kwarg: self.engine_value(knob, value)}
            record = self.record({**self.settings, **changed})
            recorded = resolve_record_path(record, knob.record_path)
            if recorded != value:
                found.append(RecordedValue(value=value, recorded=recorded))
        return found

    def model(self, ref: ModelRef) -> ModelRef:
        if ref.record_path is None:
            return ref
        namespace = {**self.default_record, "figure_data": self.figure_data}
        value = resolve_record_path(namespace, ref.record_path)
        if isinstance(value, str):
            # A backend's model name for the figure-to-data step, else a repo.
            key = "name" if ref.record_path.startswith("figure_data.") else "repo_id"
            return ref.model_copy(update={key: value})
        found = {
            "name": value.get("name"),
            "repo_id": value.get("repo_id") or value.get("default_repo_id"),
            "revision": value.get("revision"),
        }
        return ref.model_copy(update={k: v for k, v in found.items() if v})

    def step(self, step: PipelineStep, knobs: list[Knob]) -> PipelineStep:
        return step.model_copy(
            update={
                "models": [self.model(ref) for ref in step.models],
                "knobs": [knob.id for knob in knobs if knob.step == step.key],
            }
        )

    @staticmethod
    def constant(constant: PipelineConstant) -> PipelineConstant:
        if constant.symbol is None:
            return constant
        module, _, name = constant.symbol.partition(":")
        value = vars(import_module(module))[name]
        return constant.model_copy(update={"value": _plain(value)})


def build_template(
    *,
    origin: TemplateOrigin,
    origin_note: str,
    date: str,
    packages: dict[str, str | None],
    git_commit: str | None = None,
) -> PipelineTemplate:
    """The template of the running code under *origin*: the catalogue filled
    with the code's values. ``scripts/pipeline/freeze.py`` writes one per
    release (:func:`template_json`, :func:`release_path`)."""
    catalogue = load_catalogue()
    values = _Values(catalogue)
    knobs = [values.knob(knob) for knob in catalogue.knobs]
    return PipelineTemplate(
        version=ENGINE_VERSION,
        tag=f"{ENGINE_NAME}-v{ENGINE_VERSION}",
        date=date,
        docling_base=ENGINE_VERSION.rpartition("-r")[0],
        packages=packages,
        origin=origin,
        origin_note=origin_note,
        git_commit=git_commit,
        phases=catalogue.phases,
        owners=catalogue.owners,
        steps=[values.step(step, knobs) for step in catalogue.steps],
        knobs=knobs,
        hidden_defaults=HiddenDefaults(
            engine_config=values.default_record["engine_config"],
            pipeline_options=values.default_record["pipeline_options"],
            figure_data=values.figure_data,
            unordered_paths=unordered_paths(values.settings),
        ),
        constants=[values.constant(c) for c in catalogue.constants],
        presets=catalogue.presets,
        recommended_configs=catalogue.recommended_configs,
    )


def build_live_template() -> PipelineTemplate:
    """The template of the running code: this release plus whatever changed
    since its tag, labelled with the commit."""
    engine = engine_provenance()
    commit = engine.get("git_commit")
    release = engine.get("release")
    if commit is None:
        note = f"{ENGINE_VERSION}: built from the installed code (no git checkout)"
    elif release is not None and not engine.get("git_dirty"):
        note = (
            f"{ENGINE_VERSION}: built from the code of {release}, commit {commit[:10]}"
        )
    else:
        dirty = " and uncommitted changes" if engine.get("git_dirty") else ""
        note = f"{ENGINE_VERSION} + unreleased changes, commit {commit[:10]}{dirty}"
    return build_template(
        origin="live",
        origin_note=note,
        date=dt.datetime.now(dt.timezone.utc).date().isoformat(),
        packages=installed_packages(),
        git_commit=commit,
    )


# --- comparing and writing ----------------------------------------------------


def _leaves(data: Any, prefix: str) -> dict[str, Any]:
    if isinstance(data, Mapping) and data:
        found: dict[str, Any] = {}
        for key, value in data.items():
            found.update(_leaves(value, f"{prefix}.{key}"))
        return found
    return {prefix: data}


def _changed_leaves(
    old: Any, new: Any, prefix: str, *, added_ok: bool = False
) -> list[str]:
    before, after = _leaves(old, prefix), _leaves(new, prefix)
    paths = before.keys() if added_ok else before.keys() | after.keys()
    return sorted(
        f"{path}: {before.get(path, '(none)')!r} -> {after.get(path, '(none)')!r}"
        for path in paths
        if before.get(path, _ABSENT) != after.get(path, _ABSENT)
    )


def template_differences(
    frozen: PipelineTemplate, current: PipelineTemplate
) -> list[str]:
    """What *current* does differently from *frozen* in what shapes the
    output: a knob that shapes it (:attr:`Knob.shapes_output`) gone, or with
    another default, record path or recorded values; any change of the
    hidden ``engine_config`` and ``pipeline_options``; a figure-to-data
    default of *frozen* changed or gone (a new option is not a difference);
    a constant gone or with another value. Where output goes and how a batch
    runs (``-o``, ``--retries``...) are not compared."""
    found: list[str] = []
    knobs = {knob.id: knob for knob in current.knobs}
    for knob in frozen.knobs:
        if not knob.shapes_output:
            continue
        now = knobs.get(knob.id)
        if now is None:
            found.append(f"knob {knob.id}: gone")
            continue
        before = knob.model_dump(mode="json", include=set(_COMPARED_KNOB_FIELDS))
        after = now.model_dump(mode="json", include=set(_COMPARED_KNOB_FIELDS))
        found += [
            f"knob {knob.id}.{field}: {before[field]!r} -> {after[field]!r}"
            for field in sorted(_COMPARED_KNOB_FIELDS)
            if before[field] != after[field]
        ]
    old, new = frozen.hidden_defaults, current.hidden_defaults
    found += _changed_leaves(old.engine_config, new.engine_config, "engine_config")
    found += _changed_leaves(
        old.pipeline_options, new.pipeline_options, "pipeline_options"
    )
    found += _changed_leaves(
        old.figure_data, new.figure_data, "figure_data", added_ok=True
    )
    constants = {constant.id: constant for constant in current.constants}
    for constant in frozen.constants:
        now_constant = constants.get(constant.id)
        if now_constant is None or now_constant.value != constant.value:
            value = now_constant.value if now_constant is not None else "(gone)"
            found.append(f"constant {constant.id}: {constant.value!r} -> {value!r}")
    return found


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def _render(value: Any, indent: int, *, one_per_line: bool = False) -> str:
    """*value* inline where it fits in :data:`_WIDTH`, else one entry per
    line; with *one_per_line*, each entry of a list inline on a line."""
    inline = _compact(value)
    fits = indent + len(inline) <= _WIDTH
    if not isinstance(value, (dict, list)) or (fits and not one_per_line):
        return inline
    pad, inner = " " * indent, " " * (indent + 2)
    if isinstance(value, dict):
        rows = [
            f"{inner}{_compact(key)}: "
            + _render(item, indent + 2, one_per_line=indent == 0 and key in _ROWS)
            for key, item in value.items()
        ]
        return "{\n" + ",\n".join(rows) + f"\n{pad}}}"
    if one_per_line:
        rows = [f"{inner}{_compact(item)}" for item in value]
    else:
        rows = [f"{inner}{_render(item, indent + 2)}" for item in value]
    return "[\n" + ",\n".join(rows) + f"\n{pad}]"


# The lists of a template file written one entry per line.
_ROWS = frozenset({"phases", "steps", "knobs", "constants", "recommended_configs"})


def template_json(template: PipelineTemplate) -> str:
    """*template* as the text of a release file: one phase, step, knob,
    constant or config per line, the rest indented where it is long."""
    return _render(template.model_dump(mode="json"), 0) + "\n"
