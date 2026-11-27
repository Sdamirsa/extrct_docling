# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""A bundle's configuration against the template of the release that
converted it (:class:`~docling.engines.schemas.ConfigOverlay`), and the
"Configuration" section of its ``provenance.html``.

Every knob of the template gets the value the bundle's ``run.json`` (or,
for the figure-to-data step, its run record under
``figure-to-data/runs/``) records, that release's default, and a state:
``changed``, ``default``, ``not_recorded`` (an earlier release did not
write it, or it is how the batch ran), ``not_used`` (recorded only while
another knob's condition holds) or ``unknown`` (no template of that
release, so no default to compare with). The recorded options beyond the
knobs are compared leaf by leaf with the template's ``hidden_defaults``;
each difference names the changed knob that implies it. A Reproduce block
gives the checkout, the ``amir-batch`` command and, for engine arguments
the command line lacks, a ``PdfEngine(...)`` snippet.
"""

from __future__ import annotations

import functools
import html
import json
import shlex
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from docling.engines.pipeline_template.template import (
    live_template,
    resolve_record_path,
    template_for,
    version_key,
)
from docling.engines.schemas import (
    ConfigOverlay,
    Knob,
    OverlayHiddenChange,
    OverlayKnob,
    OverlayKnobState,
    OverlayReproduce,
    OverlayTemplate,
    PipelineTemplate,
)

FIGURE_BLOCK = "figure_to_data"
REPRODUCE_DIR = "reproduced"
_MISSING: Any = object()
# ``--figure-data-effort`` sets both fields (docling/engines/cli.py); the
# agent reads with the second.
_EFFORT_FIELDS = ("cloud_reasoning_effort", "claude_effort")
_STATE_ORDER: dict[OverlayKnobState, int] = {
    "changed": 0,
    "unknown": 1,
    "default": 2,
    "not_used": 3,
    "not_recorded": 4,
}
_SHOWN = 160


@functools.cache
def release_template(version: str | None) -> PipelineTemplate | None:
    """:func:`template_for`, kept for the process: a set page compares
    hundreds of bundles with the same few templates."""
    return template_for(version)


def figure_run_record(pdf_dir: Path, run: Mapping[str, Any]) -> dict[str, Any] | None:
    """The record of the figure-to-data run whose readings the bundle's
    exports hold (``run.json`` -> ``figure_to_data.record``), or None."""
    block = run.get(FIGURE_BLOCK)
    record = block.get("record") if isinstance(block, Mapping) else None
    if not isinstance(record, str):
        return None
    path = pdf_dir / record
    if not path.is_file():
        return None
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def step_options(pdf_dir: Path, run: Mapping[str, Any]) -> dict[str, Any] | None:
    """The options of that run (:func:`figure_run_record`), or None."""
    options = (figure_run_record(pdf_dir, run) or {}).get("options")
    return options if isinstance(options, dict) else None


def reading_effort(options: Mapping[str, Any] | None) -> str | None:
    """How hard the reader was asked to think: the agent's effort, the cloud
    model's reasoning effort; None for a local model."""
    if not options:
        return None
    if options.get("method") == "agent":
        return options.get(_EFFORT_FIELDS[1])
    if options.get("method") == "cloud":
        return options.get(_EFFORT_FIELDS[0])
    return None


def build_overlay(
    run: Mapping[str, Any], *, figure_options: Mapping[str, Any] | None = None
) -> ConfigOverlay:
    """*run* (a ``run.json``) against the template of the release that wrote
    it; *figure_options* are the options of its figure-to-data run
    (:func:`step_options`)."""
    engine = run.get("engine") or {}
    version = engine.get("version") if isinstance(engine, Mapping) else None
    template = release_template(version)
    if template is not None:
        about = OverlayTemplate(
            version=version, origin=template.origin, note=template.origin_note
        )
    else:
        about = OverlayTemplate(
            version=version,
            note=f"no template for {version or 'a bundle without a version'}: "
            "a template is frozen from 2.131.0-r9 on; the knobs and where "
            "run.json records them are this code's",
        )
    knobs = _Knobs(run, template or live_template(), template is not None)
    overlay_knobs = knobs.overlay(figure_options or {})
    return ConfigOverlay(
        template=about,
        knobs=overlay_knobs,
        hidden_changes=_hidden_changes(run, template, overlay_knobs, figure_options),
        reproduce=_reproduce(
            run, template or live_template(), overlay_knobs, explicit=template is None
        ),
    )


