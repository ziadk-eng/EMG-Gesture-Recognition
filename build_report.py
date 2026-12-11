from pathlib import Path
import base64
import io
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether, Image,
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle, PolyLine, Polygon


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "pdf" / "Assignment_2_EMG_Gesture_Recognition_Report.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT = Path(os.environ.get("EMG_REPORT_OUT", OUT))
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = colors.HexColor("#17324D")
BLUE = colors.HexColor("#2F6690")
TEAL = colors.HexColor("#3A8D91")
PALE = colors.HexColor("#EAF1F5")
PALE_TEAL = colors.HexColor("#E7F3F1")
AMBER = colors.HexColor("#D59A38")
INK = colors.HexColor("#243443")
MUTED = colors.HexColor("#617383")
GRID = colors.HexColor("#D7E0E6")
WHITE = colors.white

PAGE_W, PAGE_H = A4
LEFT = RIGHT = 19 * mm
TOP = 22 * mm
BOTTOM = 19 * mm
CONTENT_W = PAGE_W - LEFT - RIGHT

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=28, leading=33, textColor=NAVY, alignment=TA_LEFT, spaceAfter=7 * mm,
))
styles.add(ParagraphStyle(
    name="Subtitle", parent=styles["Normal"], fontName="Helvetica",
    fontSize=13, leading=19, textColor=MUTED, spaceAfter=5 * mm,
))
styles.add(ParagraphStyle(
    name="Section", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=18, leading=22, textColor=NAVY, spaceBefore=0, spaceAfter=3 * mm,
))
styles.add(ParagraphStyle(
    name="Subsection", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=11.5, leading=15, textColor=BLUE, spaceBefore=2 * mm, spaceAfter=2 * mm,
))
styles.add(ParagraphStyle(
    name="BodyCustom", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=9.2, leading=13.4, textColor=INK, spaceAfter=2.5 * mm,
))
styles.add(ParagraphStyle(
    name="SmallCustom", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=7.6, leading=10.2, textColor=MUTED, spaceAfter=1.5 * mm,
))
styles.add(ParagraphStyle(
    name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=9, leading=13, textColor=NAVY, backColor=PALE,
    borderColor=GRID, borderWidth=0.5, borderPadding=7, spaceBefore=1 * mm,
    spaceAfter=3 * mm,
))
styles.add(ParagraphStyle(
    name="TableHead", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=8.2, leading=10, textColor=WHITE,
))
styles.add(ParagraphStyle(
    name="TableCell", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=8, leading=10.5, textColor=INK,
))
styles.add(ParagraphStyle(
    name="Caption", parent=styles["BodyText"], fontName="Helvetica-Oblique",
    fontSize=7.5, leading=9.5, textColor=MUTED, alignment=TA_CENTER,
    spaceBefore=1 * mm, spaceAfter=2.5 * mm,
))


def P(text, style="BodyCustom"):
    return Paragraph(_ascii_punctuation(text), styles[style])


def _ascii_punctuation(value):
    value = str(value)
    return value.translate(str.maketrans({
        "–": "-", "—": "-", "−": "-", "×": "x", "•": "-",
        "✓": "[x]", "→": ">", "≤": "<=", "≥": ">=",
    }))


def drawing(width=CONTENT_W, height=150):
    return Drawing(width, height)


def box(d, x, y, w, h, fill=PALE, stroke=GRID, radius=8):
    d.add(Rect(x, y, w, h, rx=radius, ry=radius, fillColor=fill,
              strokeColor=stroke, strokeWidth=0.8))


def label(d, x, y, text, size=9, color=INK, bold=False, anchor="middle"):
    d.add(String(x, y, _ascii_punctuation(text), fontName="Helvetica-Bold" if bold else "Helvetica",
                 fontSize=size, fillColor=color, textAnchor=anchor))


def arrow(d, x1, y1, x2, y2, color=TEAL, width=1.8):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=width))
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 6
    p1 = (x2, y2)
    p2 = (x2 - size * math.cos(angle - 0.48), y2 - size * math.sin(angle - 0.48))
    p3 = (x2 - size * math.cos(angle + 0.48), y2 - size * math.sin(angle + 0.48))
    d.add(Polygon([p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]],
                  fillColor=color, strokeColor=color))


def stage_banner(num, title, subtitle):
    d = drawing(height=63)
    d.add(Circle(19, 37, 16, fillColor=TEAL, strokeColor=TEAL))
    label(d, 19, 34, str(num), 12, WHITE, True)
    label(d, 47, 41, title, 16, NAVY, True, anchor="start")
    label(d, 47, 19, subtitle, 8.6, MUTED, False, anchor="start")
    return d


def caption(text):
    return P(text, "Caption")


def observed_image(name, max_width=CONTENT_W, max_height=390):
    path = ROOT / "results" / "figures" / name
    image = Image(str(path))
    scale = min(max_width / image.imageWidth, max_height / image.imageHeight)
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    image.hAlign = "CENTER"
    return image


def table(rows, widths, header=True):
    cooked = []
    for ri, row in enumerate(rows):
        style = "TableHead" if header and ri == 0 else "TableCell"
        cooked.append([c if isinstance(c, (Paragraph, Image)) else P(str(c), style) for c in row])
    t = Table(cooked, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.35, GRID),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
        if len(rows) > 1:
            commands += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE])]
    t.setStyle(TableStyle(commands))
    return t


def objective_figure():
    d = drawing(height=220)
    # Main objective flow.
    cards = [(8, "TRAIN", "P1–33  |  S1 + S2", "3,234 trials", BLUE),
             (176, "MODEL", "Grouped by person", "Macro F1 selection", TEAL),
             (344, "TEST ONCE", "P34–43  |  S3", "490 trials", AMBER)]
    for x, title, line1, line2, color in cards:
        box(d, x, 100, 148, 82, WHITE, GRID)
        d.add(Rect(x, 100, 148, 7, fillColor=color, strokeColor=color))
        label(d, x + 74, 158, title, 11, color, True)
        label(d, x + 74, 139, line1, 8.5)
        label(d, x + 74, 122, line2, 8.4, MUTED)
    arrow(d, 158, 141, 170, 141)
    arrow(d, 326, 141, 338, 141)
    label(d, 250, 67, "Target: generalization to new participants AND a new recording day", 10, NAVY, True)
    label(d, 250, 45, "Test observations do not guide filters, features, tuning, or model choice.", 8.5, MUTED)
    return d


