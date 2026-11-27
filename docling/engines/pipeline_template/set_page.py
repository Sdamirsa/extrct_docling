# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""One page per output root: ``pipeline_extrct_docling-<version>.html``.

``<version>`` is the newest release whose code touched the bundles of the
folder: the release that converted a bundle (``run.json`` ->
``engine.version``), wrote its check (``check.json`` -> ``checked_by``; the
figure-to-data step writes it again when it embeds a reading) or made a
one-time fix (``<root>/one-time-fixes.json``, a list of
:class:`~docling.engines.schemas.OneTimeFix`). The page shows that
release's pipeline (its template: phases, steps coloured by owner, per step
how many bundles ran it, skipped it or do not record it), the bundles per
converting release, the settings across bundles, the one-time fixes as a
dated phase of their own, the checks, the figure readings per route, the
release's unsolved items, and a link to each bundle's ``provenance.html``.
It embeds the same as JSON (``<script id="extrct-set-provenance">``).

Writing the page removes the folder's other ``pipeline_extrct_docling-*.html``
pages: the newest carries everything. It reads the bundles and writes
nothing into them. ``amir-batch`` writes it at the end of a batch and of
``--check-only``, ``amir-figdata step`` after a reading;
:func:`write_set_page` is for scripts.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import logging
import re
import string
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from docling.engines.export_check import CHECK_FILENAME
from docling.engines.pipeline_template.overlay import (
    reading_effort,
    release_template,
    shown_value,
)
from docling.engines.pipeline_template.template import (
    load_catalogue,
    load_notes,
    version_key,
)
from docling.engines.provenance import PROVENANCE_FILENAME, build_provenance
from docling.engines.run_snapshot import (
    ENGINE_VERSION,
    RUN_JSON_FILENAME,
    engine_provenance,
    write_text_atomic,
)
from docling.engines.schemas import (
    BundleProvenance,
    OneTimeFix,
    OverlayTemplate,
    OwnerStyle,
    PipelinePhase,
    PipelineStep,
    ProvenanceOwner,
    SetAccount,
    SetBundle,
    SetChecks,
    SetDrawer,
    SetKnobValues,
    SetProvenance,
    SetReadingRoute,
    SetRelease,
    SetStepCount,
    SetValueCount,
)

_log = logging.getLogger(__name__)

SET_PAGE_PREFIX = "pipeline_extrct_docling-"
SET_SCRIPT_ID = "extrct-set-provenance"
ONE_TIME_FIXES_FILENAME = "one-time-fixes.json"
SITE_URL = "https://sdamirsa.github.io/extrct_docling/"
_RUNS = ("figure-to-data", "runs")
_FIXES = TypeAdapter(list[OneTimeFix])
_OUTCOMES = ("read", "no_data", "not_read", "failed")
_FALLBACK_STEP = "docling_unrecorded"


def set_page_name(version: str | None) -> str:
    return f"{SET_PAGE_PREFIX}{version or ENGINE_VERSION}.html"


def find_bundles(root: Path) -> list[Path]:
    """The bundles of *root*: each folder in it with a ``run.json``, or in
    one of its folders (``--compare`` writes ``standard/`` and
    ``full_page_vlm/``)."""
    found: list[Path] = []
    for child in sorted(p for p in root.iterdir() if p.is_dir()):
        if (child / RUN_JSON_FILENAME).is_file():
            found.append(child)
        else:
            found += sorted(
                sub
                for sub in child.iterdir()
                if sub.is_dir() and (sub / RUN_JSON_FILENAME).is_file()
            )
    return found


def load_one_time_fixes(root: Path) -> list[OneTimeFix]:
    """``<root>/one-time-fixes.json``, oldest first; none without the file."""
    path = root / ONE_TIME_FIXES_FILENAME
    if not path.is_file():
        return []
    fixes = _FIXES.validate_json(path.read_text(encoding="utf-8"))
    return sorted(fixes, key=lambda fix: fix.date)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    found = json.loads(path.read_text(encoding="utf-8"))
    return found if isinstance(found, dict) else None


def _key(version: str | None) -> tuple[tuple[int, ...], int]:
    """:func:`version_key`; a missing or unknown version sorts first."""
    try:
        return version_key(version) if version else ((), -1)
    except ValueError:
        return ((), -1)


def _sorted_versions(versions: Iterable[str | None]) -> list[str]:
    known: set[str] = {v for v in versions if v is not None and _key(v) != ((), -1)}
    return sorted(known, key=version_key)


def _newest(versions: Iterable[str]) -> str | None:
    known = _sorted_versions(versions)
    return known[-1] if known else None


