# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT
# The documents are typeset: their strings hold en dashes and minus signs.
# ruff: noqa: RUF001

"""Make the synthetic inputs of the release set and the truth of each.

Every word, number, name and image these files hold is invented by this
script; the generated documents are dedicated to the public domain
(CC0-1.0). They stand in for what the maintainer's own paper
(``showcase/Public-test-manuscript.pdf``, single column, from Word) does
not exercise. From the repository root:

    uv run --no-sync python data/test/release-set/tools/make_synthetic.py \\
        --out data/test/release-set/inputs --truth data/test/release-set/truth

Intermediates (the PNGs, the article's .docx, LibreOffice's raw PDF and
profile, the page raster) go to a temporary folder that is removed at the
end. It writes:

``inputs/synthetic-two-column.pdf``
    A two-column article of a fictional journal, built as a .docx with
    python-docx (continuous section breaks switch between one and two
    columns) and printed to PDF by LibreOffice (``soffice --headless``).
    Masthead logo and two badges (noise), title block, structured abstract,
    numbered sections, references; seven figures (a CONSORT-like flow
    diagram, a 12-lead ECG, ROC curves, a confusion-matrix heatmap, a grouped
    bar chart with value labels, a line chart with error bars, a
    Shepp-Logan phantom as an MRI-like image) and three tables, the third
    (45 rows x 9 columns: two header rows, 42 sites, a pooled row) in a
    one-column section on top of page 3. 4 pages, A4.
``inputs/synthetic-two-column-p2-scan.pdf``
    Page 2 of the article (the page that holds Table 1, also Table 2, the
    ECG and the ROC curves) rasterised with ``pdftoppm -r 200 -gray``,
    rotated by 0.4 degrees, with light Gaussian noise from a fixed seed,
    saved by Pillow as a one-image PDF with no text layer and fixed title
    and dates.
``inputs/synthetic-table.docx``
    A Word file whose one table has merged header cells (3 header rows, a
    row-label header spanning them, a group header over 4 columns, two
    sub-group headers over 2 each) and 7 data rows, with three footnotes
    and a source line.
``truth/<input stem>.json``
    What each input holds, exactly: counts, every chart's plotted values,
    every table's grid with its spans, figure types, noise pictures; see
    ``truth/README.md``.

Reproducibility (checked by running the script twice and comparing sha256):

- ``synthetic-table.docx`` is byte-reproducible: fixed core properties
  (created, modified, author, title) and the zip entries rewritten with a
  fixed date.
- ``synthetic-two-column.pdf`` is byte-reproducible with the same
  LibreOffice (24.2), fonts (Liberation), matplotlib, numpy and Pillow, but
  only because the script repairs it: LibreOffice stamps the conversion
  time into ``/CreationDate`` and puts a random ``/ID`` and its own
  ``/DocChecksum`` (an MD5 that covers the time) into the trailer. The
  script overwrites all three in place with values of the same length (the
  date with 2026-11-29 00:00:00 UTC, the ID and checksum with a hash of the
  file with them zeroed), so the xref offsets stay valid. LibreOffice runs
  with ``TZ=UTC`` and its own temporary profile.
- ``synthetic-two-column-p2-scan.pdf`` is byte-reproducible: the page
  raster is the same on every run, the noise has a fixed seed and the PDF's
  dates and title are fixed.
- The truth files are byte-reproducible.

A different LibreOffice or font set may move text between pages; the script
then stops (exit 1) when the page count or the page of a figure or table
differs from ``EXPECTED_*`` below, the layout checked by eye on the page
renders.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import NormalDist
from typing import Literal

import matplotlib
import numpy as np
from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.section import Section
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import _Element
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Polygon
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

SEED = 20261129
FIXED_DATE = datetime(2026, 11, 29, 0, 0, 0)
ZIP_DATE = (2026, 11, 29, 0, 0, 0)
PDF_DATE_DIGITS = b"20261129000000"
PDF_STRUCT_DATE = time.strptime("2026-11-29", "%Y-%m-%d")
SCHEMA_ID = "extrct.release-set-truth/1"
MADE_BY = "data/test/release-set/tools/make_synthetic.py"
LICENCE = "CC0-1.0"

ARTICLE_STEM = "synthetic-two-column"
TABLE_STEM = "synthetic-table"
# The layout LibreOffice 24.2 gives the article (checked by eye).
EXPECTED_ARTICLE_PAGES = 4
EXPECTED_FIGURE_PAGES = {1: 1, 2: 2, 3: 2, 4: 3, 5: 3, 6: 4, 7: 4}
EXPECTED_TABLE_PAGES = {1: 2, 2: 2, 3: 3}
SCAN_TABLE = 1
SCAN_DPI = 200
SCAN_ROTATION_DEG = 0.4
SCAN_NOISE_SIGMA = 4.0
SCAN_JPEG_QUALITY = 75

SYNTHETIC_NOTE = (
    "SYNTHETIC TEST DOCUMENT: all names, data, results and references are "
    "invented. Public domain (CC0-1.0)."
)
JOURNAL = "Synthetic Journal of Cardiac Testing"
JOURNAL_ABBR = "Synth J Card Test"
AUTHORS = ("Mara Testwell", "Ilan Sampleton", "Nora Fixture", "Theo Dummond")
EMAIL = "mara.testwell@example.org"

SERIF = "Liberation Serif"
SANS = "Liberation Sans"
PAGE_W_IN = 8.27
PAGE_H_IN = 11.69
MARGIN_LR_IN = 0.7
MARGIN_TOP_IN = 0.75
MARGIN_BOTTOM_IN = 0.7
COL_GAP_IN = 0.25
TEXT_W_IN = PAGE_W_IN - 2 * MARGIN_LR_IN
COL_W_IN = round((TEXT_W_IN - COL_GAP_IN) / 2, 2)
CHART_DPI = 300
matplotlib.rcParams["font.family"] = SANS

BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILION = "#D55E00"
GREY = "#7F7F7F"
NAVY = "#1F3A5F"
MARKS = "*†‡§"

FigureType = Literal[
    "ecg",
    "mri",
    "ct",
    "flow_diagram",
    "bar_chart",
    "line_chart",
    "roc_curve",
    "heatmap",
    "table_image",
    "other",
]
ChartKind = Literal["grouped_bar", "line", "heatmap"]


# --------------------------------------------------------------------------
# Truth records
# --------------------------------------------------------------------------


class Counts(BaseModel):
    pages: int
    pictures: int
    content_pictures: int
    noise_pictures: int
    tables: int
    charts: int


class Point(BaseModel):
    x: float | str
    y: float
    # Half-width of a symmetric error bar: it runs from y - err to y + err.
    err: float | None = None


class SeriesValues(BaseModel):
    name: str
    points: list[Point]


class AxisTruth(BaseModel):
    label: str
    scale: Literal["linear", "categorical"]
    range: list[float] | None = None
    categories: list[str] | None = None


class ChartTruth(BaseModel):
    figure: int
    caption: str
    page: int
    figure_type: FigureType
    kind: ChartKind
    x_axis: AxisTruth
    y_axis: AxisTruth
    legend: list[str]
    series: list[SeriesValues]
    values_printed: bool
    notes: list[str] = Field(default_factory=list)


class DiagramBox(BaseModel):
    id: str
    text: str


class DiagramEdge(BaseModel):
    source: str
    target: str


class DiagramTruth(BaseModel):
    figure: int
    caption: str
    page: int
    boxes: list[DiagramBox]
    edges: list[DiagramEdge]


class FigureTruth(BaseModel):
    figure: int | None
    name: str
    caption: str | None
    page: int
    figure_type: FigureType
    alternate_types: list[FigureType] = Field(default_factory=list)
    is_noise: bool
    parameters: dict[str, float | str] = Field(default_factory=dict)


class SpanCell(BaseModel):
    row: int
    col: int
    row_span: int
    col_span: int
    text: str


class TableTruth(BaseModel):
    table: int | None
    caption: str
    page: int
    num_rows: int
    num_cols: int
    header_rows: int
    # Every row of the grid; a merged cell's text is repeated in every
    # position it covers (Docling's grid convention), and listed in spans.
    grid: list[list[str]]
    spans: list[SpanCell]
    footnotes: list[str]


class NoiseTruth(BaseModel):
    name: str
    kind: Literal["logo", "badge"]
    page: int
    text_in_image: str


class SourcePage(BaseModel):
    pdf: str
    page: int
    dpi: int
    greyscale: bool
    rotation_degrees: float
    noise_sigma: float
    noise_seed: list[int]
    jpeg_quality: int


class InputTruth(BaseModel):
    model_config = ConfigDict(validate_by_name=True, serialize_by_alias=True)

    schema_id: str = Field(default=SCHEMA_ID, alias="schema")
    input: str
    synthetic: bool = True
    licence: str = LICENCE
    made_by: str = MADE_BY
    description: str
    counts: Counts
    figures: list[FigureTruth]
    charts: list[ChartTruth]
    diagrams: list[DiagramTruth]
    tables: list[TableTruth]
    noise: list[NoiseTruth]
    source_page: SourcePage | None = None
    # The born-digital page's own text (pdftotext), what OCR should read.
    page_text: str | None = None


# --------------------------------------------------------------------------
# Data of the article
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Span:
    row: int
    col: int
    row_span: int
    col_span: int


@dataclass(frozen=True)
class TableSpec:
    number: int | None
    caption: str
    grid: list[list[str]]
    header_rows: int
    spans: list[Span]
    footnotes: list[str]
    widths_in: list[float]
    font_pt: float

    def truth(self, page: int) -> TableTruth:
        return TableTruth(
            table=self.number,
            caption=self.caption,
            page=page,
            num_rows=len(self.grid),
            num_cols=len(self.grid[0]),
            header_rows=self.header_rows,
            grid=self.grid,
            spans=[
                SpanCell(
                    row=s.row,
                    col=s.col,
                    row_span=s.row_span,
                    col_span=s.col_span,
                    text=self.grid[s.row][s.col],
                )
                for s in self.spans
            ],
            footnotes=self.footnotes,
        )


@dataclass(frozen=True)
class FlowBox:
    id: str
    lines: tuple[str, ...]
    cx: float
    cy: float
    w: float
    h: float
    left: bool = False

    @property
    def text(self) -> str:
        return " ".join(" ".join(line.split()) for line in self.lines)


@dataclass(frozen=True)
class Figures:
    flow: Path
    ecg: Path
    roc: Path
    confusion: Path
    bars: Path
    line: Path
    phantom: Path
    logo: Path
    badge_open: Path
    badge_version: Path


FLOW_BOXES = (
    FlowBox("assessed", ("Assessed for eligibility", "(n = 1,024)"), 27, 113, 40, 9),
    FlowBox(
        "excluded",
        (
            "Excluded (n = 414)",
            "• No stored digital ECG (n = 187)",
            "• No echocardiogram within",
            "   30 days (n = 151)",
            "• Declined consent (n = 76)",
        ),
        75,
        96,
        48,
        21,
        left=True,
    ),
    FlowBox(
        "enrolled", ("Enrolled and randomly", "assigned 2:1 (n = 610)"), 27, 79, 40, 9
    ),
    FlowBox("derivation", ("Derivation cohort", "(n = 412)"), 24, 59, 44, 8),
    FlowBox("validation", ("Validation cohort", "(n = 198)"), 76, 59, 44, 8),
    FlowBox(
        "derivation_excluded",
        ("Excluded from analysis (n = 7)", "• Poor signal quality (n = 7)"),
        24,
        41,
        44,
        9,
    ),
    FlowBox(
        "validation_excluded", ("Excluded from analysis", "(n = 0)"), 76, 41, 44, 9
    ),
    FlowBox("derivation_analysed", ("Analysed (n = 405)",), 24, 24, 44, 7),
    FlowBox("validation_analysed", ("Analysed (n = 198)",), 76, 24, 44, 7),
)
FLOW_EDGES = (
    ("assessed", "enrolled"),
    ("assessed", "excluded"),
    ("enrolled", "derivation"),
    ("enrolled", "validation"),
    ("derivation", "derivation_excluded"),
    ("derivation_excluded", "derivation_analysed"),
    ("validation", "validation_excluded"),
    ("validation_excluded", "validation_analysed"),
)

ROC_FPR = (
    0.0, 0.01, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20,
    0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0,
)  # fmt: skip
# Binormal ROC curves, TPR = Phi(a + b * Phi^-1(FPR)).
ROC_MODELS = (
    ("Model A (ECG only)", 1.30, 1.0),
    ("Model B (ECG + clinical)", 1.95, 0.9),
)

CM_CLASSES = ("Normal", "Mildly reduced", "Reduced")
CM_TICKS = ("Normal\n(≥ 50%)", "Mildly reduced\n(41–49%)", "Reduced\n(≤ 40%)")
CONFUSION = ((104, 12, 4), (9, 27, 6), (2, 5, 29))

AGE_GROUPS = ("18–44", "45–64", "65–79", "≥ 80")
AGE_SENS = (88.2, 84.6, 80.3, 74.1)
AGE_SPEC = (91.5, 89.0, 85.7, 81.2)

MONTHS = (0.0, 3.0, 6.0, 9.0, 12.0)
LVEF_LOW = ((58.4, 4.1), (58.1, 4.3), (57.6, 4.6), (57.9, 4.4), (57.2, 4.8))
LVEF_HIGH = ((41.2, 6.3), (42.5, 6.1), (43.9, 6.6), (44.8, 6.0), (45.3, 6.4))

# Binary counts for reduced LVEF in the validation cohort: TP, FN, FP, TN.
BINARY_COUNTS = {
    "Model A (ECG only)": (26, 10, 16, 146),
    "Model B (ECG + clinical)": (29, 7, 10, 152),
    "Clinical score only": (22, 14, 26, 136),
}

ECG_HEART_RATE = 75.0
ECG_FS = 500
ECG_SECONDS = 10.0
ECG_PAPER_MM_S = 25.0
ECG_GAIN_MM_MV = 10.0
# Gaussian waves per beat: (offset from R in s, width in s).
ECG_WAVES = (
    (-0.18, 0.025),
    (-0.035, 0.009),
    (0.0, 0.011),
    (0.035, 0.010),
    (0.26, 0.045),
)
# Amplitudes (mV) of P, Q, R, S, T per lead.
ECG_LEADS: dict[str, tuple[float, float, float, float, float]] = {
    "I": (0.08, -0.05, 0.60, -0.10, 0.20),
    "II": (0.15, -0.08, 1.10, -0.20, 0.30),
    "III": (0.07, -0.05, 0.50, -0.15, 0.10),
    "aVR": (-0.11, 0.05, -0.80, 0.15, -0.25),
    "aVL": (0.03, -0.03, 0.30, -0.05, 0.08),
    "aVF": (0.11, -0.06, 0.80, -0.18, 0.20),
    "V1": (0.06, 0.00, 0.25, -1.00, -0.05),
    "V2": (0.08, 0.00, 0.50, -1.30, 0.35),
    "V3": (0.08, -0.02, 0.90, -0.80, 0.40),
    "V4": (0.08, -0.05, 1.40, -0.40, 0.40),
    "V5": (0.08, -0.08, 1.30, -0.20, 0.30),
    "V6": (0.08, -0.08, 1.00, -0.10, 0.25),
}
ECG_LAYOUT = (
    ("I", "aVR", "V1", "V4"),
    ("II", "aVL", "V2", "V5"),
    ("III", "aVF", "V3", "V6"),
)

# Modified Shepp-Logan phantom (Toft): intensity, semi-axes a, b, centre
# x0, y0 and rotation in degrees, on [-1, 1] x [-1, 1].
SHEPP_LOGAN = (
    (1.0, 0.6900, 0.9200, 0.00, 0.0000, 0.0),
    (-0.8, 0.6624, 0.8740, 0.00, -0.0184, 0.0),
    (-0.2, 0.1100, 0.3100, 0.22, 0.0000, -18.0),
    (-0.2, 0.1600, 0.4100, -0.22, 0.0000, 18.0),
    (0.1, 0.2100, 0.2500, 0.00, 0.3500, 0.0),
    (0.1, 0.0460, 0.0460, 0.00, 0.1000, 0.0),
    (0.1, 0.0460, 0.0460, 0.00, -0.1000, 0.0),
    (0.1, 0.0460, 0.0230, -0.08, -0.6050, 0.0),
    (0.1, 0.0230, 0.0230, 0.00, -0.6060, 0.0),
    (0.1, 0.0230, 0.0460, 0.06, -0.6050, 0.0),
)
PHANTOM_PX = 256

BASELINE: tuple[tuple[str, str | tuple[int, int], str | tuple[int, int]], ...] = (
    ("Age, years, mean (SD)", "63.4 (12.1)", "62.8 (12.6)"),
    ("Female sex", (182, 405), (91, 198)),
    ("BMI, kg/m², mean (SD)", "27.6 (4.8)", "27.9 (5.1)"),
    ("Hypertension", (221, 405), (104, 198)),
    ("Diabetes mellitus", (97, 405), (45, 198)),
    ("Atrial fibrillation", (58, 405), (27, 198)),
    ("LVEF, %, mean (SD)", "52.1 (11.8)", "51.7 (12.2)"),
    ("LVEF ≤ 40%", (74, 405), (36, 198)),
    ("QRS duration, ms, median (IQR)", "98 (88–112)", "97 (87–110)"),
)

CAPTIONS = {
    1: "Flow of participants through the study (synthetic data).",
    2: (
        "Synthetic 12-lead ECG in sinus rhythm at 75 beats per minute, with a "
        "lead II rhythm strip (25 mm/s, 10 mm/mV). The waveform was generated, "
        "not recorded."
    ),
    3: (
        "Receiver operating characteristic curves of Model A and Model B for "
        "reduced LVEF (≤ 40%) in the validation cohort (n = 198)."
    ),
    4: (
        "Confusion matrix of Model B against echocardiography in the validation "
        "cohort (n = 198); cells give the number of participants."
    ),
    5: "Sensitivity and specificity of Model B by age group in the derivation cohort.",
    6: (
        "Mean LVEF at follow-up by predicted risk group; error bars show one "
        "standard deviation."
    ),
    7: (
        "Digital head phantom (modified Shepp–Logan, computed from its ellipse "
        "definition) reconstructed as an MRI-like image; not a patient image."
    ),
}
FIGURE_NAMES = {
    1: "flow diagram",
    2: "12-lead ECG",
    3: "ROC curves",
    4: "confusion matrix",
    5: "grouped bar chart",
    6: "line chart with error bars",
    7: "Shepp-Logan phantom",
}
FIGURE_TYPES: dict[int, tuple[FigureType, list[FigureType]]] = {
    1: ("flow_diagram", []),
    2: ("ecg", []),
    3: ("roc_curve", ["line_chart"]),
    4: ("heatmap", []),
    5: ("bar_chart", []),
    6: ("line_chart", []),
    7: ("mri", ["ct"]),
}


@dataclass(frozen=True)
class Roc:
    name: str
    fpr: tuple[float, ...]
    tpr: tuple[float, ...]
    auc: float

    @property
    def label(self) -> str:
        return f"{self.name}, AUC = {self.auc:.2f}"


def _roc_curves() -> list[Roc]:
    nd = NormalDist()
    curves = []
    for name, a, b in ROC_MODELS:
        tpr = []
        for f in ROC_FPR:
            if f <= 0.0:
                tpr.append(0.0)
            elif f >= 1.0:
                tpr.append(1.0)
            else:
                tpr.append(round(nd.cdf(a + b * nd.inv_cdf(f)), 3))
        auc = sum(
            (ROC_FPR[i + 1] - ROC_FPR[i]) * (tpr[i + 1] + tpr[i]) / 2
            for i in range(len(ROC_FPR) - 1)
        )
        curves.append(Roc(name, ROC_FPR, tuple(tpr), round(auc, 3)))
    return curves


def _pct(k: int, n: int) -> str:
    return f"{k} ({100 * k / n:.1f})"


def _cell(value: str | tuple[int, int]) -> str:
    return value if isinstance(value, str) else _pct(*value)


def _table1() -> TableSpec:
    grid = [["Characteristic", "Derivation (n = 405)", "Validation (n = 198)"]]
    grid += [[label, _cell(a), _cell(b)] for label, a, b in BASELINE]
    return TableSpec(
        number=1,
        caption=(
            "Baseline characteristics of the derivation and validation cohorts "
            "(synthetic data)."
        ),
        grid=grid,
        header_rows=1,
        spans=[],
        footnotes=[
            "Values are n (%) unless stated otherwise. SD, standard deviation; "
            "IQR, interquartile range; BMI, body mass index; LVEF, left "
            "ventricular ejection fraction."
        ],
        widths_in=[1.55, 0.88, 0.88],
        font_pt=7.5,
    )


def _table2(rocs: list[Roc]) -> TableSpec:
    aucs = {
        rocs[
            0
        ].name: f"{rocs[0].auc:.2f} ({rocs[0].auc - 0.06:.2f}–{rocs[0].auc + 0.05:.2f})",
        rocs[
            1
        ].name: f"{rocs[1].auc:.2f} ({rocs[1].auc - 0.05:.2f}–{rocs[1].auc + 0.04:.2f})",
        "Clinical score only": "0.71 (0.63–0.79)",
    }
    grid = [["Model", "AUC (95% CI)", "Sens, %", "Spec, %", "F1"]]
    for name, (tp, fn, fp, tn) in BINARY_COUNTS.items():
        grid.append(
            [
                name,
                aucs[name],
                f"{100 * tp / (tp + fn):.1f}",
                f"{100 * tn / (tn + fp):.1f}",
                f"{2 * tp / (2 * tp + fp + fn):.2f}",
            ]
        )
    return TableSpec(
        number=2,
        caption="Diagnostic performance for reduced LVEF (≤ 40%) in the validation cohort (n = 198).",
        grid=grid,
        header_rows=1,
        spans=[],
        footnotes=[
            "AUC, area under the receiver operating characteristic curve; CI, "
            "confidence interval; Sens, sensitivity; Spec, specificity. The "
            "clinical score used age, sex, BMI, hypertension and diabetes mellitus."
        ],
        widths_in=[1.12, 0.86, 0.45, 0.45, 0.43],
        font_pt=7.0,
    )


def _table3() -> TableSpec:
    rng = np.random.default_rng([SEED, 3])
    n_sites = 42
    counts = 6 + rng.multinomial(603 - 6 * n_sites, np.full(n_sites, 1 / n_sites))
    age = rng.normal(62.5, 3.0, n_sites)
    age_sd = rng.uniform(9.5, 14.5, n_sites)
    female = rng.uniform(38.0, 54.0, n_sites)
    perf = np.column_stack(
        [
            rng.uniform(70.0, 95.0, n_sites),
            rng.uniform(82.0, 97.0, n_sites),
            rng.uniform(55.0, 85.0, n_sites),
            rng.uniform(92.0, 99.0, n_sites),
        ]
    )
    head0 = ["Site", "Region", "n", "Age, years, mean (SD)", "Female, %"]
    group = "Model B performance, %"
    grid = [
        [*head0, group, group, group, group],
        [*head0, "Sens", "Spec", "PPV", "NPV"],
    ]
    for i in range(n_sites):
        grid.append(
            [
                f"S{i + 1:02d}",
                "ABCDEF"[i // 7],
                str(int(counts[i])),
                f"{age[i]:.1f} ({age_sd[i]:.1f})",
                f"{female[i]:.1f}",
                *(f"{v:.1f}" for v in perf[i]),
            ]
        )
    w = counts / counts.sum()
    grid.append(
        [
            "All sites",
            "A–F",
            str(int(counts.sum())),
            f"{float(w @ age):.1f} ({float(w @ age_sd):.1f})",
            f"{float(w @ female):.1f}",
            *(f"{float(w @ perf[:, j]):.1f}" for j in range(4)),
        ]
    )
    return TableSpec(
        number=3,
        caption=(
            "Participants and performance of Model B by site (derivation and "
            "validation cohorts combined, n = 603; synthetic data)."
        ),
        grid=grid,
        header_rows=2,
        spans=[Span(0, c, 2, 1) for c in range(5)] + [Span(0, 5, 1, 4)],
        footnotes=[
            "Region codes A–F and site codes are invented. Sens, sensitivity; "
            "Spec, specificity; PPV, positive predictive value; NPV, negative "
            "predictive value. The last row pools all sites."
        ],
        widths_in=[0.55, 0.6, 0.45, 1.25, 0.8, 0.8, 0.8, 0.8, 0.8],
        font_pt=7.0,
    )


def _survey_table() -> TableSpec:
    rng = np.random.default_rng([SEED, 4])
    years = ("2014", "2016", "2018", "2020§", "2022", "2024", "2026")
    base = np.array([18.0, 15.5, 30.0, 27.0])
    slope = np.array([1.6, 1.9, 1.8, 2.2])
    group = "Daily recreational screen time ≥ 4 hours, % (95% CI)*"
    school, free = "School days†", "Non-school days†"
    grid = [
        ["Survey year", group, group, group, group],
        ["Survey year", school, school, free, free],
        ["Survey year", "Boys", "Girls", "Boys", "Girls"],
    ]
    for k, year in enumerate(years):
        est = (
            base
            + slope * k
            + rng.normal(0.0, 0.6, 4)
            + (3.0 if year.endswith("§") else 0.0)
        )
        half = rng.uniform(1.2, 2.4, 4)
        grid.append(
            [year]
            + [
                f"{e:.1f} ({e - h * 0.95:.1f}–{e + h * 1.05:.1f})"
                for e, h in zip(est, half, strict=True)
            ]
        )
    return TableSpec(
        number=None,
        caption=(
            "TABLE. Percentage of adolescents aged 13–17 years who reported 4 hours "
            "or more of daily recreational screen time, by survey year, type of day "
            "and sex — Invented Regional Youth Survey, 2014–2026"
        ),
        grid=grid,
        header_rows=3,
        spans=[Span(0, 0, 3, 1), Span(0, 1, 1, 4), Span(1, 1, 1, 2), Span(1, 3, 1, 2)],
        footnotes=[
            "* Weighted percentages with 95% confidence intervals (CI) from "
            "Taylor-series linearisation. All values are invented.",
            "† School days are Monday to Friday in term time; non-school days are "
            "weekends and school holidays.",
            "§ In 2020 the survey was completed online only; its estimates may not "
            "be comparable with those of other years.",
            "Source: Invented Regional Youth Survey (IRYS), a synthetic data set "
            "made for software testing. Dedicated to the public domain (CC0-1.0).",
        ],
        widths_in=[1.1, 1.35, 1.35, 1.35, 1.35],
        font_pt=9.0,
    )


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------


def _new_figure(w_in: float, h_in: float) -> Figure:
    fig = Figure(figsize=(w_in, h_in))
    fig.set_facecolor("white")
    return fig


def _save_png(fig: Figure, path: Path, dpi: int = CHART_DPI) -> None:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    Image.open(buf).convert("RGB").save(path, format="PNG", optimize=True)


def _style_axes(ax: Axes) -> None:
    ax.tick_params(labelsize=6.5, width=0.6, length=2.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(0.6)


def _draw_flow(path: Path) -> None:
    fig = _new_figure(COL_W_IN, 3.35)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_xlim(0, 100)
    ax.set_ylim(17, 120)
    ax.axis("off")
    boxes = {b.id: b for b in FLOW_BOXES}
    for b in FLOW_BOXES:
        ax.add_patch(
            FancyBboxPatch(
                (b.cx - b.w / 2, b.cy - b.h / 2),
                b.w,
                b.h,
                boxstyle="square,pad=0",
                fc="white",
                ec="black",
                lw=0.6,
            )
        )
        x = b.cx - b.w / 2 + 1.5 if b.left else b.cx
        ax.text(
            x,
            b.cy,
            "\n".join(b.lines),
            ha="left" if b.left else "center",
            va="center",
            fontsize=6.0,
            linespacing=1.25,
        )

    def arrow(x0: float, y0: float, x1: float, y1: float) -> None:
        ax.annotate(
            "",
            xy=(x1, y1),
            xytext=(x0, y0),
            arrowprops={
                "arrowstyle": "-|>",
                "lw": 0.6,
                "color": "black",
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )

    def line(xs: list[float], ys: list[float]) -> None:
        ax.plot(xs, ys, color="black", lw=0.6, solid_capstyle="butt")

    a, x, e = boxes["assessed"], boxes["excluded"], boxes["enrolled"]
    arrow(a.cx, a.cy - a.h / 2, e.cx, e.cy + e.h / 2)
    arrow(a.cx, x.cy, x.cx - x.w / 2, x.cy)
    d, v = boxes["derivation"], boxes["validation"]
    split_y = (e.cy - e.h / 2 + d.cy + d.h / 2) / 2
    line([e.cx, e.cx], [e.cy - e.h / 2, split_y])
    line([d.cx, v.cx], [split_y, split_y])
    arrow(d.cx, split_y, d.cx, d.cy + d.h / 2)
    arrow(v.cx, split_y, v.cx, v.cy + v.h / 2)
    for top, bottom in (
        ("derivation", "derivation_excluded"),
        ("derivation_excluded", "derivation_analysed"),
        ("validation", "validation_excluded"),
        ("validation_excluded", "validation_analysed"),
    ):
        t, b = boxes[top], boxes[bottom]
        arrow(t.cx, t.cy - t.h / 2, b.cx, b.cy + b.h / 2)
    _save_png(fig, path)


def _ecg_signal(lead: str, t: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    amps = ECG_LEADS[lead]
    rr = 60.0 / ECG_HEART_RATE
    sig = np.zeros_like(t)
    beat = 0.32
    while beat < t[-1] + 0.5:
        for (offset, width), amp in zip(ECG_WAVES, amps, strict=True):
            sig += amp * np.exp(-0.5 * ((t - beat - offset) / width) ** 2)
        beat += rr
    wander = 0.03 * np.sin(2 * np.pi * 0.3 * t + rng.uniform(0, 2 * np.pi))
    return sig + wander + rng.normal(0.0, 0.008, t.size)


def _draw_ecg(path: Path) -> None:
    rng = np.random.default_rng([SEED, 2])
    t = np.arange(0, ECG_SECONDS, 1 / ECG_FS)
    signals = {lead: _ecg_signal(lead, t, rng) for lead in ECG_LEADS}
    x0, row_h = 7.0, 26.0
    width_mm = x0 + ECG_SECONDS * ECG_PAPER_MM_S + 2
    height_mm = 4 * row_h + 8
    fig = _new_figure(COL_W_IN, COL_W_IN * height_mm / width_mm)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_xlim(0, width_mm)
    ax.set_ylim(0, height_mm)
    ax.axis("off")
    for step, color, lw in ((1, "#f6cccc", 0.15), (5, "#e58f8f", 0.35)):
        xs = np.arange(0, width_mm + 0.01, step)
        ys = np.arange(0, height_mm + 0.01, step)
        segs = [[(x, 0), (x, height_mm)] for x in xs] + [
            [(0, y), (width_mm, y)] for y in ys
        ]
        ax.add_collection(LineCollection(segs, colors=color, linewidths=lw))
    seg_s = ECG_SECONDS / 4
    n_seg = int(seg_s * ECG_FS)
    for r in range(4):
        base = height_mm - 4 - row_h / 2 - r * row_h
        ax.plot(
            [1, 2, 2, 5, 5, 6],
            [base, base, base + ECG_GAIN_MM_MV, base + ECG_GAIN_MM_MV, base, base],
            color="black",
            lw=0.45,
        )
        leads = ECG_LAYOUT[r] if r < 3 else ("II",)
        for c, lead in enumerate(leads):
            sl = slice(c * n_seg, (c + 1) * n_seg) if r < 3 else slice(None)
            xs = x0 + t[sl] * ECG_PAPER_MM_S
            ax.plot(
                xs, base + signals[lead][sl] * ECG_GAIN_MM_MV, color="black", lw=0.45
            )
            ax.text(xs[0] + 0.8, base + 7.5, lead, fontsize=4.5)
            if r < 3 and c > 0:
                ax.plot([xs[0], xs[0]], [base - 2, base + 2], color="black", lw=0.45)
    ax.text(
        x0,
        1.2,
        "25 mm/s   10 mm/mV   0.5–40 Hz   HR 75/min   synthetic",
        fontsize=4.0,
    )
    _save_png(fig, path, dpi=400)


def _draw_roc(path: Path, rocs: list[Roc]) -> None:
    fig = _new_figure(COL_W_IN, 2.75)
    ax = fig.add_axes((0.16, 0.15, 0.62, 0.80))
    ax.plot([0, 1], [0, 1], color=GREY, lw=0.8, ls=":", label="Chance, AUC = 0.50")
    for roc, color, ls in zip(rocs, (ORANGE, BLUE), ("--", "-"), strict=True):
        ax.plot(roc.fpr, roc.tpr, color=color, lw=1.3, ls=ls, label=roc.label)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.0)
    ax.set_xticks(np.linspace(0, 1, 6))
    ax.set_yticks(np.linspace(0, 1, 6))
    ax.set_xlabel("1 − specificity", fontsize=7)
    ax.set_ylabel("Sensitivity", fontsize=7)
    ax.set_aspect("equal")
    _style_axes(ax)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], fontsize=6, frameon=False, loc="lower right")
    _save_png(fig, path)


def _draw_confusion(path: Path) -> None:
    fig = _new_figure(COL_W_IN, 2.6)
    ax = fig.add_axes((0.27, 0.22, 0.52, 0.70))
    cm = np.array(CONFUSION)
    im = ax.imshow(cm, cmap="Blues", vmin=0, vmax=int(cm.max()))
    for i in range(3):
        for j in range(3):
            ax.text(
                j,
                i,
                str(cm[i, j]),
                ha="center",
                va="center",
                fontsize=8,
                color="white" if cm[i, j] > cm.max() / 2 else "black",
            )
    ax.set_xticks(range(3), CM_TICKS, fontsize=6)
    ax.set_yticks(range(3), CM_TICKS, fontsize=6)
    ax.set_xlabel("Predicted class (Model B)", fontsize=7)
    ax.set_ylabel("True class (echocardiography)", fontsize=7)
    ax.tick_params(length=0)
    cax = fig.add_axes((0.82, 0.22, 0.03, 0.70))
    cb = fig.colorbar(im, cax=cax)
    cb.ax.tick_params(labelsize=6, width=0.5, length=2)
    cb.set_label("Participants (n)", fontsize=6.5)
    cb.outline.set_linewidth(0.5)
    _save_png(fig, path)


def _draw_bars(path: Path) -> None:
    fig = _new_figure(COL_W_IN, 2.3)
    ax = fig.add_axes((0.13, 0.17, 0.84, 0.66))
    xs = np.arange(len(AGE_GROUPS))
    width = 0.36
    for k, (name, values, color) in enumerate(
        (("Sensitivity", AGE_SENS, BLUE), ("Specificity", AGE_SPEC, ORANGE))
    ):
        bars = ax.bar(xs + (k - 0.5) * width, values, width, color=color, label=name)
        ax.bar_label(bars, fmt="%.1f", fontsize=5.8, padding=1.5)
    ax.set_xticks(xs, AGE_GROUPS)
    ax.set_ylim(0, 100)
    ax.set_yticks(range(0, 101, 20))
    ax.set_xlabel("Age group (years)", fontsize=7)
    ax.set_ylabel("Percent (%)", fontsize=7)
    _style_axes(ax)
    fig.legend(
        loc="upper center",
        ncol=2,
        fontsize=6.5,
        frameon=False,
        bbox_to_anchor=(0.55, 1.0),
    )
    _save_png(fig, path)


def _draw_line(path: Path) -> None:
    fig = _new_figure(COL_W_IN, 2.3)
    ax = fig.add_axes((0.13, 0.17, 0.84, 0.66))
    for name, values, color, marker in (
        ("Low predicted risk", LVEF_LOW, BLUE, "o"),
        ("High predicted risk", LVEF_HIGH, VERMILION, "s"),
    ):
        ax.errorbar(
            MONTHS,
            [v for v, _ in values],
            yerr=[e for _, e in values],
            color=color,
            marker=marker,
            ms=3.2,
            lw=1.1,
            elinewidth=0.8,
            capsize=2.2,
            label=name,
        )
    ax.set_xticks(MONTHS)
    ax.set_xlim(-0.8, 12.8)
    ax.set_ylim(30, 70)
    ax.set_xlabel("Months since baseline", fontsize=7)
    ax.set_ylabel("LVEF (%)", fontsize=7)
    _style_axes(ax)
    fig.legend(
        loc="upper center",
        ncol=2,
        fontsize=6.5,
        frameon=False,
        bbox_to_anchor=(0.55, 1.0),
    )
    _save_png(fig, path)


def _phantom() -> np.ndarray:
    coords = np.linspace(-1.0, 1.0, PHANTOM_PX)
    x, y = np.meshgrid(coords, coords[::-1])
    img = np.zeros((PHANTOM_PX, PHANTOM_PX))
    for amp, a, b, x0, y0, deg in SHEPP_LOGAN:
        th = np.deg2rad(deg)
        xr = (x - x0) * np.cos(th) + (y - y0) * np.sin(th)
        yr = -(x - x0) * np.sin(th) + (y - y0) * np.cos(th)
        img[(xr / a) ** 2 + (yr / b) ** 2 <= 1.0] += amp
    return img


def _draw_phantom(path: Path) -> None:
    rng = np.random.default_rng([SEED, 7])
    sharp = _phantom()
    padded = np.pad(sharp, 1, mode="edge")
    blurred = np.zeros_like(sharp)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            blurred += padded[
                1 + dy : 1 + dy + PHANTOM_PX, 1 + dx : 1 + dx + PHANTOM_PX
            ]
    blurred /= 9.0
    sigma = 0.012
    img = np.hypot(
        blurred + rng.normal(0, sigma, blurred.shape),
        rng.normal(0, sigma, blurred.shape),
    )
    fig = _new_figure(2.0, 2.0)
    fig.set_facecolor("black")
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.imshow(img, cmap="gray", vmin=0.0, vmax=0.45, interpolation="bilinear")
    ax.axis("off")
    ax.text(10, PHANTOM_PX / 2, "R", color="white", fontsize=7, va="center")
    ax.text(
        PHANTOM_PX - 22, PHANTOM_PX / 2, "L", color="white", fontsize=7, va="center"
    )
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=CHART_DPI, facecolor="black")
    buf.seek(0)
    Image.open(buf).convert("RGB").save(path, format="PNG", optimize=True)


def _draw_logo(path: Path) -> None:
    fig = _new_figure(1.8, 0.5)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_xlim(0, 180)
    ax.set_ylim(0, 50)
    ax.axis("off")
    ax.add_patch(
        FancyBboxPatch(
            (3, 5), 40, 40, boxstyle="round,pad=0,rounding_size=9", fc=NAVY, ec="none"
        )
    )
    ax.plot(
        [8, 15, 19, 23, 27, 31, 38],
        [25, 25, 38, 12, 31, 25, 25],
        color="white",
        lw=2.0,
        solid_joinstyle="round",
    )
    ax.text(
        50,
        31,
        "SJCT",
        fontsize=15,
        fontweight="bold",
        color=NAVY,
        family="DejaVu Serif",
        va="center",
    )
    ax.text(
        51,
        12,
        "synthetic journal of cardiac testing",
        fontsize=4.6,
        color=NAVY,
        va="center",
    )
    _save_png(fig, path)


def _draw_badge(path: Path, text: str, open_access: bool) -> None:
    fig = _new_figure(1.05, 0.28)
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 28)
    ax.axis("off")
    fc, ec, tc = (
        ("#00796B", "#00796B", "white")
        if open_access
        else ("white", "#6B6B6B", "#3A3A3A")
    )
    ax.add_patch(
        FancyBboxPatch(
            (2, 3),
            101,
            22,
            boxstyle="round,pad=0,rounding_size=6",
            fc=fc,
            ec=ec,
            lw=1.0,
        )
    )
    if open_access:
        theta = np.linspace(0.35, 2 * np.pi - 0.35, 60)
        ax.plot(13 + 6 * np.cos(theta), 14 + 6 * np.sin(theta), color="white", lw=1.6)
    else:
        ax.add_patch(
            Polygon(
                [(13, 21), (20, 14), (13, 7), (6, 14)], closed=True, fc=NAVY, ec="none"
            )
        )
        ax.plot([9.5, 12.5, 17], [14, 11, 17], color="white", lw=1.2)
    ax.text(25, 14, text, fontsize=6.0, fontweight="bold", color=tc, va="center")
    _save_png(fig, path)


def render_figures(tmp: Path, rocs: list[Roc]) -> Figures:
    png = tmp / "png"
    png.mkdir()
    figs = Figures(
        flow=png / "fig1-flow.png",
        ecg=png / "fig2-ecg.png",
        roc=png / "fig3-roc.png",
        confusion=png / "fig4-confusion.png",
        bars=png / "fig5-bars.png",
        line=png / "fig6-line.png",
        phantom=png / "fig7-phantom.png",
        logo=png / "masthead-logo.png",
        badge_open=png / "badge-open-access.png",
        badge_version=png / "badge-version-check.png",
    )
    _draw_flow(figs.flow)
    _draw_ecg(figs.ecg)
    _draw_roc(figs.roc, rocs)
    _draw_confusion(figs.confusion)
    _draw_bars(figs.bars)
    _draw_line(figs.line)
    _draw_phantom(figs.phantom)
    _draw_logo(figs.logo)
    _draw_badge(figs.badge_open, "OPEN ACCESS", open_access=True)
    _draw_badge(figs.badge_version, "VERSION CHECK", open_access=False)
    return figs


# --------------------------------------------------------------------------
# Word helpers
# --------------------------------------------------------------------------

PPR_ORDER = (
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
    "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
    "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
    "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
    "sectPr", "pPrChange",
)  # fmt: skip
TCPR_ORDER = (
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap",
    "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
)  # fmt: skip
TBLPR_ORDER = (
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
    "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
    "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription",
)  # fmt: skip
SECTPR_ORDER = (
    "headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz",
    "pgMar", "paperSrc", "pgBorders", "lnNumType", "pgNumType", "cols", "formProt",
    "vAlign", "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid",
    "printerSettings", "sectPrChange",
)  # fmt: skip


def _local(el: _Element) -> str:
    return str(el.tag).split("}")[-1]


def _insert_ordered(parent: _Element, child: _Element, order: tuple[str, ...]) -> None:
    """Insert ``child`` where the OOXML schema's child sequence puts it."""
    rank = order.index(_local(child))
    for existing in parent:
        name = _local(existing)
        if name in order and order.index(name) > rank:
            existing.addprevious(child)
            return
    parent.append(child)


