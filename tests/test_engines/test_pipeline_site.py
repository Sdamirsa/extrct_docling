# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The pipeline site (``website/``) and the README's pipeline diagram
against the templates and notes they are built from, every command the
site's GPU picker can show against ``amir-batch`` itself, and the showcase
cards against their bundles' ``run.json``."""

from __future__ import annotations

import importlib.util
import itertools
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import typer

from docling.engines.cli import app
from docling.engines.pipeline_template import (
    load_template,
    notes_versions,
    release_versions,
    version_key,
)

_REPO = Path(__file__).resolve().parents[2]
_SCRIPTS = _REPO / "scripts" / "pipeline"


def _script(name: str) -> ModuleType:
    """A script of ``scripts/pipeline/`` as a module (its pydantic models
    need it in ``sys.modules``)."""
    module_name = f"_pipeline_{name}"
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, _SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def site() -> ModuleType:
    return _script("build_site")


@pytest.fixture(scope="module")
def latest_view(site: ModuleType) -> Any:
    """The newest release with a template, as the page shows it."""
    templates, notes = site.load_all()
    data = site.build_site_data(templates, notes)
    latest = release_versions()[-1]
    [view] = [v for v in data.versions if v.version == latest]
    return view


def _parse(args: list[str]) -> dict[str, Any]:
    """``amir-batch`` parses *args* (after the inputs and ``-o``) into its
    parameters; a flag or value it does not take raises Click's usage
    error (``NoSuchOption``, ``BadParameter``) and fails the test."""
    command = typer.main.get_command(app)
    context = command.make_context("amir-batch", ["papers/", "-o", "out", *args])
    return dict(context.params)


def _param_of_flag(flag: str) -> str:
    for param in typer.main.get_command(app).params:
        if flag in (*param.opts, *param.secondary_opts):
            assert param.name is not None
            return param.name
    raise AssertionError(f"amir-batch has no option {flag}")


def _plain(value: Any) -> Any:
    return str(value) if isinstance(value, Path) else value


def _showcase_bundle(
    root: Path,
    folder: str,
    *,
    seconds: float,
    pages: int,
    pictures: int,
    tables: int,
    picture_description: str | None,
    granite_vision_tables: bool,
    figure_to_data: dict[str, Any] | None = None,
    viewer: bytes | None = None,
) -> Path:
    """A showcase bundle under *root* as ``amir-batch`` writes it, with the
    latest release's tag and the fields the site does not read beside."""
    template = load_template(release_versions()[-1])
    assert template is not None
    bundle = root / folder / "Public-test-manuscript"
    bundle.mkdir(parents=True)
    record: dict[str, Any] = {
        "schema_version": "extrct.run/1",
        "engine": {"name": "extrct_docling", "release": template.tag},
        "status": "ConversionStatus.SUCCESS",
        "timing": {
            "started_at": "2026-11-29T17:04:05+00:00",
            "duration_seconds": seconds,
        },
        "engine_config": {
            "picture_description": picture_description,
            "granite_vision_tables": granite_vision_tables,
            "images_scale": 1.5,
        },
        "output_summary": {
            "page_count": pages,
            "pictures_extracted": pictures,
            "tables_extracted": tables,
            "error_count": 0,
        },
    }
    if figure_to_data is not None:
        record["figure_to_data"] = figure_to_data
    (bundle / "run.json").write_text(json.dumps(record), encoding="utf-8")
    if viewer is not None:
        (bundle / "preview.embedded.html").write_bytes(viewer)
    return bundle