@dataclass
class _Bundle:
    name: str
    path: Path
    run: dict[str, Any]
    check: dict[str, Any] | None
    provenance: BundleProvenance | None
    runs: list[dict[str, Any]] = field(default_factory=list)

    @property
    def version(self) -> str | None:
        engine = self.run.get("engine") or {}
        return engine.get("version") if isinstance(engine, dict) else None

    @property
    def pages(self) -> int | None:
        found = (self.run.get("output_summary") or {}).get("page_count")
        return found if isinstance(found, int) else None

    @property
    def converted(self) -> dt.datetime | None:
        started = (self.run.get("timing") or {}).get("started_at")
        try:
            return dt.datetime.fromisoformat(started) if started else None
        except ValueError:
            return None


def _read_bundle(root: Path, path: Path, notes: list[str]) -> _Bundle | None:
    name = path.relative_to(root).as_posix()
    try:
        run = _read_json(path / RUN_JSON_FILENAME) or {}
        check = _read_json(path / CHECK_FILENAME)
    except ValueError as exc:
        notes.append(f"{name}: run.json or check.json is not JSON ({exc})")
        return None
    try:
        provenance = build_provenance(path, run=run, check=check)
    except Exception as exc:
        notes.append(f"{name}: its steps could not be read ({type(exc).__name__})")
        provenance = None
    runs: list[dict[str, Any]] = []
    for record in sorted(path.joinpath(*_RUNS).glob("*.json")):
        try:
            found = json.loads(record.read_text(encoding="utf-8"))
        except ValueError:
            # A run being written by a reading that is still going.
            notes.append(f"{name}: {record.name} could not be read, left out")
            continue
        if isinstance(found, dict):
            runs.append(found)
    return _Bundle(name, path, run, check, provenance, runs)


# --- the record ---------------------------------------------------------------


def _drawer() -> SetDrawer:
    engine = engine_provenance()
    commit, release = engine.get("git_commit"), engine.get("release")
    if commit is None:
        note = f"drawn by {ENGINE_VERSION} (installed code, no git checkout)"
    elif release is not None and not engine.get("git_dirty"):
        note = f"drawn by {ENGINE_VERSION}, the code of {release}"
    else:
        dirty = " and uncommitted changes" if engine.get("git_dirty") else ""
        note = (
            f"drawn by {ENGINE_VERSION} + unreleased changes, commit "
            f"{commit[:10]}{dirty}"
        )
    return SetDrawer(
        version=ENGINE_VERSION,
        release=release,
        git_commit=commit,
        git_dirty=engine.get("git_dirty"),
        note=note,
    )


def _phases_and_steps(
    version: str | None,
) -> tuple[OverlayTemplate, list[PipelinePhase], list[PipelineStep]]:
    template = release_template(version)
    if template is not None:
        about = OverlayTemplate(
            version=version, origin=template.origin, note=template.origin_note
        )
        return about, template.phases, template.steps
    catalogue = load_catalogue()
    about = OverlayTemplate(
        version=version,
        note=f"no template for {version}: a template is frozen from 2.131.0-r9 "
        f"on; the steps are those of the catalogue of {ENGINE_VERSION}",
    )
    return about, catalogue.phases, catalogue.steps


def _releases(bundles: list[_Bundle]) -> list[SetRelease]:
    grouped: dict[str | None, list[_Bundle]] = defaultdict(list)
    for bundle in bundles:
        grouped[bundle.version].append(bundle)
    found: list[SetRelease] = []
    for version, group in grouped.items():
        engines = [b.run.get("engine") or {} for b in group]
        times = sorted(t for b in group if (t := b.converted) is not None)
        template = release_template(version)
        found.append(
            SetRelease(
                version=version,
                release=next((e["release"] for e in engines if e.get("release")), None),
                commits=sorted(
                    {e["git_commit"] for e in engines if e.get("git_commit")}
                ),
                dirty=sum(1 for e in engines if e.get("git_dirty")),
                template=template.origin if template is not None else None,
                bundles=[b.name for b in group],
                pages=sum(b.pages or 0 for b in group),
                first=times[0].isoformat(timespec="minutes") if times else None,
                last=times[-1].isoformat(timespec="minutes") if times else None,
                statuses=dict(
                    Counter(
                        str(b.run.get("status") or "not recorded").rsplit(".", 1)[-1]
                        for b in group
                    )
                ),
            )
        )
    return sorted(found, key=lambda r: _key(r.version))