def dataset_figure():
    d = drawing(height=208)
    # Record shape funnel.
    box(d, 8, 75, 134, 99, PALE, GRID)
    label(d, 75, 152, "ONE RECORDING", 10, NAVY, True)
    label(d, 75, 132, "5 s × 2048 Hz", 8.5)
    label(d, 75, 114, "10,240 samples", 8.5)
    label(d, 75, 96, "32 source channels", 8.5)
    arrow(d, 148, 124, 170, 124)
    box(d, 177, 75, 134, 99, PALE_TEAL, GRID)
    label(d, 244, 152, "KEEP", 10, TEAL, True)
    label(d, 244, 132, "columns 1–16", 8.5)
    label(d, 244, 114, "F1–F16 only", 8.5)
    label(d, 244, 96, "10,240 × 16", 8.5)
    arrow(d, 316, 124, 338, 124)
    box(d, 345, 75, 145, 99, WHITE, GRID)
    label(d, 417, 152, "SELECT", 10, BLUE, True)
    label(d, 417, 132, "gesture IDs 11–17", 8.5)
    label(d, 417, 114, "7 classes × 7 trials", 8.5)
    label(d, 417, 96, "49 / person / session", 8.2)
    # Channel status key.
    d.add(Rect(17, 44, 12, 12, fillColor=TEAL, strokeColor=TEAL)); label(d, 36, 46, "F1–F16: forearm included", 8, INK, anchor="start")
    d.add(Rect(206, 44, 12, 12, fillColor=AMBER, strokeColor=AMBER)); label(d, 225, 46, "Wrist / unused channels: excluded", 8, INK, anchor="start")
    label(d, 250, 25, "Gesture map: 11 Wrist Extension | 12 Wrist Flexion | 13 Forearm Supination | 14 Forearm Pronation", 6.1, MUTED)
    label(d, 250, 13, "15 Hand Open | 16 Hand Close | 17 Rest", 6.1, MUTED)
    return d


def metadata_figure():
    d = drawing(height=160)
    items = [(8, "WFDB files", ".hea + .dat", BLUE),
             (132, "Filename parser", "session / person / gesture / trial", TEAL),
             (256, "Metadata table", "one row per trial", BLUE),
             (380, "Completeness checks", "49 × 129 groups", AMBER)]
    for x, title, sub, col in items:
        box(d, x, 55, 110, 70, WHITE, GRID)
        d.add(Circle(x + 55, 104, 8, fillColor=col, strokeColor=col))
        label(d, x + 55, 83, title, 8.3, NAVY, True)
        label(d, x + 55, 66, sub, 7, MUTED)
    for x in (120, 244, 368):
        arrow(d, x, 90, x + 10, 90)
    label(d, 250, 29, "Only selected IDs enter the metadata table; all participant/session pairs are checked.", 8.2, MUTED)
    return d


def exploration_figure():
    d = drawing(height=221)
    # Conceptual time trace.
    box(d, 8, 47, 232, 146, WHITE, GRID)
    label(d, 124, 174, "TIME VIEW", 9, NAVY, True)
    d.add(Line(30, 84, 222, 84, strokeColor=GRID, strokeWidth=0.7))
    d.add(Line(30, 84, 30, 155, strokeColor=GRID, strokeWidth=0.7))
    pts = []
    for i in range(96):
        x = 31 + i * 1.98
        amp = (8 + (i % 16) * 1.2) if i % 37 < 30 else 2.5
        import math
        y = 119 + amp * math.sin(i * 1.07) + 2 * math.sin(i * 2.1)
        pts.extend([x, y])
    d.add(PolyLine(pts, strokeColor=TEAL, strokeWidth=1.25))
    label(d, 124, 61, "Illustrative waveform shape - not GRABMyo data", 7.2, MUTED)
    label(d, 124, 51, "Time (s)", 7, MUTED)
    # Conceptual PSD.
    box(d, 260, 47, 232, 146, WHITE, GRID)
    label(d, 376, 174, "FREQUENCY VIEW", 9, NAVY, True)
    d.add(Line(282, 84, 474, 84, strokeColor=GRID, strokeWidth=0.7))
    d.add(Line(282, 84, 282, 155, strokeColor=GRID, strokeWidth=0.7))
    curve = []
    for i in range(96):
        x = 283 + i * 1.98
        y = 87 + 58 * (1 - i / 100) * (0.16 + 0.84 * abs(__import__('math').sin(i * 0.11)) ** 2)
        curve.extend([x, y])
    d.add(PolyLine(curve, strokeColor=BLUE, strokeWidth=1.25))
    label(d, 376, 61, "Illustrative spectral shape - not GRABMyo data", 7.2, MUTED)
    label(d, 376, 51, "Frequency (Hz)", 7, MUTED)
    return d


def filter_figure():
    d = drawing(height=188)
    # Frequency response.
    box(d, 8, 40, 230, 128, WHITE, GRID)
    label(d, 123, 150, "FIXED DIGITAL BANDPASS", 9, NAVY, True)
    d.add(Line(30, 67, 217, 67, strokeColor=GRID, strokeWidth=0.8))
    d.add(Line(30, 67, 30, 135, strokeColor=GRID, strokeWidth=0.8))
    d.add(PolyLine([31,69, 48,69, 61,76, 75,125, 190,125, 202,75, 216,69],
                   strokeColor=TEAL, strokeWidth=2.2))
    label(d, 77, 51, "20 Hz", 7.5, MUTED)
    label(d, 187, 51, "450 Hz", 7.5, MUTED)
    label(d, 125, 112, "Pass band", 8.3, TEAL, True)
    label(d, 125, 88, "Schematic response", 7.1, MUTED)
    # Process chain.
    box(d, 258, 106, 102, 52, PALE, GRID)
    label(d, 309, 138, "Raw F1–F16", 8.7, NAVY, True)
    label(d, 309, 120, "10,240 × 16", 7.8)
    arrow(d, 364, 132, 378, 132)
    box(d, 383, 106, 107, 52, PALE_TEAL, GRID)
    label(d, 436, 138, "SOS filter", 8.7, TEAL, True)
    label(d, 436, 120, "4th order, zero-phase", 7.1)
    arrow(d, 436, 101, 436, 84)
    box(d, 383, 40, 107, 40, WHITE, GRID)
    label(d, 436, 63, "Filtered trial", 8.2, NAVY, True)
    label(d, 436, 49, "fixed parameters", 7.2, MUTED)
    label(d, 125, 23, "No per-trial fitted normalization; feature scaling is learned inside training folds.", 8, MUTED)
    return d