def test_readme_draws_the_latest_frozen_template() -> None:
    """The diagram between the README markers is the one the newest frozen
    template gives, with every pipeline step drawn once (provenance's
    fallback card for unrecorded bundles left out) and the steps that are
    off by default (and only those) dashed."""
    readme_script = _script("render_readme")
    template = readme_script.latest_template()
    readme = (_REPO / "README.md").read_text(encoding="utf-8")
    fresh = readme_script.with_block(readme, readme_script.block(template))
    assert fresh == readme, "README.md is stale: run scripts/pipeline/render_readme.py"

    diagram = readme_script.mermaid(template)
    for step in template.steps:
        drawn = 0 if step.key in readme_script.NOT_DRAWN else 1
        nodes = re.findall(rf"^\s+s_{step.key}\[", diagram, re.M)
        assert len(nodes) == drawn, step.key
    [dashed] = re.findall(r"^\s+class (\S+) off$", diagram, re.M)
    off = {
        f"s_{s.key}"
        for s in template.steps
        if s.default_state != "ran" and s.key not in readme_script.NOT_DRAWN
    }
    assert set(dashed.split(",")) - {"l_off"} == off


def test_website_is_self_contained_and_a_fresh_build(site: ModuleType) -> None:
    """The committed page loads nothing from elsewhere (it opens offline and
    from file://) and embeds every release, and ``website/`` is what the
    templates and notes build today."""
    page = (_REPO / "website" / "index.html").read_text(encoding="utf-8")
    assert len(page.encode("utf-8")) <= site.MAX_PAGE_BYTES
    assert "<title>extrct_docling pipeline</title>" in page
    assert not re.search(
        r"<script[^>]*\ssrc=|<link[^>]*stylesheet|@import|url\(\s*['\"]?https?:", page
    )
    assert not re.search(
        r"\bfetch\(|XMLHttpRequest|\balert\(|\bconfirm\(|\bprompt\(", page
    )
    embedded = re.search(
        r'<script type="application/json" id="site-data">(.*?)</script>', page, re.S
    )
    assert embedded is not None
    index = json.loads(
        (_REPO / "website" / "pipelines" / "index.json").read_text(encoding="utf-8")
    )
    versions = [v["version"] for v in index["versions"]]
    assert [v["version"] for v in json.loads(embedded.group(1))["versions"]] == versions
    assert (
        versions
        == sorted({*release_versions(), *notes_versions()}, key=version_key)[::-1]
    )

    # A path a tag does not hold is linked on the branch, which needs the tags.
    if any(site.tag_paths(v["tag"]) is None for v in index["versions"]):
        pytest.skip("the release tags are not fetched (git fetch --tags)")
    assert site.stale(site.build()) == [], (
        "website/ is stale: run scripts/pipeline/build_site.py"
    )


