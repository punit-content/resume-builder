# Cover letters

Offer a cover letter only when a job was given. It follows the same rule as the resume: confirmed facts only. `build_pdf.py --type cover --profile profile.json` checks its numbers against the profile in the same way.

## What it is for

The resume lists what the user has done. The letter says why this job and this employer, and points the reader at the two or three things on the resume that matter most for it. It should add something, not repeat the resume in sentences.

## What to ask first

One short batch, if you do not already know:

1. Why do you want this job, or this company in particular?
2. Is there a name to address it to? (If not, "Dear Hiring Manager".)
3. Anything the employer should know that the resume does not show: relocation, availability, a referral, a reason for a career change?

If the user has no particular reason for wanting the company, do not invent enthusiasm or facts about the company. Write about the fit between their experience and the role.

## Structure

Three or four short paragraphs, 200 to 350 words, one page.

1. **Opening:** the role applied for, and the single strongest reason the user fits it. No "I am writing to apply for".
2. **Evidence:** one or two confirmed achievements that match the posting's main requirements, told with slightly more context than the resume bullet has room for. Use the posting's wording for the requirement.
3. **Why here:** the user's own reason for wanting this role or employer, in their words where possible. Leave this paragraph out if they gave no reason.
4. **Close:** availability or next step, and thanks. One or two sentences.

## Rules

- First person is right here. Plain, direct sentences.
- Every fact comes from the profile. No new numbers; if the user offers one, it goes through the fact check first.
- Do not state anything about the employer that is not in the posting or that the user did not tell you. Do not research and insert company news.
- No claims about personality ("I am a hard-working team player"). Show it through what was done.
- Do not apologise for missing requirements. If a gap needs addressing (a career change, a relocation), one honest sentence is enough.
- Match the resume: same header, same name, same spelling convention.

## Regional conventions

| Region | Greeting | Sign-off |
| :-- | :-- | :-- |
| US, Canada | Dear Ms. Patel, / Dear Hiring Manager, | Sincerely, |
| UK, Ireland, India, Australia | Dear Ms Patel, / Dear Hiring Manager, | Yours sincerely, (named person) / Yours faithfully, (no name) |
| Elsewhere | Dear [Name], / Dear Hiring Manager, | Kind regards, |

Write the date in the country's style: `December 27, 2026` for the US, `27 December 2026` elsewhere.

## Delivering it

Build the PDF from `cover.json` (see `data-format.md`) and name it `Firstname_Lastname_Cover_Letter.pdf`. Also paste the letter as plain text in the conversation, since many application forms have a text box instead of an upload.
