# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Freeze the pipeline template of a release, or check the code against it.

    uv run --no-sync python scripts/pipeline/freeze.py --version 2.131.0-r10
    uv run --no-sync python scripts/pipeline/freeze.py --check

``--version <v>`` writes ``docling/engines/pipeline_template/releases/<v>.json``
(``origin: frozen_at_release``): the steps, knobs, defaults, hidden defaults
and constants of the running code, and the package versions ``uv.lock``
pins. Run it in the release's working tree once ``ENGINE_VERSION`` is *v*,
before the release commit, which takes the file; it is never edited after
the tag. It refuses once the tag ``extrct_docling-v<v>`` exists (before it,
running it again replaces the file). Then it prints what the release does
differently from the previous release's template, one line per difference
(packages, steps, knobs and their flags and defaults, hidden defaults,
constants, presets), for the release notes and the README row.

``--check`` compares the code with the frozen template of ``ENGINE_VERSION``
(the latest one): a difference that shapes the output (a knob's default or
record, a hidden default, a constant: ``template_differences``; a package
version in ``uv.lock``) fails and is named, the other differences are
printed as notes. It also fails when ``ENGINE_VERSION`` has no frozen
template, or when a frozen file differs from the one in its tag.

Exit codes: 0 written / no difference, 1 a difference (``--check``),
2 refused.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from pydantic import BaseModel

from docling.engines.pipeline_template import (
    build_template,
    live_template,
    locked_packages,
    release_path,
    template_differences,
    template_json,
    version_key,
)
from docling.engines.run_snapshot import ENGINE_NAME, ENGINE_VERSION
from docling.engines.schemas import PipelineTemplate

REPO = Path(__file__).resolve().parents[2]
RELEASES_DIR = release_path(ENGINE_VERSION).parent
TAG_PREFIX = f"{ENGINE_NAME}-v"
VERSION_RE = re.compile(r"^\d+(\.\d+)*-r\d+$")
UV_LOCK = "uv.lock"

# What a release's differences are read from, per kind of entry. Prose
# (titles, sentences, code locations) is left out: it does not change a
# bundle.
_STEP_FIELDS = ("phase", "owner", "default_state", "runs_when", "models", "knobs")
_KNOB_FIELDS = (
    "step",
    "type",
    "default",
    "choices",
    "cli",
    "engine_kwarg",
    "config_key",
    "option_field",
    "record_path",
    "recorded_values",
    "implies",
)
_PRESET_FIELDS = ("min_gpu_gb", "knob_values", "flags", "status")
_CONFIG_FIELDS = ("path", "flags")
_SHOWN = 160

_Item = TypeVar("_Item", bound=BaseModel)


def _refuse(message: str) -> NoReturn:
    print(f"freeze: {message}", file=sys.stderr)
    raise SystemExit(2)


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False
    )


def tag_exists(tag: str) -> bool:
    return _git("rev-parse", "-q", "--verify", f"refs/tags/{tag}").returncode == 0


def _shown(path: Path) -> str:
    resolved = path.resolve()
    return (
        resolved.relative_to(REPO).as_posix()
        if resolved.is_relative_to(REPO)
        else str(path)
    )


def frozen_templates(folder: Path) -> dict[str, PipelineTemplate]:
    """The frozen templates in *folder* by version, oldest first."""
    found = {
        path.stem: PipelineTemplate.model_validate_json(
            path.read_text(encoding="utf-8")
        )
        for path in folder.glob("*.json")
    }
    return dict(sorted(found.items(), key=lambda item: version_key(item[0])))


def locked() -> dict[str, str | None]:
    """The versions of the template's packages that ``uv.lock`` pins."""
    lock = REPO / UV_LOCK
    if not lock.is_file():
        _refuse(f"no {UV_LOCK} at the repository root")
    return locked_packages(lock.read_text(encoding="utf-8"))


# --- differences ----------------------------------------------------------------


