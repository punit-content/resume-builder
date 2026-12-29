#!/usr/bin/env python3
"""Score a finished resume PDF out of 100 and say what cost points.

    Keyword match        50  resume text vs. the keyword list for the job or role
    Format and parsing   25  the PDF is re-read the way a parser would read it
    Writing quality      25  15 from mechanical checks on every bullet, 10 from
                             per-bullet outcome ratings supplied by Claude

This is the skill's own transparent rubric. It is not the score of any
particular applicant tracking system or third-party checker.

Usage:
    python3 score.py --pdf Resume.pdf --resume resume.json --keywords keywords.json \
        --outcome-ratings 2,1,2,0,1 --md score_report.md

    python3 score.py --resume resume.json --list-bullets     # numbered bullets

Outcome ratings: one number per bullet, in the order --list-bullets prints.
    2  says what was done AND gives a concrete result, or the scale of the work
       (how many users, rows, people, how much money), that the user confirmed
    1  specific about what was done (tools, scope) but states no result or scale
    0  a vague duty that could be on anyone's resume

Exit codes: 0 scored, 1 bad input, 3 no PDF library available.
The data formats are documented in references/data-format.md.
"""

import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_text  # noqa: E402

TARGET = 90

HEADINGS = {
    "experience": [
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "relevant experience", "internships",
        "internship experience", "internship", "research experience",
        "teaching experience", "leadership experience", "volunteer experience",
        "clinical experience", "industry experience", "career history",
    ],
    "education": ["education", "education and training", "academic background",
                  "academic qualifications", "education and certifications"],
    "skills": ["skills", "technical skills", "core skills", "key skills",
               "skills and tools", "core competencies", "technical proficiencies",
               "skills and certifications", "areas of expertise"],
    "projects": ["projects", "academic projects", "personal projects",
                 "selected projects", "technical projects", "key projects",
                 "research projects"],
    "summary": ["summary", "professional summary", "profile", "career summary",
                "professional profile", "objective", "career objective"],
    "other": [
        "certifications", "licenses and certifications", "certificates", "awards",
        "honors", "honours", "honors and awards", "awards and honors",
        "achievements", "publications", "leadership", "activities",
        "extracurricular activities", "leadership and activities", "volunteering",
        "languages", "coursework", "relevant coursework", "research",
        "positions of responsibility", "patents", "training", "interests",
        "affiliations", "professional affiliations", "presentations",
        "additional information", "references",
    ],
}
HEADING_CLASS = {}
for _cls, _names in HEADINGS.items():
    for _n in _names:
        HEADING_CLASS[_n] = _cls

ACTION_VERBS = set("""
accelerate achieve acquire adapt administer advise advocate analyze analyse architect
arrange assemble assess audit author automate balance boost budget calculate capture
champion chair clarify coach code collaborate collect compile complete compose compute
conceive conduct configure consolidate construct consult contribute control convert
coordinate correct counsel create cultivate curate customize debug decrease define
deliver demonstrate deploy design detect determine develop devise diagnose direct
discover document double draft earn edit educate eliminate enable engineer enhance
establish evaluate examine execute expand expedite facilitate finalize forecast
formulate found generate guide head identify illustrate implement improve increase
influence initiate inspect install instruct integrate interview introduce invent
investigate launch lead maintain manage map market measure mentor merge migrate
model moderate modernize monitor negotiate operate optimize optimise orchestrate
organize organise originate overhaul oversee partner perform pilot pioneer plan
prepare present prioritize process produce program propose prototype prove provide
publish purchase raise rank rebuild recommend reconcile recruit redesign reduce
refactor refine reorganize replace report represent research resolve restructure
revamp review revise scale schedule secure select serve shape simplify solve source
spearhead standardize start steer streamline strengthen structure study supervise
supply support survey synthesize target teach test track train transform translate
triage troubleshoot uncover unify update upgrade validate verify visualize volunteer
build write run lead drive grow cut win sell speak set ship draw hold bring make
teach lay meet send spend take tell find give keep
""".split())