def _step_counts(
    steps: list[PipelineStep], bundles: list[_Bundle]
) -> list[SetStepCount]:
    found: list[SetStepCount] = []
    states = [
        (b.version or "not recorded", {s.key: s.state for s in b.provenance.steps})
        for b in bundles
        if b.provenance is not None
    ]
    for step in steps:
        total: Counter[str] = Counter()
        by_release: dict[str, Counter[str]] = defaultdict(Counter)
        # A step a bundle has no card for did not run when it runs only on
        # request, else its files do not record it (an earlier release).
        absent = "not_run" if step.default_state == "optional" else "not_recorded"
        for version, of_bundle in states:
            state = of_bundle.get(step.key, absent)
            total[state] += 1
            by_release[version][state] += 1
        found.append(
            SetStepCount(
                key=step.key,
                phase=step.phase,
                title=step.title,
                owner=step.owner,
                default_state=step.default_state,
                ran=total["ran"],
                skipped=total["skipped"],
                not_recorded=total["not_recorded"],
                not_run=total["not_run"],
                by_release={v: dict(c) for v, c in by_release.items()},
            )
        )
    return found


def _settings(bundles: list[_Bundle]) -> list[SetKnobValues]:
    rows: dict[str, SetKnobValues] = {}
    values: dict[str, Counter[str]] = defaultdict(Counter)
    for bundle in bundles:
        overlay = bundle.provenance.configuration if bundle.provenance else None
        if overlay is None:
            continue
        for knob in overlay.knobs:
            row = rows.setdefault(
                knob.id,
                SetKnobValues(
                    id=knob.id, title=knob.title, exposure=knob.exposure, step=knob.step
                ),
            )
            if knob.state == "not_recorded":
                row.not_recorded += 1
                continue
            if knob.state == "not_used":
                row.not_used += 1
                continue
            values[knob.id][json.dumps(knob.effective, sort_keys=True)] += 1
            row.changed += knob.changed
            if overlay.template.origin is not None and overlay.template.version:
                row.defaults.setdefault(overlay.template.version, knob.default)
    found = []
    for knob_id, row in rows.items():
        if not values[knob_id]:
            continue
        row.values = [
            SetValueCount(value=json.loads(value), count=count)
            for value, count in values[knob_id].most_common()
        ]
        row.hidden_default = (
            row.exposure in ("docling_option", "constant") and row.changed == 0
        )
        found.append(row)
    return sorted(
        found, key=lambda r: (r.changed == 0, len(r.values) == 1, r.hidden_default)
    )


def _checks(bundles: list[_Bundle]) -> SetChecks:
    checks = SetChecks(bundles=len(bundles))
    codes: Counter[str] = Counter()
    by: Counter[str] = Counter()
    for bundle in bundles:
        check = bundle.check
        if check is None:
            checks.missing += 1
            continue
        by[str(check.get("checked_by") or "not recorded")] += 1
        if check.get("ok"):
            checks.ok += 1
        else:
            checks.with_issues += 1
        codes.update({str(i).split(":", 1)[0] for i in check.get("issues") or []})
    checks.issue_codes = dict(codes.most_common())
    checks.checked_by = dict(by.most_common())
    return checks


def _route(record: Mapping[str, Any]) -> tuple[Any, ...]:
    accounts = tuple(
        (str(a.get("label")), a.get("auth_method"))
        for a in record.get("accounts") or []
        if isinstance(a, dict)
    )
    return (
        record.get("method"),
        record.get("backend"),
        record.get("model"),
        reading_effort(record.get("options")),
        accounts,
    )


def _local(moment: dt.datetime) -> dt.datetime:
    """*moment* (UTC in run.json's timing) as the naive local time the
    figure step's records are written in."""
    return moment.astimezone().replace(tzinfo=None) if moment.tzinfo else moment


