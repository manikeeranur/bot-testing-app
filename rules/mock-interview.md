# Mock interview, one flow: website → login → app → interview

Run: `qa-bot astro <test|prod> /mock-interview --conditions=mock-interview.md` (add `--both` for mobile). In the app pick this file and "As the conditions file says".
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
One file for the whole journey, in the order a candidate goes through it:
1. Signed out, on the website (Astro, `/mock-interview`): kept short, 5 resume uploads and 5 setup forms (the last Continue opens the login box), then login. The app's `/apps/mock-interview` sends a signed-out visitor here.
2. Then the bot asks you to log in (the login box opens by itself in the Chrome window; OTP too). Every signed-in run asks again.
3. Signed in: from the website into the app (Next.js, `/apps/mock-interview`), every screen of the app.
4. The interview itself (test only): ONE weekly credit of the logged-in account per run; then Continue interview reopens it for free.
Both apps are on the same site on test and prod. On local they can run on different ports, so the sections that `open "/apps/mock-interview"` are for test / prod; the [local] section starts from the website's Start practising instead, which takes a signed-in user to the app on local too.
Starting the interview is the only write that is really sent (its `send "mock-interview"` step; `send` fails on prod). Everything else is answered by the bot on test / prod, so nothing else is submitted. On local nothing is blocked, so outside the [local] section no condition presses a Continue that would start an interview (signed in, Continue is pressed only on forms the code refuses).
How the code hands over: a guest's Continue keeps the chosen resume or the setup answers in this browser (IndexedDB "impacteers-mock-interview") and opens the login box; after login, /apps/mock-interview opens its upload box with that resume, or starts the interview with those answers.
The bot clears that saved setup before it asks you to log in (it empties the site's IndexedDB, local and session storage in the Chrome window, after the signed-out checks), so a "Before and after login" run never starts an interview or spends a credit by itself at login. Only the [test] / [local] sections that press Continue on a good form start one.
The bot's Chrome has a fake camera and microphone, so the interview's device check works without real ones.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [test] / [local] (the sections that really start an interview and use a credit).
How this file is laid out: real user journeys, typos, field-by-field checks and phone checks come first in each part (a believable person doing the whole task, the mistakes people really make, every field's good and bad input, the same on a phone); then the older rules and negatives. Signed in, nothing goes past choosing a resume or filling the setup: Continue there starts the interview (one weekly credit), so only the [test] and [local] sections press it on a good form.
The setup has three fields (Target role, Experience level, Skills to focus on) and the upload box one file input; there is no job-description field or dropdown in this flow. The website shows no field messages: a bad form just keeps Continue off. The app shows a message under each missing field once Continue is pressed, and it goes as soon as the field is fixed.
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png is not a resume; big-resume.pdf is over 5 MB; qa-resume.txt is a small TXT resume; resume.doc and resume (no extension) are refused types; exactly-5mb.pdf is the 5 MB limit itself).
Negative cases are in `## …: negative` sections or start with "(negative)".

What the report shows besides pass / fail:
- **Each screenshot** has a numbered box round everything a step checked (box 3 = step 3). Click a screenshot to step through all of them with ‹ › (or ← →); under each one: pass / fail, where, and every step in plain words.
- **API calls tab**: every API call with status and time in ms and seconds, grouped by endpoint, "Same call more than once", and a curl with Copy buttons. Responses are formatted, coloured JSON.
- **UI tab**: each `ui` step gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size.

Page: `/mock-interview`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only step 1 above; [signed in] sections are skipped.
- `Auth: signed in`: only steps 3 and 4; you log in first.
- `Auth: both`: the whole flow: signed out first, then it asks you to log in, then signed in.
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line; "As the conditions file says" in the app uses it.


# 1. Website, signed out (short: 5 uploads, 5 forms, then login)

## Upload your resume: 5 files [signed out]
1. A PDF is accepted and Continue turns on → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Ready to upload"; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 0
2. A DOCX is accepted → click "Upload your resume"; upload "resumes/Killivalavan_S.docx"; see "Killivalavan_S.docx"; not see "Upload your resume as a PDF, DOCX or TXT file."
3. A TXT resume is accepted → click "Upload your resume"; upload "files/qa-resume.txt"; see "qa-resume.txt"; not see "Upload your resume as a PDF, DOCX or TXT file."
4. (negative) A picture is refused and Continue stays off → click "Upload your resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1
5. (negative) A PDF over 5 MB is refused and Continue stays off → click "Upload your resume"; upload "files/big-resume.pdf"; see "Upload a resume that is 5 MB or smaller."; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1

## Start practising: 5 forms [signed out]
1. A filled form turns Continue on → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL, Excel" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 0
2. (negative) An empty form keeps Continue off → click "Start practising"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
3. (negative) No experience level keeps Continue off → click "Start practising"; type "Data Analyst" in "Target role"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
4. (negative) No skill keeps Continue off → click "Start practising"; type "Data Analyst" in "Target role"; click "1-2 years"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
5. Continue on a filled form opens the login box → click "Start practising"; type "Data Analyst" in "Target role"; click "3-5 years"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri"; see "Start your mock interview"; see "Your interview is ready — log in or create an account to start it."

# 3. Into the app, signed in

## Signed in: real user journeys [signed in]
What a signed-in candidate does, up to (never past) Continue: Continue on a good form starts the interview and uses a weekly credit.
1. A backend developer comes from the website, fills the setup and stops before Continue → click "Start practising"; url has "/apps/mock-interview"; click "Start from scratch"; type "Backend Developer" in "Target role"; click "3-5 years"; type "Java, Spring Boot, SQL" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 3; value "Target role" is "Backend Developer"; not see "Enter the role you're practising for."; not see "Choose your experience level."; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--sec"; see "Choose how to begin"
2. Start now on the banner opens the same setup form → open "/apps/mock-interview"; click "Start now"; see "Set up your mock interview"; see "Target role"
3. They pick a resume, change their mind and start from scratch; the form is empty → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Ready to upload"; click "Cancel"; click "Start from scratch"; see "Set up your mock interview"; value "Target role" is ""; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 0
4. Change resume swaps the chosen file → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; upload "files/qa-resume.txt"; see "qa-resume.txt"; not see "Manikandan_Resume.pdf"
5. The setup form says what each field is for → open "/apps/mock-interview"; click "Start from scratch"; see "Tell us a bit about yourself and the role you're practising for — we'll tailor the questions and the scorecard to match."; see "We'll match this to the right question bank."; see "Press Enter after each skill. Drives the question set."
6. The upload box says what files it takes → open "/apps/mock-interview"; click "Upload resume"; see "Click to upload"; see "or drag and drop"; see "PDF, DOCX or TXT, up to 5MB"
7. They look at History first, then go back to Practise → open "/apps/mock-interview"; click "History"; see "Your sessions"; click "Practise"; see "Choose how to begin"; see "Start from scratch"
8. Continue on an empty form, then filling every field, clears every message (Continue is not pressed again) → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; see "Choose your experience level."; see "Add at least one skill: type it and press Enter."; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; not see "Enter the role you're practising for."; not see "Choose your experience level."; not see "Add at least one skill: type it and press Enter."; see "Set up your mock interview"

## Signed in: real user typos [signed in]
1. A trailing comma adds just the one skill → open "/apps/mock-interview"; click "Start from scratch"; type "SQL," in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 1; count css "[aria-label='Remove SQL']" is 1
2. The comma key adds a skill, like Enter → open "/apps/mock-interview"; click "Start from scratch"; type "SQL" in "Skills to focus on"; press ","; count css "[aria-label='Remove SQL']" is 1; value "Skills to focus on" is ""
3. A misspelt skill is taken back with Backspace and typed again → open "/apps/mock-interview"; click "Start from scratch"; type "SQL, Exel" in "Skills to focus on"; press "Enter"; press "Backspace"; count css "[aria-label='Remove Exel']" is 0; count css "[aria-label='Remove SQL']" is 1; type "Excel" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove Excel']" is 1
4. Picking the wrong level, then the right one, keeps only the right one → open "/apps/mock-interview"; click "Start from scratch"; click "Fresher"; click "3-5 years"; count css "[aria-labelledby='mi-setup-title'] input[type='radio']:checked" is 1; count css "[aria-labelledby='mi-setup-title'] input[type='radio'][value='3-5 years']:checked" is 1
5. Spaces round a skill are trimmed → open "/apps/mock-interview"; click "Start from scratch"; type " Power BI " in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove Power BI']" is 1
6. A resume saved as plain text (resume.txt) is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "files/resume.txt"; see "resume.txt"; not see "Upload your resume as a PDF, DOCX or TXT file."
7. A resume whose name ends in capitals (.PDF) is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "files/UPPER-CASE.PDF"; see "UPPER-CASE.PDF"; not see "Upload your resume as a PDF, DOCX or TXT file."

## App · Every field, one by one [signed in]
Each field's good and bad input, with its message under the field. Continue is pressed only when another field is still missing, so the code refuses the form and no credit is used.
1. (negative) An empty role gets its message under the role only → open "/apps/mock-interview"; click "Start from scratch"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; not see "Choose your experience level."; not see "Add at least one skill: type it and press Enter."
2. The role message goes once a role with symbols is typed, and the role is kept as typed → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; type "C++ / .NET Developer" in "Target role"; not see "Enter the role you're practising for."; value "Target role" is "C++ / .NET Developer"
3. A role with an emoji counts as a role → open "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst 📊" in "Target role"; click css "button:has-text('Continue')" #-1; not see "Enter the role you're practising for."; see "Choose your experience level."; value "Target role" is "Data Analyst 📊"
4. A one-letter role counts as a role (the code has no minimum length) → open "/apps/mock-interview"; click "Start from scratch"; type "A" in "Target role"; click css "button:has-text('Continue')" #-1; not see "Enter the role you're practising for."; see "Choose your experience level."
5. A role of exactly 120 characters is kept whole → open "/apps/mock-interview"; click "Start from scratch"; type "Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst " in "Target role"; value "Target role" is "Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst "
6. (negative) A 121st character in the role is cut off → open "/apps/mock-interview"; click "Start from scratch"; type "Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst X" in "Target role"; value "Target role" is "Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst Senior Data Analyst "
7. The role hint is swapped for the message, and comes back once the role is filled → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; not see "We'll match this to the right question bank."; type "Data Analyst" in "Target role"; see "We'll match this to the right question bank."
8. No level is picked when the form opens → open "/apps/mock-interview"; click "Start from scratch"; count css "[aria-labelledby='mi-setup-title'] input[type='radio']:checked" is 0
9. (negative) Empty skills get their message; typing a skill (even before Enter) clears it → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Add at least one skill: type it and press Enter."; type "SQL" in "Skills to focus on"; not see "Add at least one skill: type it and press Enter."
10. Skills with symbols become one badge each → open "/apps/mock-interview"; click "Start from scratch"; type "C++, C#, Node.js" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 3; count css "[aria-label='Remove C++']" is 1; count css "[aria-label='Remove C#']" is 1; count css "[aria-label='Remove Node.js']" is 1
11. A skill with an emoji is kept → open "/apps/mock-interview"; click "Start from scratch"; type "Excel 📊" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove Excel 📊']" is 1
12. (negative) Enter in an empty skills box adds nothing → open "/apps/mock-interview"; click "Start from scratch"; type "" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 0
13. (negative) An empty PDF (0 bytes) is not refused by the page: only Continue (which starts the interview) would find out → open "/apps/mock-interview"; click "Upload resume"; upload "files/empty.pdf"; see "empty.pdf"; see "Ready to upload"
14. (negative) An empty DOCX (0 bytes) is not refused by the page either → open "/apps/mock-interview"; click "Upload resume"; upload "files/empty.docx"; see "empty.docx"; see "Ready to upload"
15. (negative) Plain text renamed to .pdf passes the page's check (it only looks at the name) → open "/apps/mock-interview"; click "Upload resume"; upload "files/text-renamed.pdf"; see "text-renamed.pdf"; not see "Upload your resume as a PDF, DOCX or TXT file."
16. (negative) A picture is refused with the type message → open "/apps/mock-interview"; click "Upload resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; not see "photo.png"

## Signed in: on a phone [mobile] [signed in]
1. From the website on a phone, Start practising goes to the app → click "Start practising"; url has "/apps/mock-interview"; see "Choose how to begin"
2. The tabs and both ways to begin fit on the phone → open "/apps/mock-interview"; see "Practise"; see "History"; see "Upload resume"; see "Start from scratch"
3. Filling the setup on a phone works, and Cancel goes back → open "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL, Excel" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 2; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--sec"; see "Choose how to begin"
4. A missing field's message shows on a phone → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; see "Choose your experience level."; see "Add at least one skill: type it and press Enter."
5. Uploading a resume on a phone shows it ready, and Cancel closes the box → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Ready to upload"; click "Cancel"; not see "PDF, DOCX or TXT, up to 5MB"
6. History on a phone → open "/apps/mock-interview"; click "History"; see "Your sessions"

## Website → app [signed in]
1. Signed in, Start practising goes to the app's mock interview → click "Start practising"; url has "/apps/mock-interview"; see "Practise with an AI"; see "Choose how to begin"
2. Signed in, Upload your resume goes to the app's mock interview → click "Upload your resume"; url has "/apps/mock-interview"; see "Choose how to begin"
3. No login box is asked for on the way → click "Start practising"; url has "/apps/mock-interview"; not see "Start your mock interview"; not see "Your interview is ready — log in or create an account to start it."
4. Back on the website, the app's login is kept → open "/mock-interview"; click "Start practising"; url has "/apps/mock-interview"

## App · Practise tab [signed in]
1. The banner is shown → open "/apps/mock-interview"; see "Practise with an AI"; see "interviewer"; see "Real questions, instant AI feedback."; see "Start now"
2. Practise and History tabs are there → open "/apps/mock-interview"; see "Practise"; see "History"
3. Both ways to begin are offered → open "/apps/mock-interview"; see "Choose how to begin"; see "Fastest setup"; see "Upload your resume"; see "Questions come from your own roles, projects and last company."; see "No resume needed"; see "Start from scratch"; see "Tell us your target role and experience — we'll match the right questions."
4. The weekly credits are shown → open "/apps/mock-interview"; see "weekly"
5. No broken values → open "/apps/mock-interview"; not see "undefined"; not see "NaN"; not see "[object Object]"

## App · Upload resume [signed in]
1. Upload resume opens the upload box → open "/apps/mock-interview"; click "Upload resume"; see "We'll use this to personalise your AI interview questions and recommended rounds."; see "PDF, DOCX or TXT, up to 5MB"; see "Cancel"
2. A file that is not a resume type is refused → open "/apps/mock-interview"; click "Upload resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."
3. A PDF is ready to upload (Continue is not pressed) → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; not see "Upload your resume as a PDF, DOCX or TXT file."
4. A DOCX is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Killivalavan_S.docx"; not see "Upload your resume as a PDF, DOCX or TXT file."
5. Cancel closes the upload box → open "/apps/mock-interview"; click "Upload resume"; see "PDF, DOCX or TXT, up to 5MB"; click "Cancel"; not see "PDF, DOCX or TXT, up to 5MB"

## App · Start from scratch [signed in]
1. Start from scratch opens the setup form → open "/apps/mock-interview"; click "Start from scratch"; see "Set up your mock interview"; see "Target role"; see "Experience level"; see "Skills to focus on"
2. The four experience levels are offered → open "/apps/mock-interview"; click "Start from scratch"; see "Fresher"; see "1-2 years"; see "3-5 years"; see "5+ years"
3. Continue on an empty form names every missing field → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; see "Choose your experience level."; see "Add at least one skill: type it and press Enter."
4. A skill is added with Enter → open "/apps/mock-interview"; click "Start from scratch"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove SQL']" is 1
5. The same skill twice is added once → open "/apps/mock-interview"; click "Start from scratch"; type "SQL" in "Skills to focus on"; press "Enter"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove SQL']" is 1
6. A skill can be removed → open "/apps/mock-interview"; click "Start from scratch"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-label='Remove SQL']"; count css "[aria-label='Remove SQL']" is 0
7. Filling the role clears its message → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; type "Data Analyst" in "Target role"; click css "button:has-text('Continue')" #-1; not see "Enter the role you're practising for."
8. Cancel closes the setup form → open "/apps/mock-interview"; click "Start from scratch"; see "Set up your mock interview"; click css "[aria-label='Cancel']"; not see "Set up your mock interview"
9. Each experience level can be picked: Fresher → open "/apps/mock-interview"; click "Start from scratch"; click "Fresher"; count css "[aria-labelledby='mi-setup-title'] input[type='radio'][value='Fresher']:checked" is 1
10. Each experience level can be picked: 1-2 years → open "/apps/mock-interview"; click "Start from scratch"; click "1-2 years"; count css "[aria-labelledby='mi-setup-title'] input[type='radio'][value='1-2 years']:checked" is 1; count css "[aria-labelledby='mi-setup-title'] input[type='radio']:checked" is 1
11. Each experience level can be picked: 3-5 years → open "/apps/mock-interview"; click "Start from scratch"; click "3-5 years"; count css "[aria-labelledby='mi-setup-title'] input[type='radio'][value='3-5 years']:checked" is 1
12. Each experience level can be picked: 5+ years → open "/apps/mock-interview"; click "Start from scratch"; click "5+ years"; count css "[aria-labelledby='mi-setup-title'] input[type='radio'][value='5+ years']:checked" is 1
13. Picking a level clears its message → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; see "Choose your experience level."; click "3-5 years"; not see "Choose your experience level."
14. Comma-separated skills become one badge each → open "/apps/mock-interview"; click "Start from scratch"; type "SQL, Excel, Python" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 3
15. 30 skills (MAX_SKILLS) are all added and the skills field turns off → open "/apps/mock-interview"; click "Start from scratch"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 30; count css "input[placeholder='Type a skill and press Enter, e.g. SQL']:disabled" is 1
16. Removing a skill at 30 turns the skills field back on → open "/apps/mock-interview"; click "Start from scratch"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30" in "Skills to focus on"; press "Enter"; click css "[aria-label='Remove S30']"; count css "input[placeholder='Type a skill and press Enter, e.g. SQL']:disabled" is 0