def _value(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    return text if len(text) <= _SHOWN else text[: _SHOWN - 1] + "…"


def _compare(
    kind: str,
    old: Sequence[_Item],
    new: Sequence[_Item],
    key: Callable[[_Item], str],
    fields: Sequence[str],
    describe: Callable[[_Item], str],
) -> list[str]:
    """Entries of *kind* added, gone or changed in one of *fields*, in the
    order of *new*, then the ones gone."""
    before = {key(item): item for item in old}
    after = {key(item): item for item in new}
    found: list[str] = []
    for name, item in after.items():
        if name not in before:
            found.append(f"{kind} {name}: new ({describe(item)})")
            continue
        was = before[name].model_dump(mode="json", include=set(fields))
        now = item.model_dump(mode="json", include=set(fields))
        found += [
            f"{kind} {name}.{field}: {_value(was.get(field))} -> {_value(now.get(field))}"
            for field in fields
            if was.get(field) != now.get(field)
        ]
    found += [f"{kind} {name}: gone" for name in before if name not in after]
    return found


def package_differences(
    old: Mapping[str, str | None], new: Mapping[str, str | None]
) -> list[str]:
    return [
        f"package {name}: {old.get(name) or '(none)'} -> {new.get(name) or '(none)'}"
        for name in sorted(old.keys() | new.keys())
        if old.get(name) != new.get(name)
    ]


def _subject(line: str) -> str:
    return line.split(":", 1)[0]


def release_differences(old: PipelineTemplate, new: PipelineTemplate) -> list[str]:
    """What *new* does differently from *old*: packages, steps, knobs (their
    flags, defaults and records), hidden defaults and constants, presets and
    recommended configs, one line each."""
    found = package_differences(old.packages, new.packages)
    found += _compare(
        "step",
        old.steps,
        new.steps,
        lambda step: step.key,
        _STEP_FIELDS,
        lambda step: f"{step.title}; {step.owner}, {step.default_state}",
    )
    found += _compare(
        "knob",
        old.knobs,
        new.knobs,
        lambda knob: knob.id,
        _KNOB_FIELDS,
        lambda knob: (
            f"{knob.cli.flag if knob.cli else knob.engine_kwarg or knob.config_key}, "
            f"default {_value(knob.default)}"
        ),
    )
    # Hidden defaults and constants; the knob lines are the ones above.
    found += [
        line for line in template_differences(old, new) if not line.startswith("knob ")
    ]
    # A new option of the figure-to-data step is no difference to
    # template_differences (the old runs did not have it), but is news.
    for method, options in new.hidden_defaults.figure_data.items():
        before = old.hidden_defaults.figure_data.get(method, {})
        found += [
            f"figure_data.{method}.{name}: new, default {_value(value)}"
            for name, value in options.items()
            if name not in before
        ]
    found += _compare(
        "preset",
        old.presets,
        new.presets,
        lambda preset: preset.id,
        _PRESET_FIELDS,
        lambda preset: " ".join(preset.flags) or "defaults",
    )
    found += _compare(
        "recommended config",
        old.recommended_configs,
        new.recommended_configs,
        lambda config: config.id,
        _CONFIG_FIELDS,
        lambda config: config.path,
    )
    return found


# --- freeze -----------------------------------------------------------------------


def freeze(version: str, folder: Path, date: str) -> int:
    if not VERSION_RE.match(version):
        _refuse(f"{version!r} is not a release version (<docling base>-r<n>)")
    tag = f"{TAG_PREFIX}{version}"
    if tag_exists(tag):
        _refuse(
            f"the tag {tag} exists: releases/{version}.json is the template of "
            "that tag and is never written again. What changed since belongs "
            "to the next release."
        )
    if version != ENGINE_VERSION:
        _refuse(
            f"ENGINE_VERSION is {ENGINE_VERSION}: set it to {version} in "
            "docling/engines/run_snapshot.py first (release-tag, step 3)"
        )
    frozen = frozen_templates(folder)
    later = [v for v in frozen if version_key(v) > version_key(version)]
    if later:
        _refuse(f"releases/ already holds a later release: {', '.join(later)}")
    template = build_template(
        origin="frozen_at_release",
        origin_note=(
            f"Frozen on {date} for the release commit of {tag}: steps, knobs, "
            f"defaults and constants from its code, package versions from "
            f"its {UV_LOCK}."
        ),
        date=date,
        packages=locked(),
    )
    target = folder / f"{version}.json"
    replaced = target.is_file()
    target.write_text(template_json(template), encoding="utf-8")
    print(
        f"{'replaced' if replaced else 'wrote'} {_shown(target)}: "
        f"{len(template.steps)} steps, {len(template.knobs)} knobs, "
        f"{len(template.constants)} constants, origin frozen_at_release"
    )
    earlier = [v for v in frozen if v != version]
    if not earlier:
        print("no earlier frozen template to compare with")
        return 0
    previous = earlier[-1]
    lines = release_differences(frozen[previous], template)
    print(f"\n{len(lines)} difference(s) from {previous} (releases/{previous}.json):")
    for line in lines:
        print(f"- {line}")
    return 0


# --- check --------------------------------------------------------------------------


def _edited_after_tag(folder: Path, versions: Sequence[str]) -> list[str]:
    """The frozen files that differ from the one their tag holds."""
    found: list[str] = []
    for version in versions:
        tag = f"{TAG_PREFIX}{version}"
        if not tag_exists(tag):
            continue
        at_tag = _git(
            "show", f"{tag}:{release_path(version).relative_to(REPO).as_posix()}"
        )
        # A template made after its tag (origin from_tag_code) is not in it.
        if at_tag.returncode != 0:
            continue
        now = (folder / f"{version}.json").read_text(encoding="utf-8")
        if now != at_tag.stdout:
            found.append(
                f"releases/{version}.json differs from the one in {tag}: a frozen "
                "template is never edited after its tag"
            )
    return found


def check(folder: Path) -> int:
    frozen = frozen_templates(folder)
    if ENGINE_VERSION not in frozen:
        print(
            f"FAIL  no releases/{ENGINE_VERSION}.json for ENGINE_VERSION "
            f"{ENGINE_VERSION}: freeze.py --version {ENGINE_VERSION}"
        )
        return 1
    failures = _edited_after_tag(folder, list(frozen))
    latest = list(frozen)[-1]
    if latest != ENGINE_VERSION:
        failures.append(
            f"releases/{latest}.json is later than ENGINE_VERSION {ENGINE_VERSION}"
        )
    template = frozen[ENGINE_VERSION]
    live = live_template().model_copy(update={"packages": locked()})
    shaping = template_differences(template, live)
    shaping += package_differences(template.packages, live.packages)
    flagged = {_subject(line) for line in shaping}
    notes = [
        line
        for line in release_differences(template, live)
        if _subject(line) not in flagged
    ]
    for line in failures + shaping:
        print(f"FAIL  {line}")
    for line in notes:
        print(f"note  {line}")
    if shaping:
        print(
            f"{len(shaping)} difference(s) from releases/{ENGINE_VERSION}.json that "
            "shape the output: the code converts differently from the release "
            "it reports. That is a new release (release-tag); never edit a "
            "frozen template."
        )
    if failures or shaping:
        return 1
    print(
        f"OK: the code converts as releases/{ENGINE_VERSION}.json says"
        + (f" ({len(notes)} other difference(s))" if notes else "")
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--version", help="the release to freeze, e.g. 2.131.0-r10")
    action.add_argument(
        "--check", action="store_true", help="compare the code with the frozen template"
    )
    parser.add_argument(
        "--date",
        default=dt.date.today().isoformat(),
        help="the release's date (default: today)",
    )
    parser.add_argument(
        "--releases-dir",
        type=Path,
        default=RELEASES_DIR,
        help="where the frozen templates are (default: the package's releases/)",
    )
    args = parser.parse_args(argv)
    if args.check:
        return check(args.releases_dir)
    return freeze(args.version, args.releases_dir, args.date)


if __name__ == "__main__":
    sys.exit(main())