def feature_figure():
    d = drawing(height=205)
    cards = [
        (8, "TIME DOMAIN", "6 per channel", ["MAV, RMS, variance", "Waveform length", "Zero crossings", "Slope sign changes"], BLUE),
        (177, "FREQUENCY", "7 per channel", ["Mean / median freq.", "Total spectral power", "Four band powers", "20–450 Hz ranges"], TEAL),
        (346, "TIME–FREQUENCY", "15 per channel", ["Level-4 db4 DWT", "5 coefficient groups", "Energy, relative energy", "Log energy"], AMBER),
    ]
    for x, title, count, bullets, col in cards:
        box(d, x, 49, 146, 136, WHITE, GRID)
        d.add(Rect(x, 168, 146, 17, fillColor=col, strokeColor=col))
        label(d, x + 73, 174, title, 8.1, WHITE, True)
        label(d, x + 73, 151, count, 9.2, NAVY, True)
        for j, text in enumerate(bullets):
            label(d, x + 12, 128 - j * 18, "• " + text, 7.6, INK, anchor="start")
    label(d, 250, 28, "28 features/channel × 16 forearm channels = 448 values per complete trial", 9.2, NAVY, True)
    return d


def split_figure():
    d = drawing(height=194)
    label(d, 250, 170, "ALL SELECTED RECORDINGS: 6,321", 10, NAVY, True)
    x0, y, total_w, h = 20, 125, 460, 34
    segments = [(3234, "TRAIN  3,234  (51.2%)", BLUE),
                (490, "TEST  490  (7.8%)", AMBER),
                (2597, "UNUSED  2,597  (41.1%)", colors.HexColor("#95A7B4"))]
    x = x0
    for value, text, col in segments:
        w = total_w * value / 6321
        d.add(Rect(x, y, w, h, fillColor=col, strokeColor=WHITE, strokeWidth=1))
        if w > 60:
            label(d, x + w / 2, y + 12, text, 7.4, WHITE, True)
        x += w
    data = [
        ["Partition", "Participants", "Sessions", "Recordings"],
        ["Train", "1–33", "1 and 2", "3,234"],
        ["Test", "34–43", "3 only", "490"],
        ["Unused", "1–33 / 34–43", "3 / 1 and 2", "2,597"],
    ]
    t = table(data, [86, 116, 132, 88])
    # draw table via a small picture by embedding in report flow instead of drawing here.
    label(d, 250, 97, "Fixed participant/session membership", 8.2, MUTED)
    # Participant identity boundary graphic.
    box(d, 20, 27, 205, 49, PALE, GRID)
    label(d, 122, 57, "TRAIN PEOPLE: 1–33", 8.5, BLUE, True)
    label(d, 122, 40, "Session 1 + Session 2", 8)
    box(d, 275, 27, 205, 49, PALE_TEAL, GRID)
    label(d, 377, 57, "TEST PEOPLE: 34–43", 8.5, TEAL, True)
    label(d, 377, 40, "Session 3 only", 8)
    return d


def cv_figure():
    d = drawing(height=190)
    label(d, 250, 167, "GROUPS ARE PARTICIPANTS, NOT RECORDINGS", 9.5, NAVY, True)
    palette = [BLUE, TEAL, AMBER, colors.HexColor("#637D92"), colors.HexColor("#78A89F")]
    # 5 conceptual validation folds, each holding whole-person blocks.
    for fold in range(5):
        y = 137 - fold * 21
        label(d, 22, y + 2, f"Fold {fold + 1}", 7.6, MUTED, True, anchor="start")
        xx = 87
        for j in range(7):
            d.add(Rect(xx, y - 2, 20, 13, fillColor=palette[fold], strokeColor=WHITE, strokeWidth=0.5))
            xx += 23
        label(d, 453, y + 1, "whole participants held together", 6.8, MUTED, anchor="end")
    box(d, 18, 15, 464, 29, PALE, GRID)
    label(d, 250, 33, "StratifiedGroupKFold: preserve class mix; keep each person entirely in one side of each fold.", 7.9, NAVY)
    label(d, 250, 21, "Exact seeded fold membership is produced and checked when the notebook runs.", 7.4, MUTED)
    return d


def model_figure():
    d = drawing(height=193)
    model_cards = [(8, "LOGISTIC REGRESSION", "linear class boundaries", "C • solver • class weight • iterations", BLUE),
                   (177, "SVM", "linear and RBF kernels", "C • gamma • class weight", TEAL),
                   (346, "RANDOM FOREST", "ensemble of decision trees", "trees • depth • splits • features", AMBER)]
    for x, title, sub, params, col in model_cards:
        box(d, x, 93, 146, 68, WHITE, GRID)
        d.add(Rect(x, 154, 146, 7, fillColor=col, strokeColor=col))
        label(d, x + 73, 137, title, 8.1, col, True)
        label(d, x + 73, 120, sub, 7.2)
        label(d, x + 73, 103, params, 6.3, MUTED)
    for x in (154, 323):
        arrow(d, x, 126, x + 19, 126)
    arrow(d, 250, 89, 250, 67)
    box(d, 125, 29, 250, 36, PALE_TEAL, GRID)
    label(d, 250, 51, "Select model by highest grouped-CV macro F1", 9, NAVY, True)
    label(d, 250, 36, "Report mean, fold scores and fold-to-fold SD", 7.5, MUTED)
    return d


def evaluation_figure():
    d = drawing(height=190)
    # Metrics flow.
    cards = [(8, "PREDICTIONS", "490 test trials", BLUE),
             (132, "GLOBAL", "Accuracy + macro P/R/F1", TEAL),
             (256, "BY GESTURE", "7 class-specific F1s", AMBER),
             (380, "BY PERSON", "10 accuracies × 49", colors.HexColor("#637D92"))]
    for x, title, sub, col in cards:
        box(d, x, 119, 110, 48, WHITE, GRID)
        label(d, x + 55, 148, title, 8, col, True)
        label(d, x + 55, 132, sub, 6.9)
    for x in (119, 243, 367):
        arrow(d, x, 143, x + 10, 143)
    # Schematic confusion matrix layout.
    x0, y0, cell = 20, 24, 15
    label(d, 89, 101, "7 × 7 CONFUSION MATRIX", 8.4, NAVY, True)
    for r in range(7):
        for c in range(7):
            fill = PALE_TEAL if r == c else WHITE
            d.add(Rect(x0 + 36 + c * cell, y0 + (6 - r) * cell, cell, cell,
                       fillColor=fill, strokeColor=GRID, strokeWidth=0.5))
    label(d, 91, 16, "True / predicted gesture counts are computed after the actual test run.", 7, MUTED)
    box(d, 286, 33, 204, 57, PALE, GRID)
    label(d, 388, 70, "INTERPRETATION", 8.4, NAVY, True)
    label(d, 388, 54, "Find strong / difficult classes", 7.6)
    label(d, 388, 40, "Check consistency across people", 7.6)
    return d