## App · Start from scratch: negative [signed in]
Continue here is pressed only on forms the code refuses (it returns before any call), so no credit is used.
1. (negative) A role of only spaces is missing → open "/apps/mock-interview"; click "Start from scratch"; type "     " in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "button:has-text('Continue')" #-1; see "Enter the role you're practising for."; not see "Choose your experience level."; not see "Add at least one skill: type it and press Enter."; see "Set up your mock interview"
2. (negative) Skills of only spaces and commas add no badge and are missing → open "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; click "Fresher"; type " ,  , ,  " in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 0; click css "button:has-text('Continue')" #-1; see "Add at least one skill: type it and press Enter."; not see "Enter the role you're practising for."; see "Set up your mock interview"
3. (negative) No experience level is missing → open "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; type "SQL" in "Skills to focus on"; press "Enter"; click css "button:has-text('Continue')" #-1; see "Choose your experience level."; not see "Enter the role you're practising for."; see "Set up your mock interview"
4. (negative) A 31st skill is not added: only the first 30 are kept → open "/apps/mock-interview"; click "Start from scratch"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30, S31" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 30; count css "[aria-label='Remove S31']" is 0; count css "input[placeholder='Type a skill and press Enter, e.g. SQL']:disabled" is 1
5. (negative) The same skill in another letter case is added once → open "/apps/mock-interview"; click "Start from scratch"; type "SQL, sql, Sql" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 1
6. (negative) Escape shuts the setup form and stays on the app → open "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; press "Escape"; not see "Set up your mock interview"; url has "/apps/mock-interview"; see "Choose how to begin"; not see "Building your report"
7. (negative) The Cancel button in the footer shuts it and stays on the app → open "/apps/mock-interview"; click "Start from scratch"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--sec"; not see "Set up your mock interview"; url has "/apps/mock-interview"; see "Choose how to begin"
8. (negative) Opening it again starts empty → open "/apps/mock-interview"; click "Start from scratch"; type "SQL" in "Skills to focus on"; press "Enter"; press "Escape"; click "Start from scratch"; count css "[aria-label='Remove SQL']" is 0; value "Target role" is ""

