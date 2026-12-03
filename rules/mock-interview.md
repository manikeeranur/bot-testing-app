# Mock interview, one flow: website → login → app → interview

Run: `qa-bot astro <test|prod> /mock-interview --conditions=mock-interview.md` (add `--both` for mobile). In the app pick this file and "As the conditions file says".
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
One file for the whole journey, in the order a candidate goes through it:
1. Signed out, on the website (Astro, `/mock-interview`): the landing, "Upload your resume" and "Start practising", and Continue, which opens the login box. The app's `/apps/mock-interview` sends a signed-out visitor here.
2. Then the bot asks you to log in (the login box opens by itself in the Chrome window; OTP too). Every signed-in run asks again.
3. Signed in: from the website into the app (Next.js, `/apps/mock-interview`), every screen of the app.
4. The interview itself (test only): ONE weekly credit of the logged-in account per run; then Continue interview reopens it for free.
Both apps are on the same site on test and prod. On local they run on different ports, so this file is for test / prod.
Starting the interview is the only write that is really sent (its `send "mock-interview"` step; `send` fails on prod). Everything else is answered by the bot on test / prod, so nothing else is submitted.
How the code hands over: a guest's Continue keeps the chosen resume or the setup answers in this browser (IndexedDB "impacteers-mock-interview") and opens the login box; after login, /apps/mock-interview opens its upload box with that resume, or starts the interview with those answers.
The bot's Chrome has a fake camera and microphone, so the interview's device check works without real ones.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [test].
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


# 1. Website, signed out

## Website · Landing
1. The hero is shown with both ways to begin → see "Meet your AI interviewer"; see "Your next practise session starts here."; see "Upload your resume"; see "Start practising"
2. The hero tags are shown → see "Voice-based"; see "25–30 minutes"; see "Personalised feedback"
3. Every section is there → see "Everything you need to interview with confidence"; see "Hear from candidates who practised with us"; see "Your interview preparation in 3 simple steps"; see "Frequently Asked Questions"
4. The sections are in order → order "Everything you need to interview with confidence" before "Hear from candidates who practised with us"; order "Your interview preparation in 3 simple steps" before "Frequently Asked Questions"
5. The three features are listed → see "Practise interviews based on your resume"; see "Prepare for your target role"; see "Know your strengths. Improve your weaknesses."
6. The three steps are listed → see "Choose how you want to practise"; see "Verify and get started"; see "Practise. Get feedback. Improve."
7. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## Website · Upload your resume [signed out]
1. Upload your resume opens the upload box → click "Upload your resume"; see "We'll use this to personalise your AI interview questions and recommended rounds."; see "PDF, DOCX or TXT, up to 5MB"; see "Click to upload"
2. Continue waits for a file → click "Upload your resume"; count css "[aria-labelledby='mi-upload-title'] button[type='submit']:disabled, [aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1
3. A file that is not a resume type is refused → click "Upload your resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."
4. A file over 5 MB is refused → click "Upload your resume"; upload "files/big-resume.pdf"; see "Upload a resume that is 5 MB or smaller."
5. A PDF is accepted and shows its name → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; not see "Upload your resume as a PDF, DOCX or TXT file."
6. A DOCX is accepted → click "Upload your resume"; upload "resumes/Killivalavan_S.docx"; see "Killivalavan_S.docx"; not see "Upload your resume as a PDF, DOCX or TXT file."
7. Continue with a resume opens the login box → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; click css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri"; see "Start your mock interview"; see "Your interview is ready — log in or create an account to start it."
8. Close shuts the upload box → click "Upload your resume"; see "Click to upload"; click css "[aria-labelledby='mi-upload-title'] [aria-label='Close']"; not see "Click to upload"
9. Cancel shuts the upload box → click "Upload your resume"; see "Click to upload"; click css "[aria-labelledby='mi-upload-title'] .mi-mbtn--sec"; not see "Click to upload"

