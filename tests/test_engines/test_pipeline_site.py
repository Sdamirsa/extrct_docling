# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""The pipeline site (``website/``) and the README's pipeline diagram
against the templates and notes they are built from, and every command the
site's GPU picker can show against ``amir-batch`` itself."""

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
