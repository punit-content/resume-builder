#!/usr/bin/env python3
"""Render a resume or cover letter JSON file as an ATS-safe, single-column PDF.

Layout follows the well-known "Jake's Resume" style: centred name and contact
line, ruled section headings, bold titles with right-aligned dates, compact
bullets. Everything is real text in one column, so parsers read it in order.

Usage:
    python3 build_pdf.py resume.json -o Jane_Doe_Resume.pdf --profile profile.json
    python3 build_pdf.py cover.json -o Jane_Doe_Cover_Letter.pdf --type cover

Prints a JSON report to stdout. Exit codes:
    0  PDF written and it fits the page limit
    1  the input JSON is invalid
    2  PDF written but it overflows the page limit (cut content and rebuild)
    3  reportlab is not installed
    4  the resume contains numbers that are not confirmed in the profile

The data format is documented in references/data-format.md.
"""

import argparse
import io
import json
import math
import os
import re
import sys
import unicodedata

sys.dont_write_bytecode = True

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        Flowable,
        HRFlowable,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
except ImportError as exc:
    sys.stderr.write(
        "Cannot load the reportlab library: %s\n"
        "Install it with:\n"
        "    python3 -m pip install reportlab pypdf\n"
        "If the error above mentions the Python version, your Python is older than\n"
        "the newest reportlab supports. Install the previous major version instead:\n"
        '    python3 -m pip install "reportlab<5" pypdf\n' % exc
    )
    sys.exit(3)

SHRINK_SCALES = [1.0, 0.975, 0.95]   # bullets go from 10pt down to 9.5pt, no lower
GROW_SCALES = [1.04, 1.08]           # used only when a one-page resume is thin
THIN_PAGE = 0.84                     # below this fill, try a larger scale
FRAME_PAD = 6                        # reportlab's default frame padding
MARGIN = 0.5 * inch

LETTER_COUNTRIES = {
    "us", "usa", "u.s.", "u.s.a.", "united states", "united states of america",
    "america", "canada", "ca", "mexico", "philippines",
}

_TNR = ("Times New Roman.ttf", "Times New Roman Bold.ttf",
        "Times New Roman Italic.ttf", "Times New Roman Bold Italic.ttf")
_LIB = ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf",
        "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf")
_DJV = ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf",
        "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf")