def observed_cv_figure():
    d = drawing(height=188)
    label(d, 250, 169, "OBSERVED GROUPED-CV MACRO F1 (MEAN +/- SD)", 9, NAVY, True)
    rows = [
        ("Logistic Regression", 0.890111, 0.023627, BLUE),
        ("SVM", 0.872599, 0.019969, TEAL),
        ("Random Forest", 0.823862, 0.021362, AMBER),
    ]
    x0, plot_w = 154, 194
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        x = x0 + plot_w * tick
        d.add(Line(x, 37, x, 146, strokeColor=GRID, strokeWidth=0.5))
        label(d, x, 23, f"{tick:.2f}", 6.7, MUTED)
    for i, (name, score, spread, color) in enumerate(rows):
        y = 128 - i * 39
        label(d, x0 - 9, y - 1, name, 7.5, INK, anchor="end")
        bar_w = plot_w * score
        d.add(Rect(x0, y - 7, bar_w, 14, fillColor=color, strokeColor=color))
        lo = x0 + plot_w * (score - spread)
        hi = x0 + plot_w * (score + spread)
        d.add(Line(lo, y, hi, y, strokeColor=NAVY, strokeWidth=1.2))
        d.add(Line(lo, y - 4, lo, y + 4, strokeColor=NAVY, strokeWidth=1.0))
        d.add(Line(hi, y - 4, hi, y + 4, strokeColor=NAVY, strokeWidth=1.0))
        label(d, x0 + plot_w + 9, y - 2, f"{score:.4f} +/- {spread:.4f}", 7.1, NAVY, True, anchor="start")
    return d


def observed_test_metrics_figure():
    d = drawing(height=91)
    cards = [
        ("ACCURACY", "0.9265", BLUE),
        ("MACRO PRECISION", "0.9271", TEAL),
        ("MACRO RECALL", "0.9265", AMBER),
        ("MACRO F1", "0.9264", colors.HexColor("#637D92")),
    ]
    for i, (title, value, color) in enumerate(cards):
        x = 5 + i * 121
        box(d, x, 12, 116, 65, WHITE, GRID, radius=6)
        d.add(Rect(x, 70, 116, 7, fillColor=color, strokeColor=color))
        label(d, x + 58, 52, title, 7.0, color, True)
        label(d, x + 58, 29, value, 14, NAVY, True)
    return d


def observed_class_f1_figure():
    d = drawing(height=211)
    label(d, 250, 198, "INDEPENDENT TEST F1 BY GESTURE", 9, NAVY, True)
    rows = [
        ("Wrist Extension", 0.992806),
        ("Wrist Flexion", 0.930556),
        ("Forearm Supination", 0.933333),
        ("Forearm Pronation", 0.861314),
        ("Hand Open", 0.865248),
        ("Hand Close", 0.964539),
        ("Rest", 0.937063),
    ]
    x0, plot_w = 148, 276
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        x = x0 + plot_w * tick
        d.add(Line(x, 28, x, 180, strokeColor=GRID, strokeWidth=0.45))
        label(d, x, 14, f"{tick:.2f}", 6.5, MUTED)
    for i, (name, score) in enumerate(rows):
        y = 174 - i * 21
        label(d, x0 - 8, y - 1, name, 7.2, INK, anchor="end")
        d.add(Rect(x0, y - 6, plot_w * score, 12, fillColor=TEAL, strokeColor=TEAL))
        label(d, x0 + plot_w + 7, y - 2, f"{score:.3f}", 7.0, NAVY, True, anchor="start")
    return d


def observed_participant_accuracy_figure():
    d = drawing(height=157)
    values = [
        (34, 0.836735), (35, 1.000000), (36, 1.000000), (37, 0.775510),
        (38, 1.000000), (39, 0.938776), (40, 0.959184), (41, 0.979592),
        (42, 0.857143), (43, 0.918367),
    ]
    x0, baseline, chart_h = 29, 35, 91
    d.add(Line(x0, baseline, 474, baseline, strokeColor=GRID, strokeWidth=0.8))
    label(d, 12, baseline, "0", 6.5, MUTED, anchor="start")
    label(d, 12, baseline + chart_h, "1", 6.5, MUTED, anchor="start")
    d.add(Line(x0, baseline + chart_h, 474, baseline + chart_h, strokeColor=GRID, strokeWidth=0.5))
    for i, (participant, accuracy) in enumerate(values):
        x = 39 + i * 43
        h = chart_h * accuracy
        d.add(Rect(x, baseline, 25, h, fillColor=BLUE, strokeColor=BLUE))
        label(d, x + 12.5, baseline + h + 4, f"{accuracy:.2f}", 6.3, NAVY, True)
        label(d, x + 12.5, 18, str(participant), 6.4, MUTED)
    label(d, 250, 143, "TEST PARTICIPANT ACCURACY (49 TRIALS EACH)", 8.6, NAVY, True)
    label(d, 250, 6, "Participant ID", 6.5, MUTED)
    return d


def outputs_figure():
    d = drawing(height=190)
    stages = [
        (10, 118, "notebook", "explanations + outputs", BLUE),
        (128, 118, "models/", "best estimators", TEAL),
        (246, 118, "results/feature_data", "trial feature tables", AMBER),
        (10, 50, "results/metrics", "metrics CSVs", colors.HexColor("#637D92")),
        (168, 50, "results/figures", "PNG plots", BLUE),
        (326, 50, "config/", "fixed settings", TEAL),
    ]
    for x, y, title, sub, col in stages:
        box(d, x, y, 150, 45, WHITE, GRID)
        d.add(Rect(x, y, 6, 45, fillColor=col, strokeColor=col))
        label(d, x + 78, y + 27, title, 8, NAVY, True)
        label(d, x + 78, y + 11, sub, 7.1, MUTED)
    label(d, 430, 133, "Run top to bottom", 8, NAVY, True)
    label(d, 430, 119, "same seed", 7.5, MUTED)
    label(d, 250, 22, "GitHub includes the source, report, and figure exports; Colab keeps the raw data and model binaries.", 7.4, MUTED)
    return d


def on_page(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(GRID)
        canvas.setLineWidth(0.6)
        canvas.line(LEFT, PAGE_H - 15 * mm, PAGE_W - RIGHT, PAGE_H - 15 * mm)
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.setFillColor(NAVY)
        canvas.drawString(LEFT, PAGE_H - 11.5 * mm, "GRABMyo | ASSIGNMENT 2")
        canvas.setFont("Helvetica", 7.3)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 11.5 * mm, "Methods report")
        canvas.line(LEFT, 13 * mm, PAGE_W - RIGHT, 13 * mm)
        canvas.drawString(LEFT, 8.5 * mm, "EMG Gesture Recognition")
        canvas.drawRightString(PAGE_W - RIGHT, 8.5 * mm, f"{doc.page}")
    canvas.restoreState()