def _readings(bundles: list[_Bundle]) -> list[SetReadingRoute]:
    routes: dict[tuple[Any, ...], list[tuple[_Bundle, dict[str, Any]]]] = defaultdict(
        list
    )
    for bundle in bundles:
        for record in bundle.runs:
            routes[_route(record)].append((bundle, record))
    found: list[SetReadingRoute] = []
    for (method, backend, model, effort, accounts), runs in routes.items():
        latest: dict[str, dict[str, Any]] = {}
        for bundle, record in sorted(
            runs, key=lambda r: (str(r[1].get("started")), str(r[1].get("run_id")))
        ):
            latest[bundle.name] = record
        ids = {str(record.get("run_id")) for _, record in runs}
        figures: Counter[str] = Counter()
        values, costs = 0, []
        for record in latest.values():
            for outcome in record.get("figures") or []:
                figures[str(outcome.get("status"))] += 1
                values += int(outcome.get("values") or 0)
                if outcome.get("cost_usd") is not None:
                    costs.append(float(outcome["cost_usd"]))
        embedded = [
            b
            for b in {b.name: b for b, _ in runs}.values()
            if str((b.run.get("figure_to_data") or {}).get("run_id")) in ids
        ]
        starts = sorted(str(r.get("started")) for _, r in runs if r.get("started"))
        stopped = [r for r in latest.values() if r.get("stopped")]
        found.append(
            SetReadingRoute(
                method=str(method),
                backend=backend,
                model=model,
                effort=effort,
                accounts=[
                    SetAccount(label=label, auth_method=auth)
                    for label, auth in accounts
                ],
                step_version=", ".join(
                    sorted({str(r.get("step_version")) for _, r in runs})
                ),
                first=starts[0] if starts else None,
                last=starts[-1] if starts else None,
                runs=len(runs),
                bundles=sorted(latest),
                embedded_in=len(embedded),
                carried_over=sum(1 for b in embedded if _carried_over(b)),
                figures={k: figures[k] for k in _OUTCOMES if figures[k]},
                values=values,
                cost_usd=round(sum(costs), 2) if costs else None,
                stopped=len(stopped),
                stop_reasons=list(dict.fromkeys(str(r["stopped"]) for r in stopped))[
                    :3
                ],
                resumed=sum(1 for _, r in runs if r.get("resumed")),
            )
        )
    return sorted(found, key=lambda r: str(r.first))


def _carried_over(bundle: _Bundle) -> bool:
    """The reading the exports hold ran before the bundle was converted: it
    was read on an earlier bundle of the PDF and put back."""
    ran = (bundle.run.get("figure_to_data") or {}).get("ran_at")
    converted = bundle.converted
    if not ran or converted is None:
        return False
    try:
        return dt.datetime.fromisoformat(ran) < _local(converted)
    except ValueError:
        return False


def _bundle_row(bundle: _Bundle) -> SetBundle:
    overlay = bundle.provenance.configuration if bundle.provenance else None
    block = bundle.run.get("figure_to_data") or {}
    return SetBundle(
        name=bundle.name,
        version=bundle.version,
        pages=bundle.pages,
        status=str(bundle.run.get("status") or "").rsplit(".", 1)[-1] or None,
        check_ok=(bundle.check or {}).get("ok"),
        changed=[k.id for k in overlay.knobs if k.changed] if overlay else [],
        reading=f"{block.get('method')} {block.get('model')}" if block else None,
        provenance=(bundle.path / PROVENANCE_FILENAME).is_file(),
    )


def build_set_provenance(root: Path) -> SetProvenance:
    """Everything the page of *root* shows, from the bundles' own files and
    ``one-time-fixes.json``; nothing is written."""
    notes: list[str] = []
    bundles = [
        b for path in find_bundles(root) if (b := _read_bundle(root, path, notes))
    ]
    fixes = load_one_time_fixes(root)
    touched = {
        "conversion": _sorted_versions(b.version for b in bundles),
        "check": _sorted_versions((b.check or {}).get("checked_by") for b in bundles),
        "one_time_fix": _sorted_versions(fix.engine_version for fix in fixes),
    }
    version = _newest(v for found in touched.values() for v in found)
    about, _, steps = _phases_and_steps(version)
    if any(b.runs for b in bundles):
        notes.append(
            "A figure-to-data run record names no release; the release that "
            "embedded a reading is the one check.json names (the embedding "
            "writes the check again)."
        )
    notes_of = load_notes(version) if version else None
    return SetProvenance(
        folder=root.name,
        version=version,
        touched_by={k: v for k, v in touched.items() if v},
        drawn_by=_drawer(),
        template=about,
        site_url=f"{SITE_URL}#/{version or ENGINE_VERSION}",
        releases=_releases(bundles),
        steps=_step_counts(steps, bundles),
        one_time_fixes=fixes,
        settings=_settings(bundles),
        checks=_checks(bundles),
        readings=_readings(bundles),
        unsolved=notes_of.unsolved if notes_of is not None else [],
        bundles=[_bundle_row(b) for b in bundles],
        notes=notes,
    )


def write_set_page(root: Path) -> Path:
    """Write ``pipeline_extrct_docling-<version>.html`` into *root* and
    remove the root's other pages of that name; return its path."""
    record = build_set_provenance(root)
    page = root / set_page_name(record.version)
    write_text_atomic(page, render_set_page(record))
    for older in root.glob(f"{SET_PAGE_PREFIX}*.html"):
        if older.name != page.name and older.is_file():
            older.unlink()
    return page