TTF_SETS = [
    ("/System/Library/Fonts/Supplemental", _TNR),
    ("/Library/Fonts", _TNR),
    ("C:\\Windows\\Fonts", ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")),
    ("/usr/share/fonts/truetype/liberation", _LIB),
    ("/usr/share/fonts/truetype/liberation2", _LIB),
    ("/usr/share/fonts/liberation-serif", _LIB),
    ("/usr/share/fonts/liberation", _LIB),
    ("/usr/share/fonts/truetype/dejavu", _DJV),
    ("/usr/share/fonts/dejavu", _DJV),
]

BASE14 = {
    "regular": "Times-Roman",
    "bold": "Times-Bold",
    "italic": "Times-Italic",
    "bolditalic": "Times-BoldItalic",
}


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def walk_strings(node):
    """Yield every string found anywhere in a JSON-like structure."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            for s in walk_strings(value):
                yield s
    elif isinstance(node, list):
        for value in node:
            for s in walk_strings(value):
                yield s


def tidy(text):
    """Normalise whitespace and strip characters that confuse parsers."""
    text = str(text)
    text = text.replace("\u00a0", " ").replace("\t", " ")
    text = re.sub("[\u200b\u200c\u200d\ufeff\u00ad]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def ascii_fold(ch):
    folded = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii")
    return folded or "?"


class Fonts(object):
    """Chooses fonts. Built-in Times unless the text needs wider coverage."""

    def __init__(self, all_text):
        self.names = dict(BASE14)
        self.kind = "built-in Times"
        self.warnings = []
        self._glyphs = None
        if self._fits_cp1252(all_text):
            return
        for folder, files in TTF_SETS:
            paths = [os.path.join(folder, f) for f in files]
            if all(os.path.exists(p) for p in paths):
                try:
                    self._register(paths)
                    self.kind = "embedded " + os.path.splitext(files[0])[0]
                    return
                except Exception as exc:  # corrupt or unsupported font file
                    self.warnings.append("Could not load %s: %s" % (paths[0], exc))
        self.warnings.append(
            "Some characters are outside the built-in font and no system font was "
            "found, so they were replaced with plain ASCII equivalents."
        )

    @staticmethod
    def _fits_cp1252(text):
        try:
            text.encode("cp1252")
            return True
        except UnicodeEncodeError:
            return False

    def _register(self, paths):
        keys = ["regular", "bold", "italic", "bolditalic"]
        reg = {}
        for key, path in zip(keys, paths):
            name = "ResumeSerif-" + key
            pdfmetrics.registerFont(TTFont(name, path))
            reg[key] = name
        pdfmetrics.registerFontFamily(
            reg["regular"], normal=reg["regular"], bold=reg["bold"],
            italic=reg["italic"], boldItalic=reg["bolditalic"],
        )
        self.names = reg
        face = pdfmetrics.getFont(reg["regular"]).face
        self._glyphs = set(face.charToGlyph.keys())

    def clean(self, text):
        """Tidy text and replace any character the chosen font cannot draw."""
        text = tidy(text)
        out = []
        replaced = False
        for ch in text:
            if self._glyphs is not None:
                ok = ord(ch) in self._glyphs
            else:
                ok = self._fits_cp1252(ch)
            if ok:
                out.append(ch)
            else:
                out.append(ascii_fold(ch))
                replaced = True
        if replaced and not any("replaced" in w for w in self.warnings):
            self.warnings.append(
                "Some characters could not be drawn and were replaced with ASCII equivalents."
            )
        return "".join(out)


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def markup(text, fonts):
    """Escape text for a Paragraph and turn **bold** into bold."""
    text = esc(fonts.clean(text))
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def plain(text, fonts):
    return fonts.clean(text).replace("**", "")


def contact_parts(item, fonts):
    """A contact may be a string or {"text": ..., "url": ...}.
    Returns (plain text, paragraph markup)."""
    if isinstance(item, dict):
        text = fonts.clean(item.get("text", ""))
        url = tidy(item.get("url", ""))
    else:
        text = fonts.clean(item)
        url = ""
        if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", text):
            url = "mailto:" + text
        elif re.match(r"^(https?://)?([\w\-]+\.)+[a-z]{2,}(/\S*)?$", text, re.I):
            url = text if text.lower().startswith("http") else "https://" + text
    if not text:
        return ("", "")
    if url:
        return (text, '<link href="%s">%s</link>' % (esc(url).replace('"', "%22"), esc(text)))
    return (text, esc(text))


def contact_lines(parts, style, width):
    """Join contacts with " | " and wrap them into balanced lines, so that no
    line starts or ends with a separator."""
    sep = " | "
    texts = [p[0] for p in parts]

    def line_width(indexes):
        return pdfmetrics.stringWidth(sep.join(texts[i] for i in indexes),
                                      style.fontName, style.fontSize)

    everything = list(range(len(parts)))
    lines = [[]]
    for i in everything:
        if lines[-1] and line_width(lines[-1] + [i]) > width:
            lines.append([])
        lines[-1].append(i)
    if len(lines) == 2:
        best = None
        for k in range(1, len(parts)):
            a, b = everything[:k], everything[k:]
            if line_width(a) <= width and line_width(b) <= width:
                cost = abs(line_width(a) - line_width(b))
                if best is None or cost < best[0]:
                    best = (cost, k)
        if best:
            lines = [everything[:best[1]], everything[best[1]:]]
    return [sep.join(parts[i][1] for i in line) for line in lines]


# --------------------------------------------------------------------------
# Styles and building blocks
# --------------------------------------------------------------------------

def make_styles(scale, fonts):
    f = fonts.names
    s = scale
    black = colors.black

    def ps(name, font, size, leading, **kw):
        return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading,
                              textColor=black, **kw)

    return {
        "name": ps("name", f["bold"], 22 * s, 26 * s, alignment=TA_CENTER, spaceAfter=1 * s),
        "headline": ps("headline", f["regular"], 11 * s, 13.5 * s, alignment=TA_CENTER),
        "contacts": ps("contacts", f["regular"], 10 * s, 12.5 * s, alignment=TA_CENTER),
        "heading": ps("heading", f["bold"], 11.5 * s, 14 * s, spaceBefore=7 * s,
                      spaceAfter=0, keepWithNext=1),
        "title": ps("title", f["regular"], 11 * s, 13.2 * s),
        "title_right": ps("title_right", f["regular"], 11 * s, 13.2 * s, alignment=TA_RIGHT),
        "sub": ps("sub", f["italic"], 10 * s, 12.2 * s),
        "sub_right": ps("sub_right", f["italic"], 10 * s, 12.2 * s, alignment=TA_RIGHT),
        "bullet": ps("bullet", f["regular"], 10 * s, 12.2 * s, leftIndent=15 * s,
                     bulletIndent=5 * s, bulletFontName=f["regular"],
                     bulletFontSize=10 * s, spaceBefore=1.2 * s),
        "skills": ps("skills", f["regular"], 10 * s, 12.6 * s, leftIndent=5 * s,
                     spaceBefore=1 * s),
        "text": ps("text", f["regular"], 10 * s, 12.6 * s, spaceBefore=1 * s),
        "letter": ps("letter", f["regular"], 11 * s, 14.6 * s, alignment=TA_LEFT,
                     spaceAfter=9 * s),
        "letter_tight": ps("letter_tight", f["regular"], 11 * s, 14.6 * s, alignment=TA_LEFT),
    }


def two_column_row(left_markup, right_text, left_style, right_style, width, fonts):
    """Left text with right-aligned text on the same line. Reads left to right."""
    right_text = plain(right_text, fonts) if right_text else ""
    if not right_text:
        return Paragraph(left_markup, left_style)
    right_w = pdfmetrics.stringWidth(right_text, right_style.fontName, right_style.fontSize) + 8
    right_w = min(right_w, width * 0.5)
    table = Table(
        [[Paragraph(left_markup or "", left_style), Paragraph(esc(right_text), right_style)]],
        colWidths=[width - right_w, right_w],
    )
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table


class BulletParagraph(Paragraph):
    """A paragraph with its bullet drawn as a small filled circle.

    The bullet is a shape, not a character. With the built-in fonts a bullet
    character is written as a byte that some PDF readers hand back as a control
    character, which is exactly the kind of stray text a parser should not see.
    """

    def __init__(self, text, style, bulletText=None, frags=None, caseSensitive=1,
                 encoding="utf8"):
        Paragraph.__init__(self, text, style, bulletText=None, frags=frags,
                           caseSensitive=caseSensitive, encoding=encoding)
        self.show_bullet = True

    def split(self, avail_w, avail_h):
        parts = Paragraph.split(self, avail_w, avail_h)
        for i, part in enumerate(parts):
            # Only the first piece of a bullet split across pages keeps the dot.
            part.show_bullet = self.show_bullet and i == 0
        return parts

    def draw(self):
        Paragraph.draw(self)
        if not self.show_bullet:
            return
        size = self.style.fontSize
        radius = size * 0.15
        canvas = self.canv
        canvas.saveState()
        canvas.setFillColor(colors.black)
        canvas.circle(self.style.bulletIndent + radius, self.height - size * 0.66,
                      radius, stroke=0, fill=1)
        canvas.restoreState()


class EndMark(Flowable):
    """Zero-size marker that records where the content ends."""

    def __init__(self, sink):
        Flowable.__init__(self)
        self.sink = sink

    def wrap(self, avail_w, avail_h):
        return (0, 0)

    def draw(self):
        _, y = self.canv.absolutePosition(0, 0)
        self.sink["y"] = y
        self.sink["page"] = self.canv.getPageNumber()


def header_block(header, st, width, fonts):
    out = [Paragraph(esc(fonts.clean(header.get("name", ""))), st["name"])]
    if header.get("headline"):
        out.append(Paragraph(markup(header["headline"], fonts), st["headline"]))
    parts = [contact_parts(c, fonts) for c in header.get("contacts", [])]
    parts = [p for p in parts if p[0]]
    if parts:
        lines = contact_lines(parts, st["contacts"], width)
        out.append(Paragraph("<br/>".join(lines), st["contacts"]))
    return out


def entry_block(entry, st, width, scale, fonts):
    out = []
    title = entry.get("title", "")
    detail = entry.get("title_detail", "")
    left = ""
    if title:
        left = "<b>%s</b>" % markup(title, fonts)
    if detail:
        sep = " | " if left else ""
        left += "%s<i>%s</i>" % (sep, markup(detail, fonts))
    if left or entry.get("right"):
        row = two_column_row(left, entry.get("right", ""), st["title"], st["title_right"],
                             width, fonts)
        row.keepWithNext = 1
        out.append(row)
    if entry.get("subtitle") or entry.get("subright"):
        row = two_column_row(markup(entry.get("subtitle", ""), fonts), entry.get("subright", ""),
                             st["sub"], st["sub_right"], width, fonts)
        row.keepWithNext = 1 if entry.get("bullets") else 0
        out.append(row)
    for bullet in entry.get("bullets", []) or []:
        if tidy(bullet):
            out.append(BulletParagraph(markup(bullet, fonts), st["bullet"]))
    return out


def section_block(section, st, width, scale, fonts):
    out = [
        Paragraph(esc(fonts.clean(section["title"]).upper()), st["heading"]),
    ]
    rule = HRFlowable(width="100%", thickness=0.6, color=colors.black,
                      spaceBefore=0.5 * scale, spaceAfter=3 * scale)
    rule.keepWithNext = 1
    out.append(rule)

    if section.get("text"):
        out.append(Paragraph(markup(section["text"], fonts), st["text"]))
    for i, entry in enumerate(section.get("entries", []) or []):
        if i:
            out.append(Spacer(1, 4.5 * scale))
        out.extend(entry_block(entry, st, width, scale, fonts))
    for group in section.get("groups", []) or []:
        items = group.get("items", "")
        if isinstance(items, list):
            items = ", ".join(tidy(i) for i in items if tidy(i))
        label = group.get("label", "")
        line = markup(items, fonts)
        if label:
            line = "<b>%s:</b> %s" % (markup(label, fonts), line)
        out.append(Paragraph(line, st["skills"]))
    for item in section.get("items", []) or []:
        if tidy(item):
            out.append(BulletParagraph(markup(item, fonts), st["bullet"]))
    return out


def resume_story(data, st, width, scale, fonts):
    story = header_block(data["header"], st, width, fonts)
    for section in data["sections"]:
        story.extend(section_block(section, st, width, scale, fonts))
    return story


def cover_story(data, st, width, scale, fonts):
    story = header_block(data["header"], st, width, fonts)
    story.append(Spacer(1, 20 * scale))
    if data.get("date"):
        story.append(Paragraph(markup(data["date"], fonts), st["letter"]))
    for line in data.get("recipient", []) or []:
        story.append(Paragraph(markup(line, fonts), st["letter_tight"]))
    if data.get("recipient"):
        story.append(Spacer(1, 9 * scale))
    if data.get("greeting"):
        story.append(Paragraph(markup(data["greeting"], fonts), st["letter"]))
    for para in data.get("paragraphs", []) or []:
        story.append(Paragraph(markup(para, fonts), st["letter"]))
    if data.get("closing"):
        story.append(Paragraph(markup(data["closing"], fonts), st["letter_tight"]))
    signature = data.get("signature") or data["header"].get("name", "")
    story.append(Paragraph(markup(signature, fonts), st["letter_tight"]))
    return story


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

def validate(data, kind):
    errors = []
    if not isinstance(data, dict):
        return ["The file must contain a JSON object."]
    header = data.get("header")
    if not isinstance(header, dict) or not tidy(header.get("name", "")):
        errors.append('"header.name" is required.')
    elif not isinstance(header.get("contacts", []), list):
        errors.append('"header.contacts" must be a list.')
    if kind == "cover":
        paragraphs = data.get("paragraphs")
        if not isinstance(paragraphs, list) or not paragraphs:
            errors.append('"paragraphs" must be a non-empty list for a cover letter.')
        return errors
    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        errors.append('"sections" must be a non-empty list.')
        return errors
    for i, section in enumerate(sections):
        where = "sections[%d]" % i
        if not isinstance(section, dict) or not tidy(section.get("title", "")):
            errors.append('%s needs a "title".' % where)
            continue
        if not any(section.get(k) for k in ("text", "entries", "groups", "items")):
            errors.append('%s ("%s") is empty: give it "text", "entries", "groups" or "items".'
                          % (where, section["title"]))
        for key in ("entries", "groups", "items"):
            if key in section and not isinstance(section[key], list):
                errors.append('%s.%s must be a list.' % (where, key))
        for j, entry in enumerate(section.get("entries", []) or []):
            if not isinstance(entry, dict):
                errors.append("%s.entries[%d] must be an object." % (where, j))
            elif "bullets" in entry and not isinstance(entry["bullets"], list):
                errors.append("%s.entries[%d].bullets must be a list." % (where, j))
    return errors


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def render(data, kind, scale, pagesize, fonts):
    buf = io.BytesIO()
    name = fonts.clean(data["header"].get("name", ""))
    doc_title = "%s - %s" % (name, "Cover Letter" if kind == "cover" else "Resume")
    margin = MARGIN - FRAME_PAD
    doc = SimpleDocTemplate(
        buf, pagesize=pagesize, leftMargin=margin, rightMargin=margin,
        topMargin=margin, bottomMargin=margin, title=doc_title, author=name,
        subject=doc_title, creator="resume-builder skill",
    )
    width = doc.width - 2 * FRAME_PAD
    frame_h = doc.height - 2 * FRAME_PAD
    frame_top = pagesize[1] - MARGIN
    st = make_styles(scale, fonts)
    story = cover_story(data, st, width, scale, fonts) if kind == "cover" \
        else resume_story(data, st, width, scale, fonts)
    sink = {}
    story.append(EndMark(sink))

    footer_font = fonts.names["regular"]

    def later_pages(canvas, _doc):
        canvas.saveState()
        canvas.setFont(footer_font, 8.5)
        canvas.drawCentredString(pagesize[0] / 2.0, 0.28 * inch,
                                 "%s - Page %d" % (name, canvas.getPageNumber()))
        canvas.restoreState()

    doc.build(story, onFirstPage=lambda c, d: None, onLaterPages=later_pages)
    pages = doc.page
    fill = (frame_top - sink.get("y", frame_top)) / frame_h if frame_h else 0
    fill = max(0.0, min(1.0, fill))
    return {
        "bytes": buf.getvalue(), "pages": pages, "fill": fill, "scale": scale,
        "frame_h": frame_h, "bullet_leading": st["bullet"].leading,
        "bullet_size": st["bullet"].fontSize,
    }


def pick_pagesize(data, arg):
    choice = (arg or data.get("meta", {}).get("paper") or "").lower()
    if choice in ("a4",):
        return A4, "A4"
    if choice in ("letter", "us letter"):
        return letter, "Letter"
    country = tidy(data.get("meta", {}).get("country", "")).lower()
    if country and country not in LETTER_COUNTRIES:
        return A4, "A4"
    return letter, "Letter"


def main():
    ap = argparse.ArgumentParser(description="Build an ATS-safe resume or cover letter PDF.")
    ap.add_argument("input", help="resume or cover letter JSON file")
    ap.add_argument("-o", "--output", required=True, help="output PDF path")
    ap.add_argument("--type", choices=["resume", "cover"], help="default: resume")
    ap.add_argument("--pages", type=int, help="page limit (default: meta.page_limit or 1)")
    ap.add_argument("--paper", choices=["letter", "a4"], help="default: by meta.country")
    ap.add_argument("--profile", help="profile JSON; refuses to build if the resume "
                                      "holds numbers that are not confirmed there")
    ap.add_argument("--no-grow", action="store_true",
                    help="do not enlarge text when a one-page resume is thin")
    args = ap.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "errors": ["Cannot read %s: %s" % (args.input, exc)]},
                         indent=2))
        return 1

    kind = args.type or (data.get("type") if isinstance(data, dict) else None) or "resume"
    if kind not in ("resume", "cover"):
        kind = "resume"
    errors = validate(data, kind)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2))
        return 1

    if args.profile:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import check_facts
        try:
            with open(args.profile, "r", encoding="utf-8") as fh:
                profile = json.load(fh)
        except (OSError, ValueError) as exc:
            print(json.dumps({"ok": False,
                              "errors": ["Cannot read %s: %s" % (args.profile, exc)]}, indent=2))
            return 1
        facts = check_facts.check(data, profile)
        if not facts["ok"]:
            print(json.dumps({
                "ok": False,
                "errors": ["The document holds numbers the user has not confirmed. Confirm "
                           "them with the user or remove them, then rebuild."],
                "unconfirmed": facts["unconfirmed"],
            }, indent=2, ensure_ascii=False))
            return 4

    limit = args.pages or int(data.get("meta", {}).get("page_limit", 1) or 1)
    if kind == "cover":
        limit = 1
    pagesize, paper = pick_pagesize(data, args.paper)
    fonts = Fonts(" ".join(walk_strings(data)))

    result = render(data, kind, 1.0, pagesize, fonts)
    if result["pages"] > limit:
        for scale in SHRINK_SCALES[1:]:
            result = render(data, kind, scale, pagesize, fonts)
            if result["pages"] <= limit:
                break
    elif kind == "resume" and limit == 1 and result["fill"] < THIN_PAGE and not args.no_grow:
        for scale in GROW_SCALES:
            bigger = render(data, kind, scale, pagesize, fonts)
            if bigger["pages"] > 1:
                break
            result = bigger
            if result["fill"] >= THIN_PAGE:
                break

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with open(args.output, "wb") as fh:
        fh.write(result["bytes"])

    fits = result["pages"] <= limit
    warnings = list(fonts.warnings)
    if not args.profile:
        warnings.append(
            "No --profile was given, so the numbers in this document were not checked "
            "against the user's confirmed facts."
        )
    report = {
        "ok": fits,
        "output": os.path.abspath(args.output),
        "type": kind,
        "paper": paper,
        "pages": result["pages"],
        "page_limit": limit,
        "fits": fits,
        "last_page_fill": round(result["fill"], 2),
        "text_scale": result["scale"],
        "bullet_font_pt": round(result["bullet_size"], 2),
        "font": fonts.kind,
    }
    if not fits:
        extra = (result["pages"] - limit - 1) * result["frame_h"] + result["fill"] * result["frame_h"]
        lines = int(math.ceil(extra / result["bullet_leading"]))
        report["overflow_lines"] = lines
        warnings.append(
            "Too long by about %d line(s) even at the smallest allowed text size. "
            "Cut or shorten content and rebuild; do not shrink the text further." % lines
        )
    elif kind == "resume" and limit == 1 and result["fill"] < 0.72:
        warnings.append(
            "The page is only %d%% full. Add confirmed content if the user has more; "
            "never pad with filler." % round(result["fill"] * 100)
        )
    elif kind == "resume" and limit > 1 and result["pages"] > 1 and result["fill"] < 0.35:
        warnings.append(
            "The last page is only %d%% full. Either cut back to %d page(s) or add "
            "confirmed content." % (round(result["fill"] * 100), result["pages"] - 1)
        )
    report["warnings"] = warnings
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if fits else 2


if __name__ == "__main__":
    sys.exit(main())
