"""
Turns a finished ResearchPilot AI report into downloadable formats:

    generate_pdf     -> PDF bytes
    generate_docx    -> Word (.docx) bytes
    generate_excel   -> Excel (.xlsx) bytes, one row per section
    generate_csv     -> CSV bytes, one row per section
    generate_png     -> PNG bytes (word-wrapped report image)
    get_shareable_image_link -> uploads the PNG to ImgBB, returns a URL

All of them take the same `sections` shape: an ordered dict/list of
(title, body) pairs, e.g. [("Final Report", "..."), ("Citations", "...")].
This keeps app.py able to export whatever sections a given run actually
produced (optional agents included or not) without every export function
needing its own idea of what fields exist.
"""

import csv
import io
import os
import re
import base64
import textwrap

import requests
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt
from openpyxl import Workbook

from utils.helper import get_env


# --------------------------------------------------
# Shared helpers & Dynamic Font Downloader
# --------------------------------------------------

_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

FONTS_CONFIG = {
    "Latin": {
        "regular": {
            "name": "NotoSans-Regular.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf"
        },
        "bold": {
            "name": "NotoSans-Bold.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSans/NotoSans-Bold.ttf"
        }
    },
    "Tamil": {
        "regular": {
            "name": "NotoSansTamil-Regular.ttf",
            "url": ""
        },
        "bold": {
            "name": "NotoSansTamil-Bold.ttf",
            "url": ""
        }
    },
    "Devanagari": {
        "regular": {
            "name": "NotoSansDevanagari-Regular.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf"
        },
        "bold": {
            "name": "NotoSansDevanagari-Bold.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"
        }
    },
    "Arabic": {
        "regular": {
            "name": "NotoSansArabic-Regular.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansArabic/NotoSansArabic-Regular.ttf"
        },
        "bold": {
            "name": "NotoSansArabic-Bold.ttf",
            "url": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansArabic/NotoSansArabic-Bold.ttf"
        }
    },
    "Japanese": {
        "regular": {
            "name": "NotoSansJP-Variable.ttf",
            "url": "https://raw.githubusercontent.com/google/fonts/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf"
        },
        "bold": {
            "name": "NotoSansJP-Variable.ttf",
            "url": "https://raw.githubusercontent.com/google/fonts/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf"
        }
    }
}


def _detect_script(text: str) -> str:
    """Detects which language script is present in the text to load appropriate fonts."""
    for char in text:
        val = ord(char)
        if 0x0900 <= val <= 0x097F:
            return "Devanagari"
        elif 0x0600 <= val <= 0x06FF:
            return "Arabic"
        elif 0x3040 <= val <= 0x30FF or 0x4E00 <= val <= 0x9FAF:
            return "Japanese"
        elif 0x0B80 <= val <= 0x0BFF:
            return "Tamil"
    return "Latin"


def _ensure_font(script: str, style: str) -> str:
    """Ensures that the required font is available locally, downloading it if necessary."""
    config = FONTS_CONFIG.get(script, FONTS_CONFIG["Latin"])[style]
    file_path = os.path.join(_FONT_DIR, config["name"])
    if not os.path.exists(file_path):
        if config["url"]:
            os.makedirs(_FONT_DIR, exist_ok=True)
            import urllib.request
            try:
                urllib.request.urlretrieve(config["url"], file_path)
            except Exception:
                # Fallback to Latin if download fails
                if script != "Latin":
                    return _ensure_font("Latin", style)
        else:
            # Fallback for Tamil regular/bold default file if missing
            fallback_regular = os.path.join(_FONT_DIR, "NotoSansTamil-Regular.ttf")
            fallback_bold = os.path.join(_FONT_DIR, "NotoSansTamil-Bold.ttf")
            return fallback_bold if style == "bold" else fallback_regular
    return file_path


# --------------------------------------------------
# PDF export
# --------------------------------------------------

