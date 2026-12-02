# Skill assessment (candidate side): test conditions

Run: `qa-bot next <env> /apps/skill-assessment --conditions=next-skill-assessment.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
Flow: pick a resume → pick one of its skills → assessment details → 30 questions → the scored report at /apps/skill-assessment/<report id>.
On test / prod nothing is ever submitted (non-GET requests are answered by the bot). Picking a resume already sends it to the generate API, so the skills, test and report steps run only on local (sections tagged [local]).
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local].
An assessment in progress is kept in the browser, so a condition that needs a fresh start begins with `forget "skill-assessment"` (never touches the sign-in).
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

## Resume step [signed in]
1. Signed in, the profile resume is read (or a resume is asked for) → forget "skill-assessment"; wait 3s; not see "Checking your profile…"; not see "undefined"

## Report links
1. An unknown report says so → open "/apps/skill-assessment/qa-bot-no-such-report"; see "Report not found"; see "This report isn’t in your account. It may belong to someone else, or the link is wrong."; see "Go to Skill Assessment"
2. Go to Skill Assessment goes back → open "/apps/skill-assessment/qa-bot-no-such-report"; click "Go to Skill Assessment"; url not has "qa-bot-no-such-report"; see "Skill Assessment"
3. A missing report shows its title and Back, but no New assessment → open "/apps/skill-assessment/qa-bot-no-such-report"; see "Skill Assessment Report"; count css "[aria-label='Back']" at least 1; not see "New assessment"

## Skills step [local]
1. A resume gives a list of skills to pick → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; see "Assessments matched to your resume"; see "Each one tests a skill from your resume. Pick the assessment you want to take."; count css "[role='radio']" at least 1
2. Continue opens the picked skill's details → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; see "Before you start"; see "Start assessment"
3. A skill can be added by hand → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; type "QaBotSkill" in "Add another skill"; click "Add"; see "QaBotSkill"
4. Assessment History shows below the skills → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; see "Assessment History"

## Assessment details [local]
1. The details show questions, duration, difficulty and pass mark → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; see "Questions"; see "Duration"; see "Difficulty"; see "Pass mark"; see "18 / 30"
2. The rules are listed → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; see "Before you start"; see "Each question has one right answer. You can skip a question and come back to it before you submit."
3. Choose another assessment goes back to the skills → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Choose another assessment"; see "Assessments matched to your resume"

## Start [local] [signed out]
1. Signed out, Start assessment asks you to log in → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"

## Test [local] [signed in]
1. Start opens question 1 of 30 with the timer → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; see "Question 1 of 30"; see "Time left"; see "0 of 30 answered"
2. Picking an answer counts it → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] [role='radio']" #1; see "1 of 30 answered"
3. Next and Previous move between questions → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Next"; see "Question 2 of 30"; click "Previous"; see "Question 1 of 30"
4. Skip moves on without an answer → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Skip"; see "Question 2 of 30"; see "0 of 30 answered"
5. Clear answer takes the answer back → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] [role='radio']" #1; click "Clear answer"; see "0 of 30 answered"
6. The question list jumps to a question → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label^='Question 5']"; see "Question 5 of 30"
7. Submit with questions left warns how many → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; see "Submit your test?"; see "30 questions are still unanswered. Unanswered questions score zero."; see "Keep answering"
8. Keep answering goes back to the test → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click "Keep answering"; not see "Submit your test?"; see "Question 1 of 30"
9. A reload carries on with the same test → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] [role='radio']" #1; reload; see "1 of 30 answered"

## Report [local] [signed in]
1. Submitting opens the scored report → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] [role='radio']" #1; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; url has "/apps/skill-assessment/"; see "out of 30 correct"; see "Pass mark"
2. The report has the breakdown, insights and answer review → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; see "Skill breakdown"; see "Insights"; see "Answer review"; see "Every question with your answer and the right one."
3. The answer filter shows only skipped answers → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click "Skipped"; see "Not answered"
4. The report is in Assessment History → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click "New assessment"; see "Assessment History"; see "View Report"

## API [desktop] [local]
1. Generating from a resume is one call, in under 60 s → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; api "generate" under 60s; api "generate" at most 1 time

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Page header → forget "skill-assessment"; ui "Header" around "Skill Assessment"
2. Resume card → forget "skill-assessment"; ui "Resume card" around "Upload your resume"
3. Resume card with an error → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; ui "Resume error" around "Upload your resume"
4. Report not found → open "/apps/skill-assessment/qa-bot-no-such-report"; ui "Report not found" around "Report not found"

## UI flow [desktop] [local]
1. Skills cards → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; ui "Skills" around "Assessments matched to your resume"
2. One skill card → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; ui "Skill card" css "[role='radio']"
3. Assessment details → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; ui "Details" around "Before you start"

## UI test [desktop] [local] [signed in]
1. Question card → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question" around "Question 1 of 30"
2. Question list and Submit → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question list" around "Questions"
3. Submit box → forget "skill-assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 20s; click css "[role='radio']" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; ui "Submit box" css "[role='dialog']"

## UI [mobile]
1. Page header → forget "skill-assessment"; ui "Header (mobile)" around "Skill Assessment"
2. Resume card → forget "skill-assessment"; ui "Resume card (mobile)" around "Upload your resume"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. The test submits itself when the 30-minute timer runs out (and the timer turns red in the last 5 minutes)
2. Signed out, Start assessment then logging in starts the test by itself
3. Every answer right and wrong in the answer review matches the explanation
