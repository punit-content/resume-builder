# Data formats and script commands

The scripts read JSON files. These are working files: write them yourself, keep them in the working folder (`resume-output/.work/` in Claude Code), and never show, list or hand them to the user. The only files the user receives are the resume PDF, `Resume_Report.md` and, if asked for, the cover letter PDF. All text is UTF-8. Wrap a phrase in `**double asterisks**` to make it bold inside a bullet; use this rarely.

## Contents

- [resume.json](#resumejson)
- [keywords.json](#keywordsjson)
- [profile.json](#profilejson)
- [cover.json](#coverjson)
- [Commands and exit codes](#commands-and-exit-codes)

## resume.json

```json
{
  "meta": {
    "stage": "experienced",
    "country": "United States",
    "target_role": "Senior Backend Engineer",
    "page_limit": 1
  },
  "header": {
    "name": "Maya Okafor",
    "contacts": [
      "+1 (555) 013-2247",
      "maya.okafor@example.com",
      "linkedin.com/in/maya-okafor-example",
      "Austin, TX"
    ]
  },
  "sections": [
    { "title": "Summary", "text": "Two or three lines." },
    {
      "title": "Experience",
      "entries": [
        {
          "title": "Senior Software Engineer",
          "right": "Mar 2022 – Present",
          "subtitle": "Ledgerline",
          "subright": "Austin, TX",
          "bullets": ["Led the redesign of ...", "Designed ..."]
        }
      ]
    },
    {
      "title": "Projects",
      "entries": [
        {
          "title": "Campus Ride Share",
          "title_detail": "React, Node.js, MongoDB",
          "right": "Jan 2026 – Apr 2026",
          "bullets": ["Built ..."]
        }
      ]
    },
    {
      "title": "Technical Skills",
      "groups": [
        { "label": "Languages", "items": ["Go", "Python", "SQL"] },
        { "label": "Tools", "items": ["Docker", "Kubernetes"] }
      ]
    },
    { "title": "Certifications", "items": ["AWS Certified Developer – Associate, 2024"] }
  ]
}
```

### meta

| Field | Meaning |
| :-- | :-- |
| `stage` | `student` (college student), `fresher` or `experienced` |
| `country` | Target country. US, Canada, Mexico and the Philippines get Letter paper; everywhere else gets A4 |
| `paper` | Optional override: `letter` or `a4` |
| `page_limit` | `1`, or `2` where the rules allow it |
| `target_role` | For your own reference |

### header

- `name`: as the user wants it shown.
- `headline`: optional single line under the name, such as the target job title. Use it only when the user's own title or experience supports it.
- `contacts`: list in display order, joined with ` | `. Each item is a string, or `{"text": "...", "url": "..."}` when the link differs from the shown text. Emails and bare web addresses are linked automatically. Show web addresses as plain readable text (`linkedin.com/in/name`), never as "LinkedIn" alone, because parsers read the text and not the link.

### sections

Sections appear in the order listed. Each has a `title` and one or more of:

| Key | Use for | Shape |
| :-- | :-- | :-- |
| `text` | Summary | A string |
| `entries` | Experience, Education, Projects, Activities | List of entries (below) |
| `groups` | Skills | List of `{"label", "items"}`; `items` is a list or a comma-separated string |
| `items` | Certifications, Awards, Languages | List of strings, shown as bullets |

Use standard titles, because parsers look for them: Summary, Experience (or Work Experience, Professional Experience), Education, Skills (or Technical Skills), Projects, Certifications, Awards, Publications, Leadership and Activities, Volunteer Experience, Languages. `score.py` takes points off for titles it does not recognise.

### entries

| Field | Shown as | Typical use |
| :-- | :-- | :-- |
| `title` | Bold, left | Job title, university, project name |
| `title_detail` | Italic after ` \| ` on the same line | Project tech stack, role in a club |
| `right` | Right-aligned on the title line | Dates for jobs and projects, location for education |
| `subtitle` | Italic, second line, left | Employer, degree and grade |
| `subright` | Italic, second line, right | Location for jobs, dates for education |
| `bullets` | Bulleted lines | What was done |

Every field is optional. Write dates in one format throughout, `Mon YYYY – Mon YYYY` with `Present` for a current role (for example `Mar 2022 – Present`). If the user does not know a month, show what they do know (a year, or the end month alone); never guess a date to keep the format uniform.

Put coursework in a skills group (`"label": "Coursework"`), not in bullets, so the writing checks are applied only to real bullets.

## keywords.json

```json
{
  "source": "job description",
  "job_title": "Senior Backend Engineer at Northwind",
  "keywords": [
    { "term": "Python", "weight": 3, "category": "hard skill" },
    { "term": "REST APIs", "aliases": ["REST API", "RESTful"], "weight": 3, "category": "hard skill" },
    { "term": "mentoring", "aliases": ["mentor", "mentored"], "weight": 2, "category": "soft skill" },
    { "term": "BI tool (Tableau or Power BI)", "any_of": ["Tableau", "Power BI"], "weight": 3, "category": "hard skill" },
    { "term": "GraphQL", "weight": 1, "category": "hard skill" }
  ]
}
```

- `source`: `"job description"` or `"role profile"` (when no job was given).
- `weight`: 3 required, 2 preferred, 1 nice to have.
- `aliases`: other spellings of the same thing only.
- `any_of`: for an either/or requirement. Any one of the listed names satisfies it, and `term` is then just the label shown in the report.

See `ats-and-scoring.md` for how to build the list.

Matching ignores case, treats spaces, hyphens and slashes alike (`front end`, `front-end`, `frontend`), accepts a plural `s`, and does not match inside longer words (`Java` does not match `JavaScript`).

## profile.json

The user's confirmed record. It is what makes the next run fast, and what `build_pdf.py --profile` checks numbers against.

```json
{
  "profile_version": 1,
  "updated": "2026-12-27",
  "stage": "experienced",
  "country": "United States",
  "target_roles": ["Senior Backend Engineer"],
  "contact": {
    "name": "Maya Okafor",
    "contacts": ["+1 (555) 013-2247", "maya.okafor@example.com", "Austin, TX"]
  },
  "confirmed_facts": [
    {
      "id": "F1",
      "claim": "Payment authorization p95 latency went from 420 ms to 180 ms",
      "where": "Ledgerline, Senior Software Engineer",
      "source": "interview answer",
      "status": "confirmed"
    },
    {
      "id": "F2",
      "claim": "The order pipeline processes 2 million events a day",
      "where": "Ledgerline, Senior Software Engineer",
      "source": "original resume",
      "status": "corrected"
    }
  ],
  "removed_claims": [
    { "claim": "Saved $1.2M a year in infrastructure costs", "reason": "User did not know the source of the figure." }
  ],
  "named_terms": ["Python 3", "ISO 27001"],
  "confirmed_skills": ["Go", "Python", "Kafka"],
  "skill_gaps": ["GraphQL"],
  "presentation_choices": ["Show years only for roles before 2015"],
  "history": {
    "experience": [
      {
        "title": "Senior Software Engineer", "employer": "Ledgerline", "location": "Austin, TX",
        "dates": "Mar 2022 – Present",
        "details": ["Everything the user told you about this role, one item per point, in their words"]
      }
    ],
    "education": [],
    "projects": [],
    "other": []
  }
}
```

| Field | Meaning |
| :-- | :-- |
| `confirmed_facts` | One entry per fact the user confirmed. `status` is `confirmed` (correct as shown) or `corrected` (the user gave the right value, which is what `claim` holds; the old wrong value is not recorded anywhere). Write the claim in the words the resume line uses, with the number exactly as it will appear |
| `removed_claims` | Claims the user did not confirm. Never use them and do not ask again |
| `named_terms` | Names that contain a number but are not claims: versions, standards, product names (`Python 3`, `ISO 27001`, `3D`, `24/7`). A number is cleared only where it sits inside that exact term |
| `confirmed_skills` | Skills the user said they have really used. Add to it whenever they confirm one, at the truth check or when asked about missing keywords |
| `skill_gaps` | Keywords from a posting that the user said they do not have, did not know about, or asked to add without having used |
| `presentation_choices` | Layout or wording choices the user made after being told the downside |
| `history` | The full material you collected, so a later run can pick different content for a different job without re-interviewing. The shape above is a suggestion; no script reads it. Keep every role, project and detail, including what did not fit this resume |

How numbers are matched:

- `40%` is confirmed only by a fact containing `40%`, not by `40 people`; `$1.2M` only by `$1.2M`.
- The fact must be about the same thing. At least one of the few words next to the number in the resume line must also be next to it in the fact, so `CGPA 8.2/10` does not clear `built 10 dashboards`. This is why the claim should use the resume line's wording. If the check reports a number as "confirmed only about something else" and the user did confirm it for this line, reword the claim to match what they confirmed; if they did not, take the number out.
- Number words count (`doubled`, `three`, `dozens`).
- Four-digit years and digits glued to letters (`S3`, `EC2`, `p95`) are ignored.
- The headline, summary, titles, subtitles, bullets and list items are scanned. The name and contact line, the date and location fields and the skills groups are not.

## cover.json

```json
{
  "type": "cover",
  "meta": { "country": "United Kingdom" },
  "header": { "name": "Daniel Whitmore", "contacts": ["+44 7700 900123", "daniel.whitmore@example.com", "Leeds, UK"] },
  "date": "27 December 2026",
  "recipient": ["Hiring Manager", "Northwind Outdoor Ltd", "Leeds"],
  "greeting": "Dear Hiring Manager,",
  "paragraphs": ["First paragraph.", "Second paragraph.", "Closing paragraph."],
  "closing": "Yours faithfully,",
  "signature": "Daniel Whitmore"
}
```

Use the same `header` as the resume so the two documents match. `recipient`, `date` and `signature` are optional; the signature defaults to the name.

## Commands and exit codes

Run these with the Python that has `reportlab` and `pypdf`.

```bash
# Read a resume the user gave you
python3 scripts/extract_text.py their_resume.pdf

# Check numbers against the profile (build_pdf.py --profile does this too)
python3 scripts/check_facts.py resume.json profile.json

# Build the resume
python3 scripts/build_pdf.py resume.json -o Maya_Okafor_Resume.pdf --profile profile.json

# Number the bullets, then score with one outcome rating per bullet
python3 scripts/score.py --resume resume.json --list-bullets
python3 scripts/score.py --pdf Maya_Okafor_Resume.pdf --resume resume.json \
    --keywords keywords.json --outcome-ratings 2,1,2,2,0,1 --md Resume_Report.md

# Build a cover letter
python3 scripts/build_pdf.py cover.json -o Maya_Okafor_Cover_Letter.pdf --type cover --profile profile.json
```

| Script | Code | Meaning | What to do |
| :-- | :-- | :-- | :-- |
| `build_pdf.py` | 0 | Built and fits | Continue |
| | 1 | The JSON is invalid | Fix the fields named in `errors` |
| | 2 | Built but too long | Cut content by about `overflow_lines` lines and rebuild |
| | 3 | `reportlab` cannot be loaded | Install it (see SKILL.md) |
| | 4 | Unconfirmed numbers | Confirm each with the user or remove it |
| `check_facts.py` | 0 / 2 | All confirmed / some unconfirmed | As for code 4 |
| `score.py` | 0 | Scored | Read `lost_points` |
| | 1 | Bad input, or the ratings do not match the number of bullets | Fix and rerun |
| | 3 | No PDF reader | Install `pypdf` |

`build_pdf.py` reports `pages`, `last_page_fill` (how full the last page is, 0 to 1), `text_scale` and `warnings`. It shrinks text slightly to fit (bullets never below 9.5 pt) and enlarges it slightly when a one-page resume is thin. It does not go further in either direction; fixing length beyond that is a content decision. Without `--profile` it builds but warns that no numbers were checked; always pass the profile for a resume the user will send.