buffer = io.BytesIO()
doc = SimpleDocTemplate(
    buffer, pagesize=A4, rightMargin=RIGHT, leftMargin=LEFT,
    topMargin=TOP, bottomMargin=BOTTOM,
    title="Assignment 2 - GRABMyo EMG Gesture Recognition",
    author="EMG Gesture Recognition Project",
    subject="Pipeline methodology, explanations, and visual guides",
)

story = []

# Cover
story += [Spacer(1, 16 * mm), P("ASSIGNMENT 2 | METHODS REPORT", "Subsection"),
          P("EMG Gesture<br/>Recognition", "CoverTitle"),
          P("A reproducible pipeline for evaluating gesture recognition on unseen people and an unseen recording day.", "Subtitle"),
          Spacer(1, 3 * mm), objective_figure(),
          caption("Figure 1. Evaluation objective and fixed train/test boundary. Counts are prescribed by the assignment; no model score is implied."),
          Spacer(1, 2 * mm),
          P("Project focus", "Subsection"),
          P("This report explains the complete workflow implemented in the companion Jupyter notebook: data indexing, signal exploration, filtering, per-trial feature construction, leakage-safe model development, and final evaluation. The intended test is deliberately difficult: the model sees neither the test participants nor Session 3 during development.")]
story += [P("Recorded Colab run", "Subsection"),
          P("The uploaded Colab notebook has successful recorded outputs for all 31 code cells on Python 3.13.18. It indexed 6,321 selected headers, found the 3,724 train/test signal files, passed the data checks, and selected Logistic Regression by participant-grouped cross-validation. The run used a single Random Forest preset (n_iter=1), so its RF result is a baseline; the broader search in the source notebook remains to be run.", "Callout"),
          P("Source notebook: Assignment_2_EMG_Gesture_Recognition.ipynb  |  Executed snapshot: Assignment_2_EMG_Gesture_Recognition_Colab_Run.ipynb  |  Dataset: GRABMyo v1.1.0", "SmallCustom"),
          PageBreak()]

# Stage 1
story += [stage_banner("1", "Dataset, loading, and metadata", "What is recorded, which channels/classes are retained, and how records are validated."),
          P("Dataset scope", "Subsection"),
          P("GRABMyo contains 43 participants measured in three sessions on different days. Each source recording is a five-second WFDB signal sampled at 2048 Hz with 10,240 samples and 32 channels. The selected task contains gesture IDs 11–17, comprising six movements plus rest. Seven trials per gesture yield 49 selected records for each participant/session pair."),
          dataset_figure(), caption("Figure 2. Channel and class selection from one official 32-channel WFDB record. Wrist and unused channels are omitted."),
          P("WFDB loading and metadata", "Subsection"),
          P("The notebook scans `.hea` headers and parses the official filename fields: session, participant, gesture, and trial. It reads signals with `wfdb.rdrecord`, verifies the sample rate and full 10,240 × 32 shape, then selects Python columns 0–15, which correspond to source columns 1–16 (F1–F16). Metadata is sorted deterministically. Completeness checks require the expected seven gesture IDs and trials 1–7 for all 129 participant/session pairs."),
          metadata_figure(), caption("Figure 3. Header indexing and completeness validation. A missing or duplicate selected recording stops the run instead of silently changing the cohort."),
          P("The validated inventory has 6,321 selected headers: 49 records for each of 43 participants across three sessions. The workflow rejects missing or duplicate trials before classification."),
          PageBreak()]

# Stage 2
story += [stage_banner("2", "Signal exploration", "Inspect waveform amplitude and frequency content before filtering."),
          P("Exploration purpose", "Subsection"),
          P("Exploratory plots use representative training records only. A time trace can reveal contraction bursts, rest intervals, clipping, or gross artifacts. Welch power spectral density (PSD) provides a stable view of spectral energy and can help identify line-frequency interference. Examples across several gestures are useful for orientation, but they do not establish population-level class separation."),
          exploration_figure(), caption("Figure 4. Schematic examples of a time trace and PSD. The actual training-signal plots were generated in Colab; these curves are illustrative, not recordings."),
          P("Interpretation rules", "Subsection"),
          P("Read the notebook plots as descriptive evidence from the sampled training trials. Compare amplitude ranges and broad spectral shapes across gestures, then inspect the neighborhood around 50 Hz. The optional notch is off by default: a narrow notch can also remove genuine EMG energy. The fixed low/high cutoffs are documented before final evaluation; test records are not used to select them."),
          P("What a real run should save", "Subsection"),
          P("The notebook displays raw time-domain examples, Welch spectra, channel-amplitude summaries, and a raw-versus-filtered view from the actual WFDB recordings. The schematic guide is followed by the exported training-signal plots on the next page."),
          P("The Colab setup fetched 6,321 selected headers and the 3,724 train/test signal files from GRABMyo v1.1.0. The complete release is 9.4 GB uncompressed; the assignment setup avoids downloading unused signal recordings.", "Callout"),
          PageBreak()]

story += [stage_banner("2b", "Observed training signals", "These plots are saved from the completed Colab run and use training records."),
          P("The time traces show selected EMG channels over representative five-second gesture trials. RMS summarizes channel amplitude by gesture, while Welch PSD shows how signal power is distributed over frequency. These are descriptive examples from the run, not population estimates."),
          observed_image("raw_signal_gestures.png", CONTENT_W - 5, 340),
          caption("Figure 5. Actual training-record time-domain traces across the selected gestures."),
          P("These records illustrate the raw waveform patterns that motivate checking both channel amplitude and frequency content.", "SmallCustom"),
          PageBreak()]

story += [stage_banner("2c", "Amplitude and frequency summaries", "Actual training-run outputs for RMS and Welch power spectral density."),
          P("The RMS chart summarizes signal amplitude across channels for each gesture. Welch PSD estimates how training-signal power is distributed over frequency; broad shape differences are descriptive and do not prove class separability."),
          observed_image("rms_by_gesture.png", CONTENT_W, 205),
          caption("Figure 6. Observed channel RMS by gesture."),
          observed_image("welch_psd_by_gesture.png", CONTENT_W, 205),
          caption("Figure 7. Welch power spectral density by gesture."),
          PageBreak()]

