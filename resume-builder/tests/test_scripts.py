#!/usr/bin/env python3
"""Tests for the resume-builder scripts.

Run from the repository root with a Python that has reportlab and pypdf:

    python3 tests/test_scripts.py
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "resume-builder", "scripts")
EXAMPLES = os.path.join(ROOT, "examples")
sys.path.insert(0, SCRIPTS)

import check_facts  # noqa: E402
import extract_text  # noqa: E402
import score  # noqa: E402


def load(*parts):
    with open(os.path.join(*parts), "r", encoding="utf-8") as fh:
        return json.load(fh)


def run(script, *args):
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out = proc.stdout.decode("utf-8", "replace")
    try:
        data = json.loads(out)
    except ValueError:
        data = None
    return proc.returncode, data, out + proc.stderr.decode("utf-8", "replace")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="resume-builder-test-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        return path

    def pdf(self, name="out.pdf"):
        return os.path.join(self.tmp, name)


class BuildTests(Base):
    def test_samples_build_on_one_page_and_pass_fact_check(self):
        for stage in ("student", "fresher", "experienced"):
            code, report, raw = run(
                "build_pdf.py", os.path.join(EXAMPLES, stage, "resume.json"),
                "-o", self.pdf(stage + ".pdf"),
                "--profile", os.path.join(EXAMPLES, stage, "profile.json"))
            self.assertEqual(code, 0, raw)
            self.assertEqual(report["pages"], 1)
            self.assertTrue(report["fits"])

    def test_paper_size_follows_country(self):
        _, us, _ = run("build_pdf.py", os.path.join(EXAMPLES, "experienced", "resume.json"),
                       "-o", self.pdf("us.pdf"))
        _, india, _ = run("build_pdf.py", os.path.join(EXAMPLES, "student", "resume.json"),
                          "-o", self.pdf("in.pdf"))
        self.assertEqual(us["paper"], "Letter")
        self.assertEqual(india["paper"], "A4")

    def test_unconfirmed_number_blocks_the_build(self):
        resume = load(EXAMPLES, "experienced", "resume.json")
        resume["sections"][1]["entries"][0]["bullets"].append(
            "Increased annual revenue by 55% through a pricing change")
        code, report, raw = run(
            "build_pdf.py", self.write("r.json", resume), "-o", self.pdf(),
            "--profile", os.path.join(EXAMPLES, "experienced", "profile.json"))
        self.assertEqual(code, 4, raw)
        self.assertEqual([u["number"] for u in report["unconfirmed"]], ["55%"])
        self.assertFalse(os.path.exists(self.pdf()))

    def test_overflow_is_reported_not_hidden(self):
        resume = load(EXAMPLES, "experienced", "resume.json")
        long_bullets = ["Maintained the nightly reconciliation job for the ledger service "
                        "and wrote the runbook for its failure modes, entry %s" % chr(65 + i)
                        for i in range(20)]
        for entry in resume["sections"][1]["entries"]:
            entry["bullets"] = entry["bullets"] + long_bullets
        code, report, raw = run("build_pdf.py", self.write("r.json", resume), "-o", self.pdf())
        self.assertEqual(code, 2, raw)
        self.assertFalse(report["fits"])
        self.assertGreater(report["overflow_lines"], 5)
        self.assertGreaterEqual(report["bullet_font_pt"], 9.5)

    def test_two_page_resume_reads_back_intact(self):
        resume = load(EXAMPLES, "experienced", "resume.json")
        resume["meta"]["page_limit"] = 2
        extra = ["Maintained the nightly reconciliation job for the ledger service "
                 "and wrote the runbook for its failure modes, entry %s" % chr(65 + i)
                 for i in range(8)]
        for entry in resume["sections"][1]["entries"]:
            entry["bullets"] = entry["bullets"] + extra
        path = self.write("r.json", resume)
        code, report, raw = run("build_pdf.py", path, "-o", self.pdf())
        self.assertEqual(code, 0, raw)
        self.assertEqual(report["pages"], 2)
        code, result, raw = run(
            "score.py", "--pdf", self.pdf(), "--resume", path,
            "--keywords", os.path.join(EXAMPLES, "experienced", "keywords.json"))
        self.assertEqual(code, 0, raw)
        checks = dict((c["check"], c["points"]) for c in result["format"]["checks"])
        self.assertEqual(checks["Text survives extraction intact"], 5)
        self.assertEqual(checks["Reading order"], 3)

    def test_non_latin_characters_do_not_break_the_build(self):
        resume = load(EXAMPLES, "student", "resume.json")
        resume["header"]["name"] = "\u0141ukasz \u017b\u00f3\u0142\u0107"
        code, report, raw = run("build_pdf.py", self.write("r.json", resume), "-o", self.pdf())
        self.assertEqual(code, 0, raw)
        text, _ = extract_text.pdf_text(self.pdf())
        self.assertTrue("ukasz" in text)

    def test_cover_letter_builds_on_one_page(self):
        cover = {
            "type": "cover",
            "meta": {"country": "United Kingdom"},
            "header": load(EXAMPLES, "fresher", "resume.json")["header"],
            "date": "27 December 2026",
            "recipient": ["Hiring Manager", "Example Outdoor Ltd", "Leeds"],
            "greeting": "Dear Hiring Manager,",
            "paragraphs": ["I am applying for the Marketing Coordinator role. " * 6,
                           "During my internship I planned social media content. " * 6],
            "closing": "Yours faithfully,",
        }
        code, report, raw = run("build_pdf.py", self.write("c.json", cover), "-o", self.pdf())
        self.assertEqual(code, 0, raw)
        self.assertEqual((report["type"], report["pages"], report["paper"]), ("cover", 1, "A4"))

    def test_built_pdf_has_no_bullet_or_control_characters_in_its_text(self):
        # Found by a dry run: a text bullet in a built-in font was read back as \x7f.
        import re
        run("build_pdf.py", os.path.join(EXAMPLES, "student", "resume.json"), "-o", self.pdf())
        text, _ = extract_text.pdf_text(self.pdf())
        self.assertIsNone(re.search("[\x00-\x08\x0b\x0e-\x1f\x7f\u2022]", text))
        self.assertIn("Built a full-stack web app", text)

    def test_invalid_input_gives_clear_errors(self):
        code, report, raw = run("build_pdf.py", self.write("bad.json", {"header": {}}),
                                "-o", self.pdf())
        self.assertEqual(code, 1, raw)
        self.assertTrue(any("header.name" in e for e in report["errors"]))


class FactCheckTests(unittest.TestCase):
    def keys(self, text):
        return [t["key"] for t in check_facts.number_tokens(text)]

    def test_identifiers_and_years_are_not_claims(self):
        self.assertEqual(self.keys("Moved S3 and EC2 jobs to HTML5, B2B, p95, GPT-4 in 2021"), [])

    def test_units_are_part_of_the_claim(self):
        self.assertEqual(self.keys("cut costs 40% for 40 teams"), ["40%", "40"])
        self.assertEqual(self.keys("saved $1.2M, not $1.2K"), ["1.2m$", "1.2k$"])
        self.assertEqual(self.keys("grew 3x to 12,000 users"), ["3x", "12000"])

    def test_number_words_count(self):
        self.assertEqual(self.keys("Doubled sign-ups across three markets"), ["doubled", "three"])

    def test_only_confirmed_numbers_pass(self):
        doc = {"sections": [{"title": "Experience", "entries": [{"title": "Analyst", "bullets": [
            "Cut report time by 40% for 12 analysts",
            "Migrated the pipeline to Python 3 and ISO 27001 controls"]}]}]}
        profile = {"confirmed_facts": [{"claim": "Report time fell by 40%", "status": "confirmed"},
                                       {"claim": "Team of 15 analysts", "status": "removed"}]}
        result = check_facts.check(doc, profile)
        self.assertEqual(sorted(u["number"] for u in result["unconfirmed"]), ["12", "27001", "3"])
        profile["named_terms"] = ["Python 3", "ISO 27001"]
        result = check_facts.check(doc, profile)
        self.assertEqual([u["number"] for u in result["unconfirmed"]], ["12"])

    def test_named_term_does_not_clear_the_same_digit_elsewhere(self):
        doc = {"sections": [{"title": "Experience", "entries": [{"title": "Dev", "bullets": [
            "Ported 3 services to Python 3"]}]}]}
        result = check_facts.check(doc, {"named_terms": ["Python 3"]})
        self.assertEqual(len(result["unconfirmed"]), 1)

    def bullet_doc(self, *bullets):
        return {"sections": [{"title": "Experience", "entries": [
            {"title": "Analyst", "bullets": list(bullets)}]}]}

    def test_number_must_be_confirmed_about_the_same_thing(self):
        # Found by a dry run: a confirmed "8.2/10" used to clear "10+ dashboards".
        profile = {"confirmed_facts": [{"claim": "CGPA 8.2/10", "status": "confirmed"},
                                       {"claim": "Built 3 dashboards in Power BI"}]}
        result = check_facts.check(self.bullet_doc("Handled 10+ dashboards and ad-hoc tasks"),
                                   profile)
        self.assertEqual([u["number"] for u in result["unconfirmed"]], ["10"])
        self.assertIn("something else", result["unconfirmed"][0]["reason"])
        ok = check_facts.check(self.bullet_doc("Built 3 Power BI dashboards for the sales team"),
                               profile)
        self.assertTrue(ok["ok"])

    def test_removed_claims_are_named_as_such(self):
        profile = {"removed_claims": [{"claim": "Improved reporting efficiency by 40%"}]}
        result = check_facts.check(self.bullet_doc("Improved reporting efficiency by 40%"), profile)
        self.assertIn("removed_claims", result["unconfirmed"][0]["reason"])

    def test_numbers_with_commas_are_not_years(self):
        self.assertEqual(self.keys("Cleaned 2,000 rows in 2021 for 1,999 users"), ["2000", "1999"])

    def test_headline_is_scanned(self):
        doc = {"header": {"name": "A B", "headline": "Analyst with 8 years of experience"},
               "sections": []}
        self.assertFalse(check_facts.check(doc, {})["ok"])


class KeywordTests(unittest.TestCase):
    def hit(self, term, text):
        return bool(score.term_regex(term).search(score.norm(text)))

    def test_matching_rules(self):
        self.assertTrue(self.hit("REST API", "Designed REST APIs in Go"))
        self.assertTrue(self.hit("CI/CD", "built CI CD pipelines"))
        self.assertTrue(self.hit("node.js", "NodeJS and Express"))
        self.assertTrue(self.hit("front end", "front-end and frontend work"))
        self.assertTrue(self.hit("C++", "Wrote C++ and Rust"))
        self.assertFalse(self.hit("C", "Wrote C++ and C# code"))
        self.assertFalse(self.hit("Go", "Google Analytics"))
        self.assertFalse(self.hit("Java", "JavaScript"))
        self.assertFalse(self.hit("SQL", "MySQL"))

    def keywords(self, items, text):
        result, _, warnings = score.score_keywords({"keywords": items}, score.norm(text),
                                                   score.norm(text))
        return result, warnings

    def test_either_or_requirement_is_met_by_one_option(self):
        item = {"term": "BI tool (Tableau or Power BI)", "any_of": ["Tableau", "Power BI"]}
        result, _ = self.keywords([item], "Built Power BI dashboards")
        self.assertEqual(result["score"], 50)
        result, _ = self.keywords([item], "Built Excel charts for a BI tool")
        self.assertEqual(result["score"], 0)

    def test_a_term_and_its_alias_are_not_counted_twice(self):
        item = {"term": "dashboards", "aliases": ["dashboard"]}
        result, warnings = self.keywords([item], "dashboard " * 5)
        self.assertEqual(result["matched"][0]["count"], 5)
        self.assertFalse(any("stuffing" in w for w in warnings))


class WritingCheckTests(unittest.TestCase):
    def info(self, *bullets):
        return score.collect({"header": {"name": "Sam Example"}, "sections": [
            {"title": "Experience", "entries": [{"title": "Nurse", "bullets": list(bullets)}]}]})

    def points(self, *bullets):
        result, _ = score.score_writing(self.info(*bullets), None)
        return dict((c["check"], c["points"]) for c in result["checks"])

    def test_cliches_and_first_person_do_not_match_inside_other_words(self):
        clean = self.points(
            "Delivered compassionate care to patients at a clinic in Gurugram for two years",
            "Analysed Type I error rates in a Phase I trial with more than forty participants")
        self.assertEqual(clean["No filler or first person"], 3)
        flagged = self.points(
            "Built the intake form and I trained the reception staff to use it every day",
            "Supported the ward as a team player during a busy winter season of admissions")
        self.assertEqual(flagged["No filler or first person"], 0)

    def test_adjectives_and_unknown_openers_do_not_pass_as_verbs(self):
        self.assertEqual(self.points(
            "Experienced in patient intake and discharge planning across two hospital wards")
            ["Bullets open with an action verb"], 0)
        self.assertEqual(self.points(
            "Patient intake and discharge planning across two hospital wards every single day")
            ["Bullets open with an action verb"], 2.5)
        self.assertEqual(self.points(
            "Triaged incoming patients and wrote the discharge plan for two hospital wards")
            ["Bullets open with an action verb"], 5)

    def test_a_year_range_is_not_a_phone_number(self):
        info = self.info("Triaged incoming patients and wrote the discharge plan for two wards")

        def contact(text):
            result, _ = score.score_format(info, text, 1, 1, None)
            return dict((c["check"], c["points"]) for c in result["checks"])["Contact details"]

        self.assertEqual(contact("Sam Example\nState University 2019-2023\n"), 0)
        self.assertEqual(contact("Sam Example\n+1 555 013 2247 | sam@example.com\n"), 3)


class ScoreTests(Base):
    def score_resume(self, resume, keywords, ratings=None):
        path = self.write("r.json", resume)
        code, _, raw = run("build_pdf.py", path, "-o", self.pdf())
        self.assertIn(code, (0, 2), raw)
        args = ["--pdf", self.pdf(), "--resume", path, "--keywords", keywords]
        if ratings:
            args += ["--outcome-ratings", ratings]
        code, result, raw = run("score.py", *args)
        self.assertEqual(code, 0, raw)
        return result

    def test_well_written_samples_score_high_with_full_format_marks(self):
        # The fresher sample sits just under the 90 target on purpose: it lacks
        # several things its posting asks for, and the score must show that.
        ratings = {"student": "2,1,1,2,2,2,2,2,2,2,2", "fresher": "2,2,1,1,1,1,2,1,2,1",
                   "experienced": "2,2,2,2,2,2,2,2,2,1,2,1,1"}
        for stage, rating in ratings.items():
            result = self.score_resume(load(EXAMPLES, stage, "resume.json"),
                                       os.path.join(EXAMPLES, stage, "keywords.json"), rating)
            self.assertGreaterEqual(result["total"], 85, stage)
            self.assertEqual(result["format"]["score"], 25, stage)
            self.assertEqual(result["target_met"], result["total"] >= 90, stage)

    def test_weak_resume_scores_low_and_says_why(self):
        weak = {
            "meta": {"page_limit": 1},
            "header": {"name": "Sam Example", "contacts": ["Austin, TX"]},
            "sections": [
                {"title": "My Journey", "entries": [{
                    "title": "Software Developer", "right": "03/2021 - Present",
                    "subtitle": "Acme", "bullets": [
                        "Responsible for various tasks",
                        "Worked on the backend",
                        "Helped the team with day-to-day tasks and I was a team player",
                        "Worked on bugs", "Worked on features"]}]},
                {"title": "Schooling", "entries": [{"title": "State University",
                                                    "right": "August 2016 - May 2020"}]},
            ],
        }
        result = self.score_resume(weak, os.path.join(EXAMPLES, "experienced", "keywords.json"),
                                   "0,0,0,0,0")
        self.assertLess(result["total"], 40)
        fmt = dict((c["check"], c["points"]) for c in result["format"]["checks"])
        self.assertEqual(fmt["Contact details"], 0)
        self.assertEqual(fmt["Standard section headings"], 0)
        self.assertLess(fmt["Dates"], 2)
        wr = dict((c["check"], c["points"]) for c in result["writing"]["checks"])
        self.assertEqual(wr["Bullets open with an action verb"], 0)
        self.assertEqual(wr["Bullets state concrete outcomes"], 0)
        self.assertLess(result["keywords"]["score"], 15)

    def test_ratings_must_cover_every_bullet(self):
        path = os.path.join(EXAMPLES, "student", "resume.json")
        run("build_pdf.py", path, "-o", self.pdf())
        code, _, raw = run("score.py", "--pdf", self.pdf(), "--resume", path, "--keywords",
                           os.path.join(EXAMPLES, "student", "keywords.json"),
                           "--outcome-ratings", "2,2,2")
        self.assertEqual(code, 1)
        self.assertIn("11 bullets", raw)

    def test_removing_keywords_lowers_the_score(self):
        resume = load(EXAMPLES, "experienced", "resume.json")
        keywords = os.path.join(EXAMPLES, "experienced", "keywords.json")
        full = self.score_resume(copy.deepcopy(resume), keywords)
        resume["sections"] = [s for s in resume["sections"] if s["title"] != "Technical Skills"]
        cut = self.score_resume(resume, keywords)
        self.assertLess(cut["keywords"]["score"], full["keywords"]["score"])

    def foreign_pdf_checks(self, draw):
        """Score a PDF that was not made by build_pdf.py against the sample JSON."""
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        resume_path = os.path.join(EXAMPLES, "experienced", "resume.json")
        c = canvas.Canvas(self.pdf("foreign.pdf"), pagesize=letter)
        draw(c, load(resume_path))
        c.save()
        code, result, raw = run(
            "score.py", "--pdf", self.pdf("foreign.pdf"), "--resume", resume_path,
            "--keywords", os.path.join(EXAMPLES, "experienced", "keywords.json"))
        self.assertEqual(code, 0, raw)
        return dict((c["check"], c["points"]) for c in result["format"]["checks"]), result

    def test_scrambled_reading_order_is_caught(self):
        # Sections drawn bottom-up, as a multi-column or text-box layout can produce.
        def draw(c, resume):
            c.setFont("Times-Roman", 9)
            y = 60
            for section in reversed(resume["sections"]):
                for entry in reversed(section.get("entries", [])):
                    for bullet in reversed(entry.get("bullets", [])):
                        c.drawString(40, y, bullet[:110])
                        y += 11
                    c.drawString(40, y, entry.get("title", ""))
                    y += 11
                c.drawString(40, y, section["title"].upper())
                y += 14
            c.drawString(40, y, resume["header"]["name"])

        checks, result = self.foreign_pdf_checks(draw)
        self.assertLess(checks["Reading order"], 1.5)
        self.assertLess(checks["Contact details"], 3)
        self.assertLess(result["format"]["score"], 20)

    def test_pdf_without_text_is_caught(self):
        # A scanned or image-only resume has shapes but no text layer.
        def draw(c, resume):
            c.rect(40, 40, 500, 700, fill=1)

        checks, result = self.foreign_pdf_checks(draw)
        self.assertEqual(checks["Text can be extracted"], 0)
        self.assertEqual(checks["Text survives extraction intact"], 0)
        self.assertEqual(result["keywords"]["score"], 0)
        self.assertLess(result["format"]["score"], 12)


class ExtractTests(Base):
    def test_docx_is_read_with_header_first(self):
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        body = ('<w:document %s><w:body><w:p><w:r><w:t>Experience</w:t></w:r></w:p>'
                '<w:p><w:r><w:t>Built </w:t></w:r><w:r><w:t>things</w:t></w:r></w:p>'
                '</w:body></w:document>' % ns)
        header = '<w:hdr %s><w:p><w:r><w:t>Sam Example</w:t></w:r></w:p></w:hdr>' % ns
        path = os.path.join(self.tmp, "r.docx")
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("word/document.xml", body)
            zf.writestr("word/header1.xml", header)
        result = extract_text.read_any(path)
        self.assertEqual(result["text"].split("\n"), ["Sam Example", "Experience", "Built things"])

    def test_old_doc_files_are_refused_with_advice(self):
        path = os.path.join(self.tmp, "r.doc")
        open(path, "w").close()
        with self.assertRaises(extract_text.ExtractError):
            extract_text.read_any(path)


if __name__ == "__main__":
    unittest.main(verbosity=1)
