# Resume analyser (candidate side): test conditions

Run: `qa-bot next <env> /apps/resume-analyser --conditions=next-resume-analyser.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
Sections tagged [local] [test] really analyse a resume: their `send "/ats/check"` and `send "resume-analyses"` steps let the analyse call and (signed in) the save to your Analysis History through, so each such condition adds one report to the logged-in account. `send` fails on prod, and on prod nothing is ever submitted (non-GET requests are answered by the bot).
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

## History list [signed in]
Needs an account with at least one analysed resume (the [test] sections below add one).
1. Signed in, the history lists the reports → see "Analysis History"; not see "We couldn’t load your analyses"; not see "No analyses yet"; count css "a[href*='resume-analyser?id=']" at least 1
2. The count says how many → see "Reports"; not see "0 Reports"
3. Every row has a name, when it was analysed, its ATS score and View Analysis → see "Analysed "; see "View Analysis"; count css "[role='img'][aria-label^='ATS score']" at least 1
4. Show more loads more reports when there are more → click "Show more" if there; wait 2s; count css "a[href*='resume-analyser?id=']" at least 1; not see "We couldn’t load your analyses"
5. The first report opens → click css "a[href*='resume-analyser?id=']" #1; url has "id="; see "Your Resume Analysis"; not see "We couldn’t find this resume analysis."
6. The last report opens → click css "a[href*='resume-analyser?id=']" #-1; url has "id="; see "Your Resume Analysis"; not see "We couldn’t find this resume analysis."
7. No broken values in the list → not see "undefined"; not see "NaN"; not see "[object Object]"; not see "ATS score NaN"

## Report from History [signed in]
Each condition opens the newest report from Analysis History, as you do.
1. The header, score and the three counts → click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; see "Here’s a detailed look at your resume’s strengths and areas to improve."; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"
2. The top fixes → click css "a[href*='resume-analyser?id=']" #1; see "things to fix first"; see "These issues can improve your ATS compatibility and help you present your experience more clearly."
3. The ATS checks, actionable and passed → click css "a[href*='resume-analyser?id=']" #1; see "ATS & Resume Checks"; see "key areas to check how easily your resume can be read by ATS systems and recruiters."; see "Actionable Changes"; see "Passed Checks"
4. The skill evidence table → click css "a[href*='resume-analyser?id=']" #1; see "Skill Evidence"; see "skills found"; see "Skills with good evidence"; see "Evidence"; see "Last used"
5. Every skill shows after the "skills found" toggle → click css "a[href*='resume-analyser?id=']" #1; click css "button[aria-expanded='false']:has-text('skills found')" if there; see "Skill Evidence"; not see "undefined"
6. The skills without evidence come with a tip → click css "a[href*='resume-analyser?id=']" #1; see "Skills without supporting evidence"; see "Tip: Add specific projects, responsibilities or achievements to show how you have used these skills in practice."
7. Download and Analysis history are there → click css "a[href*='resume-analyser?id=']" #1; see "Download report (PDF)"; see "Analysis history"
8. Analysis history goes back to the list → click css "a[href*='resume-analyser?id=']" #1; click "Analysis history"; url not has "id="; see "Analysis History"
9. Back goes back to the list → click css "a[href*='resume-analyser?id=']" #1; see "Your Resume Analysis"; click css "[aria-label='Back']"; url not has "id="; see "Analysis History"
10. Reloading the report keeps it → click css "a[href*='resume-analyser?id=']" #1; reload; see "Your Resume Analysis"; see "Resume Score"
11. No broken values in the report → click css "a[href*='resume-analyser?id=']" #1; not see "undefined"; not see "NaN"; not see "[object Object]"; not see "Loading your report…"
12. Download report (PDF) opens the print dialog, and the printed report has every part → click css "a[href*='resume-analyser?id=']" #1; see "Resume Score"; print "Download report (PDF)"; see "Resume Score"; see "ATS & Resume Checks"; see "Skill Evidence"; not see "Analysis history"; not see "Download report (PDF)"
13. The report loads in time and once → click css "a[href*='resume-analyser?id=']" #1; wait 2s; api "resume-analyses/" status 200; api "resume-analyses/" under 3s; api "resume-analyses/" at most 1 time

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

## Analyse a real resume [local] [test] [signed out]
1. Signed out, Proceed analyses the resume and shows only the score with a prompt for the rest (nothing is saved) → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; see "Resume Score"; see "See the complete picture"; see "View full analysis"; not see "Skill Evidence"; ui "Signed-out score" around "Resume Score"

## Analyse a real resume [local] [test] [signed in]
One condition, so each run adds just one report to the logged-in account's Analysis History.
1. Proceed analyses the resume, opens the full report, saves it to Analysis History → click "Analyse resume"; upload "resumes/Manikandan_Resume.pdf"; send "/ats/check"; send "resume-analyses"; click "Proceed"; wait 30s; url has "id="; see "Your Resume Analysis"; see "Resume Score"; see "Checks passed"; see "Need attention"; see "Issues to fix"; see "things to fix first"; see "ATS & Resume Checks"; see "Skill Evidence"; see "Download report (PDF)"; api "/ats/check" status 200; api "/ats/check" under 60s; api "/ats/check" at most 1 time; api "resume-analyses" at most 1 time; ui "New report: score" around "Resume Score"; ui "New report: ATS checks" around "ATS & Resume Checks"; ui "New report: skill evidence" around "Skill Evidence"; click "Analysis history"; url not has "id="; see "Manikandan_Resume"; see "View Analysis"

## Every resume in resumes/ [local] [test] [signed out]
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

## Every resume in resumes/ [local] [test] [signed in]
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
6. Signed-out report link → open "/apps/resume-analyser?id=qa-bot-no-such-report"; ui "Log in to see this analysis" around "Log in to see this analysis"

## UI from History [desktop] [signed in]
1. A history row → ui "History row" css "a[href*='resume-analyser?id=']" #1
2. Score summary → click css "a[href*='resume-analyser?id=']" #1; ui "Score" around "Resume Score"
3. Top fixes → click css "a[href*='resume-analyser?id=']" #1; ui "Top fixes" around "things to fix first"
4. ATS checks → click css "a[href*='resume-analyser?id=']" #1; ui "ATS & Resume Checks" around "ATS & Resume Checks"
5. Skill evidence → click css "a[href*='resume-analyser?id=']" #1; ui "Skill Evidence" around "Skill Evidence"

## UI [mobile]
1. Page header → ui "Header (mobile)" around "Resume analyser"
2. Upload box → click "Analyse resume"; see "Upload resume"; ui "Upload box (mobile)" css "[role='dialog']"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. Saving the PDF from the print dialog itself (the bot checks the dialog opens and how the page prints)