## App · Upload resume: more [signed in]
Continue is never pressed here (it would start the interview).
1. A TXT resume is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "files/qa-resume.txt"; see "qa-resume.txt"; see "Ready to upload"; not see "Upload your resume as a PDF, DOCX or TXT file."
2. A PDF of exactly 5 MB is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "files/exactly-5mb.pdf"; see "exactly-5mb.pdf"; not see "Upload a resume that is 5 MB or smaller."
3. A good file after a wrong one clears the message → open "/apps/mock-interview"; click "Upload resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; not see "Upload your resume as a PDF, DOCX or TXT file."

## App · Upload resume: negative [signed in]
1. (negative) A legacy Word .doc is refused → open "/apps/mock-interview"; click "Upload resume"; upload "files/resume.doc"; see "Upload your resume as a PDF, DOCX or TXT file."; not see "resume.doc"
2. (negative) A file with no extension is refused → open "/apps/mock-interview"; click "Upload resume"; upload "files/resume"; see "Upload your resume as a PDF, DOCX or TXT file."
3. (negative) A picture over 5 MB gets the type message (type is checked first) → open "/apps/mock-interview"; click "Upload resume"; upload "files/big-photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; not see "Upload a resume that is 5 MB or smaller."
4. (negative) A PDF over 5 MB is refused and not shown as ready → open "/apps/mock-interview"; click "Upload resume"; upload "files/big-resume.pdf"; see "Upload a resume that is 5 MB or smaller."; not see "big-resume.pdf"
5. (negative) Escape shuts the upload box and stays on the app → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; press "Escape"; not see "PDF, DOCX or TXT, up to 5MB"; not see "Manikandan_Resume.pdf"; url has "/apps/mock-interview"; see "Choose how to begin"
6. (negative) Close (X) shuts the upload box and stays on the app → open "/apps/mock-interview"; click "Upload resume"; click css "[aria-labelledby='mi-upload-title'] [aria-label='Close']"; not see "PDF, DOCX or TXT, up to 5MB"; url has "/apps/mock-interview"; see "Choose how to begin"

