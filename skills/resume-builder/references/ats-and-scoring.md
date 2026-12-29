# ATS rules and scoring

## Contents

- [What an ATS does](#what-an-ats-does)
- [Layout rules](#layout-rules)
- [Building the keyword list](#building-the-keyword-list)
- [The score](#the-score)
- [Rating bullets for outcome](#rating-bullets-for-outcome)
- [Raising a score truthfully](#raising-a-score-truthfully)
- [What to tell the user about the score](#what-to-tell-the-user-about-the-score)

## What an ATS does

An applicant tracking system stores applications and lets recruiters search and filter them. It parses the resume into fields (name, contact, employers, titles, dates, education, skills), then recruiters search by keyword, filter on answers to screening questions, and read the resumes that come up. Some systems also rank candidates against the job description.

Two things follow:

- **Parsing has to work.** If the parser cannot read the file in order, the content is lost or scrambled no matter how good it is.
- **The words have to be there.** A recruiter searching for "Kubernetes" finds only resumes containing it.

There is no universal ATS score. Each vendor and each third-party checker has its own method, and many systems produce no score at all. The score here is this skill's own rubric, built on what parsing and searching need.

A human reads the resume in the end. Everything done for the ATS has to read well to a person too.

## Layout rules

`build_pdf.py` already applies these; they explain why the layout is what it is and what not to ask of it.

- One column. Columns, text boxes and tables get read in the wrong order.
- Real, selectable text. No images of text, no icons, no charts, no skill bars.
- Standard section headings, so the parser knows what each block is.
- Contact details in the body at the top, not in a page header or footer, which some parsers skip.
- Standard fonts, 9.5 to 11 pt body text, half-inch margins.
- Bullets drawn as small round shapes. No bullet character is written into the text, because with standard fonts some PDF readers hand it back as a control character.
- Dates in one consistent format with month and year.
- Web addresses shown as readable text.
- A PDF with a text layer. If an employer asks specifically for a Word file, tell the user this skill produces PDF only.
- File name `Firstname_Lastname_Resume.pdf`.

## Building the keyword list

Build `keywords.json` from the job posting before drafting, and do not adjust it afterwards to suit the resume. Its job is to represent what the employer asked for.

### From a job description

1. Read the whole posting. Separate **required** from **preferred** from **nice to have** using its own sections and wording ("must have", "required", "minimum" against "preferred", "a plus", "bonus").
2. Pull out 15 to 35 terms:
   - **Hard skills and tools:** languages, software, platforms, methods, standards ("Python", "Salesforce", "financial modelling", "ISO 27001").
   - **The job title.**
   - **Qualifications:** degrees, certifications, licences.
   - **Domain terms:** the industry or problem area ("payments", "clinical trials", "B2B SaaS").
   - **Soft skills the posting stresses by name**, at most three ("stakeholder management", "mentoring").
3. Give each a weight:
   - **3** for what the posting states as required.
   - **2** for what it states as preferred, for the job title, and for the main activities under responsibilities that are not also listed as requirements ("build dashboards", "present to stakeholders").
   - **1** for nice-to-haves, and for every soft skill wherever the posting lists it. Recruiters do not search on "communication", and the resume shows soft skills through what was done, so they should not decide the score.
4. Use the posting's own wording as the `term`. Add `aliases` only for other spellings of the same thing: the acronym or long form, a version of the name ("Postgres" for "PostgreSQL", "k8s" for "Kubernetes"), a verb form ("mentored" for "mentoring"). For the job title, the title without its level word is an acceptable alias ("Data Analyst" for "Junior Data Analyst").
5. Leave out filler that every posting has ("fast-paced environment", "self-starter", "passionate"), benefits, and company boilerplate.

An alias must mean the same thing. "AWS" is not an alias for "cloud"; "team" is not an alias for "leadership"; "content" is not an alias for "content strategy". Loose aliases inflate the score and tell the user they match when a recruiter's search would not find them.

### Either/or requirements

When the posting itself offers alternatives, use `any_of`, so that meeting the requirement one way is a full match:

| The posting says | Entry |
| :-- | :-- |
| "a BI tool such as Tableau or Power BI" | `{"term": "BI tool (Tableau or Power BI)", "any_of": ["Tableau", "Power BI"], "weight": 3}` |
| "degree in Statistics, Mathematics, Economics or a related field" | `{"term": "Degree field", "any_of": ["Statistics", "Mathematics", "Economics"], "weight": 3}` |
| "Bachelor's degree" | `{"term": "Bachelor's degree", "any_of": ["Bachelor", "B.Sc", "B.Tech", "BA", "BS", "B.Com", "BBA"], "weight": 3}` |

List only the alternatives the posting names, or for a degree level the standard names of that degree. If the posting also lists one of the alternatives separately ("Preferred: Tableau"), that is its own entry at its own weight.

### With no job description

Set `"source": "role profile"`. List the 15 to 25 skills, tools and qualifications that postings for this role at this level usually ask for, weighted by how often they are required. Show the user the main terms in plain language and ask whether they fit the jobs they are applying to. This list is a reasonable proxy and less precise than a real posting; say so in the final report.

### Checks before you save it

- Fewer than 12 terms makes a high score too easy; `score.py` warns about it. Short postings are the usual cause; add the role's standard requirements at weight 1 and tell the user you did.
- Every weight-3 term really is stated as required.
- No term appears twice under different names.
- The list would be the same if you had never seen the user's resume.

## The score

`score.py` gives a total out of 100.

| Part | Points | Measured how |
| :-- | --: | :-- |
| Keyword match | 50 | Weighted share of the keyword list found in the text of the finished PDF |
| Format and parsing | 25 | The PDF is read back the way a parser reads it |
| Writing quality | 25 | 15 from mechanical checks on every bullet, 10 from your outcome ratings |

**Format and parsing (25):**

| Check | Points |
| :-- | --: |
| Text can be extracted | 5 |
| Every line reads back exactly | 5 |
| Name, sections and entries read in the intended order | 3 |
| Within the page limit | 3 |
| Email and phone found at the top | 3 |
| Standard section headings; Education, Skills and Experience or Projects present | 3 |
| Dates in one consistent format | 2 |
| No unreadable characters; file under 1 MB | 1 |

**Writing quality, mechanical (15):**

| Check | Points |
| :-- | --: |
| Bullets open with an action verb, not "Responsible for", "Worked on", "Helped" (half credit for an opening word the script does not recognise) | 5 |
| Bullets are 8 to 32 words | 3 |
| No clichés, filler or first person | 3 |
| No opening verb used more than twice | 2 |
| One to six bullets per role or project | 2 |

**Writing quality, outcomes (10):** the average of your per-bullet ratings, below.

The report lists what cost points, largest first, and which matched keywords are not named in any bullet or in the summary.

Keywords are matched against all the text in the PDF, as a recruiter's search would be. A word that appears only inside an employer or project name still counts as a match, so check that each match the report shows reflects real experience and tell the user where it does not.

## Rating bullets for outcome

Run `score.py --resume resume.json --list-bullets` to get the numbered bullets, then give each a rating.

| Rating | Meaning | Example |
| :-- | :-- | :-- |
| 2 | Says what was done and gives a concrete result, or the scale of the work, that the user confirmed | Result in numbers: "Cut checkout response time from 900 ms to 400 ms by adding Redis caching". Result in words: "Implemented a CSV export that the support team uses for weekly reports". Scale: "Cleaned a returns dataset of about 50,000 rows in pandas, removing duplicates and fixing date formats" |
| 1 | Specific about what was done (tools, scope) but states no result and no scale | "Designed REST APIs in Node.js with JWT authentication and input validation" |
| 0 | A vague duty that could be on anyone's resume | "Worked on backend development tasks" |

Scale means how much: how many users, customers, rows, records, people, sessions, or how much money. A named tool or technique is not scale.

Rate the bullet as written, not the work behind it. When unsure between two ratings, give the lower. You are marking your own writing, and the user is relying on the number to decide whether the resume is ready.

A resume with no numbers at all can still score well: results stated in words earn a 2, and a resume of all 1s loses only five points here.

## Raising a score truthfully

Work down the report's list of lost points.

| What cost points | What to do |
| :-- | :-- |
| Missing keyword | Ask the user whether they have real experience with it. If yes, get one sentence on where they used it and write that into a bullet or the skills line. If no, leave it missing and record it in `skill_gaps` |
| Keyword present under a different name | Ask the user whether the posting's term is a fair name for what they did. If they agree, use the posting's wording. Do not relabel on your own; a new label is a new claim |
| Keyword not named in any bullet | Not a loss of points, but name the skill in a bullet where it was used if the user can say where |
| Weak opening verb | Rewrite the bullet to start with what the user did |
| Bullet too long or too short | Split, trim or merge |
| Low outcome ratings | Ask the user once what came of that piece of work. If they do not know, the bullet stays a 1; do not ask again |
| Non-standard heading | Rename the section to a standard title |
| Mixed date formats | Make them all `Mon YYYY – Mon YYYY` where the user knows the months. Where they do not, keep the true partial date and accept the lost point |
| Over the page limit | Cut content (see `writing-rules.md`) |
| Missing phone or email | Ask the user for it |

Never do any of these to move the number:

- Add a keyword the user has not confirmed.
- Remove or down-weight a keyword because it is missing.
- Add a loose alias so that something matches.
- Rate bullets higher on a second pass without changing them.
- Repeat a keyword to pad the count.
- Write a soft-skill word into a sentence where it does not belong, or drop or guess a date, to pick up a point.

## What to tell the user about the score

Say it in plain words, without the terms used in this file. For example:

> **Your score: 88 out of 100.** I check three things:
> - Does it use the words from the job ad? 40 out of 50
> - Can the software companies use to sort resumes read it properly? 25 out of 25
> - Is it clearly written? 23 out of 25
>
> I aim for 90. You're just under because the ad asks for two things you haven't done yet: a CRM tool and Adobe software. I've left those out because they wouldn't be true.

Cover these points:

- The total and the three parts, named as above.
- That 90 or more is the aim, and whether it was reached.
- If it was not reached, exactly why: which things the job asks for that they do not have. This is useful to them. It tells them how close a match this job is and what an interviewer will ask about.
- That this is your own check. Other checking websites and each company's software work in their own way and may show a different number.
- That the score is about the document, not their chances. A high score gets the resume read; the interview decides the rest.
