# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Draw the pipeline of the latest release in README.md, as a Mermaid
flowchart between ``<!-- extrct-pipeline:start -->`` and
``<!-- extrct-pipeline:end -->``.

    uv run --no-sync python scripts/pipeline/render_readme.py          # write
    uv run --no-sync python scripts/pipeline/render_readme.py --check  # exit 1 if stale

The diagram comes from the newest frozen template
(``docling/engines/pipeline_template/releases/<version>.json``): one row per
phase, in order, the steps of a phase left to right, each step coloured by
who owns it (the provenance palette: Docling, patched in this fork, the
Amir Engine) and dashed when it is off by default. The marker lines stay;
only what is between them is replaced.
"""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

from docling.engines.pipeline_template import load_template, release_versions
from docling.engines.schemas import PipelineStep, PipelineTemplate

REPO = Path(__file__).resolve().parents[2]
README = REPO / "README.md"
START = "<!-- extrct-pipeline:start -->"
END = "<!-- extrct-pipeline:end -->"
# A model's name goes on a second line of its step only when it is short.
_MODEL_NAME_MAX = 30
_MODEL_LINE_MAX = 40
# Darker borders of the owner colours.
_STROKES = {
    "docling": "#1d4c7e",
    "docling_patched": "#7f4208",
    "amir_engine": "#0a554d",
}
_OFF_LEGEND = "#5b6470"
# Provenance's card for old bundles whose run.json does not record Docling's
# steps (provenance.py _docling_unrecorded), not a step of the pipeline.
NOT_DRAWN = frozenset({"docling_unrecorded"})


def latest_template() -> PipelineTemplate:
    versions = release_versions()
    if not versions:
        raise SystemExit("no frozen template under pipeline_template/releases/")
    template = load_template(versions[-1])
    assert template is not None
    return template


def _label(text: str) -> str:
    """*text* safe inside a quoted Mermaid label."""
    return text.replace("#", "#35;").replace('"', "#quot;").replace("<", "#lt;")


def _model_line(step: PipelineStep) -> str | None:
    names: list[str] = []
    for model in step.models:
        name = model.name
        if name is None or "_" in name:
            name = model.repo_id.rpartition("/")[2] if model.repo_id else None
        if name is None or len(name) > _MODEL_NAME_MAX:
            return None
        if name not in names:
            names.append(name)
    line = " · ".join(names)
    return line if names and len(line) <= _MODEL_LINE_MAX else None


def _node(step: PipelineStep) -> str:
    label = _label(step.title)
    model = _model_line(step)
    if model is not None:
        label += f"<br/>{_label(model)}"
    return f's_{step.key}["{label}"]'


def mermaid(template: PipelineTemplate) -> str:
    """The flowchart of *template*, without the code fence."""
    template = template.model_copy(
        update={"steps": [s for s in template.steps if s.key not in NOT_DRAWN]}
    )
    lines = [
        '%%{init: {"flowchart": {"nodeSpacing": 22, "rankSpacing": 26}}}%%',
        "flowchart TB",
    ]
    phase_ids: list[str] = []
    for number, phase in enumerate(template.phases, start=1):
        steps = [step for step in template.steps if step.phase == phase.key]
        if not steps:
            continue
        phase_id = f"p_{phase.key}"
        phase_ids.append(phase_id)
        lines.append(f'  subgraph {phase_id}["{number} · {_label(phase.title)}"]')
        lines.append("    direction LR")
        lines += [f"    {_node(step)}" for step in steps]
        if len(steps) > 1:
            lines.append("    " + " --> ".join(f"s_{step.key}" for step in steps))
        lines.append("  end")
    optional = {
        f"p_{phase.key}"
        for phase in template.phases
        if all(
            step.default_state != "ran"
            for step in template.steps
            if step.phase == phase.key
        )
    }
    for before, after in itertools.pairwise(phase_ids):
        arrow = "-.->" if after in optional else "-->"
        lines.append(f"  {before} {arrow} {after}")
    owners = template.owners
    legend = [f'l_{key}["{_label(style.label)}"]' for key, style in owners.items()] + [
        'l_off["off by default"]'
    ]
    lines.append('  subgraph legend["Legend"]')
    lines.append("    direction LR")
    lines.append("    " + " ~~~ ".join(legend))
    lines.append("  end")
    lines.append(f"  {phase_ids[-1]} ~~~ legend")
    for key, style in owners.items():
        stroke = _STROKES.get(key, style.color)
        lines.append(
            f"  classDef {key} fill:{style.color},stroke:{stroke},color:#ffffff"
        )
    lines.append("  classDef phase fill:none,stroke:#8b949e")
    lines.append(f"  classDef neutral fill:{_OFF_LEGEND},stroke:#3d434c,color:#ffffff")
    lines.append("  classDef off stroke:#ffffff,stroke-width:2px,stroke-dasharray:5 4")
    for key in owners:
        members = [f"s_{s.key}" for s in template.steps if s.owner == key]
        members.append(f"l_{key}")
        lines.append(f"  class {','.join(members)} {key}")
    off = [f"s_{s.key}" for s in template.steps if s.default_state != "ran"]
    lines.append(f"  class {','.join([*phase_ids, 'legend'])} phase")
    lines.append("  class l_off neutral")
    lines.append(f"  class {','.join([*off, 'l_off'])} off")
    return "\n".join(lines)


def block(template: PipelineTemplate) -> str:
    """What goes between the README markers (marker lines excluded)."""
    return (
        f"<!-- Generated by scripts/pipeline/render_readme.py from release "
        f"{template.version}; do not edit by hand. -->\n"
        f"```mermaid\n{mermaid(template)}\n```"
    )


def with_block(readme: str, content: str) -> str:
    """*readme* with *content* between the markers."""
    head, start, rest = readme.partition(START)
    middle, end, tail = rest.partition(END)
    if not start or not end:
        raise ValueError(f"README.md has no {START} ... {END} block")
    return f"{head}{START}\n{content}\n{END}{tail}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Draw the latest pipeline in README.md."
    )
    parser.add_argument(
        "--check", action="store_true", help="exit 1 when README.md is stale"
    )
    args = parser.parse_args(argv)
    current = README.read_text(encoding="utf-8")
    fresh = with_block(current, block(latest_template()))
    if args.check:
        if fresh != current:
            print("README.md: the pipeline diagram is stale; run render_readme.py")
            return 1
        print("README.md: the pipeline diagram is current")
        return 0
    if fresh != current:
        README.write_text(fresh, encoding="utf-8")
        print("README.md: pipeline diagram written")
    else:
        print("README.md: pipeline diagram already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