## App · History tab [signed in]
1. History lists past sessions or says there are none → open "/apps/mock-interview"; click "History"; see "Your sessions"; see "Scores from your recent mock interviews"; not see "We couldn't load your interviews"
2. History shows a count, or the empty message → open "/apps/mock-interview"; click "History"; wait 2s; not see "Loading your interviews"; not see "undefined"

## App · API [desktop] [signed in]
1. The page's calls answer without errors → open "/apps/mock-interview"; wait 3s; api "mock" status 200
2. No call is made twice on load → open "/apps/mock-interview"; wait 3s; api "mock" at most 1 time
3. The calls answer in under 3 s → open "/apps/mock-interview"; wait 3s; api "mock" under 3s

# 4. The interview (test only, one credit): ready screen → room and AI questions → building the report → report

## Interview [desktop] [signed in] [test]
The whole interview, screen by screen, as the hosted interview (ai_mock_interview_web) and the app's code run it. Condition 1 uses ONE weekly credit of the logged-in account; 2–4 go on with that same interview (no more credit). Runs only on test, in this order: once Start Interview is pressed in the frame (3), the link can't be reopened.
The bot's camera and microphone are fake (a test picture and a beep), so the AI hears no real answers: its questions show as captions, and the report may say there wasn't enough conversation to score.
1. From the website, a filled setup starts the interview: the "ready for your interview?" screen → click "Start practising"; url has "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "label:has([aria-label^='I agree'])" if there; send "mock-interview"; click css "button:has-text('Continue')" #-1; wait 45s; count css "[role='dialog'][aria-label='Mock interview'] iframe" is 1; api "mock-interview/sessions" status 200; see "ready for your interview?"; see "Camera and microphone permissions are required."; see "The interview takes about 30 minutes."; see "You cannot pause once the interview starts."; see "Start Interview"; ui "Interview: ready screen" css "[role='dialog'][aria-label='Mock interview']"; click "Close"; see "Your interview is still open"; see "Continue interview"
2. Continue interview reopens the same interview (no credit) → open "/apps/mock-interview"; see "Your interview is still open"; click "Continue interview"; wait 15s; count css "[role='dialog'][aria-label='Mock interview'] iframe" is 1; see "ready for your interview?"; ui "Interview: reopened" css "[role='dialog'][aria-label='Mock interview']"
3. Start Interview opens the room, the AI asks its questions, End Interview builds the report → open "/apps/mock-interview"; click "Continue interview"; wait 15s; click "Start Interview"; wait 15s; click "Start Interview" if there; wait 45s; see "End Interview"; see "Time left"; ui "Interview room: first question" css "[role='dialog'][aria-label='Mock interview']"; wait 45s; ui "Interview room: next question" css "[role='dialog'][aria-label='Mock interview']"; click "End Interview"; wait 10s; see "Building your report"; see "Reviewing your answers"; see "Scoring hard & soft skills"; ui "Building your report" around "Building your report"; wait 120s; see "Interview report"; see "Back to Mock Interview"; ui "Report" around "Interview report"
4. The finished interview is in History and its report opens → open "/apps/mock-interview"; click "History"; wait 3s; see "Mock interview"; click "View report" #1; see "Interview report"; see "Back to Mock Interview"; not see "We couldn't load this report."; ui "Report from History" around "Interview report"