# Stage 3
story += [stage_banner("3", "Signal preprocessing", "Apply a fixed, phase-preserving bandpass consistently to all included trials."),
          P("Filtering choice", "Subsection"),
          P("The notebook applies a fourth-order Butterworth 20–450 Hz bandpass using second-order sections and forward-backward filtering. The lower cutoff attenuates slow baseline and movement components; the upper cutoff attenuates high-frequency noise while remaining below the 1024 Hz Nyquist frequency. Forward-backward filtering avoids a net phase delay. The notch option at 50 Hz is disabled unless training-only PSD inspection supports using it."),
          filter_figure(), caption("Figure 8. Fixed digital preprocessing configuration. The response curve is a schematic, not a measured filter response plot."),
          P("Normalization and leakage control", "Subsection"),
          P("Raw channel signals are not normalized independently per recording, preserving amplitude information that can help distinguish contraction intensity. Logistic Regression and SVM use `StandardScaler` inside the scikit-learn pipeline, so each fold learns its mean and scale from that fold's training subset. The final estimator is refit on all training trials. Random Forest does not require feature scaling."),
          P("Before/after visualization", "Subsection"),
          P("The notebook overlays the same training trial before and after filtering. The recorded output below shows that operation on an actual trial. Fixed per-trial filtering has no fitted parameters and is applied identically to test signals after model selection."),
          observed_image("raw_vs_filtered.png", CONTENT_W, 165),
          caption("Figure 9. Actual training trial before and after the fixed bandpass filter."),
          PageBreak()]

# Stage 4
story += [stage_banner("4", "Feature extraction", "Summarize each full five-second trial with complementary time, spectral, and wavelet features."),
          P("One vector per trial", "Subsection"),
          P("After filtering, each channel contributes 28 values. Six time-domain features quantify amplitude and local changes; seven frequency-domain features summarize spectral location and band energy; fifteen time-frequency features capture energy across five wavelet coefficient groups. Concatenating 16 channels gives 448 values for each recording. Each row retains participant/session/gesture/trial identifiers as metadata, while only the 448 numeric features enter the classifiers."),
          feature_figure(), caption("Figure 10. Feature families and dimensionality. Distribution, comparison, and correlation plots use the training feature table."),
          table([["Family", "Features per channel", "Why it helps"],
                 ["Time domain", "MAV, RMS, waveform length, zero crossings, slope sign changes, variance", "Activation level, energy, signal complexity and direction changes"],
                 ["Frequency domain", "Mean/median frequency, total power, power in 20–60, 60–120, 120–250, and 250–450 Hz bands", "Spectral location and where signal energy is concentrated"],
                 ["Time-frequency", "DWT energy, relative energy, and log energy for 5 coefficient groups", "Energy distribution across temporal scales; robust scale description"]],
                [90, 225, CONTENT_W - 315]),
          P("Feature summaries and visualizations", "Subsection"),
          P("The notebook previews feature rows, plots selected feature distributions by gesture, and displays correlations among selected F1 features. Such plots can reveal scale differences and redundant descriptors. They are descriptive only; no feature selection is tuned on the test set. Non-finite values or a row count that differs from the source partition raise errors."),
          PageBreak()]

story += [stage_banner("4b", "Training feature distributions", "Selected feature values by gesture in the completed Colab run."),
          P("The distribution panels compare selected descriptors across gesture labels. These plots help describe the feature table; the model still receives all 448 numeric features, and the final test set does not guide feature selection."),
          observed_image("training_feature_distributions.png", CONTENT_W, 425),
          caption("Figure 11. Selected training-feature distributions by gesture."),
          PageBreak()]

story += [stage_banner("4c", "Training feature correlations", "Pairwise correlations among the selected F1 channel features."),
          P("The matrix highlights pairs of F1 features that vary together. It is a descriptive view of the training feature table, not a feature-selection step; all 448 numeric features remain available to the classifiers."),
          observed_image("training_feature_correlations.png", CONTENT_W, 380),
          caption("Figure 12. Correlations among selected F1 channel features."),
          PageBreak()]

# Stage 5
story += [stage_banner("5", "Fixed split and leakage prevention", "Keep participants and sessions exactly where the assignment places them."),
          P("Prescribed split", "Subsection"),
          P("Training uses participants 1–33 from Sessions 1 and 2. Testing uses participants 34–43 from Session 3 only. The other combinations are explicitly unused. This yields 3,234 training recordings, 490 test recordings, and 2,597 unused selected records. The test set represents entirely unseen participants and a recording day absent from training."),
          split_figure(), caption("Figure 13. Counts and membership for train, test, and unused selected records. Segment lengths are proportional to the 6,321-record inventory."),
          table([["Partition", "Participants", "Sessions", "Expected trials"],
                 ["Training", "1–33", "1 and 2", "33 × 2 × 49 = 3,234"],
                 ["Test", "34–43", "3", "10 × 49 = 490"],
                 ["Unused", "1–33 / 34–43", "3 / 1 and 2", "53 × 49 = 2,597"]],
                [92, 105, 107, CONTENT_W - 304]),
          P("Assertions check participant sets, session sets, non-overlap, gesture IDs, channel indices, exact recording counts, and the unused combinations. Only training and test signal files are loaded for feature extraction; unused recordings remain excluded."),
          PageBreak(),
          stage_banner("5b", "Participant-grouped cross-validation", "Estimate model performance without placing one participant in both fit and validation data."),
          P("Why grouping matters", "Subsection"),
          P("EMG amplitude, anatomy, electrode contact, and placement can create participant-specific patterns. Randomly splitting trials would place recordings from the same person into both training and validation sets, allowing the model to benefit from person-specific signatures. That would overstate performance for unseen people. `StratifiedGroupKFold` stratifies by gesture while grouping all records from each participant."),
          cv_figure(), caption("Figure 14. Conceptual participant-grouped folds. Block counts are illustrative, not fold sizes; exact seeded membership is created and checked by the notebook."),
          P("Fold validation", "Subsection"),
          P("The notebook builds five folds from the 33 training participants and explicitly verifies that fit and validation participant IDs are disjoint for each fold. It also checks that all seven gesture labels are present on both sides. The splitter uses participant ID as the group variable. Scaling remains inside each estimator pipeline, so validation values never contribute to fitted means or scales."),
          P("The reported fold spread is the standard deviation of the five selected-configuration validation macro-F1 scores. It describes variation across these folds, not a confidence interval."),
          PageBreak()]