def refresh_set_pages(
    roots: Iterable[Path], *, warn: Callable[[str], None]
) -> list[Path]:
    """:func:`write_set_page` on each root; a page that cannot be written is
    a warning, never the end of a batch."""
    written: list[Path] = []
    for root in dict.fromkeys(roots):
        if not root.is_dir():
            continue
        try:
            written.append(write_set_page(root))
        except Exception as exc:
            _log.exception("set page of %s", root)
            warn(
                f"the pipeline page of {root} was not written: {type(exc).__name__}: {exc}"
            )
    return written


# --- the page -----------------------------------------------------------------

_E = html.escape
# A number, not a part of a version such as 2.131.0-r8.
_NUMBER = re.compile(r"(?<![\w.\N{EN DASH}-])\d+(?:[.,]\d+)*%?(?![\w-]|\.\d)")


def _template(name: str) -> str:
    return (files("docling.engines") / "templates" / name).read_text(encoding="utf-8")


def _fact(text: str) -> str:
    return _NUMBER.sub(lambda m: f"<b>{m.group()}</b>", _E(text))


def _n(count: int, word: str) -> str:
    return f"{count:,} {word}{'' if count == 1 else 's'}"


def _short(version: str | None) -> str:
    return (version or "not recorded").rpartition("-")[2] if version else "not recorded"


def _counts(counts: Mapping[str, int]) -> str:
    return ", ".join(f"{_short(k)} {v:,}" for k, v in counts.items())


def _header(p: SetProvenance) -> str:
    bundles = len(p.bundles)
    pages = sum(r.pages for r in p.releases)
    converted = " · ".join(
        f"{r.version or 'not recorded'}: {_n(len(r.bundles), 'bundle')}"
        for r in p.releases
    )
    fixes = (
        f"{len(p.one_time_fixes)} ({p.one_time_fixes[0].date} to "
        f"{p.one_time_fixes[-1].date})"
        if p.one_time_fixes
        else "none recorded"
    )
    routes = (
        " · ".join(f"{r.method} {r.model or ''}".strip() for r in p.readings) or "none"
    )
    facts = [
        ("Bundles", f"{bundles:,} · {pages:,} pages"),
        ("Converted by", converted or "none"),
        (
            "Checked by",
            ", ".join(f"{k} {v:,}" for k, v in p.checks.checked_by.items())
            or "no check.json",
        ),
        ("One-time fixes", fixes),
        ("Figure readings", routes),
        ("This page", p.drawn_by.note),
    ]
    rows = "".join(f"<div><dt>{_E(k)}</dt><dd>{_E(v)}</dd></div>" for k, v in facts)
    touched = "; ".join(
        f"{what.replace('_', ' ')}: {', '.join(versions)}"
        for what, versions in p.touched_by.items()
    )
    return (
        '<header class="top"><p class="eyebrow">The pipeline of an output folder</p>'
        f"<h1>{_E(p.folder)}</h1>"
        f'<p class="lead">extrct_docling <b>{_E(p.version or "(no release recorded)")}</b>'
        f", the newest release whose code touched these bundles ({_E(touched or 'none')}). "
        f'<a href="{_E(p.site_url)}">This release on the pipeline site</a>.</p>'
        f'<dl class="facts">{rows}</dl></header>'
    )


def _legend(owners: Mapping[ProvenanceOwner, OwnerStyle]) -> str:
    items = "".join(
        f'<li class="o-{key}"><span class="sw"></span>{_E(owner.label)}</li>'
        for key, owner in owners.items()
    )
    return (
        f'<ul class="legend" aria-label="Legend">{items}'
        '<li class="o-fix"><span class="sw"></span>one-time fix after the conversion</li>'
        '<li class="st-off"><span class="sw"></span>off by default</li></ul>'
    )


def _step_line(step: SetStepCount, releases: int) -> str:
    parts = [
        f"{n:,} {label}"
        for n, label in (
            (step.ran, "ran"),
            (step.skipped, "skipped"),
            (step.not_recorded, "not recorded"),
            (step.not_run, "not run"),
        )
        if n
    ]
    line = " · ".join(parts) or "no bundle"
    if releases > 1:
        per = "; ".join(
            f"{_short(version)}: "
            + ", ".join(f"{n} {s.replace('_', ' ')}" for s, n in counts.items())
            for version, counts in step.by_release.items()
        )
        return f'<span class="cnt" title="{_E(per)}">{_E(line)}</span>'
    return f'<span class="cnt">{_E(line)}</span>'