class _Knobs:
    """The knobs of one template, read from one bundle."""

    def __init__(
        self, run: Mapping[str, Any], template: PipelineTemplate, has_defaults: bool
    ) -> None:
        self.run = run
        self.template = template
        self.has_defaults = has_defaults
        self.by_id = {knob.id: knob for knob in template.knobs}
        # A path two knobs record to holds what they did together.
        paths = Counter(k.record_path for k in template.knobs if k.record_path)
        self.shared = {path for path, count in paths.items() if count > 1}

    def overlay(self, figure_options: Mapping[str, Any]) -> list[OverlayKnob]:
        raw = {k.id: self.recorded(k, figure_options) for k in self.template.knobs}
        method = raw.get("figure_data")
        method = method if isinstance(method, str) else None
        defaults = {k.id: self.default(k, method) for k in self.template.knobs}

        def current(knob_id: str) -> Any:
            value = raw.get(knob_id, _MISSING)
            return defaults.get(knob_id) if value is _MISSING else value

        found = [
            self.state(knob, raw[knob.id], defaults[knob.id], current)
            for knob in self.template.knobs
        ]
        changed = [k for k in found if k.state == "changed"]
        for knob in found:
            path = self.by_id[knob.id].record_path
            if knob.state in ("changed", "not_used") and path is not None:
                knob.implied_by = _implied_by(path, changed, self.by_id, knob.id)
        return sorted(found, key=lambda k: _STATE_ORDER[k.state])

    def recorded(self, knob: Knob, figure_options: Mapping[str, Any]) -> Any:
        if knob.record_path is not None:
            try:
                value = resolve_record_path(self.run, knob.record_path)
            except KeyError:
                return _MISSING
            for mapped in knob.recorded_values:
                if mapped.recorded == value:
                    return mapped.value
            return value
        field = self.option_field(knob, figure_options.get("method"))
        if field is not None and field in figure_options:
            return figure_options[field]
        return _MISSING

    @staticmethod
    def option_field(knob: Knob, method: Any) -> str | None:
        if knob.option_field in _EFFORT_FIELDS and method == "agent":
            return _EFFORT_FIELDS[1]
        return knob.option_field

    def default(self, knob: Knob, method: str | None) -> Any:
        if not self.has_defaults:
            return _MISSING
        default = knob.default
        field = self.option_field(knob, method)
        figure = self.template.hidden_defaults.figure_data.get(method or "")
        if default is None and field is not None and figure is not None:
            return figure.get(field)
        return default

    def state(self, knob: Knob, raw: Any, default: Any, current: Any) -> OverlayKnob:
        known = default is not _MISSING
        conditions = knob.recorded_when
        holds = not conditions or any(c.holds(current(c.knob)) for c in conditions)
        own = any(c.knob == knob.id for c in conditions)
        found = OverlayKnob(
            id=knob.id,
            title=knob.title,
            step=knob.step,
            effective=None if raw is _MISSING else raw,
            default=default if known else None,
            recorded=raw is not _MISSING,
            exposure=knob.exposure,
        )
        if raw is _MISSING and own and not holds:
            found.effective = default if known else None
            found.state = "default" if known else "unknown"
            found.note = "its record is written only when it is not at its default"
        elif not holds:
            found.state = "not_used"
            found.note = "recorded only when " + " or ".join(
                f"{c.knob} {_OPS[c.op]} {_text(c.value)}" for c in conditions
            )
        elif raw is _MISSING:
            found.state = "not_recorded"
            found.note = (
                "how the batch ran: run.json does not record it"
                if knob.record_path is None
                else f"not in run.json ({knob.record_path}): the release that "
                "converted it did not record it"
            )
        elif knob.record_path in self.shared or not _fits(knob, raw):
            found.effective, found.recorded, found.state = None, False, "not_recorded"
            found.note = (
                f"run.json records what it did at {knob.record_path}, not its value"
            )
        elif not known:
            found.state = "unknown"
        elif _same(raw, default):
            found.state = "default"
        else:
            found.state, found.changed = "changed", True
        return found