def _el(tag: str, **attrs: str) -> _Element:
    el = OxmlElement(tag)
    for key, value in attrs.items():
        el.set(qn(f"w:{key}"), value)
    return el


def _set_cols(section: Section, num: int) -> None:
    sect_pr = section._sectPr
    cols = sect_pr.find(qn("w:cols"))
    if cols is None:
        cols = _el("w:cols")
        _insert_ordered(sect_pr, cols, SECTPR_ORDER)
    cols.set(qn("w:num"), str(num))
    cols.set(qn("w:space"), str(round(COL_GAP_IN * 1440)))


def _shade(paragraph: Paragraph, fill: str) -> None:
    _insert_ordered(
        paragraph._p.get_or_add_pPr(),
        _el("w:shd", val="clear", color="auto", fill=fill),
        PPR_ORDER,
    )


def _rule_below(paragraph: Paragraph, size: int = 6) -> None:
    bdr = _el("w:pBdr")
    bdr.append(_el("w:bottom", val="single", sz=str(size), space="2", color="000000"))
    _insert_ordered(paragraph._p.get_or_add_pPr(), bdr, PPR_ORDER)


def _fix_doc_defaults(doc: DocxDocument, font: str) -> None:
    rpr = doc.styles.element.find(qn("w:docDefaults"))
    if rpr is None:
        raise RuntimeError("template without w:docDefaults")
    rfonts = rpr.find(f"{qn('w:rPrDefault')}/{qn('w:rPr')}/{qn('w:rFonts')}")
    if rfonts is None:
        raise RuntimeError("template without default w:rFonts")
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn(f"w:{attr}"), None)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn(f"w:{attr}"), font)