# Stage 6
story += [stage_banner("6", "Classification and hyperparameter tuning", "Compare three required model families on training participants only."),
          P("Models and tuning", "Subsection"),
          P("Logistic Regression is a linear baseline; SVM compares linear and radial-basis-function boundaries; Random Forest combines decision trees. Search spaces vary their regularization, kernels, trees, class weighting, and complexity controls. Macro F1 is the primary criterion so that each of the seven gestures contributes equally. Balanced accuracy can be reported alongside it."),
          model_figure(), caption("Figure 15. Model families converge on a selection rule based only on grouped cross-validation."),
          table([["Model", "Search approach", "Core parameters explored"],
                 ["Logistic Regression", "Grid search", "C, solver, class weight, max iterations"],
                 ["SVM", "Grid search", "Linear/RBF kernel, C, gamma, class weight"],
                 ["Random Forest", "Randomized search", "Estimators, depth, split/leaf size, max features, class weight"]],
                [105, 93, CONTENT_W - 198]),
          P("Model selection and saved estimators", "Subsection"),
          P("Each search uses the preverified five grouped folds, fixed random seed, macro-F1 score, and refits the selected setting on all training rows. The comparison includes the best mean fold score, each fold score, fold standard deviation, and selected parameters. The selected model family is the one with the highest grouped-CV macro F1; only after this choice is fixed does the notebook load test signals."),
          P("The notebook saves the best estimator for each family and the CV-selected estimator. It does not use the independent test score to pick a model."),
          PageBreak()]

# Stage 7
story += [stage_banner("7", "Independent test evaluation", "Use the fixed test partition once and report aggregate, gesture-level, and participant-level outcomes."),
          P("Metrics", "Subsection"),
          P("Accuracy is the fraction of correct trials. Macro precision, macro recall, and macro F1 are computed by evaluating each class separately and averaging the seven class scores equally. Balanced accuracy is the average class recall. The assignment notes that accuracy is not graded; methodology and evidence about unseen-person generalization are the priority."),
          evaluation_figure(), caption("Figure 16. Evaluation workflow; the data-derived Colab results follow in Figures 17–21."),
          table([["Analysis", "What it answers"],
                 ["Confusion matrix", "Which gestures the model confuses; names label both axes"],
                 ["Per-class F1", "Which gestures are recognized more or less successfully"],
                 ["Per-participant accuracy", "Whether performance is consistent across people 34–43 (49 trials each)"],
                 ["CV versus test", "How training grouped-CV performance compares with the combined new-person/new-day test"]],
                [135, CONTENT_W - 135]),
          P("Interpretation limits", "Subsection"),
          P("The test simultaneously changes participant identity and session/day. A test drop therefore combines inter-participant variation with day-to-day signal or electrode-placement changes; this split cannot isolate those effects. Per-person accuracy exposes variation among the ten held-out participants. Test scores must not be used to revise preprocessing, features, or model choices."),
          PageBreak()]

# Observed Colab results
story += [stage_banner("7a", "Observed grouped-CV and test results", "Recorded from the completed Colab run; model selection used training participants only."),
          P("Training-only model comparison", "Subsection"),
          P("All three search procedures completed on the same five participant-grouped folds. Logistic Regression had the highest mean macro F1 and was selected before test evaluation. Random Forest used only one preset in this quick run, so only its CV score is observed; its result is not a tuned optimum. The standard deviation describes variation across folds, not a confidence interval.", "BodyCustom"),
          observed_cv_figure(), caption("Figure 17. Mean grouped-CV macro F1 and fold standard deviation for the run's three model procedures."),
          table([["Model", "Grouped-CV macro F1 (mean +/- SD)"],
                 ["Logistic Regression", "0.8901 +/- 0.0236"],
                 ["SVM", "0.8726 +/- 0.0200"],
                 ["Random Forest (one preset)", "0.8239 +/- 0.0214"]],
                [180, CONTENT_W - 180]),
          P("The downloaded Colab snapshot used quick search grids: two C values for Logistic Regression, two C values for RBF-SVM, and RandomizedSearchCV with n_iter=1 for Random Forest. Treat the Random Forest result as a single-preset baseline, not a tuned optimum. The main project notebook retains a 16-iteration Random Forest search, which still needs a Colab rerun for a complete three-model comparison.", "Callout"),
          PageBreak(),
          P("Independent test performance", "Subsection"),
          P("The selected Logistic Regression model was evaluated once on the 490 fixed test trials from participants 34–43 in Session 3. It classified 454 of 490 trials correctly. Each gesture contributed 70 test trials.", "BodyCustom"),
          observed_test_metrics_figure(), caption("Figure 18. Aggregate test metrics from the held-out participants and session."),
          table([["Metric", "Observed test result"],
                 ["Accuracy", "0.9265 (454 / 490)"],
                 ["Macro precision", "0.9271"],
                 ["Macro recall", "0.9265"],
                 ["Macro F1", "0.9264"],
                 ["Balanced accuracy", "0.9265"]],
                [185, CONTENT_W - 185]),
          PageBreak()]

story += [stage_banner("7b", "Observed confusion matrix", "Rows are true gestures and columns are predictions for the fixed test set."),
          P("The diagonal cells are correct predictions. Off-diagonal cells show which gestures were confused by the selected Logistic Regression model. Each true gesture contributes 70 trials. This matrix is included as rendered by the completed notebook."),
          observed_image("confusion_matrix.png", CONTENT_W - 20, 465),
          caption("Figure 19. Confusion matrix from the 490 independent test trials."),
          P("The matrix supports the class-level precision, recall, and F1 values on the following page. These scores were not used to tune preprocessing or estimators.", "SmallCustom"),
          PageBreak()]

story += [stage_banner("7c", "Gesture-level test results", "Every gesture has 70 trials; per-class scores show where errors concentrate."),
          P("The strongest F1 was Wrist Extension (0.9928); Forearm Pronation was the lowest (0.8613), followed by Hand Open (0.8652). The balanced class support makes these scores directly comparable across the seven labels.", "BodyCustom"),
          observed_image("per_class_f1.png", CONTENT_W, 235), caption("Figure 20. Per-class test F1 rendered by the executed Colab notebook."),
          table([["Gesture", "Precision", "Recall", "F1", "Support"],
                 ["Wrist Extension", "1.0000", "0.9857", "0.9928", "70"],
                 ["Wrist Flexion", "0.9054", "0.9571", "0.9306", "70"],
                 ["Forearm Supination", "0.9692", "0.9000", "0.9333", "70"],
                 ["Forearm Pronation", "0.8806", "0.8429", "0.8613", "70"],
                 ["Hand Open", "0.8592", "0.8714", "0.8652", "70"],
                 ["Hand Close", "0.9577", "0.9714", "0.9645", "70"],
                 ["Rest", "0.9178", "0.9571", "0.9371", "70"]],
                [162, 75, 75, 65, CONTENT_W - 377]),
          PageBreak()]

