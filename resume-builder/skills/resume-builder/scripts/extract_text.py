#!/usr/bin/env python3
"""Extract plain text from a resume file (PDF, DOCX, TXT or MD).

Used for two things: reading the resume a user provides, and re-reading the
finished PDF the way an applicant tracking system would.

Usage:
    python3 extract_text.py my_resume.pdf
    python3 extract_text.py my_resume.docx --json

Exit codes: 0 ok, 1 cannot read the file, 3 no PDF library available.
"""

import json
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ExtractError(Exception):
    pass


def pdf_text(path):
    """Return (text, page_count). Tries pypdf, then pdfplumber, then pdftotext."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages), len(pages)
    except ImportError:
        pass
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        return "\n".join(pages), len(pages)
    except ImportError:
        pass
    try:
        out = subprocess.run(["pdftotext", "-layout", path, "-"], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, check=True)
        text = out.stdout.decode("utf-8", "replace")
        return text, max(1, text.count("\f"))
    except (OSError, subprocess.CalledProcessError):
        raise ExtractError(
            "No PDF reader is available. Install one with: python3 -m pip install pypdf"
        )


def _docx_part_text(xml_bytes):
    root = ET.fromstring(xml_bytes)
    lines = []
    for para in root.iter(W_NS + "p"):
        parts = []
        for node in para.iter():
            if node.tag == W_NS + "t":
                parts.append(node.text or "")
            elif node.tag == W_NS + "tab":
                parts.append("\t")
            elif node.tag in (W_NS + "br", W_NS + "cr"):
                parts.append("\n")
        line = "".join(parts).strip()
        if line:
            lines.append(line)
    return lines


def docx_text(path):
    """Read a .docx with the standard library only. Headers come first because
    contact details often live there."""
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            order = sorted(n for n in names if re.match(r"word/header\d*\.xml$", n))
            order.append("word/document.xml")
            order += sorted(n for n in names if re.match(r"word/footer\d*\.xml$", n))
            lines = []
            for name in order:
                if name in names:
                    lines.extend(_docx_part_text(zf.read(name)))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise ExtractError("Cannot read this .docx file: %s" % exc)
    return "\n".join(lines)


def read_any(path):
    """Return {"text", "pages", "chars", "warnings"} for a resume file."""
    if not os.path.exists(path):
        raise ExtractError("File not found: %s" % path)
    ext = os.path.splitext(path)[1].lower()
    warnings = []
    pages = None
    if ext == ".pdf":
        text, pages = pdf_text(path)
        if len(text.strip()) < 200:
            warnings.append(
                "Very little text could be read. This PDF is probably a scan or an "
                "image export; ask the user for the original file or pasted text."
            )
    elif ext == ".docx":
        text = docx_text(path)
    elif ext in (".txt", ".md", ".text", ""):
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    elif ext == ".doc":
        raise ExtractError(
            "Old .doc files are not supported. Ask the user to save it as .docx or "
            "PDF, or to paste the text."
        )
    else:
        raise ExtractError("Unsupported file type: %s" % ext)
    return {"text": text, "pages": pages, "chars": len(text), "warnings": warnings}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv[1:]
    if len(args) != 1:
        sys.stderr.write("usage: extract_text.py <file> [--json]\n")
        return 1
    try:
        result = read_any(args[0])
    except ExtractError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 3 if "No PDF reader" in str(exc) else 1
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for warning in result["warnings"]:
            sys.stderr.write("WARNING: %s\n" % warning)
        print(result["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