def _add_style(
    doc: DocxDocument,
    name: str,
    *,
    font: str,
    size: float,
    bold: bool = False,
    italic: bool = False,
    color: str | None = None,
    before: float = 0,
    after: float = 0,
    align: WD_ALIGN_PARAGRAPH | None = None,
    keep_next: bool = False,
) -> None:
    style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Normal"]
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    if color is not None:
        style.font.color.rgb = RGBColor.from_string(color)
    fmt = style.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.keep_with_next = keep_next
    if align is not None:
        fmt.alignment = align


def _new_document(
    *, title: str, subject: str, keywords: str, comments: str
) -> DocxDocument:
    doc = Document()
    # python-docx's template carries its own thumbnail image; keep only ours.
    rels = doc.part.package.rels
    for r_id in [k for k, rel in rels.items() if rel.reltype == RT.THUMBNAIL]:
        rels.pop(r_id)
    _fix_doc_defaults(doc, SERIF)
    normal = doc.styles["Normal"]
    normal.font.name = SERIF
    normal.font.size = Pt(9)
    normal.paragraph_format.space_after = Pt(3)
    normal.paragraph_format.line_spacing = 1.0
    cp = doc.core_properties
    cp.title = title
    cp.subject = subject
    cp.author = "; ".join(AUTHORS)
    cp.keywords = keywords
    cp.comments = comments
    cp.category = "Synthetic test document"
    cp.last_modified_by = "make_synthetic.py"
    cp.revision = 1
    cp.created = FIXED_DATE
    cp.modified = FIXED_DATE
    section = doc.sections[0]
    section.page_width = Inches(PAGE_W_IN)
    section.page_height = Inches(PAGE_H_IN)
    section.left_margin = section.right_margin = Inches(MARGIN_LR_IN)
    section.top_margin = Inches(MARGIN_TOP_IN)
    section.bottom_margin = Inches(MARGIN_BOTTOM_IN)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)
    return doc


