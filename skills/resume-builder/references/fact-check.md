# The fact check

The fact check is what makes this resume safe to hand to an employer. Every number and strong claim is shown to the user in one list before it is used, and only what they confirm survives.

## What goes on the list

Put an item on the list if a recruiter could ask "tell me more about that" and a wrong answer would embarrass the user.

**Always list:**

- Every number: percentages, counts, money, time saved, team sizes, user counts, volumes, rankings, grades and GPAs.
- Number words: doubled, halved, dozens, hundreds, "three teams".
- Superlatives and firsts: "first", "only", "top performer", "highest", "award-winning".
- Leadership and ownership claims: led, managed, owned, founded, "solely responsible", team size.
- Awards, certifications, publications, patents and anything with a date of issue.
- Job titles, employers, dates of employment, degrees and graduation dates, if you changed their wording or the original was ambiguous. Unchanged, unambiguous ones can be confirmed with a single line: "Titles, employers and dates are as on your current resume. All still correct?"

**Do not list:** plain descriptions of work with no number or strong claim ("Wrote unit tests for the billing service"). These came from the user and carry no figure to verify.

Include items from the user's original resume. Mark where each came from, so they can see which figures were theirs and which came out of the conversation.

The list holds what you intend to use. A figure the user already disowned while answering gap questions is not listed again; record it in `removed_claims` and note under the list that it has been dropped ("I've left out the 40% and the '10+ dashboards' as we discussed").

## Numbers you worked out

If you derived a number from figures the user gave ("800 ms to 300 ms" becomes "a 62% reduction"), show the working in the list and let the user confirm the derived figure. Prefer the raw figures over the derived percentage in the resume; they are easier to defend.

Never put a number on the list that you thought of yourself. If a bullet would be stronger with a figure and you have none, ask an open question during the gap questions, not here.

## How to present it

One list, numbered, in the order the items will appear in the resume. Keep each item to the claim itself, in plain words, and say in brackets where it came from. Call it a quick truth check when talking to the user.

> Before I write the final version, a quick truth check. An interviewer can ask you about anything on your resume, so I only want to include things you're sure of.
>
> For each line, tell me **yes** (it's right), **no** (and tell me the right one), or **not sure**. If you're not sure, I'll leave the number out and say it in words. That's completely fine.
>
> 1. Cut page load time from 4.2 s to 1.9 s (from your resume)
> 2. Led a team of 5 engineers (you told me)
> 3. Served 12,000 monthly users (from your resume)
> 4. Dean's List, 2023 and 2024 (from your resume)
>
> Short answers are fine, like: "1 yes, 2 yes, 3 not sure, 4 yes".

A reply of "all yes" is a valid confirmation. So is a reply that lists only the exceptions ("all fine except 3").

If you have a tool that shows clickable choices and the list is short (four items or fewer), you can ask each one with yes / no / not sure buttons. For longer lists the numbered message is quicker for the user.

## Reading the answers

| The user says | Treat as | What to do |
| :-- | :-- | :-- |
| "Correct", "yes", "all correct" | Confirmed | Record in `confirmed_facts` with status `confirmed` |
| "Wrong, it was 9,000" | Corrected | Use their value. Record with status `corrected` |
| "Don't know", "not sure", "can't remember" | Not confirmed | Remove the number. Record in `removed_claims` |
| "Probably", "I think so", "roughly", "something like that" | Not confirmed | Same as don't know |
| "About 9,000, I pulled it from the dashboard" | Confirmed as an approximation | Use it with "about" in the resume, and record it that way |
| No answer for that item | Not confirmed | Ask once more about unanswered items, then remove |
| "Just keep it, it sounds good" | Not confirmed | Explain once that they would have to defend it, then remove unless they then confirm it as true |

The difference between the fourth and fifth rows is whether the user stands behind the figure. A hedge is doubt about whether it is true. An approximation the user can source is a fact stated loosely. This only applies when the user offers the figure themselves. Never ask for a rough estimate to fill a gap; when they do not know, the line is written without a number.

## Rewriting a line that lost its number

Do not delete the bullet if the work was real. Rewrite it around what was done, how big the job was in words, and what changed.

| Before (number not confirmed) | After |
| :-- | :-- |
| Increased email open rates by 25% | Rewrote and tested newsletter subject lines, which the marketing manager adopted for the weekly send |
| Reduced deployment time by 70% | Replaced manual deployment steps with a scripted pipeline, so releases no longer needed a hand-off between teams |
| Managed a budget of $500K | Managed the annual training budget for the regional sales team |
| Trained 30+ new hires | Trained each new intake of support staff on the ticketing system |

Do not swap the number for a vague intensifier ("significantly", "dramatically", "greatly"). Those are claims too, and weaker ones. Say what changed.

## Presentation choices and false facts

Some requests change how true facts are shown. Others change the facts.

| Request | Kind | Response |
| :-- | :-- | :-- |
| Show years only, not months | Presentation | Say once that some recruiters read this as hiding a gap, then do it |
| Leave out a short or irrelevant job | Presentation | Say once that it leaves a gap in the dates they may be asked about, then do it |
| Leave out graduation year | Presentation | Do it |
| Put Projects above Experience | Presentation | Do it |
| Use the job title the employer used, plus a clarifying note ("Associate (Software Engineer)") | Presentation | Do it; the official title stays visible |
| Group short contracts under one "Freelance" heading | Presentation | Do it, with true dates |
| Change dates to close a gap | False fact | Decline. Offer years-only dates, or one line on what they did in the gap |
| Use a title they never held | False fact | Decline. Offer a summary line or bullets that show the level of the work |
| List a skill they have not used | False fact | Decline. Offer to list it as "currently learning" only if they are, or to leave it out and prepare an answer |
| Claim a degree in progress as completed | False fact | Decline. Offer "Expected May 2027" or "Coursework completed" |
| Turn a group result into a solo result | False fact | Decline. Offer wording that states their part in the group result |

When you decline, keep it to two sentences: what you cannot write and why it would hurt them, then the alternative. Record presentation choices in the profile under `presentation_choices`.

## Recording the result

After the check, update `profile.json`:

- `confirmed_facts`: one entry per confirmed or corrected item. Write `claim` in the words the resume line uses, with the number exactly as the resume will show it. The build check matches a number only against a fact about the same thing, so "CGPA 8.2/10" will not clear "built 10 dashboards". For a corrected item, `claim` holds the right value; the old wrong value is not recorded.
- `removed_claims`: every item that was not confirmed, with a short reason.
- `named_terms`: names with numbers in them that are not claims, such as `Python 3` or `ISO 27001`.
- `confirmed_skills`: skills the user has said they really used.

`build_pdf.py --profile` then refuses to build if the headline, summary, a title or a bullet holds a number that matches none of these. That check is a safety net for mistakes, not a substitute for asking: it does not read the skills lines, and it cannot see claims that carry no number. Entries go into the profile because the user confirmed them, never to make the check pass.

## Later changes

If the user asks for an edit after the fact check that introduces a new number or strong claim, confirm just that item in the same way before rebuilding. Wording changes that add no new claim need no check.