def test_showcase_cards_show_what_each_run_json_records(
    site: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Each card's numbers are its bundle's ``run.json``; its GPU tier is the
    smallest one whose settings that run.json records (a default-folder
    bundle converted without Granite-Vision tables is not on the defaults'
    tier: since r10 no tier converts so); its viewer is a file the site
    copies. A folder with
    no run.json, or a reading folder whose run.json has no reading, is left
    out with a warning."""
    root = tmp_path / "showcase"
    default = _showcase_bundle(
        root,
        "default",
        seconds=150.4,
        pages=7,
        pictures=3,
        tables=2,
        picture_description="granite_vision_4b",
        granite_vision_tables=False,
        viewer=b"<!doctype html>" + b"x" * 2_500_000,
    )
    _showcase_bundle(
        root,
        "fast",
        seconds=20,
        pages=7,
        pictures=3,
        tables=2,
        picture_description=None,
        granite_vision_tables=False,
    )
    _showcase_bundle(
        root,
        "figure-to-data/cloud",
        seconds=150.4,
        pages=7,
        pictures=3,
        tables=2,
        picture_description="granite_vision_4b",
        granite_vision_tables=True,
        figure_to_data={
            "method": "cloud",
            "model": "vendor/some-model",
            "seconds": 95.2,
            "figures": {"read": 2, "no_data": 1, "not_read": 1},
            "values": 41,
            "cost_usd": 0.1234,
            "embedded": 4,
        },
        viewer=b"<!doctype html>cloud",
    )
    _showcase_bundle(
        root,
        "figure-to-data/ollama",
        seconds=150.4,
        pages=7,
        pictures=3,
        tables=2,
        picture_description="granite_vision_4b",
        granite_vision_tables=True,
        figure_to_data={
            "method": "ollama",
            "model": "gemma4:26b-a4b-it-qat",
            "seconds": 1200.0,
            "figures": {"read": 3, "not_read": 1},
            "values": 90,
            "cost_usd": None,
            "embedded": 4,
        },
    )
    (root / "figures-vlm").mkdir()
    templates, _ = site.load_all()

    showcase, copies = site.build_showcase(root, templates)

    cards = {card.folder: card for card in showcase.cards}
    assert list(cards) == [
        "fast",
        "default",
        "figure-to-data/cloud",
        "figure-to-data/ollama",
    ]
    card = cards["default"]
    assert (card.pages, card.pictures, card.tables) == (7, 3, 2)
    assert (card.seconds, card.minutes) == (150, 2.5)
    assert card.picture_description == "granite_vision_4b"
    assert card.granite_vision_tables is False
    assert card.tier is None
    assert cards["fast"].picture_description == "off"
    assert cards["fast"].tier is not None and cards["fast"].tier.id == "no-gpu"
    assert cards["figure-to-data/cloud"].tier is not None
    assert cards["figure-to-data/cloud"].tier.id == "gpu-16gb-defaults"
    # Read on this machine after the conversion let go of its models: the
    # card's tier stays the conversion's, and the picker's own tier for a
    # reading on this machine says what the reading model needs.
    assert cards["figure-to-data/ollama"].tier is not None
    assert cards["figure-to-data/ollama"].tier.id == "gpu-16gb-defaults"
    reading = cards["figure-to-data/cloud"].reading
    assert reading is not None
    assert (reading.method, reading.model) == ("cloud", "vendor/some-model")
    assert (reading.values, reading.figures_read, reading.figures) == (41, 2, 4)
    assert (reading.seconds, reading.minutes, reading.cost_usd) == (95, 1.6, 0.1234)
    assert card.reading is None and cards["fast"].viewer is None
    assert card.viewer_mb == 2.5
    assert copies == {
        card.viewer: default / "preview.embedded.html",
        cards["figure-to-data/cloud"].viewer: root
        / "figure-to-data/cloud/Public-test-manuscript/preview.embedded.html",
    }
    warned = capsys.readouterr().err
    assert "figures-vlm" in warned

    # A reading folder converted but not yet read is no reading card.
    record = root / "figure-to-data/cloud/Public-test-manuscript/run.json"
    without = json.loads(record.read_text(encoding="utf-8"))
    del without["figure_to_data"]
    record.write_text(json.dumps(without), encoding="utf-8")
    showcase, copies = site.build_showcase(root, templates)
    assert [c.folder for c in showcase.cards] == [
        "fast",
        "default",
        "figure-to-data/ollama",
    ]
    assert list(copies) == [card.viewer]
    assert "figure_to_data" in capsys.readouterr().err


def test_check_fails_when_a_viewer_copy_differs_from_its_bundle(
    site: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """``build_site.py`` copies each card's viewer into the site; ``--check``
    passes on that site and fails, naming the copy, once the copy no
    longer has its bundle's bytes; building again restores it, and a
    folder gone from the showcase takes its copy with it."""
    show = tmp_path / "showcase"
    web = tmp_path / "website"
    bundle = _showcase_bundle(
        show,
        "default",
        seconds=60,
        pages=7,
        pictures=3,
        tables=2,
        picture_description="granite_vision_4b",
        granite_vision_tables=True,
        viewer=b"<!doctype html><p>viewer</p>",
    )
    copy = web / "showcase" / "default" / "preview.embedded.html"

    assert site.main([], site_root=web, showcase_root=show) == 0
    assert copy.read_bytes() == (bundle / "preview.embedded.html").read_bytes()
    assert site.main(["--check"], site_root=web, showcase_root=show) == 0
    capsys.readouterr()

    copy.write_bytes(b"<!doctype html><p>VIEWER</p>")
    assert site.main(["--check"], site_root=web, showcase_root=show) == 1
    assert (
        "website/showcase/default/preview.embedded.html: stale"
        in capsys.readouterr().out
    )

    assert site.main([], site_root=web, showcase_root=show) == 0
    assert site.main(["--check"], site_root=web, showcase_root=show) == 0

    (bundle / "run.json").unlink()
    assert site.main([], site_root=web, showcase_root=show) == 0
    assert not (web / "showcase").exists()
    assert site.main(["--check"], site_root=web, showcase_root=show) == 0


def test_each_gpu_tier_command_sets_what_the_tier_says(
    site: ModuleType, latest_view: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each tier's command, as the page concatenates it, parses through
    ``amir-batch`` into the same parameters as the template's own flags of
    that tier, and sets every value the tier names (a figure-to-data
    config's method included). The latest release only: an older one's
    flags belong to its own tag's command line."""
    monkeypatch.chdir(_REPO)  # the recommended configs are repository paths
    template = load_template(latest_view.version)
    assert template is not None
    picker = latest_view.picker
    presets = {preset.id: preset for preset in template.presets}
    assert [p.id for p in picker.presets] == list(presets)
    for view in picker.presets:
        preset = presets[view.id]
        assert view.args == site.command_args(picker, view.values, view.figure_data)
        params = _parse(view.args)
        assert params == _parse(preset.flags), preset.id
        for knob_id, value in preset.knob_values.items():
            knob = template.knob(knob_id)
            assert knob.cli is not None, knob_id
            assert _plain(params[_param_of_flag(knob.cli.flag)]) == value, (
                preset.id,
                knob_id,
            )


def test_every_choice_the_picker_offers_parses_to_its_value(
    site: ModuleType, latest_view: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every value of every setting the picker shows, and every
    figure-to-data choice at every tier, gives arguments ``amir-batch``
    takes, and the setting ends up at the value shown."""
    monkeypatch.chdir(_REPO)
    picker = latest_view.picker
    for knob in picker.knobs:
        if knob.kind == "number":
            value = knob.default + 1 if knob.integer else knob.default * 2
            args = site.knob_args(knob, value)
            assert args == [knob.flag, str(value)]
            assert _parse(args)[_param_of_flag(knob.flag)] == value, knob.id
            continue
        assert [o.args for o in knob.options if o.value == knob.default] == [[]], (
            knob.id
        )
        for option in knob.options:
            params = _parse(option.args)
            flag = option.args[0] if option.args else None
            if flag is not None:
                assert params[_param_of_flag(flag)] == option.value, (
                    knob.id,
                    option.value,
                )
    for preset in picker.presets:
        for choice in picker.figure_data:
            _parse(site.command_args(picker, preset.values, choice.id))


def test_resolved_items_link_back_through_carried_releases(site: ModuleType) -> None:
    """An item another release resolves shows that resolver; an unsolved
    item carried unchanged into the next release shares its resolvers, so
    "resolved in" reaches back to where the item was first left open."""
    templates, notes = site.load_all()
    views = {
        v.version: v.notes
        for v in site.build_site_data(templates, notes).versions
        if v.notes
    }
    items = {
        (version, item.id): item
        for version, view in views.items()
        for item in [*view.faced, *view.solved, *view.unsolved]
    }
    for (version, _), item in items.items():
        for ref in item.resolves:
            target = items[(ref.version, ref.id)]
            assert any(
                r.version == version and r.id == item.id for r in target.resolved_by
            )
    named = {(ref.version, ref.id) for item in items.values() for ref in item.resolves}
    order = sorted(views, key=version_key)
    for before, after in itertools.pairwise(order):
        carried = {item.id: item for item in views[after].unsolved}
        for item in views[before].unsolved:
            if item.id in carried and (before, item.id) not in named:
                assert item.resolved_by == carried[item.id].resolved_by, (
                    before,
                    item.id,
                )