def _write_docx(doc: DocxDocument, path: Path) -> None:
    """Save with every zip entry dated ZIP_DATE, so the bytes repeat."""
    buf = io.BytesIO()
    doc.save(buf)
    with (
        zipfile.ZipFile(io.BytesIO(buf.getvalue())) as src,
        zipfile.ZipFile(path, "w") as dst,
    ):
        for info in src.infolist():
            entry = zipfile.ZipInfo(info.filename, date_time=ZIP_DATE)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.create_system = 0
            entry.external_attr = 0
            dst.writestr(entry, src.read(info.filename))


def _cell_text(paragraph: Paragraph, text: str, *, size: float, bold: bool) -> None:
    body = text.rstrip(MARKS)
    mark = text[len(body) :]
    run = paragraph.add_run(body)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = SANS
    if mark:
        sup = paragraph.add_run(mark)
        sup.font.size = Pt(size)
        sup.font.bold = bold
        sup.font.name = SANS
        sup.font.superscript = True


def _border(tag: str, size: int) -> _Element:
    if size == 0:
        return _el(tag, val="nil")
    return _el(tag, val="single", sz=str(size), space="0", color="000000")


def _bottom_rule(tc: _Element) -> None:
    tc_pr = tc.get_or_add_tcPr()
    if tc_pr.find(qn("w:tcBorders")) is None:
        tcb = _el("w:tcBorders")
        tcb.append(_border("w:bottom", 4))
        _insert_ordered(tc_pr, tcb, TCPR_ORDER)


