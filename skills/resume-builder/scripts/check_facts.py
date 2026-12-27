#!/usr/bin/env python3
"""Check that every number in a resume or cover letter was confirmed by the user.

The profile file holds the facts the user confirmed during the fact check.
This script scans the document for numbers (digits and number words) and
reports any that do not appear in a confirmed fact. build_pdf.py runs the same
check when given --profile and refuses to build if anything is unconfirmed.

Usage:
    python3 check_facts.py resume.json profile.json

Exit codes: 0 all numbers confirmed, 2 unconfirmed numbers found, 1 bad input.

What is scanned: the headline, summary text, bullets, list items, titles, title
details, subtitles and cover letter paragraphs. What is not: the name and
contact line, the date and location fields ("right", "subright"), skills
groups, and four-digit years.

A number is confirmed only when a confirmed fact holds the same number about
the same thing: at least one of the words next to it must also sit next to it
in the fact. So "CGPA 8.2/10" does not clear "built 10 dashboards".

Names that contain a number but are not claims (for example "Python 3",
"ISO 27001", "3D") go in the profile's "named_terms" list. A number is only
cleared where it sits inside that exact term.
"""

import json
import re
import sys

sys.dont_write_bytecode = True

NUMBER_WORDS = {
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
    "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty",
    "seventy", "eighty", "ninety", "dozen", "dozens", "hundred", "hundreds",
    "thousand", "thousands", "million", "millions", "billion", "billions",
    "lakh", "lakhs", "crore", "crores", "double", "doubled", "doubling",
    "triple", "tripled", "tripling", "quadrupled", "halved", "halving", "half",
    "twofold", "threefold", "fivefold", "tenfold",
}

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORD = re.compile(r"[A-Za-z]+")
_CURRENCY = "$\u20ac\u00a3\u20b9\u00a5"
_PIECE = re.compile(r"[A-Za-z][A-Za-z'&]*|\d[\d,]*(?:\.\d+)?")
_STOP = set("""
a an the of to in on for by from with and or at as per over across into than about
around approximately roughly nearly more less up its their his her our my was were is
are that which who whom each every during within out all some total it this these
""".split())
CONTEXT_WORDS = 4


def _stem(piece):
    piece = piece.lower().replace(",", "")
    if piece[:1].isdigit():
        return piece
    if len(piece) > 5:
        return piece[:5]
    if len(piece) > 3 and piece.endswith("s"):
        return piece[:-1]
    return piece


def context(text, start, end):
    """The few meaningful words on each side of text[start:end], stemmed."""
    before, after = [], []
    for m in _PIECE.finditer(text):
        word = m.group(0)
        if word.lower() in _STOP:
            continue
        if m.end() <= start:
            before.append(_stem(word))
        elif m.start() >= end:
            after.append(_stem(word))
    return set(before[-CONTEXT_WORDS:] + after[:CONTEXT_WORDS])


def number_tokens(text):
    """Return a list of {"key", "shown", "start", "end"} for each number claim
    found in text. The key keeps the percent sign, currency and magnitude suffix,
    so "40%" is not confirmed by "40 people" and "$1.2M" is not confirmed by "$1.2K"."""
    found = []
    for m in _NUM.finditer(text):
        start, end = m.span()
        before = text[start - 1] if start > 0 else ""
        # Skip digits glued to a letter before them: S3, EC2, HTML5, B2B, p95, GPT-4.
        if before.isalpha():
            continue
        if before in "-_" and start > 1 and text[start - 2].isalpha():
            continue
        raw = m.group(0).rstrip(",.")
        end = start + len(raw)
        core = raw.replace(",", "")
        if not core:
            continue
        after = text[end:end + 10].lower()
        is_percent = after.startswith("%") or after.lstrip().startswith("percent")
        is_money = before != "" and before in _CURRENCY
        suffix = re.match(r"^(bn|mm|k|m|b|x)(?![a-z])", after)
        suffix = suffix.group(1) if suffix else ""
        # Four-digit years are dates, not measurable claims. "2,000" is not a year.
        if (re.match(r"^(19[5-9]\d|20\d\d)$", raw) and not is_percent and not is_money
                and not suffix):
            continue
        key = core + suffix + ("%" if is_percent else "") + ("$" if is_money else "")
        show_from = start - 1 if is_money else start
        show_to = end + len(suffix) + (1 if after.startswith("%") else 0)
        found.append({"key": key, "shown": text[show_from:show_to].strip(),
                      "start": start, "end": end})
    for m in _WORD.finditer(text):
        word = m.group(0).lower()
        if word in NUMBER_WORDS:
            found.append({"key": word, "shown": m.group(0),
                          "start": m.start(), "end": m.end()})
    return found