## Signed in: really starting an interview [desktop] [signed in] [local]
Runs only on local, where nothing is blocked: conditions 1 and 2 each really start one interview and use ONE weekly credit of the logged-in account. They start from the website's Start practising (signed in it goes to the app, on local too), never press Start Interview in the frame, and close it; 3 reopens it for free.
1. Upload resume, then Continue, starts an interview from that resume and opens it → click "Start practising"; url has "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Ready to upload"; click css "label:has([aria-label^='I agree'])" if there; send "mock-interview"; click css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri"; wait 45s; count css "[role='dialog'][aria-label='Mock interview'] iframe" is 1; click "Close"; see "Your interview is still open"; see "Continue interview"
2. Start from scratch, then Continue, starts an interview from the setup and opens it → click "Start practising"; url has "/apps/mock-interview"; click "Start from scratch"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL, Excel" in "Skills to focus on"; press "Enter"; click css "label:has([aria-label^='I agree'])" if there; send "mock-interview"; click css "button:has-text('Continue')" #-1; wait 45s; count css "[role='dialog'][aria-label='Mock interview'] iframe" is 1; click "Close"; see "Your interview is still open"
3. Continue interview reopens the open interview without another credit → click "Start practising"; url has "/apps/mock-interview"; see "Your interview is still open"; click "Continue interview"; wait 15s; count css "[role='dialog'][aria-label='Mock interview'] iframe" is 1; click "Close"