def _graph(p: SetProvenance, phases: list[PipelinePhase]) -> str:
    releases = len(p.releases)
    columns = []
    number = 0
    for phase in phases:
        # provenance.html's fallback card for a run.json without Docling's
        # steps (a caller's converter): drawn only when a bundle has it.
        steps = [
            s
            for s in p.steps
            if s.phase == phase.key
            and (s.key != _FALLBACK_STEP or s.ran + s.skipped + s.not_recorded)
        ]
        if not steps:
            continue
        chips = []
        for step in steps:
            number += 1
            off = " st-off" if step.default_state != "ran" else ""
            none = " st-none" if not step.ran else ""
            chips.append(
                f'<li class="chip o-{step.owner}{off}{none}"><span class="no">{number}</span>'
                f'<span class="t">{_E(step.title)}</span>{_step_line(step, releases)}</li>'
            )
        columns.append(
            f'<li class="ph"><p>{_E(phase.title)}</p><ol>{"".join(chips)}</ol></li>'
        )
    if p.one_time_fixes:
        chips = []
        for fix in p.one_time_fixes:
            number += 1
            chips.append(
                f'<li class="chip o-fix"><span class="no">{number}</span>'
                f'<a class="t" href="#fix-{_E(fix.key)}">{_E(fix.title)}</a>'
                f'<span class="cnt">{_E(fix.date)} · {_n(len(fix.bundles), "bundle")} · '
                f"{_E(fix.engine_version)}</span></li>"
            )
        first, last = p.one_time_fixes[0].date, p.one_time_fixes[-1].date
        dates = first if first == last else f"{first} to {last}"
        columns.append(
            f'<li class="ph"><p>One-time fixes · {_E(dates)}</p><ol>{"".join(chips)}</ol></li>'
        )
    return f'<nav class="graph" aria-label="The pipeline"><ol>{"".join(columns)}</ol></nav>'


def _section(title: str, body: str, anchor: str, sub: str = "") -> str:
    small = f" <small>{_E(sub)}</small>" if sub else ""
    return f'<section id="{anchor}"><h2>{_E(title)}{small}</h2>{body}</section>'


def _table(head: list[str], rows: list[list[str]]) -> str:
    th = "".join(f"<th>{_E(h)}</th>" for h in head)
    body = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows
    )
    return f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def _names(names: list[str], what: str) -> str:
    if not names:
        return ""
    listed = ", ".join(_E(n) for n in names)
    return f'<details class="names"><summary>{_n(len(names), what)}</summary><p>{listed}</p></details>'


def _releases_section(p: SetProvenance) -> str:
    rows = []
    for r in p.releases:
        statuses = ", ".join(f"{k} {v:,}" for k, v in r.statuses.items())
        when = r.first[:10] if r.first else "not recorded"
        if r.last and r.first and r.last[:10] != r.first[:10]:
            when += f" to {r.last[:10]}"
        code = r.release or (
            f"commit {r.commits[0][:10]}" if r.commits else "not recorded"
        )
        if r.dirty:
            code += f" ({r.dirty} with uncommitted changes)"
        rows.append(
            [
                f"<b>{_E(r.version or 'not recorded')}</b>",
                _E(code),
                f"{len(r.bundles):,}{_names(r.bundles, 'bundle')}",
                f"{r.pages:,}",
                _E(when),
                _E(statuses),
                _E(r.template or "no template"),
            ]
        )
    return _section(
        "Bundles per converting release",
        _table(
            [
                "Release",
                "Code",
                "Bundles",
                "Pages",
                "Converted (UTC)",
                "Status",
                "Template",
            ],
            rows,
        ),
        "releases",
        "run.json → engine",
    )


def _fixes_section(p: SetProvenance) -> str:
    if not p.one_time_fixes:
        return _section(
            "One-time fixes",
            f'<p class="none">None recorded: {ONE_TIME_FIXES_FILENAME} in this folder lists '
            "a change made to finished bundles after their conversion.</p>",
            "fixes",
        )
    cards = []
    for fix in p.one_time_fixes:
        settings = "".join(
            f"<div><dt>{_E(k)}</dt><dd>{_E(shown_value(v))}</dd></div>"
            for k, v in fix.settings.items()
        )
        outcome = "".join(f"<li>{_fact(o)}</li>" for o in fix.outcome)
        cards.append(
            f'<li class="card o-fix" id="fix-{_E(fix.key)}"><div class="head">'
            f'<span class="date">{_E(fix.date)}</span><h3>{_E(fix.title)}</h3>'
            f'<span class="tag">code of {_E(fix.engine_version)}</span></div>'
            f'<p>{_E(fix.does)}</p><p class="why"><span>Why:</span> {_E(fix.why)}</p>'
            + (f'<dl class="settings">{settings}</dl>' if settings else "")
            + (f'<ul class="outcome">{outcome}</ul>' if outcome else "")
            + _names(fix.bundles, "bundle")
            + "</li>"
        )
    return _section(
        "One-time fixes",
        f'<ol class="cards">{"".join(cards)}</ol>',
        "fixes",
        f"changes to finished bundles that no release made, from {ONE_TIME_FIXES_FILENAME}",
    )