IRREGULAR_PAST = set("""
built wrote ran led drove grew cut won sold spoke set shipped drew held brought made
taught laid met sent spent took told found gave kept oversaw overhauled rebuilt
undertook began chose dealt fed fought got hit knew left lent lost paid put read rose
saw sought shot stood struck swept thought understood withdrew wrote-up upheld
planned mapped scrapped stepped debugged programmed submitted transferred co-led
co-founded co-authored co-developed co-designed
""".split())

WEAK_OPENERS = {
    "responsible", "worked", "helped", "assisted", "participated", "involved",
    "tasked", "duties", "handled", "was", "were", "had", "did", "i", "we", "my",
    "our", "the", "a", "an", "various", "also", "currently", "job", "role",
    "experience", "exposure", "familiar", "knowledge", "gained", "learned", "learnt",
    # Adjectives that end in "ed" and would otherwise look like verbs.
    "experienced", "skilled", "dedicated", "motivated", "seasoned", "talented",
    "accomplished", "qualified", "driven", "committed", "interested", "excited",
    "based", "assigned", "exposed", "entrusted", "required", "expected", "supposed",
    "detailed", "focused", "proven",
}

CLICHES = [
    "team player", "hard-working", "hardworking", "hard working", "detail-oriented",
    "detail oriented", "results-driven", "results driven", "results-oriented",
    "self-motivated", "self motivated", "go-getter", "synergy", "synergies",
    "think outside the box", "outside the box", "dynamic individual", "passionate",
    "responsible for", "duties included", "various tasks", "etc",
    "go-to person", "proven track record", "fast learner", "quick learner",
    "highly motivated", "strong work ethic", "excellent communication skills",
    "best of breed", "rockstar", "ninja", "guru", "wide range of", "day-to-day tasks",
]
CLICHE_PATTERNS = [(c, re.compile(r"(?<![a-z])" + re.escape(c) + r"(?![a-z])"))
                   for c in CLICHES]
# "I built", "and I led", "my team", "we shipped", "our users". Not "Type I error".
FIRST_PERSON = re.compile(
    r"(?:^|[.;:,]\s+|\b(?:and|while|when|where|that|as|which)\s+)I\s+[a-z]"
    r"|\b[Mm]y\s+[a-z]|\b[Ww]e\s+[a-z]|\b[Oo]ur\s+[a-z]|\bme\b")

MONTHS_ABBR = ["jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct",
               "nov", "dec"]
MONTHS_FULL = ["january", "february", "march", "april", "june", "july", "august",
               "september", "october", "november", "december"]


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def norm(text):
    text = str(text).lower()
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2013", "-"), ("\u2014", "-"), ("\u2212", "-"), ("\u2010", "-"),
                 ("\u2011", "-"), ("\u00a0", " "), ("\ufb01", "fi"), ("\ufb02", "fl")):
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def squash(text):
    return re.sub(r"\s+", "", norm(text))


def field(value):
    return re.sub(r"\s+", " ", str(value or "").replace("**", "")).strip()


def contact_text(item):
    return field(item.get("text", "")) if isinstance(item, dict) else field(item)


def heading_class(title):
    key = norm(title).replace("&", "and")
    key = re.sub(r"[^a-z ]", "", key).strip()
    return HEADING_CLASS.get(key)