# UI (UI tab)

## Website · UI [desktop] [signed in]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab).
1. Hero → ui "Hero" css "section.mi-hero"
2. Feature cards → ui "Features" around "Everything you need to interview with confidence"
3. Testimonials → ui "Testimonials" around "Hear from candidates who practised with us"
4. Three steps → ui "Steps" around "Your interview preparation in 3 simple steps"
5. FAQ → ui "FAQ" around "Frequently Asked Questions"

## Website · UI boxes [desktop] [signed in]
1. Upload box → click "Upload your resume"; ui "Upload box" css "[aria-labelledby='mi-upload-title']"
2. Upload box with an error → click "Upload your resume"; upload "files/photo.png"; ui "Upload error" css "[aria-labelledby='mi-upload-title']"
3. Setup box → click "Start practising"; ui "Setup box" css "[aria-labelledby='mi-setup-title']"
4. Login box after Continue → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri"; see "Start your mock interview"; ui "Login box" css "[role='dialog']" #-1

## Website · UI [mobile] [signed in]
1. Hero → ui "Hero (mobile)" css "section.mi-hero"

## Website · UI boxes [mobile] [signed in]
1. Setup box → click "Start practising"; ui "Setup box (mobile)" css "[aria-labelledby='mi-setup-title']"