def add_table(doc: DocxDocument, spec: TableSpec) -> Table:
    n_rows, n_cols = len(spec.grid), len(spec.grid[0])
    if any(len(row) != n_cols for row in spec.grid):
        raise ValueError(f"table {spec.number}: ragged grid")
    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    borders = _el("w:tblBorders")
    for edge, size in (
        ("top", 8),
        ("left", 0),
        ("bottom", 8),
        ("right", 0),
        ("insideH", 0),
        ("insideV", 0),
    ):
        borders.append(_border(f"w:{edge}", size))
    _insert_ordered(tbl_pr, borders, TBLPR_ORDER)
    mar = _el("w:tblCellMar")
    for edge, twips in (("top", 12), ("left", 50), ("bottom", 12), ("right", 50)):
        mar.append(_el(f"w:{edge}", w=str(twips), type="dxa"))
    _insert_ordered(tbl_pr, mar, TBLPR_ORDER)
    for c, width in enumerate(spec.widths_in):
        table.columns[c].width = Inches(width)
    covered = {
        (s.row + dr, s.col + dc)
        for s in spec.spans
        for dr in range(s.row_span)
        for dc in range(s.col_span)
        if dr or dc
    }
    for r, row in enumerate(table.rows):
        header = r < spec.header_rows
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(_el("w:cantSplit"))
        if header:
            tr_pr.append(_el("w:tblHeader"))
        for c in range(n_cols):
            cell = row.cells[c]
            cell.width = Inches(spec.widths_in[c])
            para = cell.paragraphs[0]
            # Keep the table in one piece: every row keeps with the next.
            para.paragraph_format.keep_with_next = r < n_rows - 1
            if (r, c) in covered:
                continue
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if c == 0 else WD_ALIGN_PARAGRAPH.CENTER
            )
            _cell_text(para, spec.grid[r][c], size=spec.font_pt, bold=header)
            cell.vertical_alignment = (
                WD_CELL_VERTICAL_ALIGNMENT.BOTTOM
                if header
                else WD_CELL_VERTICAL_ALIGNMENT.CENTER
            )
    for s in spec.spans:
        origin = table.cell(s.row, s.col)
        origin.merge(table.cell(s.row + s.row_span - 1, s.col + s.col_span - 1))
    # A rule under the whole last header row, and one under each group
    # header that spans columns above it (journal "spanner" rules).
    for tc in table.rows[spec.header_rows - 1]._tr.tc_lst:
        _bottom_rule(tc)
    for s in spec.spans:
        if s.col_span > 1 and s.row + s.row_span < spec.header_rows:
            _bottom_rule(table.cell(s.row, s.col)._tc)
    return table


# --------------------------------------------------------------------------
# The article
# --------------------------------------------------------------------------


class Article:
    """Writes the article's paragraphs, figures and tables into a .docx."""

    def __init__(self, figs: Figures) -> None:
        self.figs = figs
        self.doc = _new_document(
            title=f"SYNTHETIC TEST DOCUMENT: {TITLE}",
            subject="Synthetic test document: all names, data and results are invented",
            keywords="synthetic-test-document, invented-data, CC0-1.0, two-column",
            comments=SYNTHETIC_NOTE,
        )
        d = self.doc
        _add_style(
            d, "Body", font=SERIF, size=9, after=3, align=WD_ALIGN_PARAGRAPH.JUSTIFY
        )
        _add_style(
            d, "H1", font=SANS, size=10, bold=True, before=8, after=3, keep_next=True
        )
        _add_style(
            d,
            "H2",
            font=SANS,
            size=9,
            bold=True,
            italic=True,
            before=5,
            after=2,
            keep_next=True,
        )
        _add_style(
            d,
            "Caption Text",
            font=SANS,
            size=7.5,
            after=7,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        )
        _add_style(
            d, "Table Caption", font=SANS, size=7.5, before=4, after=3, keep_next=True
        )
        _add_style(d, "Table Note", font=SANS, size=6.5, before=2, after=8)
        _add_style(d, "Running", font=SANS, size=7, color="555555")
        _add_style(d, "Reference", font=SERIF, size=7.5, after=1.5)
        section = d.sections[0]
        _set_cols(section, 1)
        head = section.header.paragraphs[0]
        head.style = d.styles["Running"]
        head.text = f"{JOURNAL} (fictional) · 2026 · Volume 3 · Testwell et al."
        _rule_below(head, 4)
        foot = section.footer.paragraphs[0]
        foot.style = d.styles["Running"]
        foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
        foot.add_run(f"{SYNTHETIC_NOTE}  Page ")
        fld = _el("w:fldSimple", instr="PAGE")
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = "1"
        run.append(text)
        fld.append(run)
        foot._p.append(fld)

    def para(self, text: str, style: str = "Body") -> Paragraph:
        return self.doc.add_paragraph(text, style=style)

    def rich(self, parts: list[tuple[str, bool]], style: str = "Body") -> Paragraph:
        p = self.doc.add_paragraph(style=style)
        for text, bold in parts:
            p.add_run(text).bold = bold
        return p

    def h1(self, text: str) -> None:
        self.para(text, "H1")

    def h2(self, text: str) -> None:
        self.para(text, "H2")

    def figure(self, number: int, png: Path, width_in: float = COL_W_IN) -> None:
        p = self.doc.add_paragraph(style="Body")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(4)
        p.add_run().add_picture(str(png), width=Inches(width_in))
        self.rich(
            [(f"Figure {number}. ", True), (CAPTIONS[number], False)], "Caption Text"
        )

    def table(self, spec: TableSpec) -> None:
        self.rich(
            [(f"Table {spec.number}. ", True), (spec.caption, False)], "Table Caption"
        )
        add_table(self.doc, spec)
        for note in spec.footnotes:
            self.para(note, "Table Note")

    def columns(self, num: int, new_page: bool = False) -> None:
        section = self.doc.add_section(
            WD_SECTION.NEW_PAGE if new_page else WD_SECTION.CONTINUOUS
        )
        _set_cols(section, num)

    def masthead(self) -> None:
        d = self.doc
        p = d.add_paragraph(style="Body")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.tab_stops.add_tab_stop(
            Inches(TEXT_W_IN), WD_TAB_ALIGNMENT.RIGHT
        )
        p.add_run().add_picture(str(self.figs.logo), width=Inches(1.8))
        p.add_run("\t")
        p.add_run().add_picture(str(self.figs.badge_open), width=Inches(1.05))
        p.add_run("  ")
        p.add_run().add_picture(str(self.figs.badge_version), width=Inches(1.05))
        line = self.para(
            f"{JOURNAL} · {JOURNAL_ABBR}. 2026;3(2):101–105 · DOI: none (fictional journal)",
            "Running",
        )
        _rule_below(line, 6)
        line.paragraph_format.space_after = Pt(6)
        banner = self.para(SYNTHETIC_NOTE, "Running")
        banner.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        banner.runs[0].font.bold = True
        banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _shade(banner, "7A1F1F")
        banner.paragraph_format.space_after = Pt(8)


TITLE = (
    "Detecting reduced left ventricular ejection fraction from the 12-lead "
    "electrocardiogram: two invented scores in a synthetic cohort"
)