def _route_card(r: SetReadingRoute) -> str:
    accounts = (
        ", ".join(
            a.label + (f" ({a.auth_method})" if a.auth_method else "")
            for a in r.accounts
        )
        or "the login of the shell that ran it"
    )
    dates = (r.first or "")[:10]
    if r.last and r.last[:10] != dates:
        dates += f" to {r.last[:10]}"
    facts = [
        ("model", r.model or "not recorded"),
        ("effort", r.effort or "none (a local model)"),
        ("Claude Code login", accounts) if r.method == "agent" else None,
        ("run on", f"{dates} (local time)"),
        ("step version", r.step_version or "not recorded"),
    ]
    settings = "".join(
        f"<div><dt>{_E(k)}</dt><dd>{_E(v)}</dd></div>" for k, v in filter(None, facts)
    )
    figures = (
        ", ".join(f"{n:,} {k.replace('_', ' ')}" for k, n in r.figures.items())
        or "no figure"
    )
    outcome = [
        f"{_n(len(r.bundles), 'bundle')}, {_n(r.runs, 'run')}; figures of each "
        f"bundle's latest run: {figures}; {_n(r.values, 'value')}",
        f"in the exports of {_n(r.embedded_in, 'bundle')}"
        + (
            f", {r.carried_over:,} of them read on an earlier bundle of the PDF "
            "and put back (read before the bundle was converted)"
            if r.carried_over
            else ""
        ),
    ]
    if r.stopped:
        outcome.append(
            f"stopped at a usage limit on {_n(r.stopped, 'bundle')}: "
            + "; ".join(r.stop_reasons)
        )
    if r.resumed:
        outcome.append(f"{_n(r.resumed, 'run')} resumed after a stop")
    if r.cost_usd is not None:
        outcome.append(f"{r.cost_usd:.2f} USD as the endpoint reported it")
    items = "".join(f"<li>{_fact(o)}</li>" for o in outcome)
    return (
        f'<li class="card o-amir_engine"><div class="head"><h3>{_E(r.method)} on '
        f"{_E(r.backend or 'a backend not recorded')}</h3></div>"
        f'<dl class="settings">{settings}</dl><ul class="outcome">{items}</ul>'
        f"{_names(r.bundles, 'bundle')}</li>"
    )


def _readings_section(p: SetProvenance) -> str:
    if not p.readings:
        return _section(
            "Figure readings",
            '<p class="none">No figure-to-data run in these bundles.</p>',
            "readings",
        )
    cards = "".join(_route_card(r) for r in p.readings)
    return _section(
        "Figure readings per route",
        f'<ol class="cards">{cards}</ol>',
        "readings",
        "figure-to-data/runs/*.json of each bundle; a route is a method, "
        "backend, model, effort and login",
    )


def _value_list(row: SetKnobValues) -> str:
    return " · ".join(
        f"<code>{_E(shown_value(v.value))}</code> \N{MULTIPLICATION SIGN}{v.count:,}"
        for v in row.values
    )


