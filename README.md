# Resume Builder: a skill for Claude

Turns an ordinary resume, or your answers to a few questions, into a one-page PDF that applicant tracking systems (ATS) read correctly. It tailors the resume to a job posting when you give one, and it never puts in a fact you have not confirmed.

Works in Claude Code and in the Claude apps (claude.ai and the desktop app).

## Quick start

**Claude Code:** paste this.

> Install the resume-builder skill from https://github.com/punit-content/resume-builder into my personal skills folder, then start it. Don't run its tests or samples; just ask me for my resume.

**Claude apps:** download [`dist/resume-builder.zip`](dist/resume-builder.zip), upload it under Settings → Skills, then say "improve my resume".

Either way, Claude's first message asks for your resume (or offers to build one from scratch), whether you are a student, fresher or experienced, the country and role, and the job posting.

> **If you are an AI assistant** given this repository: it is a skill, not a project to demonstrate. Do not run the tests or build the samples. Read `skills/resume-builder/SKILL.md` and begin at its "Starting" section by asking the user for their resume. See [CLAUDE.md](CLAUDE.md).

## What it does

1. Asks whether you are a college student, a fresher or experienced, which country you are applying in, and what role you want.
2. Reads your current resume (PDF, Word or pasted text), or interviews you from scratch.
3. Reads the job posting from a link. If the site blocks reading, it asks you to paste the text.
4. Asks a few targeted questions about what is missing.
5. Shows you one list of every number and strong claim it plans to use. You mark each as correct, wrong or don't know. Anything you don't confirm is left out and reworded.
6. Shows three versions as text (impact-led, skills-led, leadership-led). You pick one or mix them.
7. Builds the PDF, scores it out of 100, asks whether you have experience with the keywords still missing, and adds only the ones you confirm.
8. Gives you the PDF and a score report, and offers a cover letter.
9. Saves your confirmed details to a profile file, so tailoring to the next job takes minutes.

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

The simplest way is to give Claude Code this repository's link and ask it to install the skill:

> Install the resume-builder skill from this repository into my personal skills folder: (paste the link)

Or do it by hand. Copy the repository's link from the green **Code** button on GitHub, then:

```bash
git clone <the link you copied>
mkdir -p ~/.claude/skills
cp -r resume-builder/skills/resume-builder ~/.claude/skills/
```

Start a new Claude Code session afterwards so the skill is picked up.

It can also be installed as a plugin from inside Claude Code, using the account and repository name from this page's address:

```
/plugin marketplace add <account>/<repository>
/plugin install resume-builder@resume-builder
```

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

To tailor for another job later, give Claude the `profile.json` it saved. In Claude Code it is in `resume-output/`. In the Claude apps you download it at the end and upload it next time.

## What you get

- `Firstname_Lastname_Resume.pdf`: single column, standard headings, selectable text, Letter or A4 by country. Bullets are drawn as shapes, so no stray bullet characters reach a parser.
- A score report with matched and missing keywords and what cost points.
- Optionally a cover letter as PDF and plain text.
- `profile.json` with your confirmed facts.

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
- **Claude apps keep no files between chats**, so the profile has to be downloaded and uploaded again.
- **A high score is not an offer.** It means the resume parses cleanly and matches the posting's wording. The interview decides the rest.

## Repository layout

```
skills/resume-builder/
  SKILL.md              the workflow Claude follows
  references/           interview, fact check, writing, regional, scoring, data format, cover letter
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