def build_article(
    figs: Figures, rocs: list[Roc], tables: dict[int, TableSpec], path: Path
) -> None:
    a = Article(figs)
    auc_a, auc_b = f"{rocs[0].auc:.2f}", f"{rocs[1].auc:.2f}"
    cm = np.array(CONFUSION)
    correct = int(np.trace(cm))
    site_n = [int(row[2]) for row in tables[3].grid[2:-1]]

    a.masthead()
    kind = a.para("ORIGINAL RESEARCH · SYNTHETIC", "Running")
    kind.runs[0].font.bold = True
    title = a.para(TITLE, "H1")
    title.runs[0].font.size = Pt(15)
    title.paragraph_format.space_after = Pt(6)
    a.para(
        "Mara Testwell¹*, Ilan Sampleton², Nora Fixture¹ and Theo Dummond²", "Body"
    ).runs[0].font.size = Pt(10)
    for line in (
        "¹ Department of Imaginary Cardiology, Placeholder University Hospital, Nowhereton",
        "² Institute for Synthetic Signals, Fictional Institute of Technology, Nowhereton",
        f"* Correspondence: {EMAIL}",
        "Received 3 March 2026 · Accepted 9 July 2026 · Published 29 November 2026 (invented dates)",
    ):
        a.para(line, "Reference")
    abstract = [
        ("Abstract", ""),
        (
            "Background: ",
            "Reduced left ventricular ejection fraction (LVEF) often goes "
            "unrecognised until symptoms appear. We describe two invented scores "
            "that read the 12-lead electrocardiogram (ECG) and report their "
            "performance in a synthetic cohort created for software testing.",
        ),
        (
            "Methods: ",
            "Of 1,024 invented adults assessed, 610 were enrolled and split into a "
            "derivation cohort (n = 412) and a validation cohort (n = 198). Model A "
            "used the ECG alone; Model B added age, sex and three clinical "
            "variables. Discrimination was summarised by the area under the "
            "receiver operating characteristic curve (AUC).",
        ),
        (
            "Results: ",
            f"In the validation cohort, Model B reached an AUC of {auc_b} against "
            f"{auc_a} for Model A, with a sensitivity of 80.6% and a specificity of "
            "93.8% for LVEF ≤ 40%. Three-class agreement with echocardiography "
            f"was {100 * correct / cm.sum():.1f}%.",
        ),
        (
            "Conclusions: ",
            "In this synthetic test document, adding clinical variables to an ECG "
            "score improved discrimination. No result here describes real patients.",
        ),
        (
            "Keywords: ",
            "electrocardiogram; ejection fraction; screening; synthetic test document",
        ),
    ]
    for k, (label, text) in enumerate(abstract):
        p = a.rich([(label, True), (text, False)])
        _shade(p, "EEF2F5")
        fmt = p.paragraph_format
        fmt.space_after = Pt(0)
        fmt.space_before = Pt(4) if k == 0 else Pt(0)
        fmt.left_indent = fmt.right_indent = Inches(0.08)
    a.para("", "Body").paragraph_format.space_after = Pt(4)

    a.columns(2)
    a.h1("1 Introduction")
    a.para(
        "Heart failure with reduced ejection fraction is common, costly and "
        "frequently detected late. Echocardiography remains the reference test "
        "for left ventricular function, but it needs trained staff, dedicated "
        "equipment and an appointment that many patients in primary care never "
        "receive. The electrocardiogram, by contrast, is cheap, quick and already "
        "recorded at most clinical encounters, which makes it an attractive first "
        "step in a screening pathway [1, 2]."
    )
    a.para(
        "Several groups have described scores that estimate left ventricular "
        "function from ECG features or from the raw waveform [3–5]. Their "
        "reported discrimination varies widely between settings, and few reports "
        "state how a score behaves across sites, age groups or over follow-up. "
        "These are exactly the questions a health system asks before it adopts a "
        "new test."
    )
    a.para(
        "This article is a synthetic test document. Its cohort, scores and results "
        "were invented to give document-conversion software a realistic "
        "two-column article with known content. Within that frame, we describe two "
        "scores: Model A, which reads the ECG alone, and Model B, which adds five "
        "routinely available clinical variables. We report their discrimination, "
        "their three-class agreement with echocardiography, their behaviour across "
        "42 invented sites and the course of LVEF over twelve months of "
        "follow-up [6]."
    )
    a.h1("2 Methods")
    a.h2("2.1 Study design and participants")
    a.para(
        "The invented study enrolled adults referred for a resting ECG at 42 sites "
        "in six regions, labelled A to F, between January 2023 and June 2024. "
        "Adults aged 18 years or older were eligible when a transthoracic "
        "echocardiogram had been or would be recorded within 30 days of the ECG. "
        "Participants were excluded when no digital ECG was stored, when no "
        "echocardiogram fell within the 30-day window or when they declined "
        "consent. The flow of participants is shown in Fig. 1."
    )
    a.figure(1, figs.flow)
    a.para(
        "Enrolled participants were assigned at random, in a ratio of two to one, "
        "to a derivation cohort and a validation cohort. Seven derivation "
        "recordings were later excluded for poor signal quality, leaving 405 "
        "participants for derivation and 198 for validation. Site staff were "
        "unaware of the score results when echocardiograms were reported."
    )
    a.h2("2.2 ECG acquisition")
    a.para(
        "ECGs were recorded at rest in the supine position with a standard 12-lead "
        "configuration at 500 samples per second, a paper speed of 25 mm/s and a "
        "gain of 10 mm/mV. Recordings were stored as digital waveforms and printed "
        "as reports for review; a representative synthetic recording in sinus "
        "rhythm at 75 beats per minute is shown in Fig. 2. Signals were filtered "
        "with a 0.5–40 Hz band-pass filter before feature extraction, and "
        "recordings with lead reversal or more than two seconds of artefact were "
        "flagged for manual review."
    )
    a.figure(2, figs.ecg)
    a.h2("2.3 Echocardiography")
    a.para(
        "LVEF was measured by the biplane method of discs by sonographers blinded "
        "to the ECG. Participants were classed as having normal LVEF (≥ 50%), "
        "mildly reduced LVEF (41–49%) or reduced LVEF (≤ 40%). The binary outcome "
        "of the main analysis was reduced LVEF; the three-class label was used for "
        "the agreement analysis."
    )
    a.h2("2.4 Model development")
    a.para(
        "Model A was an invented convolutional network that takes the eight "
        "independent leads of the ECG as input and returns the probability of "
        "reduced LVEF. Model B combined the output of Model A with age, sex, body "
        "mass index, hypertension and diabetes mellitus in a logistic regression. "
        "Both models were fitted in the derivation cohort only; thresholds were "
        "fixed before the validation cohort was examined, at the point that "
        "maximised Youden's index in derivation."
    )
    a.h2("2.5 Imaging substudy")
    a.para(
        "A subset of sites recorded cardiac magnetic resonance imaging. To check "
        "the image-processing pipeline independently of patient data, every "
        "scanner first reconstructed a digital head phantom computed from ten "
        "ellipses (Fig. 7). The phantom has a known geometry, so any distortion in "
        "the processed image can be attributed to the pipeline rather than to the "
        "subject."
    )
    a.h2("2.6 Statistical analysis")
    a.para(
        "Continuous variables are reported as mean (standard deviation) or median "
        "(interquartile range), and categorical variables as counts and "
        "percentages. Discrimination was summarised by the AUC with 95% confidence "
        "intervals from 2,000 bootstrap samples. Sensitivity, specificity and "
        "predictive values were computed at the prespecified thresholds. "
        "Three-class agreement was the proportion of participants on the diagonal "
        "of the confusion matrix. Repeated LVEF measurements were described by "
        "visit and predicted risk group without formal modelling. All analyses "
        "are invented; no statistical software was run on patient data."
    )
    a.h1("3 Results")
    a.h2("3.1 Participants")
    a.para(
        "Of 1,024 adults assessed for eligibility, 414 were excluded: 187 had no "
        "stored digital ECG, 151 had no echocardiogram within 30 days and 76 "
        "declined consent. The derivation and validation cohorts were similar in "
        "age, sex and comorbidity, as Table 1 shows. Reduced LVEF was present in 74 "
        "participants (18.3%) in derivation and 36 (18.2%) in validation."
    )
    a.table(tables[1])
    a.h2("3.2 Discrimination")
    a.para(
        "In the validation cohort, Model B discriminated reduced from preserved or "
        "mildly reduced LVEF better than Model A (Fig. 3). The AUC was "
        f"{auc_b} for Model B and {auc_a} for Model A; the clinical variables "
        "alone reached 0.71. At the prespecified threshold, Model B had a "
        "sensitivity of 80.6% and a specificity of 93.8%, against 72.2% and 90.1% "
        "for Model A (Table 2)."
    )
    a.figure(3, figs.roc)
    a.table(tables[2])
    a.h2("3.3 Three-class agreement")
    a.para(
        "The three-class confusion matrix of Model B against echocardiography is "
        f"shown in Fig. 4. Of 198 participants, {correct} "
        f"({100 * correct / cm.sum():.1f}%) were placed in the correct class. Most "
        f"errors were between adjacent classes: {cm[0, 1]} participants with "
        f"normal LVEF were labelled mildly reduced, and {cm[1, 0]} with mildly "
        f"reduced LVEF were labelled normal. Only {cm[2, 0]} participants with "
        "reduced LVEF were labelled normal."
    )

    # The wide table goes on top of the next page, across both columns.
    a.columns(1, new_page=True)
    a.table(tables[3])
    a.columns(2)

    a.figure(4, figs.confusion)
    a.h2("3.4 Subgroups by age")
    a.para(
        "Sensitivity and specificity of Model B declined with age in the "
        f"derivation cohort (Fig. 5). Sensitivity fell from {AGE_SENS[0]}% in "
        f"participants aged 18–44 years to {AGE_SENS[-1]}% in those aged 80 years "
        f"or older, while specificity fell from {AGE_SPEC[0]}% to {AGE_SPEC[-1]}%. "
        "The oldest group was the smallest, and its estimates are the least "
        "precise."
    )
    a.figure(5, figs.bars)
    a.h2("3.5 Performance across sites")
    a.para(
        "The number of participants and the performance of Model B at each of the "
        f"42 sites are listed in Table 3. Site sizes ranged from {min(site_n)} to "
        f"{max(site_n)} participants. Sensitivity and specificity varied between "
        "sites, as expected for small samples, without a clear pattern by region."
    )
    a.h2("3.6 Follow-up")
    low = [v for v, _ in LVEF_LOW]
    a.para(
        "Participants were followed for twelve months. Mean LVEF remained stable "
        f"in the group with low predicted risk, between {min(low)}% and "
        f"{max(low)}%, and rose from {LVEF_HIGH[0][0]}% to {LVEF_HIGH[-1][0]}% in "
        "the group with high predicted risk, most of whom started "
        "guideline-directed treatment after the baseline visit (Fig. 6)."
    )
    a.figure(6, figs.line)
    a.h2("3.7 Imaging substudy")
    a.para(
        "The digital phantom was reconstructed without measurable distortion at "
        "every participating scanner (Fig. 7). The ellipse boundaries of the "
        "processed image matched the definition to within one pixel along both "
        "axes, and the mean intensities of the ten regions differed from their "
        "nominal values by less than 2%."
    )
    a.figure(7, figs.phantom, width_in=2.0)
    a.h1("4 Discussion")
    a.para(
        "In this synthetic cohort, an ECG score that added five clinical variables "
        "discriminated reduced LVEF better than the ECG alone, with an AUC of "
        f"{auc_b} against {auc_a}. Errors in the three-class task were mostly "
        "between adjacent classes, which matters less in a screening pathway where "
        "a positive result leads to echocardiography rather than to treatment."
    )
    a.para(
        "The decline in sensitivity with age is plausible: older adults more often "
        "have conduction disease, paced rhythms and atrial fibrillation, all of "
        "which change the ECG independently of ventricular function. A score meant "
        "for older populations may need to be calibrated, or validated, separately "
        "in that group."
    )
    a.para(
        "Compared with the invented scores of earlier reports [3–5], both models "
        "here are simple: Model A reads eight leads rather than twelve, and Model B "
        "adds only five clinical variables that are recorded at almost every visit. "
        "Simplicity matters for adoption, because a score that needs variables from "
        "several systems is rarely run in practice, however well it discriminates "
        "in a study."
    )
    tp, fn, fp, _ = BINARY_COUNTS["Model B (ECG + clinical)"]
    a.para(
        "For a health system, the practical question is how many echocardiograms a "
        "score saves and how many cases it misses. At the threshold used here, "
        f"Model B would send {tp + fp} of 198 validation participants "
        f"({100 * (tp + fp) / 198:.1f}%) to echocardiography and miss {fn} of the "
        f"{tp + fn} with reduced LVEF. Whether that balance is acceptable depends on "
        "local capacity, and it can be shifted by moving the threshold."
    )
    a.para(
        "Site-level results varied, as they always will with small samples. "
        "Reporting them in full lets a reader see the spread rather than a single "
        "pooled figure, and it shows where a local check of performance would be "
        "worthwhile before adoption [7]."
    )
    a.h2("4.1 Limitations")
    a.para(
        "Every participant, measurement and result in this document is invented. "
        "The document exists to test software that converts scientific articles; "
        "it must not be cited as evidence about electrocardiography, "
        "echocardiography or any clinical decision. Its tables and figures were "
        "drawn from known values so that the output of a conversion can be "
        "checked exactly [8]."
    )
    a.h1("5 Conclusions")
    a.para(
        "Within the limits of a synthetic test document, adding routinely "
        "available clinical variables to an ECG score improved the detection of "
        "reduced LVEF, and its performance was consistent across invented sites "
        "and stable over follow-up."
    )
    a.h1("Abbreviations")
    a.para(
        "AUC, area under the receiver operating characteristic curve; BMI, body "
        "mass index; CI, confidence interval; ECG, electrocardiogram; IQR, "
        "interquartile range; LVEF, left ventricular ejection fraction; NPV, "
        "negative predictive value; PPV, positive predictive value; SD, standard "
        "deviation."
    )
    a.h1("Author contributions")
    a.para(
        "MT and IS designed the invented study. NF built the invented models. TD "
        "drew the synthetic figures. All four invented authors approved this "
        "synthetic text."
    )
    a.h1("Declarations")
    a.para(
        "Synthetic test document. All names, affiliations, data, results and "
        "references in this article are invented, and the journal named in the "
        "masthead does not exist. The text, figures and tables are dedicated to the "
        "public domain (CC0-1.0). Funding: none. Competing interests: none. Ethics "
        "approval: not applicable; no human participant took part. Data "
        "availability: the values behind every figure and table are published with "
        "the generator of this document."
    )
    a.h1("References")
    for k, ref in enumerate(
        (
            "Testwell M, Fixture N. An invented survey of electrocardiograms in primary care. Synth J Card Test. 2024;1:11–19.",
            "Sampleton I. Placeholder methods for cheap screening tests. Fict Rev Signals. 2023;7:201–209.",
            "Dummond T, Testwell M. Imaginary features of the QRS complex. Synth J Card Test. 2025;2:45–52.",
            "Fixture N, Sampleton I, Dummond T. A made-up network for twelve-lead signals. Proc Invented Conf Cardiol. 2025:88–95.",
            "Mockridge P. Fabricated scores across fabricated sites. Fict Rev Signals. 2024;8:12–20.",
            "Mockridge P, Stubbington R. Twelve months of invented follow-up. Synth J Card Test. 2025;2:130–138.",
            "Stubbington R. Why site-level results matter in imaginary studies. Fict Rev Signals. 2025;9:77–81.",
            "Testwell M, Sampleton I. Ground truth by construction: drawing documents from known values. Synth J Card Test. 2026;3:1–6.",
        ),
        start=1,
    ):
        a.para(f"[{k}] {ref}", "Reference")
    # A last continuous break balances the columns of the last page.
    a.columns(2)
    _write_docx(a.doc, path)


