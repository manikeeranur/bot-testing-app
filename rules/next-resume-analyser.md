# Resume analyser (candidate side): test conditions

Run: `qa-bot next <env> /apps/resume-analyser --conditions=next-resume-analyser.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
On test / prod nothing is ever submitted (non-GET requests are answered by the bot), so no resume is analysed and nothing is saved: clicking Proceed there ends on "We couldn’t complete your analysis" (see "Analysis call fails").
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], and [local] for what really analyses a resume. A real analysis spends parser time (and signed in, adds a report to the account's Analysis History and may fill an empty My Profile from the resume), so those run only on local: their `send "/ats/check"` and `send "resume-analyses"` steps let the analyse call and the save to Analysis History through.
The bot never types a log-in, password or OTP. Signed-in runs use the account you log in with yourself before the run.
Negative cases are in `: negative` / typo sections or start with (negative).
The page has no text box or dropdown: its only field is the resume file box in the upload box, and the report id in the link (`?id=`). Both are checked with good, wrong, too big, empty and odd values below. Sections with no [signed in] / [signed out] tag run in both runs, so every upload-box check runs before and after log-in.
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (see files/README.md: photo.png is not a resume; big-resume.pdf and big-photo.png are over 5 MB; empty.pdf, empty.docx, text-renamed.pdf, not-a-resume.pdf, resume.txt, resume (no extension), resume.doc, UPPER-CASE.PDF, exactly-5mb.pdf).
A signed-out analysis is kept only in this browser tab (session storage key "impacteers-resume-analysis"), so `forget "impacteers-resume-analysis"` acts like opening the report link in a new tab.

How this file is laid out:
- **Real user journeys come first**: what a person actually does in one sitting (open the page, pick the wrong file, fix it, analyse, read the report, come back to it later, use a phone).
- Signed-out runs check the empty history, the upload box and the log-in gate. Signed-in runs check what changes: Analysis History lists saved reports and a report link opens the full report.
- Signed-in conditions that open a saved report need an account with at least one analysed resume (the [local] signed-in sections add one).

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


## Real user journeys [signed out]
A first-time visitor, start to finish, without analysing (nothing is sent).
1. A first visit shows an empty history, and the empty state's own button opens the upload → see "Resume analyser"; see "No analyses yet"; see "0 Reports"; click "Analyse resume" #2; see "Upload resume"; see "PDF, DOC or DOCX (5 MB max)"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1
2. Picking their photo by mistake, then the real resume: the error goes and Proceed turns on → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; see "Choose another file"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; not see "Unsupported file format"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1
3. Changing their mind about the file: delete the PDF, pick the Word copy instead → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; click css "[role='dialog'] [aria-label='Delete']"; see "PDF, DOC or DOCX (5 MB max)"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; not see "Manikandan_Resume.pdf"
4. Giving up half-way: Close, the page is as before, and opening again starts empty → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; click css "[role='dialog'] [aria-label='Close']"; not see "Upload resume"; see "No analyses yet"; click "Analyse resume"; see "PDF, DOC or DOCX (5 MB max)"; not see "Swathi_Resume.docx"
5. A report link a friend shared asks to log in and offers both buttons → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "Log in to see this analysis"; see "Your resume analyses are saved to your account. Log in to open this one."; see "Create account"; see "Log in"; not see "Resume Score"
6. Leaving for the dashboard with the back button → see "Resume analyser"; click css "[aria-label='Back to dashboard']"; url has "/apps/dashboard"

## Real user journeys [local] [signed out]
Really analysed. Signed out nothing is saved to a history; the score is kept only in this tab.
1. Analysing a PDF shows the quick overview, the score and the log-in prompt, with no history or download buttons → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; see "Analysing your resume…"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Here’s a quick overview of your resume’s strengths and areas to improve."; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"; see "See the complete picture"; see "Explore detailed checks, skill evidence and recommendations in your full analysis."; see "View full analysis"; not see "Skill Evidence"; not see "Download report (PDF)"; not see "Analysis history"; ui "Signed-out score" around "Resume Score"
2. After analysing, going back to the analyser still shows an empty history (signed out nothing is saved) → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; open "/apps/resume-analyser"; see "No analyses yet"; see "0 Reports"
3. The score stays after a reload, but opening the link in a new tab (no copy in this tab) asks to log in → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; reload; see "Resume Score"; see "See the complete picture"; forget "impacteers-resume-analysis"; see "Log in to see this analysis"; not see "Resume Score"
4. Wrong file first, then the right one, then analyse → click "Analyse resume"; upload "files/resume.txt"; see "Unsupported file format"; upload "resumes/Swathi_Resume.docx"; not see "Unsupported file format"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "We couldn’t"

## Real user journeys [signed in]
A returning user coming back to their reports. Needs an account with at least one analysed resume. Nothing is sent.
1. From the dashboard to the analyser, open the newest report, read it, and go back to the list → open "/apps/dashboard"; click "Resume Analyser"; url has "/apps/resume-analyser"; see "Analysis History"; click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; see "Here’s a detailed look at your resume’s strengths and areas to improve."; see "Resume Score"; see "ATS & Resume Checks"; see "Skill Evidence"; click "Analysis history"; url not has "id="; see "Analysis History"
2. Opening a report, reloading it, then Back returns to the list → click css "a[href*='resume-analyser?id=']" #1; see "Resume Score"; reload; see "Resume Score"; click css "[aria-label='Back']"; url not has "id="; see "Analysis History"
3. Saving the report as a PDF: the print view has every part and no buttons → click css "a[href*='resume-analyser?id=']" #1; see "Resume Score"; print "Download report (PDF)"; see "Resume Score"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "Analysis history"; not see "Download report (PDF)"; screen; see "Download report (PDF)"
4. Opening the upload from the list and closing it keeps the list → see "Analysis History"; click "Analyse resume"; see "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; click css "[role='dialog'] [aria-label='Close']"; not see "Upload resume"; count css "a[href*='resume-analyser?id=']" at least 1

## Real user journeys [local] [signed in]
Really analysed and saved: each condition adds one report to the logged-in account's Analysis History.
1. Analyse a PDF, read the full report, find it at the top of Analysis History and open it again → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; see "Analysing your resume…"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"; see "things to fix first"; see "ATS & Resume Checks"; see "Skill Evidence"; see "Download report (PDF)"; api "/ats/check" status 200; api "/ats/check" under 60s; api "/ats/check" at most 1 time; api "resume-analyses" at most 1 time; ui "New report: score" around "Resume Score"; ui "New report: ATS checks" around "ATS & Resume Checks"; ui "New report: skill evidence" around "Skill Evidence"; click "Analysis history"; url not has "id="; see "Manikandan_Resume"; see "Analysed "; click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; see "Resume Score"
2. A second analysis adds one more report to Analysis History → remember number "Reports"; click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; click "Analysis history"; see "Swathi_Resume"; number "Reports" is not remembered
3. (negative) A file the parser can't read adds nothing to Analysis History → remember number "Reports"; click "Analyse resume"; upload "files/empty.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 20s; see "We couldn’t read this resume"; click css "[role='dialog'] [aria-label='Close']"; reload; number "Reports" is remembered

## Real user typos [signed out]
Mistakes people really make when picking a file or pasting a link. All checked in the browser; nothing is sent.
1. Picking the same wrong file twice keeps the error → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; upload "files/photo.png"; see "Unsupported file format"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
2. A resume saved as a .txt is refused → click "Analyse resume"; upload "files/resume.txt"; see "Unsupported file format"; see "Please upload your resume as a PDF, DOC, or DOCX file."
3. A resume saved with no extension is refused → click "Analyse resume"; upload "files/resume"; see "Unsupported file format"
4. A file named in capitals (.PDF) is accepted → click "Analyse resume"; upload "files/UPPER-CASE.PDF"; see "UPPER-CASE.PDF"; not see "Unsupported file format"
5. A scan saved too big (over 5 MB) says so and offers another file → click "Analyse resume"; upload "files/big-resume.pdf"; see "File is too large"; see "Please upload a resume that is 5 MB or smaller."; see "Choose another file"
6. A big photo picked by mistake says too large, not wrong type (size is checked first) → click "Analyse resume"; upload "files/big-photo.png"; see "File is too large"; not see "Unsupported file format"
7. Pressing Escape out of habit does not close the upload box (only Close does) → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; press "Escape"; see "Upload resume"; see "Manikandan_Resume.pdf"
8. Proceed before picking a file does nothing (it is off) → click "Analyse resume"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[aria-disabled='true'], [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
9. A link typed with ?ID= in capitals shows the history, not a report (the id name is exact) → open "/apps/resume-analyser?ID=qa-bot-no-such-report"; see "Analysis History"; not see "Log in to see this analysis"
10. A shared report link pasted with a space at the end still asks to log in → open "/apps/resume-analyser?id=qa-bot-no-such-report%20"; see "Log in to see this analysis"

## Real user on a phone [mobile] [signed out]
1. The heading, its line and the button fit on a phone → see "Resume analyser"; see "Check how ATS systems read your resume, and find every report you’ve analysed in Analysis History."; see "Analyse resume"; see "No analyses yet"
2. Picking a resume on a phone shows its name and turns Proceed on → click "Analyse resume"; see "Upload resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1
3. A wrong file on a phone shows the error inside the box → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; see "Choose another file"
4. Close works on a phone → click "Analyse resume"; click css "[role='dialog'] [aria-label='Close']"; not see "Upload resume"
5. A shared report link on a phone asks to log in → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "Log in to see this analysis"; see "Create account"; see "Log in"

## Real user on a phone [mobile] [signed in]
On a phone each history row shows only the arrow (the "View Analysis" words are for screen readers).
1. The history lists reports with their score rings → see "Analysis History"; count css "a[href*='resume-analyser?id=']" at least 1; count css "[role='img'][aria-label^='ATS score']" at least 1
2. Tapping a row opens the full report → click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; see "Resume Score"; see "Download report (PDF)"; see "Analysis history"
3. Analysis history on a phone goes back to the list → click css "a[href*='resume-analyser?id=']" #1; click "Analysis history"; url not has "id="; see "Analysis History"

## Real user on a phone [local] [mobile] [signed out]
1. Analysing on a phone shows the score and the log-in prompt → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "See the complete picture"; see "View full analysis"

## History page
1. The heading and line are shown → see "Resume analyser"; see "Check how ATS systems read your resume, and find every report you’ve analysed in Analysis History."
2. Analyse resume and the back button are there → see "Analyse resume"; count css "[aria-label='Back to dashboard']" at least 1
3. Analysis History is shown with its count → see "Analysis History"; see "Report"
4. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## History page [signed out]
1. Signed out, the history is empty and says how to start → see "No analyses yet"; see "Upload your resume to see how ATS systems read it. Every report you open is kept here."; see "0 Reports"
2. Signed out, no history row and no list error → count css "a[href*='resume-analyser?id=']" is 0; not see "We couldn’t load your analyses"; not see "Show more"

## Signed in: Analysis History [signed in]
Needs an account with at least one analysed resume (the [local] signed-in sections add one).
1. Signed in, the history lists the reports → see "Analysis History"; not see "We couldn’t load your analyses"; not see "No analyses yet"; count css "a[href*='resume-analyser?id=']" at least 1
2. The count says how many → see "Reports"; not see "0 Reports"
3. Every row has its ATS score ring and when it was analysed → see "Analysed "; count css "[role='img'][aria-label^='ATS score']" at least 1
4. Show more loads more reports when there are more → click "Show more" if there; wait 2s; count css "a[href*='resume-analyser?id=']" at least 1; not see "We couldn’t load your analyses"
5. The first report opens → click css "a[href*='resume-analyser?id=']" #1; url has "id="; see "Your Resume Analysis"; not see "We couldn’t find this resume analysis."
6. The last report opens → click css "a[href*='resume-analyser?id=']" #-1; url has "id="; see "Your Resume Analysis"; not see "We couldn’t find this resume analysis."
7. No broken values in the list → not see "undefined"; not see "NaN"; not see "[object Object]"; not see "ATS score NaN"

## Signed in: Analysis History [desktop] [signed in]
1. Every row says View Analysis → see "View Analysis"

## Signed in: a saved report [signed in]
Each condition opens the newest report from Analysis History, as you do.
1. The header, score and the three counts → click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; see "Here’s a detailed look at your resume’s strengths and areas to improve."; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"
2. Signed in, the log-in prompt is not shown → click css "a[href*='resume-analyser?id=']" #1; see "Resume Score"; not see "See the complete picture"; not see "View full analysis"; not see "Log in to see this analysis"
3. The top fixes → click css "a[href*='resume-analyser?id=']" #1; see "things to fix first"; see "These issues can improve your ATS compatibility and help you present your experience more clearly."
4. The ATS checks, actionable and passed → click css "a[href*='resume-analyser?id=']" #1; see "ATS & Resume Checks"; see "key areas to check how easily your resume can be read by ATS systems and recruiters."; see "Actionable Changes"; see "Passed Checks"
5. The skill evidence table → click css "a[href*='resume-analyser?id=']" #1; see "Skill Evidence"; see "skills found"; see "Skills with good evidence"; see "Evidence"; see "Last used"
6. Every skill shows after the "skills found" toggle → click css "a[href*='resume-analyser?id=']" #1; click css "button[aria-expanded='false']:has-text('skills found')" if there; see "Skill Evidence"; not see "undefined"
7. The skills without evidence come with a tip → click css "a[href*='resume-analyser?id=']" #1; see "Skills without supporting evidence"; see "Tip: Add specific projects, responsibilities or achievements to show how you have used these skills in practice."
8. Download and Analysis history are there → click css "a[href*='resume-analyser?id=']" #1; see "Download report (PDF)"; see "Analysis history"
9. No broken values in the report → click css "a[href*='resume-analyser?id=']" #1; not see "undefined"; not see "NaN"; not see "[object Object]"; not see "Loading your report…"
10. The report loads in time and once → click css "a[href*='resume-analyser?id=']" #1; wait 2s; api "resume-analyses/" status 200; api "resume-analyses/" under 3s; api "resume-analyses/" at most 1 time

## Upload box
Runs signed out and signed in (no auth tag).
1. Analyse resume opens the upload box → click "Analyse resume"; see "Upload resume"; see "Check how ATS systems read your resume and get clear fixes to improve it."; see "PDF, DOC or DOCX (5 MB max)"
2. A PDF is accepted and shows its name → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; not see "Unsupported file format"
3. A DOCX is accepted → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; not see "Unsupported file format"
4. Change resume swaps the file → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; not see "Manikandan_Resume.pdf"
5. Close closes the upload box → click "Analyse resume"; see "Upload resume"; click css "[role='dialog'] [aria-label='Close']"; not see "PDF, DOC or DOCX (5 MB max)"

## Upload box: every control
Each button in the box shows only when it should. Runs signed out and signed in.
1. With no file, there is no Change resume and no Delete → click "Analyse resume"; not see "Change resume"; count css "[role='dialog'] [aria-label='Delete']" is 0
2. Picking a file brings Change resume and Delete → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Change resume"; count css "[role='dialog'] [aria-label='Delete']" is 1
3. Proceed is off with no file, on with a good file, and off again after Delete → click "Analyse resume"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1; upload "resumes/Manikandan_Resume.pdf"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1; click css "[role='dialog'] [aria-label='Delete']"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
4. Closing with an error showing, then opening again, starts clean → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; click css "[role='dialog'] [aria-label='Close']"; click "Analyse resume"; not see "Unsupported file format"; see "PDF, DOC or DOCX (5 MB max)"
5. A good file after a too-big one clears "File is too large" → click "Analyse resume"; upload "files/big-resume.pdf"; see "File is too large"; upload "resumes/Swathi_Resume.docx"; not see "File is too large"; see "Swathi_Resume.docx"
6. The error sits inside the upload box, under the file → click "Analyse resume"; upload "files/resume.txt"; count css "[role='dialog'] [role='alert']:has-text('Unsupported file format')" is 1

## Upload box: positive
Every check here is in the page itself (nothing is sent), so it runs on every env and in both runs. The types and the 5 MB limit are ACCEPTED_RESUME_TYPES ".pdf,.doc,.docx" and MAX_RESUME_BYTES in utils/apps/resume-report.ts.
1. A DOC is accepted and Proceed turns on → click "Analyse resume"; upload "files/resume.doc"; see "resume.doc"; see "Change resume"; not see "Unsupported file format"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1
2. A file of exactly 5 MB is accepted (only over 5 MB is refused) → click "Analyse resume"; upload "files/exactly-5mb.pdf"; see "exactly-5mb.pdf"; not see "File is too large"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1
3. Change resume from a DOCX to a DOC → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; upload "files/resume.doc"; see "resume.doc"; not see "Swathi_Resume.docx"
4. Delete takes the file out and the drop box comes back → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; click css "[role='dialog'] [aria-label='Delete']"; not see "Manikandan_Resume.pdf"; see "PDF, DOC or DOCX (5 MB max)"
5. A file name with spaces and brackets is shown in full → click "Analyse resume"; upload "resumes/VIJAY_ANAND_Resume (2).pdf"; see "VIJAY_ANAND_Resume (2).pdf"; not see "Unsupported file format"
6. A file name with dots, a dash and double spaces is accepted → click "Analyse resume"; upload "resumes/M.Ponnisha -  resume 1 (1).pdf"; not see "Unsupported file format"; count css "[role='dialog'] button:has-text('Proceed'):not([disabled]):not([data-disabled])" at least 1

## Upload box: negative
Refused in the browser before anything is sent (resumeFileErrorKind): over 5 MB is "too_large", any other extension is "unsupported". Runs signed out and signed in.
1. (negative) A PDF over 5 MB keeps Proceed off → click "Analyse resume"; upload "files/big-resume.pdf"; see "File is too large"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
2. (negative) A .txt keeps Proceed off → click "Analyse resume"; upload "files/resume.txt"; see "Unsupported file format"; see "Choose another file"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
3. (negative) An image keeps Proceed off → click "Analyse resume"; upload "files/photo.png"; see "Unsupported file format"; count css "[role='dialog'] button:has-text('Proceed'):disabled, [role='dialog'] button:has-text('Proceed')[data-disabled]" at least 1
4. (negative) The error is announced (role alert) → click "Analyse resume"; upload "files/resume.txt"; count css "[role='dialog'] [role='alert']" at least 1
5. (negative) Deleting a refused file clears its error → click "Analyse resume"; upload "files/resume.txt"; see "Unsupported file format"; click css "[role='dialog'] [aria-label='Delete']"; not see "Unsupported file format"; see "PDF, DOC or DOCX (5 MB max)"
6. (negative) An empty (0-byte) PDF gets past the browser with no message (only the parser refuses it, see "Analyse: negative") → click "Analyse resume"; upload "files/empty.pdf"; see "empty.pdf"; not see "Unsupported file format"; not see "File is too large"
7. (negative) An empty (0-byte) DOCX gets past the browser too → click "Analyse resume"; upload "files/empty.docx"; see "empty.docx"; not see "Unsupported file format"
8. (negative) A text file renamed .pdf gets past the browser (it checks only the name) → click "Analyse resume"; upload "files/text-renamed.pdf"; see "text-renamed.pdf"; not see "Unsupported file format"

## Analysis call fails [test] [prod]
On test and prod (no `send`) the bot answers the analyse call itself with an empty 204, so the page gets no analysis id: the "analysis_failed" message must show and nothing opens.
1. (negative) No analysis in the answer: the page says so and stays put → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "We couldn’t complete your analysis"; see "Your resume was uploaded successfully, but the analysis couldn’t be completed. Please try again."; see "Try analysis again"; url not has "id="
2. (negative) Try analysis again asks once more and fails the same way → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "Try analysis again"; click "Try analysis again"; wait 2s; see "We couldn’t complete your analysis"; url not has "id="; see "Manikandan_Resume.pdf"

## Report links [signed out]
1. Signed out, a report link asks to log in → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "Log in to see this analysis"; see "Your resume analyses are saved to your account. Log in to open this one."
2. Signed out, Log in on that page opens the log in box → open "/apps/resume-analyser?id=qa-bot-no-such-report"; click "Log in"; count css "[role='dialog']" at least 1

## Report links [signed in]
1. An unknown report id says so → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "We couldn’t find this resume analysis."; see "Analyse a resume"
2. Analyse a resume goes back to the history → open "/apps/resume-analyser?id=qa-bot-no-such-report"; click "Analyse a resume"; url not has "id="; see "Analysis History"

## Report links: negative
1. (negative) An empty id (?id=) shows the history, not a report → open "/apps/resume-analyser?id="; see "Analysis History"; not see "Log in to see this analysis"; not see "We couldn’t find this resume analysis."; not see "Loading your report…"
2. (negative) A junk id with symbols does not break the page → open "/apps/resume-analyser?id=%3Cscript%3Ealert(1)%3C%2Fscript%3E%20%27%22"; wait 2s; not see "alert(1)"; not see "Loading your report…"; not see "undefined"; not see "Resume Score"
3. (negative) A very long id does not break the page → open "/apps/resume-analyser?id=qa-bot-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"; wait 2s; not see "Loading your report…"; not see "undefined"; not see "Resume Score"

## Report links: negative [signed out]
Signed out, a report not analysed in this browser tab shows the log-in gate (SignedOutReport), whatever the id.
1. (negative) A junk id asks to log in → open "/apps/resume-analyser?id=%3Cscript%3Ealert(1)%3C%2Fscript%3E"; see "Log in to see this analysis"; see "Your resume analyses are saved to your account. Log in to open this one."; see "Create account"
2. (negative) A very long id asks to log in → open "/apps/resume-analyser?id=qa-bot-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"; see "Log in to see this analysis"
3. (negative) Create account on that page opens the sign-up box → open "/apps/resume-analyser?id=qa-bot-no-such-report"; click "Create account"; count css "[role='dialog']" at least 1
4. (negative) Signed out, no report part leaks on a report link → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "Log in to see this analysis"; not see "Resume Score"; not see "Skill Evidence"; not see "Download report (PDF)"

## Report links: negative [signed in]
1. (negative) A junk id says it cannot be found → open "/apps/resume-analyser?id=%3Cscript%3Ealert(1)%3C%2Fscript%3E"; see "Analyse a resume"; not see "Loading your report…"; not see "Resume Score"
2. (negative) A very long id ends on the not-found or could-not-load page (both have Analyse a resume) → open "/apps/resume-analyser?id=qa-bot-cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"; see "Analyse a resume"; not see "Loading your report…"; not see "Resume Score"

## Report links: emoji and spaces [signed out]
1. (negative) An id that is only an emoji asks to log in → open "/apps/resume-analyser?id=%F0%9F%98%80"; see "Log in to see this analysis"; not see "undefined"
2. (negative) An id that is only spaces asks to log in → open "/apps/resume-analyser?id=%20%20%20"; see "Log in to see this analysis"

## Report links: emoji and spaces [signed in]
1. (negative) An id that is only an emoji ends on the not-found or could-not-load page → open "/apps/resume-analyser?id=%F0%9F%98%80"; see "Analyse a resume"; not see "Resume Score"; not see "undefined"
2. (negative) An id that is only spaces ends on the not-found or could-not-load page → open "/apps/resume-analyser?id=%20%20%20"; see "Analyse a resume"; not see "Resume Score"

## Analyse: positive [local] [signed out]
Really analysed (signed out nothing is saved).
1. A DOC is analysed and gets a score → click "Analyse resume"; upload "files/resume.doc"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "We couldn’t"; not see "Unsupported file format"
2. An upper-case .PDF is analysed and gets a score → click "Analyse resume"; upload "files/UPPER-CASE.PDF"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "We couldn’t"; not see "Unsupported file format"
3. A file of exactly 5 MB is analysed (the parser takes it too) → click "Analyse resume"; upload "files/exactly-5mb.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 60s; see "Resume Score"; not see "File is too large"; not see "We couldn’t"
4. While analysing, the button says so, tells screen readers, and Change resume is off → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; see "Analysing your resume…"; count css "[role='dialog'] button[data-loading]" at least 1; count css "[role='dialog'] button[aria-busy='true']" at least 1; count css "[role='dialog'] button:has-text('Change resume'):disabled, [role='dialog'] button:has-text('Change resume')[data-disabled]" at least 1; wait 30s; see "Resume Score"
5. View full analysis opens the log in box → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; click "View full analysis"; count css "[role='dialog']" at least 1
6. A second analysis in the same tab shows the new score → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; open "/apps/resume-analyser"; click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "We couldn’t"

## Analyse: negative [local]
Files the browser lets through but the parser refuses (signed out and signed in; nothing is saved). The message comes from the parser's status (failureKind in services/resume-analyser/ats-parser-service.ts): 422 "unreadable", a detail with a message "not_resume", 413 "too_large", 415 "unsupported", 500 "parse_failed", 503 "unavailable".
1. (negative) An empty (0-byte) PDF cannot be read → click "Analyse resume"; upload "files/empty.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 20s; see "We couldn’t read this resume"; see "The file may be empty, corrupted, or unreadable. Please upload another resume and try again."; see "Upload another resume"; url not has "id="
2. (negative) An empty (0-byte) DOCX cannot be read → click "Analyse resume"; upload "files/empty.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 20s; see "We couldn’t read this resume"; see "Upload another resume"; url not has "id="
3. (negative) A text file renamed .pdf cannot be read → click "Analyse resume"; upload "files/text-renamed.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 20s; see "We couldn’t read this resume"; url not has "id="
4. (negative) A real PDF that is not a resume (a recipe) is refused → click "Analyse resume"; upload "files/not-a-resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "We couldn’t analyse this resume"; see "We couldn’t find enough resume information to continue. Please upload a complete resume with your experience and education details."; see "Upload another resume"; url not has "id="
5. (negative) After a refused file, a real resume is analysed → click "Analyse resume"; upload "files/empty.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 20s; see "We couldn’t read this resume"; upload "resumes/Manikandan_Resume.pdf"; not see "We couldn’t read this resume"; click "Proceed"; wait 30s; see "Resume Score"
6. (negative) Closing while it analyses stops it: no report opens → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; see "Analysing your resume…"; click css "[role='dialog'] [aria-label='Close']"; not see "Upload resume"; wait 30s; url not has "id="; see "Analysis History"; not see "Resume Score"

## Every resume in resumes/ [local] [signed out]
Each resume in the qa-bot resumes/ folder is uploaded and really analysed (signed out nothing is saved): the score and the prompt for the rest must show.
1. ArunKumar_S.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/ArunKumar_S.pdf"; see "ArunKumar_S.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
2. Killivalavan_S.docx is analysed and gets a score → click "Analyse resume"; upload "resumes/Killivalavan_S.docx"; see "Killivalavan_S.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
3. M.Ponnisha -  resume 1 (1).pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/M.Ponnisha -  resume 1 (1).pdf"; see "M.Ponnisha -  resume 1 (1).pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
4. Manikandan_Resume.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
5. Swathi_Resume.docx is analysed and gets a score → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
6. Template_2.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/Template_2.pdf"; see "Template_2.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
7. Template_4.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/Template_4.pdf"; see "Template_4.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
8. VIJAY_ANAND_Resume (2).pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/VIJAY_ANAND_Resume (2).pdf"; see "VIJAY_ANAND_Resume (2).pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
9. Vijay_Anand_Resume.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/Vijay_Anand_Resume.pdf"; see "Vijay_Anand_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
10. Vijay_Anand_aq_Resume.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/Vijay_Anand_aq_Resume.pdf"; see "Vijay_Anand_aq_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
11. dulkar salmaan.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/dulkar salmaan.pdf"; see "dulkar salmaan.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"
12. resume-analysis.pdf is analysed and gets a score → click "Analyse resume"; upload "resumes/resume-analysis.pdf"; see "resume-analysis.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "View full analysis"; not see "Unsupported file format"; not see "undefined"; not see "NaN"

## Every resume in resumes/ [local] [signed in]
Each resume is uploaded, really analysed and saved: its full report must show, and it must be in Analysis History. This adds 12 reports to the logged-in account per run.
1. ArunKumar_S.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/ArunKumar_S.pdf"; see "ArunKumar_S.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "ArunKumar_S"
2. Killivalavan_S.docx: full report and in Analysis History → click "Analyse resume"; upload "resumes/Killivalavan_S.docx"; see "Killivalavan_S.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Killivalavan_S"
3. M.Ponnisha -  resume 1 (1).pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/M.Ponnisha -  resume 1 (1).pdf"; see "M.Ponnisha -  resume 1 (1).pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "M.Ponnisha -  resume 1 (1)"
4. Manikandan_Resume.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Manikandan_Resume"
5. Swathi_Resume.docx: full report and in Analysis History → click "Analyse resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Swathi_Resume"
6. Template_2.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/Template_2.pdf"; see "Template_2.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Template_2"
7. Template_4.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/Template_4.pdf"; see "Template_4.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Template_4"
8. VIJAY_ANAND_Resume (2).pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/VIJAY_ANAND_Resume (2).pdf"; see "VIJAY_ANAND_Resume (2).pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "VIJAY_ANAND_Resume (2)"
9. Vijay_Anand_Resume.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/Vijay_Anand_Resume.pdf"; see "Vijay_Anand_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Vijay_Anand_Resume"
10. Vijay_Anand_aq_Resume.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/Vijay_Anand_aq_Resume.pdf"; see "Vijay_Anand_aq_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "Vijay_Anand_aq_Resume"
11. dulkar salmaan.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/dulkar salmaan.pdf"; see "dulkar salmaan.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "dulkar salmaan"
12. resume-analysis.pdf: full report and in Analysis History → click "Analyse resume"; upload "resumes/resume-analysis.pdf"; see "resume-analysis.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Issues to fix"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "undefined"; not see "NaN"; print "Download report (PDF)"; see "Resume Score"; screen; click "Analysis history"; see "resume-analysis"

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

## UI [desktop] [signed out]
1. Empty history → ui "Empty history" around "No analyses yet"
2. Signed-out report link → open "/apps/resume-analyser?id=qa-bot-no-such-report"; ui "Log in to see this analysis" around "Log in to see this analysis"

## UI from History [desktop] [signed in]
1. A history row → ui "History row" css "a[href*='resume-analyser?id=']" #1
2. Score summary → click css "a[href*='resume-analyser?id=']" #1; ui "Score" around "Resume Score"
3. Top fixes → click css "a[href*='resume-analyser?id=']" #1; ui "Top fixes" around "things to fix first"
4. ATS checks → click css "a[href*='resume-analyser?id=']" #1; ui "ATS & Resume Checks" around "ATS & Resume Checks"
5. Skill evidence → click css "a[href*='resume-analyser?id=']" #1; ui "Skill Evidence" around "Skill Evidence"
6. Report not found → open "/apps/resume-analyser?id=qa-bot-no-such-report"; see "We couldn’t find this resume analysis."; ui "Report not found" around "We couldn’t find this resume analysis."

## UI [mobile]
1. Page header → ui "Header (mobile)" around "Resume analyser"
2. Upload box → click "Analyse resume"; see "Upload resume"; ui "Upload box (mobile)" css "[role='dialog']"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## UI [mobile] [signed in]
1. A history row (arrow only) → ui "History row (mobile)" css "a[href*='resume-analyser?id=']" #1

## Not automated (checked by hand)
1. Saving the PDF from the print dialog itself (the bot checks the dialog opens and how the page prints)
2. The parser's "Something went wrong while reading your resume" (500), "Resume Analyser is temporarily unavailable" (503) and "Something went wrong" (other errors, no network): only when the parser itself fails, which a test cannot cause
3. The parser's own 413 / 415 answers: the browser refuses those files first (over 5 MB, other types), so they never reach it
4. Dropping a file on the drop box, and the "Choose another file" / "Upload another resume" links opening the computer's file picker (the bot puts files in the file box directly)
5. Logging in from "View full analysis" or "Log in to see this analysis" and the full report then opening and being saved to Analysis History: needs a log-in in the middle of a condition, and the bot never types a log-in or OTP
6. A signed-in analysis filling an empty My Profile ("Added from your resume: …" toast): depends on what the account's My Profile already has; check by hand with an account whose profile has no resume
7. "We couldn’t load your analyses" with "Try again" under the list: only when the list call fails after some rows have loaded
8. Show more with more than 20 reports: needs an account with over 20 analyses
9. The score badge colour on the signed-out overview (always green) against the history's colours (orange under 50, yellow under 75, green from 75)
