# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The release pipeline's checks (``scripts/pipeline/notes.py`` and
``freeze.py``, run by ``release_check.py`` and the release-tag skill): they
pass on the repository as it is and catch what they are there to catch."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from docling.engines.pipeline_template import release_path, release_versions

_REPO = Path(__file__).resolve().parents[2]


def _script(name: str) -> ModuleType:
    path = _REPO / "scripts" / "pipeline" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"release_pipeline_{name}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up while the module runs.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


notes = _script("notes")
freeze = _script("freeze")


@pytest.fixture
def notes_copy(tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    shutil.copytree(notes.NOTES_DIR, folder)
    return folder


def _versions(folder: Path) -> list[str]:
    return [path.stem for path in sorted(folder.glob("*.json"))]


def _edit(folder: Path, version: str, change: Callable[[dict[str, Any]], None]) -> None:
    path = folder / f"{version}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def _latest_pair(folder: Path) -> tuple[str, str]:
    versions = sorted(_versions(folder), key=freeze.version_key)
    return versions[-2], versions[-1]


def test_the_release_notes_pass_the_check() -> None:
    report = notes.check_notes()
    assert report.errors == []
    assert len(report.counts) == len(_versions(notes.NOTES_DIR))


def test_an_unsolved_item_dropped_without_a_resolution_fails(notes_copy: Path) -> None:
    older, newer = _latest_pair(notes_copy)
    before = json.loads((notes_copy / f"{older}.json").read_text(encoding="utf-8"))
    after = json.loads((notes_copy / f"{newer}.json").read_text(encoding="utf-8"))
    still_open = {item["id"] for item in after["unsolved"]}
    dropped = next(
        item["id"] for item in before["unsolved"] if item["id"] in still_open
    )

    def drop(data: dict[str, Any]) -> None:
        data["unsolved"] = [i for i in data["unsolved"] if i["id"] != dropped]

    _edit(notes_copy, newer, drop)
    errors = notes.check_notes(notes_copy).errors
    assert any(
        e.startswith("carry-forward") and f"{older}:{dropped}" in e for e in errors
    ), errors


def test_resolving_an_item_no_earlier_release_has_fails(notes_copy: Path) -> None:
    older, newer = _latest_pair(notes_copy)
    unknown = f"{older}:no-such-item"

    def resolve(data: dict[str, Any]) -> None:
        data["solved"][0]["resolves"] = [unknown]

    _edit(notes_copy, newer, resolve)
    errors = notes.check_notes(notes_copy).errors
    assert any(unknown in e and "no release has" in e for e in errors), errors


def test_evidence_untracked_or_rewritten_each_session_fails(notes_copy: Path) -> None:
    _, newer = _latest_pair(notes_copy)

    def cite(data: dict[str, Any]) -> None:
        data["faced"][0]["evidence"] = [
            {"label": "A report never committed", "path": "docs/no-such-report.md"},
            {"label": "Status, next steps", "path": ".claude/STATUS.md"},
        ]

    _edit(notes_copy, newer, cite)
    errors = notes.check_notes(notes_copy).errors
    assert any("not tracked" in e and "docs/no-such-report.md" in e for e in errors), (
        errors
    )
    assert any(".claude/STATUS.md is rewritten every session" in e for e in errors), (
        errors
    )


def test_the_next_releases_draft_carries_every_open_item_and_fails_until_written(
    notes_copy: Path,
) -> None:
    """``notes.py new``: the previous release's unsolved items are carried
    (same ids), so the carry-forward rule holds, and the draft itself fails
    the check until it is written."""
    _, latest = _latest_pair(notes_copy)
    base, _, revision = latest.rpartition("-r")
    upcoming = f"{base}-r{int(revision) + 1}"
    assert notes.new(upcoming, notes_copy, "2026-12-01") == 0
    draft = json.loads((notes_copy / f"{upcoming}.json").read_text(encoding="utf-8"))
    previous = json.loads((notes_copy / f"{latest}.json").read_text(encoding="utf-8"))
    assert [i["id"] for i in draft["unsolved"]] == [
        i["id"] for i in previous["unsolved"]
    ]
    errors = notes.check_notes(notes_copy, engine_version=upcoming).errors
    assert not [e for e in errors if e.startswith("carry-forward")], errors
    assert any(f"{upcoming}.json: a draft" in e for e in errors), errors


def test_freeze_check_passes_on_the_code_as_it_is() -> None:
    assert freeze.main(["--check"]) == 0


def test_freeze_check_names_a_changed_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A frozen template whose knob default the code no longer has fails,
    naming the knob."""
    shutil.copytree(
        release_path(freeze.ENGINE_VERSION).parent, tmp_path, dirs_exist_ok=True
    )
    frozen = tmp_path / f"{freeze.ENGINE_VERSION}.json"
    template = freeze.PipelineTemplate.model_validate_json(
        frozen.read_text(encoding="utf-8")
    )
    knob = template.knob("chunk_max_tokens")
    knob.default = knob.default + 1
    frozen.write_text(freeze.template_json(template), encoding="utf-8")
    assert freeze.main(["--check", "--releases-dir", str(tmp_path)]) == 1
    assert "FAIL  knob chunk_max_tokens.default" in capsys.readouterr().out


def test_freeze_refuses_a_release_whose_tag_exists(tmp_path: Path) -> None:
    version = release_versions()[0]
    assert freeze.tag_exists(f"{freeze.TAG_PREFIX}{version}")
    shutil.copytree(release_path(version).parent, tmp_path, dirs_exist_ok=True)
    before = (tmp_path / f"{version}.json").read_bytes()
    with pytest.raises(SystemExit) as refused:
        freeze.main(["--version", version, "--releases-dir", str(tmp_path)])
    assert refused.value.code == 2
    assert (tmp_path / f"{version}.json").read_bytes() == before