def build_survey_docx(spec: TableSpec, path: Path) -> None:
    doc = _new_document(
        title="SYNTHETIC TEST DOCUMENT: invented survey table with merged header cells",
        subject="Synthetic test document: the survey, its data and its results are invented",
        keywords="synthetic-test-document, invented-data, CC0-1.0, merged-header-cells",
        comments=SYNTHETIC_NOTE,
    )
    _add_style(doc, "Banner", font=SANS, size=8, bold=True, color="7A1F1F", after=8)
    _add_style(doc, "Table Title", font=SANS, size=11, bold=True, after=6)
    _add_style(doc, "Note", font=SANS, size=8, after=2)
    doc.add_paragraph(SYNTHETIC_NOTE, style="Banner")
    doc.add_paragraph(spec.caption, style="Table Title")
    add_table(doc, spec)
    doc.add_paragraph("", style="Note")
    for note in spec.footnotes:
        p = doc.add_paragraph(style="Note")
        if note[0] in MARKS:
            p.add_run(note[0]).font.superscript = True
            p.add_run(note[1:])
        else:
            p.add_run(note)
    _write_docx(doc, path)


# --------------------------------------------------------------------------
# PDF steps
# --------------------------------------------------------------------------


def soffice_pdf(docx_path: Path, tmp: Path) -> Path:
    out_dir = tmp / f"lo-{docx_path.stem}"
    out_dir.mkdir()
    env = dict(os.environ, TZ="UTC")
    subprocess.run(
        [
            "soffice",
            f"-env:UserInstallation={(tmp / 'lo-profile').as_uri()}",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(docx_path),
        ],
        check=True,
        env=env,
        capture_output=True,
    )
    pdf = out_dir / f"{docx_path.stem}.pdf"
    if not pdf.is_file():
        raise RuntimeError(f"LibreOffice wrote no PDF for {docx_path.name}")
    return pdf


_DATE_RE = re.compile(rb"(/(?:CreationDate|ModDate)\(D:)\d{14}")
# The trailer's /ID pair and LibreOffice's own /DocChecksum (an MD5 that
# covers the conversion time): 32 hex digits each.
_TRAILER_HEX_RE = re.compile(
    rb"/ID \[ <([0-9A-F]{32})>\s*<([0-9A-F]{32})> \]\s*/DocChecksum /([0-9A-F]{32})"
)


def fix_pdf_stamps(raw: bytes) -> bytes:
    """Overwrite LibreOffice's conversion date, /ID and /DocChecksum in place.

    Same-length replacements, so the xref offsets stay right; the new /ID and
    checksum are a hash of the file with those fields zeroed.
    """
    fixed, n = _DATE_RE.subn(rb"\g<1>" + PDF_DATE_DIGITS, raw)
    if n == 0:
        raise RuntimeError("no /CreationDate in the PDF")
    m = _TRAILER_HEX_RE.search(fixed)
    if m is None:
        raise RuntimeError("no /ID and /DocChecksum in the PDF trailer")

    def fill(data: bytes, value: bytes) -> bytes:
        out = bytearray(data)
        for group in (1, 2, 3):
            out[m.start(group) : m.end(group)] = value
        return bytes(out)

    zeroed = fill(fixed, b"0" * 32)
    return fill(zeroed, hashlib.sha256(zeroed).hexdigest()[:32].upper().encode())


def _run(args: list[str]) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


@dataclass(frozen=True)
class PdfLayout:
    pages: int
    figure_pages: dict[int, int]
    table_pages: dict[int, int]
    images_per_page: dict[int, int]
    page_texts: dict[int, str]


def read_layout(pdf: Path) -> PdfLayout:
    info = _run(["pdfinfo", str(pdf)])
    m = re.search(r"^Pages:\s+(\d+)", info, re.M)
    if m is None:
        raise RuntimeError(f"pdfinfo gave no page count for {pdf}")
    pages = int(m.group(1))
    figure_pages: dict[int, int] = {}
    table_pages: dict[int, int] = {}
    texts: dict[int, str] = {}
    for page in range(1, pages + 1):
        text = _run(
            [
                "pdftotext",
                "-f",
                str(page),
                "-l",
                str(page),
                "-enc",
                "UTF-8",
                str(pdf),
                "-",
            ]
        )
        texts[page] = text.replace("\f", "").strip() + "\n"
        for n in re.findall(r"^Figure (\d+)\. ", text, re.M):
            figure_pages[int(n)] = page
        for n in re.findall(r"^Table (\d+)\. ", text, re.M):
            table_pages[int(n)] = page
    images: dict[int, int] = {}
    for row in _run(["pdfimages", "-list", str(pdf)]).splitlines()[2:]:
        cols = row.split()
        if len(cols) > 2 and cols[2] == "image":
            images[int(cols[0])] = images.get(int(cols[0]), 0) + 1
    return PdfLayout(pages, figure_pages, table_pages, images, texts)


def make_scan(pdf: Path, page: int, out: Path, tmp: Path) -> None:
    prefix = tmp / "scan-page"
    subprocess.run(
        [
            "pdftoppm",
            "-f",
            str(page),
            "-l",
            str(page),
            "-r",
            str(SCAN_DPI),
            "-gray",
            "-singlefile",
            str(pdf),
            str(prefix),
        ],
        check=True,
    )
    with Image.open(prefix.with_suffix(".pgm")) as raster:
        page_img = raster.convert("L")
    rotated = page_img.rotate(
        SCAN_ROTATION_DEG, resample=Image.Resampling.BICUBIC, fillcolor=255
    )
    rng = np.random.default_rng([SEED, 9])
    arr = np.asarray(rotated, dtype=np.float64) + rng.normal(
        0.0, SCAN_NOISE_SIGMA, rotated.size[::-1]
    )
    scan = Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8))
    scan.save(
        out,
        format="PDF",
        resolution=float(SCAN_DPI),
        quality=SCAN_JPEG_QUALITY,
        title=f"SYNTHETIC TEST DOCUMENT: {ARTICLE_STEM} page {page}, image only",
        author="; ".join(AUTHORS),
        subject="Synthetic test document: an invented page rasterised with no text layer",
        keywords="synthetic test document; invented data; CC0-1.0; image only",
        creator=MADE_BY,
        producer=MADE_BY,
        creationDate=PDF_STRUCT_DATE,
        modDate=PDF_STRUCT_DATE,
    )


# --------------------------------------------------------------------------
# Truths
# --------------------------------------------------------------------------