_OPS = {"eq": "=", "ne": "≠", "in": "in"}


def _fits(knob: Knob, value: Any) -> bool:
    """Whether *value* can be the knob's value (``related`` records the
    supplements a pairing made, not the pairing option); None is "unset"."""
    kind = knob.type or "object"
    if value is None:
        return True
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind in ("str", "path"):
        return isinstance(value, str)
    if kind == "list[str]":
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    if kind == "choice" and knob.choices:
        return value in knob.choices
    return True


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return sorted(map(_compact, a)) == sorted(map(_compact, b))
    return a == b


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _text(value: Any) -> str:
    return value if isinstance(value, str) else _compact(value)


def _implied_by(
    path: str, changed: Iterable[OverlayKnob], knobs: Mapping[str, Knob], own: str
) -> str | None:
    for knob in changed:
        if knob.id == own:
            continue
        for prefix in knobs[knob.id].implies:
            if path == prefix or path.startswith(f"{prefix}."):
                return knob.id
    return None


# --- the options beyond the knobs ---------------------------------------------


def _leaves(data: Any, prefix: str, unordered: set[str]) -> dict[str, Any]:
    if isinstance(data, Mapping) and data:
        found: dict[str, Any] = {}
        for key, value in data.items():
            found.update(_leaves(value, f"{prefix}.{key}", unordered))
        return found
    if prefix in unordered and isinstance(data, list):
        return {prefix: sorted(data, key=_compact)}
    return {prefix: data}


def _hidden_changes(
    run: Mapping[str, Any],
    template: PipelineTemplate | None,
    knobs: list[OverlayKnob],
    figure_options: Mapping[str, Any] | None,
) -> list[OverlayHiddenChange]:
    """The leaves of ``engine_config`` and ``pipeline_options`` (and of the
    figure-to-data run's options) that differ from the template's hidden
    defaults, the knobs' own record paths left out."""
    if template is None:
        return []
    by_id = {knob.id: knob for knob in template.knobs}
    changed = [knob for knob in knobs if knob.changed]
    shown = {knob.record_path for knob in template.knobs if knob.record_path}
    unordered = set(template.hidden_defaults.unordered_paths)
    found: list[OverlayHiddenChange] = []
    hidden = template.hidden_defaults
    for part, default in (
        ("engine_config", hidden.engine_config),
        ("pipeline_options", hidden.pipeline_options),
    ):
        recorded = run.get(part)
        if not isinstance(recorded, Mapping):
            continue
        found += _diff(
            _leaves(recorded, part, unordered),
            _leaves(default, part, unordered),
            shown,
            lambda path: _implied_by(path, changed, by_id, ""),
        )
    method = (figure_options or {}).get("method")
    figure_default = hidden.figure_data.get(method) if isinstance(method, str) else None
    if figure_options and figure_default is not None:
        fields: dict[str, str] = {}
        for knob in template.knobs:
            if knob.option_field in _EFFORT_FIELDS:
                fields.update(dict.fromkeys(_EFFORT_FIELDS, knob.id))
            elif knob.option_field is not None:
                fields[knob.option_field] = knob.id
        # A knob's own field is its row; the other effort field stays here.
        own = {
            _Knobs.option_field(by_id[knob_id], method) for knob_id in fields.values()
        }
        prefix = f"{FIGURE_BLOCK}.options"
        recorded = _leaves(dict(figure_options), prefix, set())
        # A field the record leaves out (the login folder) is not a change.
        found += _diff(
            recorded,
            {
                k: v
                for k, v in _leaves(figure_default, prefix, set()).items()
                if k in recorded
            },
            {f"{prefix}.{field}" for field in own if field is not None},
            lambda path: fields.get(path.rpartition(".")[2]),
        )
    return found