## App · UI [desktop] [signed in]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Page header → open "/apps/mock-interview"; ui "Header" around "Mock Interview"
2. Banner → open "/apps/mock-interview"; ui "Banner" around "Real questions, instant AI feedback."
3. Upload resume card → open "/apps/mock-interview"; ui "Upload card" around "Fastest setup"
4. Start from scratch card → open "/apps/mock-interview"; ui "Scratch card" around "No resume needed"
5. Upload box → open "/apps/mock-interview"; click "Upload resume"; see "PDF, DOCX or TXT, up to 5MB"; ui "Upload box" css "[role='dialog'], .mi-modal"
6. Upload box with an error → open "/apps/mock-interview"; click "Upload resume"; upload "files/photo.png"; ui "Upload error" css "[role='dialog'], .mi-modal"
7. Setup form → open "/apps/mock-interview"; click "Start from scratch"; ui "Setup form" css "[role='dialog'], .mi-modal"
8. Setup form with every message → open "/apps/mock-interview"; click "Start from scratch"; click css "button:has-text('Continue')" #-1; ui "Setup form (errors)" css "[role='dialog'], .mi-modal"
9. History tab → open "/apps/mock-interview"; click "History"; ui "History" around "Your sessions"

## App · UI [mobile] [signed in]
1. Banner → open "/apps/mock-interview"; ui "Banner (mobile)" around "Real questions, instant AI feedback."
2. Upload resume card → open "/apps/mock-interview"; ui "Upload card (mobile)" around "Fastest setup"
3. Bottom menu bar → open "/apps/mock-interview"; ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. The hand-over: Continue as a guest, log in in that login box, and /apps/mock-interview opens its upload box with the same resume (or starts the interview with the setup answers: uses a credit). The bot logs in before its signed-in checks, so it can't log in in the middle of this one.
2. A scored report (Overall score, Skill scores, At a glance, What's working / What to improve, question-by-question review, transcript): it needs real spoken answers, and the bot's microphone only beeps. The bot checks the report opens; read the scores by hand after a real interview.
3. No credits left: "You've used N of M interviews this week" (needs an account with no credits left)
4. A real link that is completed ("This interview link has already been completed.") or already started ("This interview link has already been used and cannot be resumed."), or rejected by the API ("This interview link is invalid." / "This interview link has expired."): it needs a token signed by the API, and making one uses a credit. The bot checks only junk / expired-looking / missing tokens (Hosted interview link: negative).
5. A resume the API can't read (empty or scanned PDF): the file passes the page's checks and the error only comes back from Continue, which starts the interview (uses a credit).
6. The terms box ("I agree to Impacteers's Terms of Use and Privacy Policy" and "Please agree to the Terms of Use and Privacy Policy to continue.") shows only for an account that didn't accept the terms at sign-up.
7. "Resume on your profile" with "or upload another one" shows only for an account with a PDF, DOCX or TXT resume on My Profile.
8. History with more than 5 interviews ("Show all N" / "Show less"), the "Best N%" badge, and the "Incomplete" / "Report processing" badges need an account with that history.
9. No credits left: "You've exhausted your weekly interview credits" in the setup and upload boxes (Continue off) needs an account with no credits left.
10. Dragging a file onto "Click to upload or drag and drop": the bot picks files, it can't drag them from the desktop.