def document_texts(doc):
    """Yield (where, text) for every field that can carry a claim."""
    headline = (doc.get("header", {}) or {}).get("headline")
    if headline:
        yield ("Headline", str(headline))
    for i, para in enumerate(doc.get("paragraphs", []) or []):
        yield ("cover letter paragraph %d" % (i + 1), str(para))
    for section in doc.get("sections", []) or []:
        title = str(section.get("title", ""))
        if section.get("text"):
            yield (title, str(section["text"]))
        for item in section.get("items", []) or []:
            yield (title, str(item))
        for entry in section.get("entries", []) or []:
            label = entry.get("title") or entry.get("subtitle") or ""
            where = "%s > %s" % (title, label) if label else title
            for key in ("title", "title_detail", "subtitle"):
                if entry.get(key):
                    yield (where, str(entry[key]))
            for bullet in entry.get("bullets", []) or []:
                yield (where, str(bullet))


def _index(claims):
    """Map each number key to the claims it appears in, with its context there."""
    index = {}
    for text in claims:
        for token in number_tokens(text):
            index.setdefault(token["key"], []).append(
                (context(text, token["start"], token["end"]), text))
    return index


def confirmed_index(profile):
    claims = []
    for fact in profile.get("confirmed_facts", []) or []:
        if isinstance(fact, dict):
            if str(fact.get("status", "confirmed")).lower() not in ("confirmed", "corrected"):
                continue
            claims.append(str(fact.get("claim", "")))
        else:
            claims.append(str(fact))
    return _index(claims)


def removed_index(profile):
    claims = []
    for item in profile.get("removed_claims", []) or []:
        claims.append(str(item.get("claim", "")) if isinstance(item, dict) else str(item))
    return _index(claims)


def named_spans(text, named_terms):
    """Character spans where a named term (e.g. "Python 3") appears in text."""
    spans = []
    low = text.lower()
    for term in named_terms:
        term = str(term).strip().lower()
        if not term:
            continue
        at = low.find(term)
        while at >= 0:
            spans.append((at, at + len(term)))
            at = low.find(term, at + 1)
    return spans


def check(doc, profile):
    confirmed = confirmed_index(profile)
    removed = removed_index(profile)
    named = profile.get("named_terms", []) or []
    unconfirmed = []
    checked = 0
    for where, text in document_texts(doc):
        clean = text.replace("**", "")
        spans = named_spans(clean, named)
        for token in number_tokens(clean):
            checked += 1
            # A number inside a named term (a version or a standard) is not a claim.
            if any(a <= token["start"] and token["end"] <= b for a, b in spans):
                continue
            here = context(clean, token["start"], token["end"])
            matches = confirmed.get(token["key"], [])
            if any((not here) or (here & there) for there, _ in matches):
                continue
            problem = {"number": token["shown"], "where": where, "text": clean}
            was_removed = [claim for there, claim in removed.get(token["key"], [])
                           if (not here) or (here & there)]
            if was_removed:
                problem["reason"] = ("The user did not confirm this earlier (it is in "
                                     "removed_claims). Take it out.")
            elif matches:
                problem["reason"] = ("This number is confirmed only about something else: "
                                     + "; ".join('"%s"' % claim for _, claim in matches)
                                     + ". If the user did confirm it for this line, record "
                                     "that fact in the same words the line uses.")
            else:
                problem["reason"] = "No confirmed fact contains this number."
            unconfirmed.append(problem)
    return {"ok": not unconfirmed, "numbers_checked": checked, "unconfirmed": unconfirmed}


def main():
    if len(sys.argv) != 3:
        sys.stderr.write("usage: check_facts.py <resume-or-cover.json> <profile.json>\n")
        return 1
    try:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        with open(sys.argv[2], "r", encoding="utf-8") as fh:
            profile = json.load(fh)
    except (OSError, ValueError) as exc:
        sys.stderr.write("Cannot read input: %s\n" % exc)
        return 1
    result = check(doc, profile)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