def _write(pdf: FPDF, text: str, h: float = 6) -> None:
    """multi_cell in fpdf2 can leave the cursor at an odd x position after
    a line that fills the width exactly, which then raises 'not enough
    horizontal space' on the next call. Resetting x to the left margin
    before every call avoids that."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(0, h, text)


def generate_pdf(topic: str, sections: list) -> bytes:
    """Builds a clean PDF from an ordered list of (title, body) sections.
    Returns raw PDF bytes, ready for st.download_button."""

    full_text = topic + " " + " ".join(title + " " + (body or "") for title, body in sections)
    script = _detect_script(full_text)
    reg_path = _ensure_font(script, "regular")
    bold_path = _ensure_font(script, "bold")

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    
    pdf.add_font("CustomFont", "", reg_path)
    pdf.add_font("CustomFont", "B", bold_path)
    pdf.set_text_shaping(True)

    pdf.set_font("CustomFont", "B", 18)
    _write(pdf, "RESEARCHPILOT AI Report", 10)
    pdf.set_font("CustomFont", "", 12)
    pdf.set_text_color(90, 90, 90)
    _write(pdf, f"Topic: {topic}", 8)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    for title, body in sections:
        pdf.set_font("CustomFont", "B", 14)
        _write(pdf, title, 9)
        pdf.set_font("CustomFont", "", 11)
        for line in (body or "").split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                pdf.set_font("CustomFont", "B", 12)
                _write(pdf, stripped.lstrip("#").strip(), 7)
                pdf.set_font("CustomFont", "", 11)
            else:
                _write(pdf, line, 6)
        pdf.ln(4)

    return bytes(pdf.output(dest="S"))


# --------------------------------------------------
# Word (.docx) export
# --------------------------------------------------

def generate_docx(topic: str, sections: list) -> bytes:
    doc = Document()

    title = doc.add_heading("RESEARCHPILOT AI Report", level=0)
    subtitle = doc.add_paragraph(f"Topic: {topic}")
    subtitle.runs[0].italic = True
    subtitle.runs[0].font.size = Pt(11)

    for heading, body in sections:
        doc.add_heading(heading, level=1)
        for line in (body or "").split("\n"):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("###"):
                doc.add_heading(stripped.lstrip("#").strip(), level=3)
            elif stripped.startswith("##"):
                doc.add_heading(stripped.lstrip("#").strip(), level=2)
            elif stripped.startswith("#"):
                doc.add_heading(stripped.lstrip("#").strip(), level=2)
            else:
                doc.add_paragraph(stripped)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# --------------------------------------------------
# Excel (.xlsx) export
# --------------------------------------------------

def generate_excel(topic: str, sections: list) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"

    ws.append(["Topic", topic])
    ws.append([])
    ws.append(["Section", "Content"])

    for heading, body in sections:
        ws.append([heading, body or ""])

    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 100

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------
# CSV export
# --------------------------------------------------

def generate_csv(topic: str, sections: list) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["topic", topic])
    writer.writerow([])
    writer.writerow(["section", "content"])
    for heading, body in sections:
        writer.writerow([heading, (body or "").replace("\r", " ").replace("\n", " ")])
    return buf.getvalue().encode("utf-8")


# --------------------------------------------------
# PNG export + ImgBB shareable link
# --------------------------------------------------

def _render_report_image(topic: str, sections: list, width: int = 1000) -> bytes:
    """Renders the report as a simple word-wrapped PNG."""

    full_text = topic + " " + " ".join(heading + " " + (body or "") for heading, body in sections)
    script = _detect_script(full_text)
    reg_path = _ensure_font(script, "regular")
    bold_path = _ensure_font(script, "bold")

    try:
        font_title = ImageFont.truetype(bold_path, 28)
        font_heading = ImageFont.truetype(bold_path, 20)
        font_body = ImageFont.truetype(reg_path, 16)
    except OSError:
        font_title = font_heading = font_body = ImageFont.load_default()

    wrapped_lines = [("title", f"Topic: {topic}"), ("body", "")]
    for heading, body in sections:
        wrapped_lines.append(("heading", heading))
        for paragraph in (body or "").split("\n"):
            for wrapped in (textwrap.wrap(paragraph, width=95) or [""]):
                wrapped_lines.append(("body", wrapped))
        wrapped_lines.append(("body", ""))

    line_height = 22
    height = 100 + line_height * len(wrapped_lines)
    img = Image.new("RGB", (width, max(height, 300)), "white")
    draw = ImageDraw.Draw(img)

    draw.text((30, 20), "RESEARCHPILOT AI - Report", font=font_title, fill="black")
    y = 70
    for kind, line in wrapped_lines:
        font = font_heading if kind == "heading" else font_body
        draw.text((30, y), line, font=font, fill="black")
        y += line_height + (6 if kind == "heading" else 0)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_png(topic: str, sections: list) -> bytes:
    """Renders the report to a PNG image, ready for st.download_button."""
    return _render_report_image(topic, sections)


def get_shareable_image_link(topic: str, sections: list) -> str:
    """Renders the report to an image and uploads it to ImgBB.
    Returns the public image URL. Raises on failure."""

    api_key = get_env("IMGBB_API_KEY")
    image_bytes = _render_report_image(topic, sections)
    image_b64 = base64.b64encode(image_bytes).decode()

    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={
            "key": api_key,
            "image": image_b64,
            "name": re.sub(r"[^a-zA-Z0-9_-]", "_", topic)[:60] or "report",
        },
        timeout=30,
    )
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(data.get("error", {}).get("message", "ImgBB upload failed"))

    return data["data"]["url"]