def _diff(
    recorded: dict[str, Any],
    default: dict[str, Any],
    shown: set[str],
    implied: Any,
) -> list[OverlayHiddenChange]:
    return [
        OverlayHiddenChange(
            path=path,
            effective=recorded.get(path),
            default=default.get(path),
            implied_by=implied(path),
        )
        for path in sorted(recorded.keys() | default.keys())
        if path not in shown
        and recorded.get(path, _MISSING) != default.get(path, _MISSING)
    ]


# --- Reproduce ----------------------------------------------------------------


def _reproduce(
    run: Mapping[str, Any],
    template: PipelineTemplate,
    knobs: list[OverlayKnob],
    *,
    explicit: bool,
) -> OverlayReproduce:
    engine = run.get("engine") or {}
    release, commit = engine.get("release"), engine.get("git_commit")
    notes: list[str] = []
    checkout = None
    if release:
        checkout = f"git checkout {release}"
    elif commit:
        checkout = f"git checkout {commit}"
    else:
        notes.append("run.json names no release or commit to check out")
    if engine.get("git_dirty"):
        notes.append(
            "converted with uncommitted changes, which the checkout does not hold"
        )
    by_id = {knob.id: knob for knob in template.knobs}
    if explicit:
        # No defaults to compare with: every recorded option the command
        # line of that release had, as it was.
        version = engine.get("version") or ""
        given_knobs = [
            k
            for k in knobs
            if k.recorded
            and by_id[k.id].cli is not None
            and _since(by_id[k.id].since, version)
        ]
        notes.append(
            f"no template for {version}: the command gives every recorded "
            "option of its command line as the bundle records it"
        )
    else:
        given_knobs = [k for k in knobs if k.changed]
    flags: list[str] = []
    python_args: list[str] = []
    elsewhere: list[str] = []
    for found in given_knobs:
        knob = by_id[found.id]
        if knob.cli is not None:
            flags += _flags(knob, found.effective)
        elif knob.engine_kwarg is None:
            elsewhere.append(knob.id)
        if knob.engine_kwarg is not None:
            python_args.append(f"{knob.engine_kwarg}={_py(knob, found.effective)}")
    source = run.get("source") or {}
    given = _public_input(source)
    command = " ".join(["amir-batch", *_inputs(given, source, run), "-o"])
    command += f" {REPRODUCE_DIR}" + "".join(f" {flag}" for flag in flags)
    python = None
    if any(by_id[k.id].cli is None and by_id[k.id].engine_kwarg for k in given_knobs):
        python = "\n".join(
            [
                "from pathlib import Path",
                "",
                "from docling.engines import PdfEngine",
                "",
                f"engine = PdfEngine({', '.join(python_args)})",
                f"engine.convert({given!r}, output_dir=Path({REPRODUCE_DIR!r}), "
                f"make_html_preview={_preview(run)})",
            ]
        )
    if elsewhere:
        notes.append(
            "Docling options no argument of amir-batch or PdfEngine sets differ "
            f"from the defaults ({', '.join(elsewhere)}): they were set in code, "
            "through a converter of the caller's"
        )
    made_from = (source.get("converted_from") or {}).get("file_name")
    if made_from:
        notes.append(
            f"the PDF was made from {made_from}: give that file to make it the same way"
        )
    accounts = (run.get(FIGURE_BLOCK) or {}).get("accounts") or []
    if accounts:
        labels = ", ".join(str(a.get("label")) for a in accounts)
        notes.append(
            f"the figures were read on the Claude Code login {labels}: give "
            "--figure-data-config a file with claude_config_dir set to a login "
            "folder of yours"
        )
    return OverlayReproduce(
        command=command, python=python, checkout=checkout, notes=notes
    )


