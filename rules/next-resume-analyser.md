# Resume analyser (candidate side): test conditions

Run: `qa-bot next <env> /apps/resume-analyser --conditions=next-resume-analyser.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
On test / prod nothing is ever submitted (non-GET requests are answered by the bot), so no resume is uploaded or analysed there. Sections tagged [local] really analyse a resume, so they run only on local.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local].
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png is not a resume; big-resume.pdf is over 5 MB).

What the report shows besides pass / fail:
- **Each screenshot** has a numbered box round everything a step checked (box 3 = step 3). Click a screenshot to step through all of them with ‹ › (or ← →); under each one: pass / fail, where, and every step in plain words.
- **API calls tab**: every API call with status and time in ms and seconds, grouped by endpoint, "Same call more than once", and a curl with Copy buttons. Responses are formatted, coloured JSON.
- **UI tab**: each `ui` step gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size.

Page: `/apps/resume-analyser`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only the signed-out run; [signed in] sections are skipped.
- `Auth: signed in`: only the signed-in run; [signed out] sections are skipped. A Chrome window opens and waits for you to log in yourself (OTP too); every signed-in run asks again (the login box opens by itself), so you always test with the account you log in with.
- `Auth: both`: signed out first, then signed in (you log in once, as above).
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line; "As the conditions file says" in the app uses it.


## History page
1. The heading and line are shown → see "Resume analyser"; see "Check how ATS systems read your resume, and find every report you’ve analysed in Analysis History."
2. Analyse resume and the back button are there → see "Analyse resume"; count css "[aria-label='Back to dashboard']" at least 1
3. Analysis History is shown with its count → see "Analysis History"; see "Report"
4. The back button goes to the dashboard → click css "[aria-label='Back to dashboard']"; url has "/apps/dashboard"
5. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## History page [signed out]
1. Signed out, the history is empty and says how to start → see "No analyses yet"; see "Upload your resume to see how ATS systems read it. Every report you open is kept here."; see "0 Reports"

## History page [signed in]
1. Signed in, the history lists reports or says there are none → see "Analysis History"; not see "We couldn’t load your analyses"
2. A report row opens its analysis → click "View Analysis"; url has "id="; see "Your Resume Analysis"

## Upload box
1. Analyse resume opens the upload box → click "Analyse resume"; see "Upload resume"; see "Check how ATS systems read your resume and get clear fixes to improve it."; see "PDF, DOC or DOCX (5 MB max)"
2. Proceed waits for a file → click "Analyse resume"; see "Upload resume"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[aria-disabled='true'], [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
3. A file that is not a resume type is refused → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; see "Please upload your resume as a PDF, DOC, or DOCX file."; see "Choose another file"
4. A file over 5 MB is refused → click "Analyse resume"; upload "files/big-resume.pdf"; see "File is too large"; see "Please upload a resume that is 5 MB or smaller."
5. A PDF is accepted and shows its name → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; not see "Unsupported file format"
6. A DOCX is accepted → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; not see "Unsupported file format"
7. Change resume swaps the file → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"
8. Close closes the upload box → click "Analyse resume"; see "Upload resume"; click css "[role='dialog'] [aria-label='Close']"; not see "PDF, DOC or DOCX (5 MB max)"

## Report links
1. Signed out, a report link asks to log in → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "Log in to see this analysis"; see "Your resume analyses are saved to your account. Log in to open this one."
2. Signed out, Log in on that page opens the log in box → open "/apps/resume-analyser?id=qa-bot-no-such-report"; click "Log in"; count css "[role='dialog']" at least 1

## Report links [signed in]
1. An unknown report id says so → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "We couldn’t find this resume analysis."; see "Analyse a resume"
2. Analyse a resume goes back to the history → open "/apps/resume-analyser?id=qa-bot-no-such-report"; click "Analyse a resume"; url not has "id="; see "Analysis History"

## Analyse a real resume [local]
1. Proceed analyses the resume and opens its report → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; url has "id="; see "Your Resume Analysis"
2. Signed out, only the score shows with a prompt for the rest → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; see "Resume Score"; see "See the complete picture"; see "View full analysis"; not see "Skill Evidence"
3. An unreadable file gets a clear error → click "Analyse resume"; upload "files/big-resume.pdf"; see "File is too large"

## Full report [local] [signed in]
1. The full report has every part → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"
2. The report has a download and history link → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; see "Download report (PDF)"; see "Analysis history"
3. The new report is in Analysis History → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; url has "id="; click "Analysis history"; see "Manikandan_Resume"; see "View Analysis"
4. The analyse call answers in time → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; api "analys" under 30s; api "analys" at most 1 time

## API [desktop] [signed in]
1. The history list loads with 200 → wait 2s; api "resume-analyses" status 200
2. The history list answers in under 3 s → wait 2s; api "resume-analyses" under 3s
3. The history list is not fetched twice → wait 2s; api "resume-analyses" at most 1 time

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Page header → ui "Header" around "Resume analyser"
2. Analysis History → ui "Analysis History" around "Analysis History"
3. Upload box, empty → click "Analyse resume"; see "Upload resume"; ui "Upload box" css "[role='dialog']"
4. Upload box with a file → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; ui "Upload box with a file" css "[role='dialog']"
5. Upload error → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; ui "Upload error" css "[role='dialog']"
6. Signed-out report link → open "/apps/resume-analyser?id=qa-bot-no-such-report"; ui "Log in to see this analysis" around "Log in to see this analysis"

## UI report [desktop] [local] [signed in]
1. Score summary → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; ui "Score" around "Resume Score"
2. ATS checks → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; ui "ATS & Resume Checks" around "ATS & Resume Checks"
3. Skill evidence → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; wait 20s; ui "Skill Evidence" around "Skill Evidence"

## UI [mobile]
1. Page header → ui "Header (mobile)" around "Resume analyser"
2. Upload box → click "Analyse resume"; see "Upload resume"; ui "Upload box (mobile)" css "[role='dialog']"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. Download report (PDF) saves the report as a PDF (the browser's print dialog)
2. Show more in Analysis History when there are more reports than one page
