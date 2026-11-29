# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Score the release set's synthetic bundles against their exact truths.

    uv run --no-sync python data/test/release-set/tools/score_synthetic.py \\
        data/test/release-set/conversions/<version> data/test/release-set/truth

Prints, per synthetic bundle: pages; every picture (page, type, confidence,
noise, caption) and how many content pictures got their truth type (or an
allowed alternate) and how many noise pictures were hidden; every truth
table paired with a converted one (by page and "Table N" caption), its
shape, and the cells whose text equals the truth's at the same row and
column, strictly (after Unicode NFKC and whitespace folding) and forgiving
dashes and the space before a footnote marker. Reads the bundles only.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path


def jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    return re.sub(r"\s+", " ", text).strip()


def loose(text: str | None) -> str | None:
    """Dashes as hyphens, no space before a footnote marker."""
    if text is None:
        return None
    text = re.sub("[\u2010-\u2015\u2212]", "-", text)
    return re.sub("\\s+([*\u2020\u2021\u00a7])", r"\1", text)


def page_of(record: dict) -> int | None:
    prov = record.get("prov") or []
    return prov[0]["page_no"] if prov else None


def top_of(record: dict) -> float:
    prov = record.get("prov") or []
    return -prov[0]["bbox"]["t"] if prov else 0.0


def grid_of(record: dict) -> dict[tuple[int, int], str]:
    cells: dict[tuple[int, int], str] = {}
    for cell in record.get("cells") or []:
        r0, r1 = cell["row_offset"]
        c0, c1 = cell["col_offset"]
        for r in range(r0, r1):
            for c in range(c0, c1):
                cells[(r, c)] = norm(cell.get("text", ""))
    return cells


def caption_number(text: str) -> int | None:
    m = re.match(r"\s*Table\s+(\d+)", text or "")
    return int(m.group(1)) if m else None


def score(bundle: Path, truth: dict) -> None:
    print(f"== {bundle.name}")
    run = json.loads((bundle / "run.json").read_text(encoding="utf-8"))
    print(
        f"   pages {run['output_summary']['page_count']} (truth {truth['counts']['pages']})"
    )
    figures = sorted(
        jsonl(bundle / "figures.jsonl"), key=lambda r: (page_of(r) or 0, top_of(r))
    )
    content = [f for f in truth["figures"] if not f["is_noise"]]
    noise = [f for f in truth["figures"] if f["is_noise"]]
    print(
        f"   pictures {len(figures)} (truth {len(truth['figures'])}: {len(content)} content + {len(noise)} noise)"
    )
    for rec in figures:
        print(
            f"     p{page_of(rec)} {rec['self_ref']:14} type={rec.get('figure_type')!s:14} "
            f"conf={rec.get('figure_type_confidence')!s:6} noise={rec.get('is_noise')} "
            f"generic={rec.get('generic_classifier_label')} cap={norm(rec.get('caption_text') or '')[:48]!r}"
        )
    by_page: dict[int, list[dict]] = {}
    for f in content:
        by_page.setdefault(f["page"], []).append(f)
    right_types = 0
    for page, items in sorted(by_page.items()):
        got = [r for r in figures if page_of(r) == page and not r.get("is_noise")]
        for t in items:
            allowed = {t["figure_type"], *t.get("alternate_types", [])}
            hit = next((r for r in got if r.get("figure_type") in allowed), None)
            right_types += hit is not None
    hidden_content = [r for r in figures if r.get("is_noise") and page_of(r) != 1]
    shown_noise = [
        r
        for r in figures
        if page_of(r) == 1 and not r.get("is_noise") and r.get("figure_type") == "other"
    ]
    print(
        f"   content figure types right: {right_types} of {len(content)}; "
        f"noise hidden: {sum(1 for r in figures if r.get('is_noise'))} (truth {len(noise)}); "
        f"hidden off page 1: {len(hidden_content)}; page-1 'other' shown: {len(shown_noise)}"
    )
    tables = jsonl(bundle / "tables.jsonl")
    print(f"   tables {len(tables)} (truth {len(truth['tables'])})")
    for t in truth["tables"]:
        cands = [
            r for r in tables if page_of(r) == t["page"] or len(truth["tables"]) == 1
        ]
        if t["table"] is not None:
            numbered = [
                r
                for r in cands
                if caption_number(r.get("caption_text", "")) == t["table"]
            ]
            cands = numbered or cands
        if not cands:
            print(f"     table {t['table']}: not found on page {t['page']}")
            continue
        best = None
        for r in cands:
            g = grid_of(r)
            want = {
                (i, j): norm(v)
                for i, row in enumerate(t["grid"])
                for j, v in enumerate(row)
            }
            right = sum(1 for k, v in want.items() if g.get(k) == v)
            near = sum(1 for k, v in want.items() if loose(g.get(k)) == loose(v))
            empty_rows = sorted({k[0] for k, v in want.items() if g.get(k) is None})
            if best is None or right > best[0]:
                best = (right, near, len(want), r, empty_rows)
        right, near, total, r, empty_rows = best
        print(
            f"     table {t['table']}: {r['self_ref']} {r.get('structure_model')} "
            f"{r.get('num_rows')}x{r.get('num_cols')} (truth {t['num_rows']}x{t['num_cols']}), "
            f"cells right {right}/{total} ({right / total:.1%}), "
            f"ignoring dashes and marker spaces {near}/{total} ({near / total:.1%}); "
            f"rows with an empty cell: {empty_rows}"
        )


def main() -> None:
    conversions, truth_dir = Path(sys.argv[1]), Path(sys.argv[2])
    for truth_path in sorted(truth_dir.glob("*.json")):
        bundle = conversions / truth_path.stem
        if (bundle / "run.json").is_file():
            score(bundle, json.loads(truth_path.read_text(encoding="utf-8")))
        else:
            print(f"== {truth_path.stem}: no bundle")


if __name__ == "__main__":
    main()