def collect(resume):
    """Flatten the resume JSON into the pieces the checks need."""
    header = resume.get("header", {}) or {}
    name = field(header.get("name"))
    units = [name]
    if header.get("headline"):
        units.append(field(header["headline"]))
    units += [contact_text(c) for c in header.get("contacts", []) or []]
    order = [name]
    bullets, dates, body, sections = [], [], [], []
    for section in resume.get("sections", []) or []:
        title = field(section.get("title"))
        cls = heading_class(title)
        units.append(title)
        order.append(title)
        info = {"title": title, "class": cls, "entries": []}
        if section.get("text"):
            units.append(field(section["text"]))
            body.append(field(section["text"]))
            info["text"] = field(section["text"])
        for entry in section.get("entries", []) or []:
            label = field(entry.get("title")) or field(entry.get("subtitle"))
            for key in ("title", "title_detail", "right", "subtitle", "subright"):
                if entry.get(key):
                    units.append(field(entry[key]))
            if label:
                order.append(label)
            for key in ("right", "subright"):
                if entry.get(key):
                    dates.append(field(entry[key]))
            entry_bullets = [field(b) for b in entry.get("bullets", []) or [] if field(b)]
            for b in entry_bullets:
                units.append(b)
                body.append(b)
                bullets.append({"text": b, "section": title, "entry": label})
            info["entries"].append({"label": label, "bullets": len(entry_bullets)})
        for group in section.get("groups", []) or []:
            items = group.get("items", "")
            if isinstance(items, list):
                items = ", ".join(field(i) for i in items if field(i))
            if group.get("label"):
                units.append(field(group["label"]))
            units.append(field(items))
        for item in section.get("items", []) or []:
            if field(item):
                units.append(field(item))
                body.append(field(item))
        sections.append(info)
    return {
        "name": name, "units": [u for u in units if u], "order": [o for o in order if o],
        "bullets": bullets, "dates": dates, "body": " \n ".join(body), "sections": sections,
    }


# --------------------------------------------------------------------------
# Keyword match (50)
# --------------------------------------------------------------------------

def term_regex(term):
    t = norm(term)
    parts = [p for p in re.split(r"[\s\-/]+", t) if p]
    if not parts:
        return None
    pieces = []
    for p in parts:
        e = re.escape(p)
        # An internal dot is optional: "node.js" also matches "nodejs".
        e = re.sub(r"(?<=\w)\\\.(?=\w)", r"\\.?", e)
        pieces.append(e)
    pat = r"[\s\-/]*".join(pieces)
    last = parts[-1]
    if last.isalpha() and len(last) >= 3:
        pat += r"(?:s|es)?"
    return re.compile(r"(?<![a-z0-9+#])" + pat + r"(?![a-z0-9+#])")


def score_keywords(keyword_file, pdf_norm, body_norm):
    raw = keyword_file.get("keywords", []) if isinstance(keyword_file, dict) else keyword_file
    warnings, rows = [], []
    for item in raw or []:
        if isinstance(item, str):
            item = {"term": item}
        term = field(item.get("term"))
        if not term:
            continue
        try:
            weight = int(item.get("weight", 2))
        except (TypeError, ValueError):
            weight = 2
        weight = max(1, min(3, weight))
        # "any_of" is for either/or requirements ("Tableau or Power BI"): any one
        # satisfies it, and "term" is then only the label shown in the report.
        options = [field(a) for a in item.get("any_of", []) or [] if field(a)]
        names = (options or [term]) + [field(a) for a in item.get("aliases", []) or []
                                       if field(a)]
        spans, in_body, hit = set(), False, None
        for n in names:
            rx = term_regex(n)
            if rx is None:
                continue
            found = [m.start() for m in rx.finditer(pdf_norm)]
            if found:
                spans.update(found)      # a term and its alias can match the same spot
                hit = hit or n
                if rx.search(body_norm):
                    in_body = True
        count = len(spans)
        rows.append({"term": term, "weight": weight, "category": item.get("category", ""),
                     "matched": count > 0, "matched_as": hit, "count": count,
                     "backed_by_experience": in_body})
    total_w = sum(r["weight"] for r in rows)
    got_w = sum(r["weight"] for r in rows if r["matched"])
    score = 50.0 * got_w / total_w if total_w else 0.0
    if len(rows) < 12:
        warnings.append("The keyword list has only %d terms. Lists under 12 make a high "
                        "score too easy; build the full list from the job description."
                        % len(rows))
    if len(rows) > 45:
        warnings.append("The keyword list has %d terms. Keep it to the 15-35 that matter."
                        % len(rows))
    stuffed = [r["term"] for r in rows if r["count"] > 8]
    if stuffed:
        warnings.append("Possible keyword stuffing (used more than 8 times): %s."
                        % ", ".join(stuffed))
    lost = [{"part": "keywords", "points": round(50.0 * r["weight"] / total_w, 1),
             "reason": 'The job ad asks for "%s" (%s) and it is not on the resume'
                       % (r["term"], {3: "must-have", 2: "good to have", 1: "bonus"}[r["weight"]])}
            for r in rows if not r["matched"]] if total_w else []
    def uses_evidence(row):
        # Only skills and tools are worth flagging; a degree or a job title is not
        # something a bullet is expected to demonstrate.
        category = str(row["category"]).lower()
        return not category or "skill" in category or "tool" in category

    return {
        "score": round(score, 1), "max": 50,
        "matched": [r for r in rows if r["matched"]],
        "missing": [r for r in rows if not r["matched"]],
        "skills_only": [r["term"] for r in rows if r["matched"]
                        and not r["backed_by_experience"] and uses_evidence(r)],
        "total_keywords": len(rows),
    }, lost, warnings


