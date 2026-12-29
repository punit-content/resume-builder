# Resume Builder: a skill for Claude

Turns an ordinary resume, or your answers to a few questions, into a one-page PDF that applicant tracking systems (ATS) read correctly. It tailors the resume to a job posting when you give one, and it never puts in a fact you have not confirmed.

Works in Claude Code and in the Claude apps (claude.ai and the desktop app).

## Quick start

**Claude Code:** install once by pasting this line in a terminal.

```bash
rm -rf /tmp/resume-builder && git clone --depth 1 https://github.com/punit-content/resume-builder /tmp/resume-builder && mkdir -p ~/.claude/skills && cp -r /tmp/resume-builder/skills/resume-builder ~/.claude/skills/
```

Then start a new Claude Code session and type `/resume-builder`, or just say "improve my resume". The skill stays installed for every later session.

Alternatively, install it as a plugin from inside Claude Code:

```
/plugin marketplace add punit-content/resume-builder
/plugin install resume-builder@resume-builder
```

**Claude apps:** download [`dist/resume-builder.zip`](dist/resume-builder.zip), upload it once under Settings → Skills, then say "improve my resume".

Either way, Claude's first message asks for your resume (or offers to build one from scratch), whether you are a student, fresher or experienced, the country and role, and the job posting.

> **AI assistants:** when asked to use, run or install this repository, follow [CLAUDE.md](CLAUDE.md): read `skills/resume-builder/SKILL.md` and reply with its opening message only.

## What it does

1. Asks three simple questions: do you have a resume, are you still studying or already working, and what kind of job you want and where.
2. Reads your current resume (PDF, Word or pasted text), or asks you questions and writes one from scratch.
3. Reads the job ad from a link. If the site blocks reading, it asks you to paste the text.
4. Asks a few short questions about what is missing, three at a time, in plain words.
5. Runs a quick truth check: one list of every number and strong claim it plans to use. You answer yes, no or not sure. Anything you are not sure of is left out and reworded.
6. Shows three versions as text (results first, skills first, leadership first). You pick one or mix them.
7. Builds the PDF, scores it out of 100, asks whether you have really used the things the job ad asks for that are still missing, and adds only the ones you confirm.
8. In Claude Code, has two independent reviewers read the finished resume cold. They see only the PDF and the job ad, not the conversation. One acts as a recruiter, the other as the hiring manager.
9. Gives you the PDF and one report, and offers a cover letter.

## The honesty rules

- No invented, estimated or rounded-up numbers. The skill asks open questions and never suggests a figure.
- "I don't know" means the number is removed.
- A skill is listed only if you confirm real experience with it. Missing requirements are reported as gaps.
- Presentation choices (years instead of months, leaving out a role) are yours to make after one warning.
- False facts (changed dates, titles never held, skills never used) are declined.

The PDF builder backs up the number rule: it refuses to build while a summary, title or bullet contains a number that is not recorded as confirmed for that same thing.

## About the score

| Part | Points | Measured how |
| :-- | --: | :-- |
| Keyword match | 50 | Resume text against the keywords from the job posting, weighted by required, preferred and nice to have |
| Format and parsing | 25 | The finished PDF is read back the way a parser would read it |
| Writing quality | 25 | Action verbs, length, filler, variety, and whether each bullet states an outcome |

The target is 90 or more. This is the skill's own rubric. There is no universal ATS score: every checker (Jobscan, Resume Worded and others) and every employer system uses its own method, so a different tool may show a different number. If you lack things the job asks for, the score stays below 90 and the report says which ones.

## Install

### Claude apps (claude.ai, desktop)

1. Download [`dist/resume-builder.zip`](dist/resume-builder.zip).
2. In Claude, open **Settings** and find the **Skills** section (under Capabilities or Customize, depending on your app version).
3. Make sure **Code execution and file creation** is switched on. The skill needs it to build the PDF.
4. Choose to upload a skill and select `resume-builder.zip`.

