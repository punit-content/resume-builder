# Regional rules

Ask which country the user is applying in, then apply the row that fits. These are general conventions. When a job posting or an employer's application form asks for something specific (a photo, a declaration, a set format, a page count), the employer's instruction wins; tell the user and follow it as far as this layout allows.

Two things do not change by country:

- **No photo.** This layout carries no images, because applicant tracking systems cannot read them and often mis-parse the text around them. Where a photo is customary, tell the user so they can decide whether to send a separate photo version to employers who ask.
- **The resume is written in English.** If the posting is in another language, tell the user the employer may expect an application in that language.

## Quick reference

| Region | Called | Paper | Length | Spelling | Personal details |
| :-- | :-- | :-- | :-- | :-- | :-- |
| United States | Resume | Letter | 1 page; 2 for 10+ years | American | City and state only. No date of birth, age, marital status, nationality or photo |
| Canada | Resume | Letter | 1 page; 2 for 10+ years | Canadian | Same as the US |
| India | Resume or CV | A4 | 1 page; 2 for 10+ years | Indian or British | City only. Date of birth, father's name, marital status, a declaration and a signature are not needed for most private-sector roles |
| United Kingdom, Ireland | CV | A4 | 1 page for students and freshers; experienced may choose 2 | British | City only. No date of birth, marital status or photo |
| Germany, Austria, Switzerland | CV (Lebenslauf) | A4 | Experienced may choose 2 | British or American, consistently | Date of birth, nationality and a photo are traditional but not required; many international employers do not expect them |
| France, Spain, Italy, Netherlands, Nordics and the rest of Europe | CV | A4 | Experienced may choose 2 | British or American, consistently | City only by default. A photo is common in some countries and not required |
| Australia, New Zealand | Resume or CV | A4 | Experienced may choose 2 | Australian or British | City only. No date of birth or photo. Work rights can be stated in one line |
| UAE, Saudi Arabia, Qatar and the Gulf | CV | A4 | 1 page; experienced may choose 2 | British or American, consistently | Nationality and visa status are commonly included; add them if the user wants |
| Singapore, Malaysia, Hong Kong | Resume or CV | A4 | 1 page; experienced may choose 2 | British | City only. Work pass or residency status can be stated in one line |
| Anywhere else | Either | A4 | 1 page; 2 for 10+ years | Ask the user | City only. Ask whether local employers expect anything more |

"Experienced may choose 2" means: where two pages is the norm, a user in the experienced stage with enough relevant, confirmed material may have two pages even with under ten years of experience. Ask them; do not assume. Students and freshers stay on one page everywhere.

Set `meta.country` in `resume.json` so the paper size is right, and `meta.page_limit` to the agreed length.

## Notes by region

### United States and Canada

- Phone with country code if applying from abroad; otherwise the national format is fine.
- Anti-discrimination practice means employers do not want age, date of birth, marital status, religion or a photo. Leave them out even if the user's old resume has them.
- If the user needs sponsorship or is already authorised to work, one short line is optional ("Authorized to work in the US"). Include it only if they ask or the posting requires it, and only if true.
- GPA is commonly shown by students and recent graduates when it is strong. Ask the user.

### India

- Phone with +91.
- Students and freshers usually show CGPA or percentage. Ask the user whether to show it.
- Campus placement cells sometimes require a fixed format, including school marks (10th and 12th) or a declaration. If the user says their college or the employer requires one, follow it as far as this layout allows and tell them where it differs.
- Government and public-sector applications often have their own forms. Tell the user this resume suits private-sector and multinational employers.
- Leave out date of birth, father's name, gender, marital status, religion, passport number, full postal address, "Declaration" and signature unless a stated requirement asks for them.

### United Kingdom and Ireland

- Call it a CV when talking to the user.
- Degree classification is normally shown (First, 2:1, 2:2). A-levels can be one line for students and freshers; drop them for experienced candidates.
- British spelling and date wording.
- Right to work can be stated in one line if relevant.

### Germany, Austria, Switzerland

- A traditional local CV includes a photo, date of birth and nationality, and may be signed and dated. None of these is legally required, and international companies and English-language tech roles commonly accept an English CV without them.
- Tell the user about the convention and ask what they want. Date of birth and nationality can be added as a short line under the contacts if they choose.
- If the posting is in German, a German-language application is usually expected; say so.

### Rest of Europe

- Do not use the Europass format unless the employer asks for it.
- Language skills matter more than in most regions. List languages with levels (CEFR levels such as B2 or C1 if the user knows theirs).
- Nationality or work permit status can be one line where relevant to the role.

### Australia and New Zealand

- Australian or British spelling.
- Two pages is normal for experienced candidates and three is not unusual, but this skill stops at two.
- State work rights in one line if the user is on a visa or applying from abroad.
- Referees are often requested later; do not list them unless asked.

### The Gulf

- Nationality and visa status (for example "UAE residence visa, transferable") are routinely included and help recruiters screen. Add a short line if the user wants.
- Date of birth and marital status appear on many local CVs but are not required; include only if the user asks.

### Singapore, Malaysia, Hong Kong

- Citizenship or work pass status in one line helps, since eligibility is checked early.
- Expected salary and notice period are sometimes requested in the application form; keep them off the resume itself.

## Spelling

Match the target country across the whole document, including the user's own bullets:

| American | British, Indian, Australian |
| :-- | :-- |
| organized, analyzed, optimized | organised, analysed, optimised |
| program (general) | programme (but computer program) |
| center, color, labor | centre, colour, labour |
| license (noun and verb) | licence (noun), license (verb) |

Canadian spelling mixes the two (colour, centre, but organize). Do not change the spelling of proper names, job titles as the employer wrote them, or product names.

## Adding a personal-details line

When the conventions and the user call for extra details (nationality, visa status, date of birth), add them as items in `header.contacts` after the location, for example `"Nationality: Indian"` or `"UAE residence visa (transferable)"`. Keep it to what the user asked for.