def _charts(rocs: list[Roc], pages: dict[int, int]) -> list[ChartTruth]:
    unit = AxisTruth(label="", scale="linear", range=[0.0, 1.0])
    roc = ChartTruth(
        figure=3,
        caption=CAPTIONS[3],
        page=pages[3],
        figure_type="roc_curve",
        kind="line",
        x_axis=unit.model_copy(update={"label": "1 − specificity"}),
        y_axis=unit.model_copy(update={"label": "Sensitivity"}),
        legend=[r.label for r in reversed(rocs)] + ["Chance, AUC = 0.50"],
        series=[
            SeriesValues(
                name=r.name,
                points=[Point(x=f, y=t) for f, t in zip(r.fpr, r.tpr, strict=True)],
            )
            for r in rocs
        ]
        + [
            SeriesValues(
                name="Chance", points=[Point(x=0.0, y=0.0), Point(x=1.0, y=1.0)]
            )
        ],
        values_printed=False,
        notes=[
            "Each curve is the polyline through its points; the printed AUC is "
            "the trapezoid area under that polyline, rounded to 2 decimals "
            f"({', '.join(f'{r.name}: {r.auc}' for r in rocs)}).",
        ],
    )
    confusion = ChartTruth(
        figure=4,
        caption=CAPTIONS[4],
        page=pages[4],
        figure_type="heatmap",
        kind="heatmap",
        x_axis=AxisTruth(
            label="Predicted class (Model B)",
            scale="categorical",
            categories=list(CM_CLASSES),
        ),
        y_axis=AxisTruth(
            label="True class (echocardiography)",
            scale="categorical",
            categories=list(CM_CLASSES),
        ),
        legend=["Participants (n)"],
        series=[
            SeriesValues(
                name=f"True: {true}",
                points=[
                    Point(x=pred, y=float(n))
                    for pred, n in zip(CM_CLASSES, row, strict=True)
                ],
            )
            for true, row in zip(CM_CLASSES, CONFUSION, strict=True)
        ],
        values_printed=True,
        notes=[
            "Rows are the true class, columns the predicted class; colour scale 0 to 104 (Blues)."
        ],
    )
    bars = ChartTruth(
        figure=5,
        caption=CAPTIONS[5],
        page=pages[5],
        figure_type="bar_chart",
        kind="grouped_bar",
        x_axis=AxisTruth(
            label="Age group (years)", scale="categorical", categories=list(AGE_GROUPS)
        ),
        y_axis=AxisTruth(label="Percent (%)", scale="linear", range=[0.0, 100.0]),
        legend=["Sensitivity", "Specificity"],
        series=[
            SeriesValues(
                name=name,
                points=[
                    Point(x=g, y=v) for g, v in zip(AGE_GROUPS, values, strict=True)
                ],
            )
            for name, values in (("Sensitivity", AGE_SENS), ("Specificity", AGE_SPEC))
        ],
        values_printed=True,
    )
    line = ChartTruth(
        figure=6,
        caption=CAPTIONS[6],
        page=pages[6],
        figure_type="line_chart",
        kind="line",
        x_axis=AxisTruth(
            label="Months since baseline", scale="linear", range=[-0.8, 12.8]
        ),
        y_axis=AxisTruth(label="LVEF (%)", scale="linear", range=[30.0, 70.0]),
        legend=["Low predicted risk", "High predicted risk"],
        series=[
            SeriesValues(
                name=name,
                points=[
                    Point(x=m, y=v, err=e)
                    for m, (v, e) in zip(MONTHS, values, strict=True)
                ],
            )
            for name, values in (
                ("Low predicted risk", LVEF_LOW),
                ("High predicted risk", LVEF_HIGH),
            )
        ],
        values_printed=False,
        notes=["Error bars are one standard deviation, symmetric."],
    )
    return [roc, confusion, bars, line]


def _figures(pages: dict[int, int]) -> list[FigureTruth]:
    params: dict[int, dict[str, float | str]] = {
        2: {
            "heart_rate_bpm": ECG_HEART_RATE,
            "rhythm": "sinus",
            "paper_speed_mm_s": ECG_PAPER_MM_S,
            "gain_mm_mv": ECG_GAIN_MM_MV,
            "sampling_hz": float(ECG_FS),
            "duration_s": ECG_SECONDS,
            "layout": "3 x 4 leads (I aVR V1 V4 / II aVL V2 V5 / III aVF V3 V6), 2.5 s each, + lead II rhythm strip 10 s",
        },
        7: {
            "phantom": "modified Shepp-Logan (Toft), 10 ellipses",
            "matrix_px": float(PHANTOM_PX),
            "display_window": "0 to 0.45 (skull saturated)",
            "noise": "Rician, sigma 0.012, seed [20261129, 7]",
        },
    }
    out = [
        FigureTruth(
            figure=n,
            name=FIGURE_NAMES[n],
            caption=CAPTIONS[n],
            page=pages[n],
            figure_type=FIGURE_TYPES[n][0],
            alternate_types=FIGURE_TYPES[n][1],
            is_noise=False,
            parameters=params.get(n, {}),
        )
        for n in sorted(CAPTIONS)
    ]
    out += [
        FigureTruth(
            figure=None,
            name=n.name,
            caption=None,
            page=n.page,
            figure_type="other",
            is_noise=True,
        )
        for n in NOISE
    ]
    return out


NOISE = (
    NoiseTruth(
        name="masthead logo",
        kind="logo",
        page=1,
        text_in_image="SJCT synthetic journal of cardiac testing",
    ),
    NoiseTruth(
        name="open access badge", kind="badge", page=1, text_in_image="OPEN ACCESS"
    ),
    NoiseTruth(
        name="version check badge", kind="badge", page=1, text_in_image="VERSION CHECK"
    ),
)


def _diagram(page: int) -> DiagramTruth:
    return DiagramTruth(
        figure=1,
        caption=CAPTIONS[1],
        page=page,
        boxes=[DiagramBox(id=b.id, text=b.text) for b in FLOW_BOXES],
        edges=[DiagramEdge(source=s, target=t) for s, t in FLOW_EDGES],
    )


def _write_truth(truth: InputTruth, path: Path) -> None:
    path.write_text(
        truth.model_dump_json(indent=2, by_alias=True) + "\n", encoding="utf-8"
    )


def _check_layout(layout: PdfLayout) -> None:
    problems = []
    if layout.pages != EXPECTED_ARTICLE_PAGES:
        problems.append(f"pages {layout.pages}, expected {EXPECTED_ARTICLE_PAGES}")
    if layout.figure_pages != EXPECTED_FIGURE_PAGES:
        problems.append(
            f"figure pages {layout.figure_pages}, expected {EXPECTED_FIGURE_PAGES}"
        )
    if layout.table_pages != EXPECTED_TABLE_PAGES:
        problems.append(
            f"table pages {layout.table_pages}, expected {EXPECTED_TABLE_PAGES}"
        )
    n_images = sum(layout.images_per_page.values())
    if n_images != len(CAPTIONS) + len(NOISE):
        problems.append(
            f"{n_images} images in the PDF, expected {len(CAPTIONS) + len(NOISE)}"
        )
    if problems:
        raise SystemExit("layout differs from the checked one: " + "; ".join(problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Make the synthetic inputs of the release set and their truths."
    )
    parser.add_argument("--out", type=Path, required=True, help="inputs folder")
    parser.add_argument("--truth", type=Path, required=True, help="truth folder")
    args = parser.parse_args(argv)
    out: Path = args.out
    truth_dir: Path = args.truth
    out.mkdir(parents=True, exist_ok=True)
    truth_dir.mkdir(parents=True, exist_ok=True)
    if shutil.which("soffice") is None:
        raise SystemExit("soffice (LibreOffice) is not on PATH")

    rocs = _roc_curves()
    tables = {1: _table1(), 2: _table2(rocs), 3: _table3()}
    survey = _survey_table()
    with tempfile.TemporaryDirectory(prefix="make-synthetic-") as tmp_name:
        tmp = Path(tmp_name)
        figs = render_figures(tmp, rocs)
        article_docx = tmp / f"{ARTICLE_STEM}.docx"
        build_article(figs, rocs, tables, article_docx)
        article_pdf = out / f"{ARTICLE_STEM}.pdf"
        article_pdf.write_bytes(
            fix_pdf_stamps(soffice_pdf(article_docx, tmp).read_bytes())
        )
        layout = read_layout(article_pdf)
        _check_layout(layout)

        scan_page = layout.table_pages[SCAN_TABLE]
        scan_pdf = out / f"{ARTICLE_STEM}-p{scan_page}-scan.pdf"
        make_scan(article_pdf, scan_page, scan_pdf, tmp)

        survey_docx = out / f"{TABLE_STEM}.docx"
        build_survey_docx(survey, survey_docx)
        survey_pages = read_layout(soffice_pdf(survey_docx, tmp)).pages

    fig_pages = layout.figure_pages
    charts = _charts(rocs, fig_pages)
    figures = _figures(fig_pages)
    diagram = _diagram(fig_pages[1])
    table_truths = [tables[n].truth(layout.table_pages[n]) for n in sorted(tables)]
    _write_truth(
        InputTruth(
            input=article_pdf.name,
            description=(
                "Synthetic two-column article of a fictional journal, Word -> LibreOffice "
                "PDF: masthead logo and two badges (noise), title block, abstract, numbered "
                "sections, 7 figures, 3 tables (Table 3 in a one-column section), references."
            ),
            counts=Counts(
                pages=layout.pages,
                pictures=len(figures),
                content_pictures=len(CAPTIONS),
                noise_pictures=len(NOISE),
                tables=len(table_truths),
                charts=len(charts),
            ),
            figures=figures,
            charts=charts,
            diagrams=[diagram],
            tables=table_truths,
            noise=list(NOISE),
        ),
        truth_dir / f"{ARTICLE_STEM}.json",
    )

    scan_figures = [
        f.model_copy(update={"page": 1}) for f in figures if f.page == scan_page
    ]
    scan_charts = [
        c.model_copy(update={"page": 1}) for c in charts if c.page == scan_page
    ]
    scan_tables = [
        t.model_copy(update={"page": 1}) for t in table_truths if t.page == scan_page
    ]
    scan_noise = [
        n.model_copy(update={"page": 1}) for n in NOISE if n.page == scan_page
    ]
    scan_diagrams = (
        [diagram.model_copy(update={"page": 1})] if diagram.page == scan_page else []
    )
    _write_truth(
        InputTruth(
            input=scan_pdf.name,
            description=(
                f"Page {scan_page} of {article_pdf.name} as one greyscale image with no "
                "text layer, made to look a little like a scan; the text is OCR's to read."
            ),
            counts=Counts(
                pages=1,
                pictures=len(scan_figures),
                content_pictures=sum(not f.is_noise for f in scan_figures),
                noise_pictures=len(scan_noise),
                tables=len(scan_tables),
                charts=len(scan_charts),
            ),
            figures=scan_figures,
            charts=scan_charts,
            diagrams=scan_diagrams,
            tables=scan_tables,
            noise=scan_noise,
            source_page=SourcePage(
                pdf=article_pdf.name,
                page=scan_page,
                dpi=SCAN_DPI,
                greyscale=True,
                rotation_degrees=SCAN_ROTATION_DEG,
                noise_sigma=SCAN_NOISE_SIGMA,
                noise_seed=[SEED, 9],
                jpeg_quality=SCAN_JPEG_QUALITY,
            ),
            page_text=layout.page_texts[scan_page],
        ),
        truth_dir / f"{scan_pdf.stem}.json",
    )
    _write_truth(
        InputTruth(
            input=survey_docx.name,
            description=(
                "Word file with one table of merged header cells (3 header rows, a "
                "row-label header over all three, a group header over 4 columns, two "
                "sub-group headers over 2 each), 7 data rows, three footnotes and a "
                "source line; amir-batch turns it into PDF with LibreOffice."
            ),
            counts=Counts(
                pages=survey_pages,
                pictures=0,
                content_pictures=0,
                noise_pictures=0,
                tables=1,
                charts=0,
            ),
            figures=[],
            charts=[],
            diagrams=[],
            tables=[survey.truth(1)],
            noise=[],
        ),
        truth_dir / f"{TABLE_STEM}.json",
    )
    for path in sorted(out.glob("synthetic-*")) + sorted(
        truth_dir.glob("synthetic-*.json")
    ):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{digest}  {path.stat().st_size:>9}  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