story += [stage_banner("7d", "Generalization across unseen participants", "All ten test participants contributed 49 trials from Session 3."),
          P("Per-participant accuracy ranged from 0.7755 to 1.0000. Participants 35, 36, and 38 were classified correctly on all 49 trials; participant 37 had the lowest observed accuracy. This spread describes only the prescribed cohort and does not estimate performance for every possible group of people.", "BodyCustom"),
          observed_image("per_participant_accuracy.png", CONTENT_W, 230), caption("Figure 21. Test accuracy by participant, rendered by the executed Colab notebook."),
          table([["Participant", "Correct / trials", "Accuracy"],
                 ["34", "41 / 49", "0.8367"],
                 ["35", "49 / 49", "1.0000"],
                 ["36", "49 / 49", "1.0000"],
                 ["37", "38 / 49", "0.7755"],
                 ["38", "49 / 49", "1.0000"],
                 ["39", "46 / 49", "0.9388"],
                 ["40", "47 / 49", "0.9592"],
                 ["41", "48 / 49", "0.9796"],
                 ["42", "42 / 49", "0.8571"],
                 ["43", "45 / 49", "0.9184"]],
                [120, 165, CONTENT_W - 285]),
          P("Because participant identity and recording day change together, these results combine person-to-person variation with session and electrode-placement effects. The fixed test scores were not used to change preprocessing or select the model.", "Callout"),
          PageBreak()]

# Reproducibility and conclusion
story += [stage_banner("+", "Reproducibility and deliverables", "How to run the analysis and where generated evidence is stored."),
          P("Run procedure", "Subsection"),
          P("In Colab, run the setup cell to install dependencies and fetch the selected PhysioNet files, then run all cells from top to bottom. Locally, install `requirements.txt` and run the same setup cell or provide the full release under the configured root. The notebook checks session folders and record counts, then writes its fixed seed, filter, wavelet, grouped-CV, and scoring settings to the configuration file."),
          outputs_figure(), caption("Figure 22. Project output structure. The GitHub copy includes the notebooks, report, and recorded figure exports; raw signals and binary model artifacts remain in Colab."),
          table([["Artifact", "Purpose"],
                 ["Notebook", "Executable pipeline, displays, interpretations"],
                 ["models/", "Logistic Regression, SVM, Random Forest, selected best model"],
                 ["results/feature_data/", "One-row-per-trial training and test feature tables"],
                 ["results/metrics/", "Final metrics, per-class scores, per-participant accuracy"],
                 ["results/figures/", "Nine PNG figures exported from the executed notebook"],
                 ["config/", "Reproducible preprocessing and CV settings"]],
                [150, CONTENT_W - 150]),
          PageBreak(),
          stage_banner("R", "Results interpretation and conclusion", "Interpret the recorded evaluation without using test outcomes to revise the model."),
          P("Result reporting guide", "Subsection"),
          P("The selected model is chosen by the highest mean participant-grouped CV macro F1 before test evaluation. The independent test summary then reports accuracy, macro precision, macro recall, macro F1, and optionally balanced accuracy. Per-class F1 and the confusion matrix identify gesture-specific errors; participant accuracy reveals whether performance is consistent for all ten unseen participants."),
          table([["Output", "Interpretation"],
                 ["Accuracy", "Fraction of correct predictions among 490 test trials"],
                 ["Macro precision", "Mean precision across the seven gesture classes"],
                 ["Macro recall", "Mean class recall; equals balanced accuracy for single-label multiclass classification"],
                 ["Macro F1", "Mean class F1; primary model-selection metric in grouped CV"],
                 ["Per-class F1", "Gesture-level balance of precision and recall; inspect with confusion counts"],
                 ["Participant accuracy", "49-trial accuracy for each of participants 34–43"]],
                [120, CONTENT_W - 120]),
          P("Recorded execution", "Subsection"),
          P("The Colab run completed setup, data checks, feature construction, participant-grouped model procedures, fixed model selection, independent test evaluation, confusion-matrix rendering, per-class analysis, participant analysis, and results discussion. Random Forest used n_iter=1, so its recorded score reflects only one preset. Raw signals, trained estimator files, and generated CSVs are not included in the local repository.", "Callout"),
          P("Conclusion and limits", "Subsection"),
          P("This design tests transfer to unseen participants and a different recording session. Because both participant identity and day change together, the evaluation cannot separate person-to-person differences from session or electrode-placement changes. A single fixed cohort also does not describe performance across every possible split. Keep the test set locked while making model-development decisions."),
          PageBreak(),
          stage_banner("C", "Implementation checklist and references", "Completed pipeline, observed metrics, sources, and reproducibility notes."),
          P("Notebook implementation", "Subsection"),
          table([["Requirement", "Status in deliverables"],
                 ["Seven gestures; F1–F16; WFDB", "Implemented and executed in Colab"],
                 ["Fixed 3,234 / 490 split", "Dataset and split checks passed"],
                 ["Participant-grouped CV and fold checks", "Five grouped folds completed"],
                 ["Three classifiers and grouped tuning", "Colab used one RF preset; full RF search remains"],
                 ["Final metrics and visual analysis", "Test, class, and participant results recorded"]],
                [220, CONTENT_W - 220]),
          P("Experimental execution", "Subsection"),
          P("The report and notebook explain the pipeline; the report records the completed Colab results. Raw GRABMyo signals and trained model files remain outside this repository. Rerun the notebook to regenerate them and verify results under a new runtime or software version.", "Callout"),
          P("References", "Subsection"),
          P("Pradhan, A., He, J. & Jiang, N. (2022). Multi-day dataset of forearm and wrist electromyogram for hand gesture recognition and biometrics. <i>Scientific Data</i>, 9, 733. doi:10.1038/s41597-022-01836-y.<br/>GRABMyo v1.1.0, PhysioNet: https://physionet.org/content/grabmyo/1.1.0/<br/>Assignment specification: IEEE EMBS CUSB-AI Committee, Session 2, Machine Learning for EMG, Assignment 2."),
          Spacer(1, 3 * mm),
          P("Prepared to accompany the executable Jupyter Notebook. All schematic diagrams are explanatory; only figures produced by the notebook after execution represent dataset observations.", "SmallCustom")]

doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
if "--stdout-b64" in sys.argv:
    sys.stdout.write(base64.b64encode(buffer.getvalue()).decode("ascii"))
else:
    OUT.write_bytes(buffer.getvalue())
    print(OUT)