## Website · Start practising [signed out]
1. Start practising opens the setup box → click "Start practising"; see "Set up your mock interview"; see "Tell us the role you're practising for — we'll tailor the questions and the scorecard to match."; see "Target role"; see "Experience level"; see "Skills to focus on"
2. The four experience levels are offered → click "Start practising"; see "Fresher"; see "1-2 years"; see "3-5 years"; see "5+ years"
3. Continue stays off on an empty form → click "Start practising"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
4. A skill is added with Enter → click "Start practising"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove SQL']" is 1
5. The same skill twice is added once → click "Start practising"; type "SQL" in "Skills to focus on"; press "Enter"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove SQL']" is 1
6. "SQL, Excel" adds both → click "Start practising"; type "SQL, Excel" in "Skills to focus on"; press "Enter"; count css "[aria-label='Remove SQL']" is 1; count css "[aria-label='Remove Excel']" is 1
7. A skill can be removed → click "Start practising"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-label='Remove SQL']"; count css "[aria-label='Remove SQL']" is 0
8. A filled form turns Continue on → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 0
9. Continue on a filled form opens the login box → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri"; see "Start your mock interview"; see "Your interview is ready — log in or create an account to start it."
10. Escape closes the setup box → click "Start practising"; see "Set up your mock interview"; press "Escape"; not see "Set up your mock interview"
11. Cancel closes the setup box → click "Start practising"; see "Set up your mock interview"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--sec"; not see "Set up your mock interview"
12. No terms box on the website (it is asked on /apps/mock-interview) → click "Start practising"; not see "Terms of Use"
13. Each experience level can be picked: Fresher → click "Start practising"; click "Fresher"; count css "input[name='mi-level'][value='Fresher']:checked" is 1
14. Each experience level can be picked: 1-2 years → click "Start practising"; click "1-2 years"; count css "input[name='mi-level'][value='1-2 years']:checked" is 1; count css "input[name='mi-level']:checked" is 1
15. Each experience level can be picked: 3-5 years → click "Start practising"; click "3-5 years"; count css "input[name='mi-level'][value='3-5 years']:checked" is 1
16. Each experience level can be picked: 5+ years → click "Start practising"; click "5+ years"; count css "input[name='mi-level'][value='5+ years']:checked" is 1
17. Comma-separated skills become one badge each → click "Start practising"; type "SQL, Excel, Python" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 3; value "Skills to focus on" is ""
18. 30 skills (MAX_SKILLS) are all added and the skills field turns off → click "Start practising"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 30; count css "#mi-skills:disabled" is 1
19. Removing a skill at 30 turns the skills field back on → click "Start practising"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30" in "Skills to focus on"; press "Enter"; click css "[aria-label='Remove S30']"; count css "#mi-skills:disabled" is 0

## Website · Start practising: negative [signed out]
1. (negative) A role of only spaces keeps Continue off → click "Start practising"; type "     " in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
2. (negative) Skills of only spaces and commas add no badge and keep Continue off → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type " ,  , ,  " in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 0; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
3. (negative) No experience level keeps Continue off → click "Start practising"; type "Data Analyst" in "Target role"; type "SQL" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
4. (negative) No skill keeps Continue off → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; count css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri:disabled" is 1
5. (negative) A 31st skill is not added: only the first 30 are kept → click "Start practising"; type "S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30, S31" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 30; count css "[aria-label='Remove S31']" is 0; count css "#mi-skills:disabled" is 1
6. (negative) The same skill in another letter case is added once → click "Start practising"; type "SQL, sql, Sql" in "Skills to focus on"; press "Enter"; count css "[aria-labelledby='mi-setup-title'] [aria-label^='Remove ']" is 1
7. (negative) The role field stops at 120 characters → click "Start practising"; count css "#mi-role[maxlength='120']" is 1
8. (negative) Close shuts the setup box and stays on the landing → click "Start practising"; see "Set up your mock interview"; click css "[aria-labelledby='mi-setup-title'] [aria-label='Close']"; not see "Set up your mock interview"; url has "/mock-interview"; see "Meet your AI interviewer"; not see "Start your mock interview"
9. (negative) Escape shuts the setup box without the login box, and stays on the landing → click "Start practising"; type "Data Analyst" in "Target role"; press "Escape"; not see "Set up your mock interview"; not see "Start your mock interview"; url has "/mock-interview"; see "Meet your AI interviewer"