# --------------------------------------------------------------------------
# Format and parsing (25)
# --------------------------------------------------------------------------

def date_classes(text):
    t = norm(text)
    if not re.search(r"\b(19|20)\d{2}\b", t):
        return None
    classes = set()
    rest = t
    full = r"\b(%s)\s+\d{4}" % "|".join(MONTHS_FULL)
    abbr = r"\b(%s)\.?\s+\d{4}" % "|".join(MONTHS_ABBR)
    if re.search(full, rest):
        classes.add("full month names")
        rest = re.sub(full, " ", rest)
    if re.search(abbr, rest):
        classes.add("short month names")
        rest = re.sub(abbr, " ", rest)
    rest = re.sub(r"\bmay\s+\d{4}", " ", rest)   # "May" fits either style
    if re.search(r"\b\d{1,2}/\d{4}\b", rest):
        classes.add("numeric months")
        rest = re.sub(r"\b\d{1,2}/\d{4}\b", " ", rest)
    if re.search(r"\b(19|20)\d{2}\b", rest):
        classes.add("years only")
    return classes


def score_format(info, pdf_text, pages, page_limit, pdf_path):
    checks, lost = [], []

    def add(name, points, maximum, detail):
        points = round(max(0.0, min(maximum, points)), 1)
        checks.append({"check": name, "points": points, "max": maximum, "detail": detail})
        if points < maximum:
            lost.append({"part": "format", "points": round(maximum - points, 1), "reason": detail})

    footer = re.compile(re.escape(norm(info["name"])) + r"\s*-\s*page\s*\d+")
    text_norm = footer.sub(" ", norm(pdf_text))
    text_sq = re.sub(r"\s+", "", text_norm)

    expected = sum(len(u) for u in info["units"])
    need = max(300, int(expected * 0.6))
    got = len(pdf_text.strip())
    add("Text can be extracted", 5.0 * min(1.0, got / float(need)), 5,
        "Extracted %d characters (need at least %d)." % (got, need) if got < need
        else "All text is selectable and extractable.")

    units = [squash(u) for u in info["units"] if squash(u)]
    found = sum(1 for u in units if u in text_sq)
    frac = found / float(len(units)) if units else 0
    missing_units = [u for u in info["units"] if squash(u) and squash(u) not in text_sq][:5]
    add("Text survives extraction intact", 5.0 * frac, 5,
        "Every line was read back exactly." if frac == 1 else
        "%d of %d lines were not read back intact, e.g. %s"
        % (len(units) - found, len(units), "; ".join(repr(m[:60]) for m in missing_units)))

    pos, in_order, seq = 0, 0, [squash(o) for o in info["order"] if squash(o)]
    for unit in seq:
        i = text_sq.find(unit, pos)
        if i >= 0:
            in_order += 1
            pos = i + len(unit)
    ofrac = in_order / float(len(seq)) if seq else 0
    add("Reading order", 3.0 * ofrac, 3,
        "Name, sections and entries are read in the intended order." if ofrac == 1 else
        "%d of %d headings or entries were read out of order." % (len(seq) - in_order, len(seq)))

    add("Page limit", 3.0 if pages <= page_limit else 0.0, 3,
        "%d page(s), limit %d." % (pages, page_limit))

    head = pdf_text[:1000]
    has_email = bool(re.search(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+", head))
    has_phone = any(
        8 <= len(re.sub(r"\D", "", m)) <= 15
        and not re.match(r"^(19|20)\d{2}\s*[-.]\s*(19|20)\d{2}$", m.strip())   # a year range
        for m in re.findall(r"\+?\d[\d\s().\-]{6,}\d", head))
    detail = "Email and phone found at the top."
    if not (has_email and has_phone):
        detail = "Missing at the top: %s." % " and ".join(
            n for n, ok in (("email", has_email), ("phone number", has_phone)) if not ok)
    add("Contact details", 1.5 * has_email + 1.5 * has_phone, 3, detail)

    classes = [s["class"] for s in info["sections"]]
    unknown = [s["title"] for s in info["sections"] if not s["class"]]
    has_core = ("education" in classes and "skills" in classes
                and ("experience" in classes or "projects" in classes))
    detail = "All section headings are standard."
    if unknown:
        detail = "Non-standard heading(s): %s." % ", ".join(unknown)
    if not has_core:
        detail += " Needs Education, Skills and either Experience or Projects."
    add("Standard section headings", (1.0 if not unknown else 0.0) + (2.0 if has_core else 0.0),
        3, detail.strip())

    used = set()
    dated = 0
    for d in info["dates"]:
        c = date_classes(d)
        if c is not None:
            dated += 1
            used |= c
    if dated == 0:
        add("Dates", 0, 2, "No dates were found on any entry.")
    elif len(used) <= 1:
        add("Dates", 2, 2, "Dates use one consistent format.")
    else:
        add("Dates", 1 if len(used) == 2 else 0, 2,
            "Dates mix formats: %s. Use one format throughout." % ", ".join(sorted(used)))

    bad = ("\ufffd" in pdf_text) or ("(cid:" in pdf_text) or bool(
        re.search("[\x00-\x08\x0b\x0e-\x1f\x7f]", pdf_text))   # control characters
    size_ok = True
    if pdf_path and os.path.exists(pdf_path):
        size_ok = os.path.getsize(pdf_path) <= 1024 * 1024
    detail = "No unreadable characters; file size is small."
    if bad:
        detail = "The PDF contains characters a parser cannot read."
    elif not size_ok:
        detail = "The PDF is larger than 1 MB."
    add("Clean characters and file size", 0 if (bad or not size_ok) else 1, 1, detail)

    score = round(sum(c["points"] for c in checks), 1)
    return {"score": score, "max": 25, "checks": checks}, lost


# --------------------------------------------------------------------------
# Writing quality (25)
# --------------------------------------------------------------------------

def opener_status(bullet):
    words = re.findall(r"[A-Za-z][A-Za-z\-']*", bullet)
    if not words:
        return "weak", ""
    first = words[0].lower()
    if first in WEAK_OPENERS:
        return "weak", first
    if first in IRREGULAR_PAST or first in ACTION_VERBS:
        return "strong", first
    for suffix, cut in (("ed", 2), ("d", 1), ("s", 1), ("es", 2)):
        if first.endswith(suffix) and (first[:-cut] in ACTION_VERBS or first.endswith("ed")):
            return "strong", first
    return "unknown", first


def score_writing(info, ratings):
    bullets = info["bullets"]
    checks, lost, notes = [], [], []

    def add(name, points, maximum, detail, examples=None):
        points = round(max(0.0, min(maximum, points)), 1)
        row = {"check": name, "points": points, "max": maximum, "detail": detail}
        if examples:
            row["examples"] = examples[:6]
        checks.append(row)
        if points < maximum:
            lost.append({"part": "writing", "points": round(maximum - points, 1), "reason": detail})

    n = len(bullets)
    if n == 0:
        add("Bullets", 0, 25, "The resume has no bullets under any entry.")
        return {"score": 0.0, "max": 25, "checks": checks, "notes": notes}, lost

    weak, unknown, firsts = [], [], {}
    for b in bullets:
        status, first = opener_status(b["text"])
        firsts[first] = firsts.get(first, 0) + 1
        if status == "weak":
            weak.append(b["text"])
        elif status == "unknown":
            unknown.append(b["text"])
    # An opener the script cannot identify earns half credit, so that an unusual
    # verb is not punished fully and a non-verb is not waved through.
    detail = "Every bullet opens with an action verb."
    if weak or unknown:
        bits = []
        if weak:
            bits.append("%d of %d bullets open weakly (for example \"Responsible for\", "
                        "\"Worked on\", \"Helped\")" % (len(weak), n))
        if unknown:
            bits.append("%d open with a word the script does not recognise as an action "
                        "verb (half credit)" % len(unknown))
        detail = "; ".join(bits) + "."
    add("Bullets open with an action verb",
        5.0 * (n - len(weak) - 0.5 * len(unknown)) / n, 5, detail, weak + unknown)

    off = [b["text"] for b in bullets if not 8 <= len(b["text"].split()) <= 32]
    add("Bullet length", 3.0 * (n - len(off)) / n, 3,
        "Every bullet is 8-32 words." if not off else
        "%d of %d bullets are shorter than 8 or longer than 32 words." % (len(off), n), off)

    filler = []
    texts = [b["text"] for b in bullets]
    summary = [s.get("text") for s in info["sections"] if s.get("text")]
    for t in texts + summary:
        low = norm(t)
        hit = [c for c, rx in CLICHE_PATTERNS if rx.search(low)]
        if FIRST_PERSON.search(t):
            hit.append("first person")
        if hit:
            filler.append("%s  [%s]" % (t, ", ".join(hit)))
    total = n + len(summary)
    add("No filler or first person", 3.0 * (total - len(filler)) / total, 3,
        "No cliches, filler or first-person wording." if not filler else
        "%d line(s) use cliches, filler or first person." % len(filler), filler)

    repeats = sorted(((c, w) for w, c in firsts.items() if w and c > 2), reverse=True)
    worst = repeats[0][0] if repeats else 0
    add("Varied opening verbs", 2 if worst <= 2 else (1 if worst == 3 else 0), 2,
        "No opening verb is used more than twice." if not repeats else
        "Repeated opening verbs: %s." % ", ".join("%s x%d" % (w, c) for c, w in repeats))

    too_many, empty = [], []
    for s in info["sections"]:
        for e in s["entries"]:
            if e["bullets"] > 6:
                too_many.append(e["label"])
            if e["bullets"] == 0 and s["class"] in ("experience", "projects"):
                empty.append(e["label"])
    detail = "Every role and project has 1-6 bullets."
    if too_many or empty:
        bits = []
        if too_many:
            bits.append("more than 6 bullets: %s" % ", ".join(too_many))
        if empty:
            bits.append("no bullets: %s" % ", ".join(empty))
        detail = "Entries with " + "; ".join(bits) + "."
    add("Bullets per entry", (0 if too_many else 1) + (0 if empty else 1), 2, detail)

    mechanical = sum(c["points"] for c in checks)
    if ratings is None:
        notes.append({"note": "No outcome ratings were given, so writing quality was scaled "
                              "from the mechanical checks alone. Pass --outcome-ratings for "
                              "the full rubric."})
        score = mechanical * 25.0 / 15.0
    else:
        avg = sum(ratings) / float(len(ratings))
        pts = round(10.0 * avg / 2.0, 1)
        zeros = [bullets[i]["text"] for i, r in enumerate(ratings) if r == 0]
        ones = [bullets[i]["text"] for i, r in enumerate(ratings) if r == 1]
        detail = "Every bullet states a concrete, confirmed result."
        if pts < 10:
            bits = []
            if zeros:
                bits.append("%d bullet(s) read as vague duties" % len(zeros))
            if ones:
                bits.append("%d bullet(s) describe the work without a result" % len(ones))
            detail = " and ".join(bits) + "."
        add("Bullets state concrete outcomes", pts, 10, detail, zeros + ones)
        score = mechanical + pts
    return {"score": round(score, 1), "max": 25, "checks": checks, "notes": notes}, lost


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

PLAIN_CHECK_NAMES = {
    "Text can be extracted": "Software can read the text",
    "Text survives extraction intact": "Every line is read back correctly",
    "Reading order": "Sections are read in the right order",
    "Page limit": "Fits on the page",
    "Contact details": "Email and phone are at the top",
    "Standard section headings": "Section titles are the usual ones",
    "Dates": "Dates are written the same way",
    "Clean characters and file size": "No odd characters, small file",
    "Bullets open with an action verb": "Lines start with a strong action word",
    "Bullet length": "Lines are a good length",
    "No filler or first person": "No empty phrases, no \"I\" or \"my\"",
    "Varied opening verbs": "Lines start with different words",
    "Bullets per entry": "A sensible number of lines per job or project",
    "Bullets state concrete outcomes": "Lines say what came of the work",
    "Bullets": "Lines under each job or project",
}
PLAIN_WEIGHTS = {3: "must-have", 2: "good to have", 1: "bonus"}


def markdown_report(report):
    """The report the user reads. Plain words; no terms from the rubric."""
    kw, fmt, wr = report["keywords"], report["format"], report["writing"]
    out = ["# Your resume report", ""]
    out.append("**Score: %s out of 100.** The aim is %d or more: %s." % (
        report["total"], TARGET,
        "reached" if report["target_met"] else "not reached yet"))
    out += ["", "This is the resume builder's own check. Other checking websites, and the "
                "software each company uses to sort resumes, work in their own way and "
                "may show a different number.", ""]
    out += ["| What was checked | Score | Out of |", "| :-- | --: | --: |",
            "| Does it use the words from the job ad? | %s | 50 |" % kw["score"],
            "| Can resume-sorting software read it? | %s | 25 |" % fmt["score"],
            "| Is it clearly written? | %s | 25 |" % wr["score"], ""]
    out += ["## Words from the job ad", "",
            "Compared with: %s" % report.get("keyword_source", "the usual needs of this job"),
            "", "%d of the %d things the job asks for are on your resume."
            % (len(kw["matched"]), kw["total_keywords"]), ""]
    if kw["missing"]:
        out.append("Not on your resume. Add one only if you have really done it; otherwise "
                   "expect to be asked about it:")
        out.append("")
        for r in sorted(kw["missing"], key=lambda r: -r["weight"]):
            out.append("- %s (%s)" % (r["term"], PLAIN_WEIGHTS[r["weight"]]))
        out.append("")
    if kw["skills_only"]:
        out.append("Listed as a skill, but no line shows where you used it. A skill is "
                   "more convincing with an example: " + ", ".join(kw["skills_only"]))
        out.append("")
    for title, part in (("Can resume-sorting software read it?", fmt),
                        ("Is it clearly written?", wr)):
        out += ["## " + title, "", "| Check | Points | What was found |", "| :-- | --: | :-- |"]
        for c in part["checks"]:
            out.append("| %s | %s / %s | %s |" % (
                PLAIN_CHECK_NAMES.get(c["check"], c["check"]), c["points"], c["max"],
                c["detail"]))
        out.append("")
    if report["lost_points"]:
        out += ["## Where points were lost", ""]
        for item in report["lost_points"][:10]:
            out.append("- %s points: %s" % (item["points"], item["reason"]))
        out.append("")
    return "\n".join(out)


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main():
    ap = argparse.ArgumentParser(description="Score a resume PDF out of 100.")
    ap.add_argument("--resume", required=True, help="the resume JSON the PDF was built from")
    ap.add_argument("--pdf", help="the finished resume PDF")
    ap.add_argument("--keywords", help="keywords JSON for the job or role")
    ap.add_argument("--outcome-ratings", help="comma-separated 0/1/2, one per bullet")
    ap.add_argument("--pages", type=int, help="page limit (default: meta.page_limit or 1)")
    ap.add_argument("--md", help="also write a Markdown report to this path")
    ap.add_argument("--list-bullets", action="store_true",
                    help="print numbered bullets (the order ratings must follow) and exit")
    args = ap.parse_args()

    try:
        resume = load_json(args.resume)
    except (OSError, ValueError) as exc:
        sys.stderr.write("Cannot read %s: %s\n" % (args.resume, exc))
        return 1
    info = collect(resume)

    if args.list_bullets:
        for i, b in enumerate(info["bullets"], 1):
            print("%d. [%s > %s] %s" % (i, b["section"], b["entry"], b["text"]))
        return 0

    if not args.pdf or not args.keywords:
        sys.stderr.write("--pdf and --keywords are required to score.\n")
        return 1

    ratings = None
    if args.outcome_ratings:
        try:
            ratings = [int(x) for x in re.split(r"[,\s]+", args.outcome_ratings.strip()) if x]
        except ValueError:
            sys.stderr.write("--outcome-ratings must be numbers 0, 1 or 2.\n")
            return 1
        if any(r not in (0, 1, 2) for r in ratings):
            sys.stderr.write("--outcome-ratings must only contain 0, 1 or 2.\n")
            return 1
        if len(ratings) != len(info["bullets"]):
            sys.stderr.write(
                "Got %d outcome ratings but the resume has %d bullets. Run with "
                "--list-bullets and rate each one.\n" % (len(ratings), len(info["bullets"])))
            return 1

    try:
        keyword_file = load_json(args.keywords)
        pdf_text, pages = extract_text.pdf_text(args.pdf)
    except extract_text.ExtractError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 3
    except (OSError, ValueError) as exc:
        sys.stderr.write("Cannot read input: %s\n" % exc)
        return 1

    limit = args.pages or int((resume.get("meta", {}) or {}).get("page_limit", 1) or 1)
    kw, lost_kw, warnings = score_keywords(keyword_file, norm(pdf_text), norm(info["body"]))
    fmt, lost_fmt = score_format(info, pdf_text, pages, limit, args.pdf)
    wr, lost_wr = score_writing(info, ratings)

    total = round(kw["score"] + fmt["score"] + wr["score"], 1)
    lost = sorted(lost_kw + lost_fmt + lost_wr, key=lambda x: -x["points"])
    source = ""
    if isinstance(keyword_file, dict):
        source = field(keyword_file.get("source")) or ""
        if keyword_file.get("job_title"):
            source = (source + " - " if source else "") + field(keyword_file["job_title"])
    report = {
        "total": total, "target": TARGET, "target_met": total >= TARGET,
        "keyword_source": source or "keyword list",
        "keywords": kw, "format": fmt, "writing": wr,
        "lost_points": lost, "warnings": warnings, "pages": pages, "page_limit": limit,
    }
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(markdown_report(report))
        report["markdown_report"] = os.path.abspath(args.md)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