def _settings_section(p: SetProvenance) -> str:
    if not p.settings:
        return ""
    with_defaults = any(row.defaults for row in p.settings)
    shown, same = [], []
    for row in p.settings:
        badges = []
        if row.changed:
            badges.append(
                f'<span class="b b-changed">changed in {row.changed:,}</span>'
            )
        if len(row.values) > 1:
            badges.append('<span class="b b-implied">differs across bundles</span>')
        if row.not_recorded:
            badges.append(
                f'<span class="b b-unrec">not recorded in {row.not_recorded:,}</span>'
            )
        if row.not_used:
            badges.append(
                f'<span class="b b-unrec">not used in {row.not_used:,}</span>'
            )
        if not badges:
            same.append(row)
            continue
        cells = [
            f'<code>{_E(row.id)}</code><div class="note">{_E(row.title)}</div>',
            _value_list(row),
        ]
        if with_defaults:
            cells.append(_defaults(row))
        shown.append([*cells, "".join(badges)])
    head = ["Knob", "Values (bundles)"]
    head += ["Default of the release"] if with_defaults else []
    body = _table([*head, ""], shown) if shown else ""
    for title, rows in (
        ("the same in every bundle, at the default", [r for r in same if r.defaults]),
        ("the same in every bundle", [r for r in same if not r.defaults]),
    ):
        if not rows:
            continue
        hidden = sum(1 for r in rows if r.hidden_default)
        listed = "; ".join(
            f"<code>{_E(r.id)}</code> {_E(shown_value(r.values[0].value))}"
            for r in rows
        )
        about = f" ({hidden} of them hidden defaults)" if hidden else ""
        body += (
            f'<details class="names"><summary>{len(rows)} knobs {title}{about}'
            f"</summary><p>{listed}</p></details>"
        )
    sub = (
        "each bundle against the template of its release (provenance.html → "
        "Configuration)"
        if with_defaults
        else "no converting release has a template, so no default to compare with "
        "(provenance.html → Configuration)"
    )
    return _section("Settings across bundles", body, "settings", sub)


def _defaults(row: SetKnobValues) -> str:
    return (
        " · ".join(
            f"{_short(v)}: <code>{_E(shown_value(d))}</code>"
            for v, d in row.defaults.items()
        )
        or '<span class="muted">no template</span>'
    )


def _checks_section(p: SetProvenance) -> str:
    c = p.checks
    codes = ", ".join(f"{k} {v:,}" for k, v in list(c.issue_codes.items())[:8])
    facts = [
        f"{c.ok:,} of {c.bundles:,} bundles pass their check",
        f"{c.with_issues:,} with issues"
        + (f"; bundles per check: {codes}" if codes else ""),
    ]
    if c.missing:
        facts.append(f"{c.missing:,} without check.json")
    facts.append(
        "written by " + ", ".join(f"{k} ({v:,})" for k, v in c.checked_by.items())
    )
    items = "".join(f"<li>{_fact(f)}</li>" for f in facts)
    return _section(
        "Checks", f'<ul class="outcome">{items}</ul>', "checks", "check.json"
    )


def _unsolved_section(p: SetProvenance) -> str:
    if not p.unsolved:
        return ""
    items = "".join(
        f"<li><code>{_E(item.id)}</code> {_E(item.text)}</li>" for item in p.unsolved
    )
    return _section(
        f"Left unsolved in {p.version}",
        f'<ul class="unsolved">{items}</ul>',
        "unsolved",
        "its release notes",
    )


def _bundles_section(p: SetProvenance) -> str:
    items = []
    for b in p.bundles:
        name = _E(b.name)
        link = (
            f'<a href="{_E(b.name)}/{PROVENANCE_FILENAME}">{name}</a>'
            if b.provenance
            else name
        )
        check = "" if b.check_ok is None else (" ✓" if b.check_ok else " ⚠")
        items.append(
            f'<li>{link}<span class="muted"> {_E(_short(b.version))}{check}</span></li>'
        )
    missing = sum(1 for b in p.bundles if not b.provenance)
    note = (
        f'<p class="note">{missing:,} bundles have no provenance.html (converted before '
        "2.131.0-r9; the figure-to-data step writes it when it embeds a reading).</p>"
        if missing
        else ""
    )
    return _section(
        "Bundles",
        f'{note}<ol class="bundles">{"".join(items)}</ol>',
        "bundles",
        "release that converted it; ✓ check passes, ⚠ issues",
    )


def render_set_page(p: SetProvenance) -> str:
    _, phases, _ = _phases_and_steps(p.version)
    owners = load_catalogue().owners
    data = json.dumps(p.model_dump(mode="json"), ensure_ascii=False)
    notes = [p.template.note, *p.notes]
    return string.Template(_template("set_page.html")).substitute(
        title=_E(f"Pipeline {p.version or ''} · {p.folder}"),
        script_id=SET_SCRIPT_ID,
        data=data.replace("</", "<\\/"),
        header=_header(p),
        legend=_legend(owners),
        graph=_graph(p, phases),
        sections="".join(
            (
                _fixes_section(p),
                _readings_section(p),
                _releases_section(p),
                _settings_section(p),
                _checks_section(p),
                _unsolved_section(p),
                _bundles_section(p),
            )
        ),
        notes="".join(f"<li>{_E(n)}</li>" for n in notes if n),
        drawn_by=_E(p.drawn_by.note),
        site_url=_E(p.site_url),
    )