## Website · Upload your resume: more [signed out]
1. A TXT resume is accepted and shows its name → click "Upload your resume"; upload "files/qa-resume.txt"; see "qa-resume.txt"; see "Ready to upload"; not see "Upload your resume as a PDF, DOCX or TXT file."; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 0
2. A PDF of exactly 5 MB is accepted (the limit is "5 MB or smaller") → click "Upload your resume"; upload "files/exactly-5mb.pdf"; see "exactly-5mb.pdf"; not see "Upload a resume that is 5 MB or smaller."
3. A file name in capitals (.PDF) is accepted → click "Upload your resume"; upload "files/UPPER-CASE.PDF"; see "UPPER-CASE.PDF"; not see "Upload your resume as a PDF, DOCX or TXT file."
4. A good file after a wrong one clears the message → click "Upload your resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; not see "Upload your resume as a PDF, DOCX or TXT file."
5. Change resume swaps the file → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; upload "files/qa-resume.txt"; see "qa-resume.txt"; not see "Manikandan_Resume.pdf"

## Website · Upload your resume: negative [signed out]
1. (negative) A picture is refused and Continue stays off → click "Upload your resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; not see "photo.png"; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1
2. (negative) A legacy Word .doc is refused → click "Upload your resume"; upload "files/resume.doc"; see "Upload your resume as a PDF, DOCX or TXT file."; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1
3. (negative) A file with no extension is refused → click "Upload your resume"; upload "files/resume"; see "Upload your resume as a PDF, DOCX or TXT file."
4. (negative) A PDF over 5 MB is refused and Continue stays off → click "Upload your resume"; upload "files/big-resume.pdf"; see "Upload a resume that is 5 MB or smaller."; not see "big-resume.pdf"; count css "[aria-labelledby='mi-upload-title'] .mi-mbtn--pri:disabled" is 1
5. (negative) A picture over 5 MB gets the type message (type is checked first) → click "Upload your resume"; upload "files/big-photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."; not see "Upload a resume that is 5 MB or smaller."
6. (negative) Escape shuts the upload box without the login box, and stays on the landing → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; press "Escape"; not see "Click to upload"; not see "Start your mock interview"; url has "/mock-interview"; see "Meet your AI interviewer"
7. (negative) Close with a file chosen doesn't open the login box → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; click css "[aria-labelledby='mi-upload-title'] [aria-label='Close']"; not see "Manikandan_Resume.pdf"; not see "Start your mock interview"; url has "/mock-interview"
8. (negative) Opening the box again starts empty → click "Upload your resume"; upload "resumes/Manikandan_Resume.pdf"; click css "[aria-labelledby='mi-upload-title'] .mi-mbtn--sec"; click "Upload your resume"; see "Click to upload"; not see "Manikandan_Resume.pdf"

## App · signed out goes to the website [signed out]
1. Signed out, the page goes to the website's mock interview → open "/apps/mock-interview"; wait 3s; url has "/mock-interview"; url not has "/apps/mock-interview"
2. (negative) Signed out, the app's screens are not shown, the website's landing is → open "/apps/mock-interview"; wait 3s; see "Meet your AI interviewer"; see "Start practising"; not see "Choose how to begin"; not see "Your sessions"
3. (negative) Signed out, the History tab link goes to the website too → open "/apps/mock-interview?tab=history"; wait 3s; url not has "/apps/mock-interview"; url has "/mock-interview"; not see "Your sessions"

## Hosted interview link: negative [signed out] [test]
The hosted interview (ai_mock_interview_web, `MOCK_INTERVIEW_FRONTEND_URL` on test) opened straight, without a link made by the app. A real link's token is signed by the API, so only a missing, junk or expired-looking token can be tried here.
1. (negative) A junk token says the token is invalid, no interview → open "https://mock-interview.impacteers.com/interview?token=junk"; wait 3s; see "Invalid session token"; not see "Start Interview"; not see "ready for your interview?"
2. (negative) A token whose expiry has passed says the link has expired → open "https://mock-interview.impacteers.com/interview?token=x.eyJleHAiOjF9.y"; wait 3s; see "This interview link has expired"; not see "Start Interview"
3. (negative) No token goes to the link-required page → open "https://mock-interview.impacteers.com/interview"; wait 3s; url has "/setup"; see "Interview link required or expired"; not see "Start Interview"
4. (negative) An empty token is treated as none → open "https://mock-interview.impacteers.com/interview?token="; wait 3s; see "Interview link required or expired"; not see "Start Interview"