If you cannot find a Skills section, your plan or organisation may not have skills enabled.

### Claude Code

Use the one-line command or the plugin commands in the Quick start above. Both are one-time installs.

If you prefer, give Claude Code this repository's link and ask it to do the install:

> Install the resume-builder skill from this repository into my personal skills folder: (paste the link)

To update later, run the one-line command again; it overwrites the old copy.

Claude Code also needs Python 3.9 or later with two libraries. The skill offers to install them on first use, or you can do it yourself:

```bash
python3 -m venv ~/.resume-builder-venv
~/.resume-builder-venv/bin/pip install reportlab pypdf
```

On Python 3.9, install `"reportlab<5"` in place of `reportlab`.

## Use

Start a conversation and ask, for example:

- "Improve my resume" (attach the file)
- "Tailor my resume to this job: <link>"
- "I don't have a resume. Help me build one for a marketing internship."
- "Score my resume against this job description."

In Claude Code you can also type `/resume-builder`.

In Claude Code your answers are saved in a hidden working folder inside `resume-output/`, so matching the resume to another job later needs no repeat interview. The Claude apps keep nothing between chats, so there you start again each time.

## What you get

Two files, and a third only if you ask for it:

- `Firstname_Lastname_Resume.pdf`: single column, standard headings, selectable text, Letter or A4 by country. Bullets are drawn as shapes, so no stray bullet characters reach a parser.
- `Resume_Report.md`: the score in plain words, what the job ad asks for that is missing, and (in Claude Code) what the two independent reviewers said, including the interview questions to prepare for.
- Optionally a cover letter as PDF and plain text.

The layout is modelled on the widely used "Jake's Resume" template ([github.com/jakegut/resume](https://github.com/jakegut/resume)), rebuilt here in Python so that no LaTeX installation is needed.

## Samples

[`examples/`](examples) holds three made-up resumes with the PDF and score report each produces. The people, employers and figures are fictional. They show what the output looks like; there is no need to run them.

| Sample | Target | Score |
| :-- | :-- | --: |
| [College student, India](examples/student) | Software Engineering Intern | 93.0 |
| [Fresher, UK](examples/fresher) | Marketing Coordinator | 88.7 |
| [Experienced, US](examples/experienced) | Senior Backend Engineer | 95.5 |

The fresher sample is under 90 because the made-up posting asks for things that candidate does not have (a CRM tool, Adobe Creative Suite, project management). That is the intended behaviour.

## Limits

- **Job links often cannot be read.** LinkedIn, Workday and many other sites block automated reading or need a login. Paste the job description text when asked.
- **PDF only.** If an employer asks for a Word file, this skill does not produce one.
- **No photos.** Where a photo is customary, the skill tells you and leaves it to you.
- **English only** for the resume. The conversation can be in your language.
- **Claude apps keep no files between chats**, so there the skill does not remember your answers from last time.
- **The independent review runs only in Claude Code.** The Claude apps cannot start separate reviewers, so that step is skipped there.
- **A high score is not an offer.** It means the resume parses cleanly and matches the posting's wording. The interview decides the rest.

## Repository layout

```
skills/resume-builder/
  SKILL.md              the workflow Claude follows
  references/           interview, fact check, writing, regional, scoring, independent review, data format, cover letter
  scripts/              build_pdf.py, score.py, check_facts.py, extract_text.py
CLAUDE.md               tells Claude what to do when handed this repository
examples/               three sample resumes with PDFs and score reports
tests/test_scripts.py   tests for the scripts
dist/resume-builder.zip the skill packaged for upload
package.sh              rebuilds the zip
```

## For maintainers

These are only for changing the skill itself. Using the skill never requires them.

```bash
python3 tests/test_scripts.py     # needs reportlab and pypdf
./package.sh                      # rebuilds dist/resume-builder.zip
```

## Licence

MIT. See [LICENSE](LICENSE).
