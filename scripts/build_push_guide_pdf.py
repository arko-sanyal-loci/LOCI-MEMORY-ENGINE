#!/usr/bin/env python3
"""Build the visual push guide PDF from its maintained Markdown source."""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Flowable, Paragraph, Preformatted, SimpleDocTemplate, Spacer
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "PUSH_GUIDE.md"
TARGET = ROOT / "docs" / "PUSH_GUIDE.pdf"
NAVY = colors.HexColor("#172942")
BLUE = colors.HexColor("#2565A8")
PALE = colors.HexColor("#EAF3FB")


class InvariantCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        kwargs.pop("invariant", None)
        super().__init__(*args, invariant=1, **kwargs)


class PushFlow(Flowable):
    """Seven readable stages, with the active path drawn between them."""

    steps = (
        "1  Sync main",
        "2  Work on area/branch",
        "3  Change code, docs, changelog",
        "4  Check dependencies and tests",
        "5  Push branch and open PR",
        "6  CI and review",
        "7  Merge, verify SHA, email summary",
    )

    def __init__(self, width: float):
        super().__init__()
        self.width = width
        self.height = len(self.steps) * 29 + 10

    def draw(self):
        c = self.canv
        left = 16
        box_width = self.width - 2 * left
        for index, label in enumerate(self.steps):
            y = self.height - 28 - index * 29
            c.setFillColor(PALE if index < len(self.steps) - 1 else BLUE)
            c.setStrokeColor(BLUE)
            c.roundRect(left, y, box_width, 25, 7, stroke=1, fill=1)
            c.setFillColor(NAVY if index < len(self.steps) - 1 else colors.white)
            c.setFont("Helvetica-Bold", 10)
            c.drawCentredString(self.width / 2, y + 8, label)
            if index < len(self.steps) - 1:
                c.setStrokeColor(BLUE)
                c.line(self.width / 2, y, self.width / 2, y - 5)
                path = c.beginPath()
                path.moveTo(self.width / 2 - 3, y - 3)
                path.lineTo(self.width / 2, y - 6)
                path.lineTo(self.width / 2 + 3, y - 3)
                c.drawPath(path)


def plain(text: str) -> str:
    """Keep Markdown labels while removing link targets and inline markers."""
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    return html.escape(text.replace("`", ""))


def footer(c: canvas.Canvas, doc: SimpleDocTemplate):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#D7E1EA"))
    c.line(20 * mm, 17 * mm, A4[0] - 20 * mm, 17 * mm)
    c.setFont("Helvetica", 8)
    c.setFillColor(NAVY)
    c.drawString(20 * mm, 12 * mm, "Billo Tech  |  LOCI push guide  |  Source: docs/PUSH_GUIDE.md")
    c.drawRightString(A4[0] - 20 * mm, 12 * mm, str(doc.page))
    c.restoreState()


def build(destination: Path):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="GuideTitle", parent=styles["Title"], textColor=NAVY, fontSize=19, leading=22, spaceAfter=8))
    styles.add(ParagraphStyle(name="GuideSection", parent=styles["Heading2"], textColor=BLUE, fontSize=11, leading=14, spaceBefore=9, spaceAfter=4))
    styles.add(ParagraphStyle(name="GuideBody", parent=styles["BodyText"], fontSize=9, leading=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="GuideStep", parent=styles["BodyText"], leftIndent=12, firstLineIndent=-12, fontSize=9, leading=12, spaceAfter=3))
    styles.add(ParagraphStyle(name="GuideCode", parent=styles["Code"], backColor=PALE, borderPadding=7, fontSize=8, leading=10, spaceAfter=5))

    width = A4[0] - 40 * mm
    story = []
    in_code = False
    code_lines = []
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("```mermaid"):
            in_code = "mermaid"
            story.extend([Spacer(1, 4), PushFlow(width), Spacer(1, 4)])
            continue
        if line.startswith("```"):
            if in_code == "mermaid":
                in_code = False
            elif in_code:
                story.append(Preformatted("\n".join(code_lines), styles["GuideCode"]))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code == "mermaid":
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip():
            continue
        if line.startswith("# "):
            story.append(Paragraph(plain(line[2:]), styles["GuideTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(plain(line[3:]), styles["GuideSection"]))
        elif re.match(r"\d+\. ", line):
            story.append(Paragraph(plain(line), styles["GuideStep"]))
        else:
            story.append(Paragraph(plain(line), styles["GuideBody"]))

    doc = SimpleDocTemplate(
        str(destination), pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=17 * mm, bottomMargin=20 * mm,
        title="LOCI push guide", author="Billo Tech",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer, canvasmaker=InvariantCanvas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the committed PDF differs")
    args = parser.parse_args()
    if args.check:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            candidate = Path(directory) / "PUSH_GUIDE.pdf"
            build(candidate)
            if not TARGET.exists() or candidate.read_bytes() != TARGET.read_bytes():
                print("PUSH_GUIDE.pdf is stale; run python scripts/build_push_guide_pdf.py", file=sys.stderr)
                return 1
        print("PUSH_GUIDE.pdf matches PUSH_GUIDE.md")
    else:
        build(TARGET)
        print(TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
