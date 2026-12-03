# Skill assessment (candidate side): test conditions

Run: `qa-bot next <env> /apps/skill-assessment --conditions=next-skill-assessment.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
Flow: pick a resume → pick one of its skills → assessment details → 30 questions → the scored report at /apps/skill-assessment/<report id>.
On test / prod nothing is ever submitted (non-GET requests are answered by the bot). Picking a resume sends it straight to the generate API (POST /dashboard/generate), so every condition that goes past the resume step starts with `send "/dashboard/generate"`: on local / test that one call really goes out. It only reads the resume's skills (and, at Start, writes or reuses that skill's 30 questions on the assessment service); signed out nothing is saved to any account. `send` fails on prod, so those sections are tagged [local] [test]. Scoring a test (/dashboard/evaluate) saves a report, so Report stays [local].
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local] / [test] / [prod]. Negative cases are in the `: negative` sections or marked (negative).
An assessment in progress is kept in the tab's sessionStorage (`impacteers-skill-assessment`; a signed-out Start sets `impacteers-skill-assessment-pending-start`), so a condition that needs a fresh start begins with `forget "skill-assessment"` (never touches the sign-in).
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png is not a resume; big-resume.pdf is over 5 MB).

What the report shows besides pass / fail:
- **Each screenshot** has a numbered box round everything a step checked (box 3 = step 3). Click a screenshot to step through all of them with ‹ › (or ← →); under each one: pass / fail, where, and every step in plain words.
- **API calls tab**: every API call with status and time in ms and seconds, grouped by endpoint, "Same call more than once", and a curl with Copy buttons. Responses are formatted, coloured JSON.
- **UI tab**: each `ui` step gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size.

Page: `/apps/skill-assessment`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only the signed-out run; [signed in] sections are skipped.
- `Auth: signed in`: only the signed-in run; [signed out] sections are skipped. A Chrome window opens and waits for you to log in yourself (OTP too); every signed-in run asks again (the login box opens by itself), so you always test with the account you log in with.
- `Auth: both`: signed out first, then signed in (you log in once, as above).
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line; "As the conditions file says" in the app uses it.


## Page header
1. The heading and line are shown → forget "skill-assessment"; see "Skill Assessment"; see "Pick a skill from your resume, answer 30 questions on it and see where you stand."
2. No broken values → forget "skill-assessment"; not see "undefined"; not see "NaN"; not see "[object Object]"

## Resume step [signed out]
1. Signed out, it asks for a resume → forget "skill-assessment"; see "Upload your resume"; see "We'll build the questions from the skills on your resume."; see "PDF, DOC or DOCX (5 MB max)"
2. A file that is not a resume type is refused → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; see "Please upload your resume as a PDF, DOC, or DOCX file."
3. A file over 5 MB is refused → forget "skill-assessment"; upload "files/big-resume.pdf"; see "File is too large"; see "Please upload a resume that is 5 MB or smaller."
4. A refused file can be changed → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; see "Change resume"

## Resume step: negative [signed out]
Checked in the browser before anything is sent (resumeFileErrorKind: over 5 MB first, then the extension must be .pdf, .doc or .docx).
1. (negative) A .txt resume is refused → forget "skill-assessment"; upload "files/resume.txt"; see "Unsupported file format"; see "Please upload your resume as a PDF, DOC, or DOCX file."
2. (negative) A file with no extension is refused → forget "skill-assessment"; upload "files/resume"; see "Unsupported file format"
3. (negative) An image over 5 MB is "too large", not "unsupported" (size is checked first) → forget "skill-assessment"; upload "files/big-photo.png"; see "File is too large"; not see "Unsupported file format"
4. (negative) A refused file sends nothing and stays on the resume step → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; not see "Analysing your skills…"; not see "Assessments matched to your resume"
5. (negative) A refused file is marked Failed, not Complete → forget "skill-assessment"; upload "files/photo.png"; see "photo.png"; see "Failed"; not see "Complete"
6. (negative) Delete takes a refused file away and brings back the drop zone → forget "skill-assessment"; upload "files/photo.png"; click "Delete"; not see "photo.png"; not see "Unsupported file format"; see "PDF, DOC or DOCX (5 MB max)"
7. (negative) A refused file is not kept over a reload → forget "skill-assessment"; upload "files/photo.png"; reload; see "Upload your resume"; not see "photo.png"; not see "Unsupported file format"
8. (negative) Signed out there is no Assessment History, Continue or Start before a resume → forget "skill-assessment"; not see "Assessment History"; not see "Continue"; not see "Start assessment"

## Resume step: real resumes [signed out] [local] [test]
`send "/dashboard/generate"` lets the resume through to the generate API: it only reads the resume's skills (nothing is saved for a guest).
1. A .docx resume gives assessment cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Killivalavan_S.docx"; wait 60s; see "Assessments matched to your resume"; count css "[role='radiogroup'] label" at least 1
2. An upper-case .PDF extension is accepted → forget "skill-assessment"; send "/dashboard/generate"; upload "files/UPPER-CASE.PDF"; wait 20s; not see "Unsupported file format"; not see "File is too large"
3. A good resume after a refused one goes through → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; not see "Unsupported file format"
4. (negative) Exactly 5 MB is allowed (the limit is over 5 MB) → forget "skill-assessment"; send "/dashboard/generate"; upload "files/exactly-5mb.pdf"; wait 5s; not see "File is too large"
5. (negative) A text file renamed .pdf passes the browser check but the API refuses it → forget "skill-assessment"; send "/dashboard/generate"; upload "files/text-renamed.pdf"; wait 20s; see "We couldn't create your assessment"; see "Try again"; not see "Assessments matched to your resume"
6. (negative) An empty PDF is refused by the API → forget "skill-assessment"; send "/dashboard/generate"; upload "files/empty.pdf"; wait 20s; see "We couldn't create your assessment"; see "Try again"

## Skills step [signed out] [local] [test]
1. A resume gives a list of skills to pick → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; see "Each one tests a skill from your resume. Pick the assessment you want to take."; count css "[role='radiogroup'] label" at least 1
2. Each card shows its length → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "30 questions · 30 min"
3. Picking a card shows Continue → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; see "Continue"
4. Continue opens the picked skill's details → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; see "Start assessment"
5. Only six cards show until View more → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; count css "[role='radiogroup'] label" at most 6; click "View more" if there; see "Assessments matched to your resume"
6. The skills are kept over a reload → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; reload; see "Assessments matched to your resume"; not see "Upload your resume"
7. Clearing the saved progress starts over → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; forget "skill-assessment"; see "Upload your resume"; not see "Assessments matched to your resume"

## Skills step: negative [signed out] [local] [test]
1. (negative) With no skill picked there is no Continue → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Continue"
2. (negative) Only one skill can be picked: a second pick replaces the first → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click css "[role='radiogroup'] label" #2; count css "[role='radiogroup'] label[data-selected]" is 1
3. (negative) The add-a-skill box is hidden for now → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Add another skill"
4. (negative) Signed out there is no Assessment History under the skills → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Assessment History"

## Assessment details [signed out] [local] [test]
1. The details show questions, duration, difficulty and pass mark → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; see "Questions"; see "Duration"; see "30 min"; see "Difficulty"; see "Pass mark"; see "18 / 30"
2. The rules are listed → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; see "You have 30 minutes. The timer starts when the questions open and the test submits itself when time runs out."; see "Each question has one right answer. You can skip a question and come back to it before you submit."; see "Your report, with the right answers and explanations, opens as soon as you submit."
3. Choose another assessment goes back to the skills, the same card still picked → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Choose another assessment"; see "Assessments matched to your resume"; count css "[role='radiogroup'] label[data-selected]" is 1; see "Continue"
4. The details are kept over a reload → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; reload; see "Before you start"; see "Start assessment"

## Start: negative [signed out] [local] [test]
1. (negative) Signed out, Start assessment asks you to log in → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; see "Create an account or log in to take this skill assessment and get your score report."
2. (negative) Signed out, Start does not prepare questions or open the test → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; not see "Preparing your questions…"; not see "Question 1 of 30"
3. (negative) Closing the login box leaves you on the details → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; press "Escape"; not see "Log in to start the assessment"; see "Before you start"; see "Start assessment"

## Test [signed in] [local] [test]
Start sends the picked skill to `/dashboard/generate` again: it writes (or reuses) that skill's 30 questions. Nothing is scored here.
1. Start opens question 1 of 30 with the timer → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; see "Question 1 of 30"; count css "[role='timer']" is 1; count css "[aria-label='0 of 30 answered']" at least 1
2. An answer counts once it is saved with Next → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; count css "[aria-label='1 of 30 answered']" at least 1
3. Next and Previous move between questions → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; see "Question 2 of 30"; click "Previous"; see "Question 1 of 30"
4. Skip moves on without an answer → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Skip"; see "Question 2 of 30"; count css "[aria-label='0 of 30 answered']" at least 1
5. Clear answer takes the answer back → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Clear answer"; see "Skip"; not see "Clear answer"
6. The question list jumps to a question → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Question 5']"; see "Question 5 of 30"
7. Submit with questions left warns how many → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; see "Submit your test?"; see "30 questions are still unanswered. Unanswered questions score zero."; see "Keep answering"
8. Keep answering goes back to the test → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click "Keep answering"; not see "Submit your test?"; see "Question 1 of 30"

## Test: negative [signed in] [local] [test]
1. (negative) The first question's Previous is disabled → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; count css "button[disabled]:has-text('Previous')" is 1
2. (negative) A picked but unsaved answer does not count → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; count css "[aria-label='0 of 30 answered']" at least 1; see "Clear answer"
3. (negative) Submit with one saved answer warns about the other 29 → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; click "Submit test"; see "29 questions are still unanswered. Unanswered questions score zero."
4. (negative) A reload mid-test keeps the test and its saved answers → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; reload; see "Question 2 of 30"; count css "[aria-label='1 of 30 answered']" at least 1
5. (negative) Leaving mid-test for another page and coming back carries on → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; open "/apps/jobs"; open "/apps/skill-assessment"; see "Question 1 of 30"; count css "[role='timer']" is 1
6. (negative) Clearing the saved progress mid-test loses the test → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; forget "skill-assessment"; see "Upload your resume"; not see "Question 1 of 30"

## Report [local] [signed in]
1. Submitting opens the scored report → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; url has "/apps/skill-assessment/"; see "out of 30 correct"; see "Pass mark"
2. The report has the breakdown, insights and answer review → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; see "Skill breakdown"; see "Insights"; see "Answer review"; see "Every question with your answer and the right one."
3. The answer filter shows only skipped answers → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click "Skipped"; see "Not answered"
4. The report is in Assessment History → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click "New assessment"; see "Assessment History"; see "View Report"
5. (negative) After submitting, the page starts a new assessment, not the old test → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; open "/apps/skill-assessment"; not see "Question 1 of 30"

## API [desktop] [local] [test]
1. Generating from a resume is one call, in under 60 s → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; api "/dashboard/generate" under 60s; api "/dashboard/generate" at most 1 time

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Page header → forget "skill-assessment"; ui "Header" around "Skill Assessment"
2. Resume card → forget "skill-assessment"; ui "Resume card" around "Upload your resume"
3. Resume card with an error → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; ui "Resume error" around "Upload your resume"
4. Report not found → open "/apps/skill-assessment/qa-bot-no-such-report"; ui "Report not found" around "Report not found"

## UI flow [desktop] [local] [test]
1. Skills cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; ui "Skills" around "Assessments matched to your resume"
2. One skill card → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; ui "Skill card" css "[role='radiogroup'] label"
3. Assessment details → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; ui "Details" around "Before you start"

## UI test [desktop] [signed in] [local] [test]
1. Question card → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question" around "Question 1 of 30"
2. Question list and Submit → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question list" around "Questions"
3. Submit box → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; ui "Submit box" css "[role='dialog']"

## UI [mobile]
1. Page header → forget "skill-assessment"; ui "Header (mobile)" around "Skill Assessment"
2. Resume card → forget "skill-assessment"; ui "Resume card (mobile)" around "Upload your resume"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. The test submits itself when the 30-minute timer runs out (and the timer turns red in the last 5 minutes)
2. Signed out, Start assessment then logging in starts the test by itself (needs a real login)
3. Every answer right and wrong in the answer review matches the explanation
4. Signed in with a resume on My Profile, it is read straight away (no upload box); a profile resume replaced elsewhere starts the flow over
5. The skill-preparing errors ("Your questions are taking longer than usual. Please try again in a minute." / "We couldn't load your questions. Please try again.") need a slow or broken API