def _since(since: str | None, version: str) -> bool:
    """Whether a knob that came in release *since* was there in *version*."""
    if since is None:
        return True
    try:
        return version_key(since) <= version_key(version)
    except ValueError:
        return False


def _public_input(source: Mapping[str, Any]) -> str:
    given = source.get("input")
    if not isinstance(given, str) or not given or given.startswith(("/", "~")):
        given = source.get("file_name") or "<the PDF>"
    return str(given)


def _inputs(given: str, source: Mapping[str, Any], run: Mapping[str, Any]) -> list[str]:
    """The PDF; with its manuscript or supplements, their folder and
    ``--only``, so the pairing is made again."""
    folder = PurePosixPath(given).parent
    if not run.get("related") or str(folder) == ".":
        return [shlex.quote(given)]
    name = source.get("file_name") or PurePosixPath(given).name
    return [shlex.quote(f"{folder}/"), "--only", shlex.quote(str(name))]


def _preview(run: Mapping[str, Any]) -> bool:
    config = run.get("engine_config") or {}
    return bool(config.get("make_html_preview", True))


def _flags(knob: Knob, value: Any) -> list[str]:
    assert knob.cli is not None
    if isinstance(value, bool):
        if value:
            return [knob.cli.flag]
        return [knob.cli.off_flag] if knob.cli.off_flag else []
    if value is None:
        return []
    if isinstance(value, list):
        return [f"{knob.cli.flag} {shlex.quote(_text(v))}" for v in value]
    return [f"{knob.cli.flag} {shlex.quote(_text(value))}"]


def _py(knob: Knob, value: Any) -> str:
    if value == "off" and knob.cli is not None:
        return "None"
    if isinstance(value, list):
        items = ", ".join(repr(v) for v in sorted(value, key=_compact))
        return f"frozenset({{{items}}})" if items else "frozenset()"
    return repr(value)


# --- the section of provenance.html ---------------------------------------------

_BADGES: dict[OverlayKnobState, tuple[str, str]] = {
    "changed": ("b-changed", "changed"),
    "unknown": ("b-unknown", "no default known"),
    "default": ("b-default", "default"),
    "not_used": ("b-unused", "not used"),
    "not_recorded": ("b-unrec", "not recorded"),
}