# 3. Into the app, signed in

## Website → app [signed in]
1. Signed in, Start practising goes to the app's mock interview → click "Start practising"; url has "/apps/mock-interview"; see "Practise with an AI"; see "Choose how to begin"
2. Signed in, Upload your resume goes to the app's mock interview → click "Upload your resume"; url has "/apps/mock-interview"; see "Choose how to begin"
3. No login box is asked for on the way → click "Start practising"; url has "/apps/mock-interview"; not see "Start your mock interview"; not see "Your interview is ready — log in or create an account to start it."
4. The app shows the weekly credits → click "Start practising"; url has "/apps/mock-interview"; see "weekly"
5. Back on the website, the app's login is kept → open "/mock-interview"; click "Start practising"; url has "/apps/mock-interview"

## App · Practise tab [signed in]
1. The banner is shown → open "/apps/mock-interview"; see "Practise with an AI"; see "interviewer"; see "Real questions, instant AI feedback."; see "Start now"
2. Practise and History tabs are there → open "/apps/mock-interview"; see "Practise"; see "History"
3. Both ways to begin are offered → open "/apps/mock-interview"; see "Choose how to begin"; see "Fastest setup"; see "Upload your resume"; see "Questions come from your own roles, projects and last company."; see "No resume needed"; see "Start from scratch"; see "Tell us your target role and experience — we'll match the right questions."
4. The weekly credits are shown → open "/apps/mock-interview"; see "weekly"
5. No broken values → open "/apps/mock-interview"; not see "undefined"; not see "NaN"; not see "[object Object]"

## App · Upload resume [signed in]
1. Upload resume opens the upload box → open "/apps/mock-interview"; click "Upload resume"; see "We'll use this to personalise your AI interview questions and recommended rounds."; see "PDF, DOCX or TXT, up to 5MB"; see "Cancel"
2. A file that is not a resume type is refused → open "/apps/mock-interview"; click "Upload resume"; upload "files/photo.png"; see "Upload your resume as a PDF, DOCX or TXT file."
3. A file over 5 MB is refused → open "/apps/mock-interview"; click "Upload resume"; upload "files/big-resume.pdf"; see "Upload a resume that is 5 MB or smaller."
4. A PDF is ready to upload (Continue is not pressed) → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; not see "Upload your resume as a PDF, DOCX or TXT file."
5. A DOCX is accepted → open "/apps/mock-interview"; click "Upload resume"; upload "resumes/Killivalavan_S.docx"; not see "Upload your resume as a PDF, DOCX or TXT file."
6. Cancel closes the upload box → open "/apps/mock-interview"; click "Upload resume"; see "PDF, DOCX or TXT, up to 5MB"; click "Cancel"; not see "PDF, DOCX or TXT, up to 5MB"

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

# UI (UI tab)

## Website · UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab).
1. Hero → ui "Hero" css "section.mi-hero"
2. Feature cards → ui "Features" around "Everything you need to interview with confidence"
3. Testimonials → ui "Testimonials" around "Hear from candidates who practised with us"
4. Three steps → ui "Steps" around "Your interview preparation in 3 simple steps"
5. FAQ → ui "FAQ" around "Frequently Asked Questions"

## Website · UI boxes [desktop] [signed out]
1. Upload box → click "Upload your resume"; ui "Upload box" css "[aria-labelledby='mi-upload-title']"
2. Upload box with an error → click "Upload your resume"; upload "files/photo.png"; ui "Upload error" css "[aria-labelledby='mi-upload-title']"
3. Setup box → click "Start practising"; ui "Setup box" css "[aria-labelledby='mi-setup-title']"
4. Login box after Continue → click "Start practising"; type "Data Analyst" in "Target role"; click "Fresher"; type "SQL" in "Skills to focus on"; press "Enter"; click css "[aria-labelledby='mi-setup-title'] .mi-mbtn--pri"; see "Start your mock interview"; ui "Login box" css "[role='dialog']" #-1

## Website · UI [mobile]
1. Hero → ui "Hero (mobile)" css "section.mi-hero"

## Website · UI boxes [mobile] [signed out]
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