def shown_value(value: Any) -> str:
    """A recorded value as the pages print it, cut where it is long."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "on" if value else "off"
    text = _text(value)
    return text if len(text) <= _SHOWN else text[: _SHOWN - 1] + "…"


def _cell(value: Any) -> str:
    full = html.escape(value if isinstance(value, str) else _compact(value))
    return f'<code title="{full}">{html.escape(shown_value(value))}</code>'


_NONE = '<span class="muted">\N{EM DASH}</span>'


def _badge(css: str, label: str) -> str:
    return f'<span class="b {css}">{html.escape(label)}</span>'


def _knob_row(knob: OverlayKnob, no_template: str | None) -> str:
    badges = [_badge(*_BADGES[knob.state])]
    if knob.hidden_default and knob.state == "default":
        badges.append(_badge("b-hidden", "hidden default"))
    if knob.implied_by:
        badges.append(_badge("b-implied", f"by {knob.implied_by}"))
    effective = _cell(knob.effective) if knob.recorded else _NONE
    if no_template is not None:
        default = f'<span class="muted">{html.escape(no_template)}</span>'
    else:
        default = _cell(knob.default)
    note = f'<div class="cfg-note">{html.escape(knob.note)}</div>' if knob.note else ""
    return (
        f'<tr class="s-{knob.state}"><th scope="row">'
        f"<code>{html.escape(knob.id)}</code>"
        f'<div class="cfg-note">{html.escape(knob.title)}</div></th>'
        f"<td>{effective}{note}</td><td>{default}</td><td>{''.join(badges)}</td></tr>"
    )


def _knob_table(knobs: list[OverlayKnob], no_template: str | None) -> str:
    rows = "".join(_knob_row(k, no_template) for k in knobs)
    return (
        '<div class="cfg-scroll"><table class="cfg"><thead><tr><th>Knob</th>'
        "<th>This bundle</th><th>Default of its release</th><th></th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div>"
    )


def render_overlay(overlay: ConfigOverlay) -> str:
    """The collapsed "Configuration" section of ``provenance.html``."""
    version = overlay.template.version
    no_template = None if overlay.template.origin else f"no template for {version}"
    by_state: dict[str, list[OverlayKnob]] = {}
    for knob in overlay.knobs:
        by_state.setdefault(knob.state, []).append(knob)
    changed = by_state.get("changed", [])
    hidden = len(overlay.hidden_changes)
    if overlay.template.origin is not None:
        counts = [
            f"{len(changed)} changed from the {version} defaults",
            f"{hidden} hidden option{'' if hidden == 1 else 's'} differ{'s' if hidden == 1 else ''}",
        ]
    else:
        counts = [f"no template for {version}"]
    counts.append(f"{len(by_state.get('not_recorded', []))} not recorded")
    if overlay.template.origin is not None:
        against = (
            f"Compared with the template of {html.escape(str(version))}: "
            f"{html.escape(overlay.template.note)}."
        )
    else:
        against = f"{html.escape(overlay.template.note).capitalize()}."
    parts = [f'<p class="cfg-about">{against}</p>']
    first = [k for s in ("changed", "unknown") for k in by_state.get(s, [])]
    if first:
        parts.append(_knob_table(first, no_template))
    for state, title in (
        ("default", "at the default"),
        ("not_used", "not used by this bundle"),
        ("not_recorded", "not recorded"),
    ):
        if state in by_state:
            group = by_state[state]
            parts.append(
                f'<details class="cfg-more"><summary>{len(group)} {title}</summary>'
                f"{_knob_table(group, no_template)}</details>"
            )
    if overlay.hidden_changes:
        rows = "".join(
            f'<tr><th scope="row"><code>{html.escape(c.path)}</code></th>'
            f"<td>{_cell(c.effective)}</td><td>{_cell(c.default)}</td><td>"
            + (
                _badge("b-implied", f"by {c.implied_by}")
                if c.implied_by
                else _badge("b-changed", "no knob explains it")
            )
            + "</td></tr>"
            for c in overlay.hidden_changes
        )
        parts.append(
            f'<details class="cfg-more"><summary>{len(overlay.hidden_changes)} '
            "recorded options beyond the knobs differ from the hidden defaults"
            '</summary><div class="cfg-scroll"><table class="cfg"><thead><tr>'
            "<th>Recorded at</th><th>This bundle</th><th>Default</th><th></th></tr>"
            f"</thead><tbody>{rows}</tbody></table></div></details>"
        )
    reproduce = overlay.reproduce
    lines = [line for line in (reproduce.checkout, reproduce.command) if line]
    parts.append(
        '<h4>Reproduce</h4><p class="cfg-note">From a clone of '
        "extrct_docling, with its environment installed:</p>"
        f"<pre>{html.escape(chr(10).join(lines))}</pre>"
    )
    if reproduce.python:
        parts.append(
            '<p class="cfg-note">Engine arguments the command line does not '
            f"take:</p><pre>{html.escape(reproduce.python)}</pre>"
        )
    if reproduce.notes:
        parts.append(
            '<ul class="cfg-notes">'
            + "".join(f"<li>{html.escape(n)}</li>" for n in reproduce.notes)
            + "</ul>"
        )
    summary = " · ".join(c for c in counts if c)
    return (
        '<details class="config" id="configuration"><summary><b>Configuration</b>'
        f' <span class="muted">{html.escape(summary)}</span></summary>'
        f'<div class="cfg-body">{"".join(parts)}</div></details>'
    )
