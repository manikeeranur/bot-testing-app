# Skill assessment (candidate side): test conditions

Run: `qa-bot next <env> /apps/skill-assessment --conditions=next-skill-assessment.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
Flow: pick a resume → pick one of its skills → assessment details → 30 questions → the scored report at /apps/skill-assessment/<report id>. There is no list to browse, no search box and no filter dropdown: the assessments come from the skills on the resume. The only things a user fills in are the resume file, the skill cards, the answer options and the report's answer filter; each has its own positive and negative checks below.
On test / prod nothing is ever submitted (non-GET requests are answered by the bot). Reading a resume calls the generate API (POST /dashboard/generate), so every condition that goes past the resume step starts with `send "/dashboard/generate"`: on local / test that one call really goes out. It only reads the resume's skills; signed out nothing is saved to any account. `send` fails on prod, so those sections are tagged [local] [test].
**Start assessment and Submit test are [local] only.** Start opens the timed 30-minute test (and writes that skill's 30 questions on the assessment service); Submit scores it and saves a report to the account. Signed-in sections on test stop on the details page, just before Start.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local] / [test] / [prod]. Negative cases are in the `: negative` sections or marked (negative).
An assessment in progress is kept in the tab's sessionStorage (`impacteers-skill-assessment`; a signed-out Start sets `impacteers-skill-assessment-pending-start`), so a condition that needs a fresh start begins with `forget "skill-assessment"` (never touches the sign-in).
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png is not a resume; big-resume.pdf is over 5 MB).

How this file is laid out:
- **Real user journeys come first**: what a person really does in one sitting (open the page, upload the wrong file, fix it, pick a skill, read the rules, change their mind, try to start, use a phone).
- **Signed out** you upload a resume; the upload-box rules run signed out only.
- **Signed in** the page reads the resume on My Profile by itself (no upload box), so signed-in conditions need an account **with a resume on My Profile** (any upload signed in puts one there, see "Signed in: real uploads [local]"). The history and report sections also need an account with **at least one finished assessment**. They don't assume which skills or scores the account has.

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


## Real user journeys [signed out]
A first-time visitor, before any resume is read.
1. A visitor lands, reads what the page does and sees where to put their resume → forget "skill-assessment"; see "Skill Assessment"; see "Pick a skill from your resume, answer 30 questions on it and see where you stand."; see "Upload your resume"; see "We'll build the questions from the skills on your resume."; see "PDF, DOC or DOCX (5 MB max)"; not see "Assessment History"
2. They pick a photo by mistake, read the error, delete it and are back at the drop zone → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; see "Please upload your resume as a PDF, DOC, or DOCX file."; click "Delete"; not see "photo.png"; not see "Unsupported file format"; see "PDF, DOC or DOCX (5 MB max)"
3. They try a huge scanned PDF, are told it is too big, and the page offers to change it → forget "skill-assessment"; upload "files/big-resume.pdf"; see "File is too large"; see "Please upload a resume that is 5 MB or smaller."; see "Change resume"; not see "Analysing your skills…"

## Real user journeys: with a resume [signed out] [local] [test]
The resume really goes to the generate API (it only reads skills; nothing is saved for a guest). Start only opens the login box signed out, so nothing is started.
1. Uploads a resume, picks the first assessment, reads the rules and is asked to log in at Start → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; see "18 / 30"; click "Start assessment"; see "Log in to start the assessment"; see "Create an account or log in to take this skill assessment and get your score report."
2. Wrong file first, then the right resume, all the way to the details → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; not see "Unsupported file format"; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; see "Start assessment"
3. Changes their mind on the details page, goes back and picks another skill → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Choose another assessment"; click css "[role='radiogroup'] label" #2; count css "[role='radiogroup'] label[data-selected]" is 1; click "Continue"; see "Before you start"
4. Closes the login box with Escape and is still on the details, nothing started → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; press "Escape"; not see "Log in to start the assessment"; see "Before you start"; not see "Preparing your questions…"; not see "Question 1 of 30"
5. Wanders off to Jobs and comes back: the picked skill's details are still there → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; open "/apps/jobs"; open "/apps/skill-assessment"; see "Before you start"; see "Start assessment"
6. Opens View more to see every skill before picking → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click "View more" if there; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; see "Continue"

## Real user typos [signed out]
Addresses typed or pasted wrong.
1. (negative) A misspelt page address asks to sign in instead of opening the assessment (not a public page) → open "/apps/skill-assesment"; url has "auth=signin"; not see "Upload your resume"
2. (negative) A report id that does not exist ends on the empty report page with a way back → open "/apps/skill-assessment/qa-bot-no-such-report"; see "Go to Skill Assessment"; not see "Skill breakdown"; not see "Answer review"
3. (negative) Go to Skill Assessment from a bad report link opens the start page → open "/apps/skill-assessment/qa-bot-no-such-report"; click "Go to Skill Assessment"; url not has "qa-bot-no-such-report"; see "Upload your resume"
4. (negative) A report link with spaces in its id does not break the page → open "/apps/skill-assessment/qa%20bot%20report"; see "Go to Skill Assessment"; not see "undefined"
5. (negative) A report link with a stray % in it does not break the page (the page decodes the id a second time) → open "/apps/skill-assessment/100%25"; see "Go to Skill Assessment"
6. (negative) A report link with an emoji in its id does not break the page → open "/apps/skill-assessment/%F0%9F%98%80"; see "Go to Skill Assessment"
7. (negative) A trailing slash still opens the page → open "/apps/skill-assessment/"; see "Skill Assessment"; see "Upload your resume"
8. (negative) A made-up query string is ignored → open "/apps/skill-assessment?step=test&skill=Java"; see "Upload your resume"; not see "Question 1 of 30"

## Real user on a phone [mobile] [signed out]
1. The heading comes first, the upload card under it → forget "skill-assessment"; order "Skill Assessment" before "Upload your resume"; see "PDF, DOC or DOCX (5 MB max)"
2. A wrong file on a phone shows the error and Change resume → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; see "Change resume"
3. A file too large on a phone shows its own error → forget "skill-assessment"; upload "files/big-resume.pdf"; see "File is too large"
4. The bottom menu is there → forget "skill-assessment"; count css "nav[aria-label='Main']" is 1

## Real user on a phone: with a resume [mobile] [signed out] [local] [test]
1. On a phone: upload, pick, Continue, and Start asks to log in → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; click "Start assessment"; see "Log in to start the assessment"
2. On a phone the first six cards show before View more → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; count css "[role='radiogroup'] label" at most 6

## Signed in: real user journeys [signed in] [local] [test]
Needs a resume on My Profile. The page reads it by itself (the generate call is let through). These stop on the details page and never press Start.
1. A returning user's profile resume is read straight away, with no upload box → forget "skill-assessment"; send "/dashboard/generate"; not see "PDF, DOC or DOCX (5 MB max)"; wait 30s; see "Assessments matched to your resume"; not see "Upload your resume"
2. Picks a skill and reads everything before starting: length, difficulty, pass mark and rules → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; see "Questions"; see "Duration"; see "30 min"; see "Difficulty"; see "Pass mark"; see "18 / 30"; see "You have 30 minutes. The timer starts when the questions open and the test submits itself when time runs out."; see "Start assessment"
3. Signed in, the details page has no login box before Start → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; not see "Log in to start the assessment"
4. Not ready yet: goes back with Choose another assessment, the same card still picked → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Choose another assessment"; see "Assessments matched to your resume"; count css "[role='radiogroup'] label[data-selected]" is 1; see "Continue"
5. Leaves for Jobs on the details page and comes back to the same place → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; open "/apps/jobs"; open "/apps/skill-assessment"; see "Before you start"; see "Start assessment"
6. A reload on the details page keeps it → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; reload; see "Before you start"
7. Their past reports show under the skills → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; see "Assessment History"; count css "a[href^='/apps/skill-assessment/']" at least 1

## Signed in: skill cards [signed in] [local] [test]
The same card rules as signed out, on the profile resume's skills.
1. With no card picked there is no Continue → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; not see "Continue"
2. A second pick replaces the first → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click css "[role='radiogroup'] label" #2; count css "[role='radiogroup'] label[data-selected]" is 1
3. Each card shows its length → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; see "30 questions · 30 min"
4. View more then View less goes back to six cards → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click "View more" if there; click "View less" if there; count css "[role='radiogroup'] label" at most 6

## Signed in: real user typos [signed in]
1. (negative) A report id that is not in the account says so → open "/apps/skill-assessment/qa-bot-no-such-report"; see "Report not found"; see "This report isn’t in your account. It may belong to someone else, or the link is wrong."; see "Go to Skill Assessment"
2. (negative) A report not found has no New assessment button (only shown on a real report) → open "/apps/skill-assessment/qa-bot-no-such-report"; see "Report not found"; not see "New assessment"
3. (negative) A report link with an emoji in its id says not found → open "/apps/skill-assessment/%F0%9F%98%80"; see "Report not found"
4. (negative) A misspelt page address shows Page not found → open "/apps/skill-assesment"; see "Page not found"; see "Return to the homepage"

## Signed in: Assessment History [signed in]
Needs at least one finished assessment. Only reads (GET), so it runs on every env. Waits 30 s so the profile resume has been read (the history hides while it is).
1. The history lists the finished reports, each with a score ring → forget "skill-assessment"; wait 30s; see "Assessment History"; count css "a[href^='/apps/skill-assessment/']" at least 1; count css "[role='img'][aria-label^='Score ']" at least 1
2. A report card opens its report page → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; url has "/apps/skill-assessment/"; see "Skill breakdown"; see "Insights"; see "Answer review"; see "Every question with your answer and the right one."
3. The report page has every answer filter → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; count css "[role='tab']:has-text('All')" is 1; count css "[role='tab']:has-text('Correct')" is 1; count css "[role='tab']:has-text('Wrong')" is 1; count css "[role='tab']:has-text('Skipped')" is 1; see "Pass mark"
4. Each answer filter can be picked and All brings every question back → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; click css "[role='tab']:has-text('Correct')"; click css "[role='tab']:has-text('Wrong')"; click css "[role='tab']:has-text('Skipped')"; click css "[role='tab']:has-text('All')"; see "Question 1"
5. The report still opens after the tab forgets it (it is read from the account) → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; forget "skill-assessment-report"; see "Skill breakdown"; not see "Report not found"
6. New assessment on a report goes back to the start page → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; click "New assessment"; url not has "/apps/skill-assessment/"; see "Pick a skill from your resume, answer 30 questions on it and see where you stand."
7. No broken values on a report → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; not see "undefined"; not see "NaN"; not see "[object Object]"

## Signed in: History on a phone [mobile] [signed in]
On a phone the card's "View Report" word is hidden (only the arrow shows); the whole card opens the report.
1. A report card opens its report on a phone → forget "skill-assessment"; wait 30s; click css "a[href^='/apps/skill-assessment/']" #1; wait 3s; see "Skill breakdown"; see "New assessment"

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
2. (negative) A resume saved as plain text with a resume-like name is still refused → forget "skill-assessment"; upload "files/qa-resume.txt"; see "Unsupported file format"
3. (negative) A file with no extension is refused → forget "skill-assessment"; upload "files/resume"; see "Unsupported file format"
4. (negative) An image over 5 MB is "too large", not "unsupported" (size is checked first) → forget "skill-assessment"; upload "files/big-photo.png"; see "File is too large"; not see "Unsupported file format"
5. (negative) A refused file sends nothing and stays on the resume step → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; not see "Analysing your skills…"; not see "Assessments matched to your resume"
6. (negative) A refused file is marked Failed, not Complete → forget "skill-assessment"; upload "files/photo.png"; see "photo.png"; see "Failed"; not see "Complete"
7. (negative) A second wrong file replaces the first one in the list → forget "skill-assessment"; upload "files/photo.png"; see "photo.png"; upload "files/resume.txt"; see "resume.txt"; not see "photo.png"
8. (negative) Fixing a too-large file with a wrong-type one swaps the error → forget "skill-assessment"; upload "files/big-resume.pdf"; see "File is too large"; upload "files/photo.png"; see "Unsupported file format"; not see "File is too large"
9. (negative) A refused file is not kept over a reload → forget "skill-assessment"; upload "files/photo.png"; reload; see "Upload your resume"; not see "photo.png"; not see "Unsupported file format"
10. (negative) Signed out there is no Assessment History, Continue or Start before a resume → forget "skill-assessment"; not see "Assessment History"; not see "Continue"; not see "Start assessment"

## Resume step: real resumes [signed out] [local] [test]
`send "/dashboard/generate"` lets the resume through to the generate API: it only reads the resume's skills (nothing is saved for a guest).
1. A .docx resume gives assessment cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Killivalavan_S.docx"; wait 60s; see "Assessments matched to your resume"; count css "[role='radiogroup'] label" at least 1
2. An upper-case .PDF extension is accepted → forget "skill-assessment"; send "/dashboard/generate"; upload "files/UPPER-CASE.PDF"; wait 20s; not see "Unsupported file format"; not see "File is too large"
3. An old Word .doc passes the browser check → forget "skill-assessment"; send "/dashboard/generate"; upload "files/resume.doc"; wait 20s; not see "Unsupported file format"; not see "File is too large"
4. A resume whose file name has spaces and brackets is accepted → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/VIJAY_ANAND_Resume (2).pdf"; wait 30s; not see "Unsupported file format"; see "Assessments matched to your resume"
5. The analysing message shows while the resume is read → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; see "Analysing your skills…"; see "Reading your resume and preparing your questions. This can take a minute the first time."
6. (negative) Exactly 5 MB is allowed (the limit is over 5 MB) → forget "skill-assessment"; send "/dashboard/generate"; upload "files/exactly-5mb.pdf"; wait 5s; not see "File is too large"
7. (negative) A text file renamed .pdf passes the browser check but the API refuses it → forget "skill-assessment"; send "/dashboard/generate"; upload "files/text-renamed.pdf"; wait 20s; see "We couldn't create your assessment"; see "Try again"; not see "Assessments matched to your resume"
8. (negative) An empty PDF is refused by the API → forget "skill-assessment"; send "/dashboard/generate"; upload "files/empty.pdf"; wait 20s; see "We couldn't create your assessment"; see "Try again"
9. (negative) An empty Word file is refused by the API → forget "skill-assessment"; send "/dashboard/generate"; upload "files/empty.docx"; wait 20s; see "We couldn't create your assessment"; see "Try again"
10. (negative) A PDF that is not a resume never opens a test → forget "skill-assessment"; send "/dashboard/generate"; upload "files/not-a-resume.pdf"; wait 30s; not see "Before you start"; not see "Question 1 of 30"
11. (negative) After an API refusal a good resume goes through and the error clears → forget "skill-assessment"; send "/dashboard/generate"; upload "files/empty.pdf"; wait 20s; see "We couldn't create your assessment"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; not see "We couldn't create your assessment"

## Skills step [signed out] [local] [test]
1. A resume gives a list of skills to pick → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"; see "Each one tests a skill from your resume. Pick the assessment you want to take."; count css "[role='radiogroup'] label" at least 1
2. Each card shows its length → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "30 questions · 30 min"
3. Picking a card shows Continue → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; see "Continue"
4. Only six cards show until View more → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; count css "[role='radiogroup'] label" at most 6; click "View more" if there; see "Assessments matched to your resume"
5. View more then View less goes back to six cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click "View more" if there; click "View less" if there; count css "[role='radiogroup'] label" at most 6
6. The last card can be picked too → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click "View more" if there; click css "[role='radiogroup'] label" #-1; see "Continue"; count css "[role='radiogroup'] label[data-selected]" is 1
7. The skills are kept over a reload → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; reload; see "Assessments matched to your resume"; not see "Upload your resume"
8. Clearing the saved progress starts over → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; forget "skill-assessment"; see "Upload your resume"; not see "Assessments matched to your resume"

## Skills step: negative [signed out] [local] [test]
1. (negative) With no skill picked there is no Continue → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Continue"
2. (negative) Only one skill can be picked: a second pick replaces the first → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click css "[role='radiogroup'] label" #2; count css "[role='radiogroup'] label[data-selected]" is 1
3. (negative) Clicking the same card twice keeps it picked → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click css "[role='radiogroup'] label" #1; count css "[role='radiogroup'] label[data-selected]" is 1; see "Continue"
4. (negative) The add-a-skill box is hidden for now → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Add another skill"; not see "Type a skill, e.g. Java"
5. (negative) Signed out there is no Assessment History under the skills → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; not see "Assessment History"

## Assessment details [signed out] [local] [test]
1. The details show questions, duration, difficulty and pass mark → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; see "Questions"; see "Duration"; see "30 min"; see "Difficulty"; see "Pass mark"; see "18 / 30"
2. The rules are listed → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; see "Before you start"; see "You have 30 minutes. The timer starts when the questions open and the test submits itself when time runs out."; see "Each question has one right answer. You can skip a question and come back to it before you submit."; see "Your report, with the right answers and explanations, opens as soon as you submit."
3. The details are kept over a reload → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; reload; see "Before you start"; see "Start assessment"

## Start: negative [signed out] [local] [test]
1. (negative) Signed out, Start does not prepare questions or open the test → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; not see "Preparing your questions…"; not see "Question 1 of 30"
2. (negative) A Start left waiting signed out does not carry over to a fresh visit → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; see "Log in to start the assessment"; press "Escape"; reload; see "Before you start"; not see "Log in to start the assessment"; not see "Preparing your questions…"

## Test [desktop] [signed in] [local]
Local only: Start opens the timed test and writes that skill's 30 questions on the assessment service. Nothing is scored here. On desktop the question list and Submit test are beside the question.
1. Start opens question 1 of 30 with the timer → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; see "Question 1 of 30"; count css "[role='timer']" is 1; count css "[aria-label='0 of 30 answered']" at least 1
2. An answer counts once it is saved with Next → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; count css "[aria-label='1 of 30 answered']" at least 1
3. Next and Previous move between questions → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; see "Question 2 of 30"; click "Previous"; see "Question 1 of 30"
4. Skip moves on without an answer → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Skip"; see "Question 2 of 30"; count css "[aria-label='0 of 30 answered']" at least 1
5. Clear answer takes the answer back → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Clear answer"; see "Skip"; not see "Clear answer"
6. The question list jumps to a question → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Question 5']"; see "Question 5 of 30"
7. The question list explains its colours → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; see "Questions"; see "Answered"; see "Skipped"; see "Visited"; see "Not visited"
8. The last answer option can be picked too → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #-1; count css "[aria-label='Answer options'] label[data-selected]" is 1; see "Next"
9. Submit with questions left warns how many → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; see "Submit your test?"; see "30 questions are still unanswered. Unanswered questions score zero."; see "Keep answering"
10. Keep answering goes back to the test → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click "Keep answering"; not see "Submit your test?"; see "Question 1 of 30"
11. Escape closes the submit box without submitting → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; see "Submit your test?"; press "Escape"; not see "Submit your test?"; see "Question 1 of 30"; not see "Scoring your answers…"

## Test: negative [desktop] [signed in] [local]
1. (negative) The first question's Previous is disabled → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; count css "button[disabled]:has-text('Previous')" is 1
2. (negative) Changing the answer keeps only one option picked → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click css "[aria-label='Answer options'] label" #2; count css "[aria-label='Answer options'] label[data-selected]" is 1
3. (negative) A picked but unsaved answer does not count → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; count css "[aria-label='0 of 30 answered']" at least 1; see "Clear answer"
4. (negative) Clear answer after Next takes the saved answer off the count → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; click "Previous"; click "Clear answer"; count css "[aria-label='0 of 30 answered']" at least 1
5. (negative) Submit with one saved answer warns about the other 29 → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; click "Submit test"; see "29 questions are still unanswered. Unanswered questions score zero."
6. (negative) A reload mid-test keeps the test and its saved answers → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Next"; reload; see "Question 2 of 30"; count css "[aria-label='1 of 30 answered']" at least 1
7. (negative) Leaving mid-test for another page and coming back carries on → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; open "/apps/jobs"; open "/apps/skill-assessment"; see "Question 1 of 30"; count css "[role='timer']" is 1
8. (negative) Clearing the saved progress mid-test loses the test → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; forget "skill-assessment"; not see "Question 1 of 30"

## Test on a phone [mobile] [signed in] [local]
Local only (Start opens the timed test). On a phone the question list is hidden: Submit test only comes on the last question.
1. The test opens on a phone with the timer and no question list → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; see "Question 1 of 30"; count css "[role='timer']" is 1; not see "Not visited"; not see "Submit test"
2. Skip and Previous work on a phone → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Skip"; see "Question 2 of 30"; click "Previous"; see "Question 1 of 30"
3. Picking an answer on a phone turns Skip into Next → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; see "Next"; see "Clear answer"

## Report [local] [signed in]
Local only: Submit test scores the answers and saves a report to the account. Conditions 3 to 6 submit with nothing answered, so every question is Skipped.
1. Submitting opens the scored report → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click css "[aria-label='Answer options'] label" #1; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; url has "/apps/skill-assessment/"; see "out of 30 correct"; see "Pass mark"
2. The report has the breakdown, insights and answer review → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; see "Skill breakdown"; see "Insights"; see "Answer review"; see "Every question with your answer and the right one."
3. A test submitted with nothing answered is Not passed → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; see "Not passed"; see "0 out of 30 correct"
4. The Skipped filter shows the unanswered questions → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click css "[role='tab']:has-text('Skipped')"; see "Not answered"
5. (negative) The Correct and Wrong filters are empty when nothing was answered → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click css "[role='tab']:has-text('Correct')"; see "No questions here."; click css "[role='tab']:has-text('Wrong')"; see "No questions here."; click css "[role='tab']:has-text('All')"; not see "No questions here."
6. The review shows ten questions at a time with Show more → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; see "Show 10 more"
7. The report is in Assessment History → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; click "New assessment"; wait 30s; see "Assessment History"; see "View Report"
8. (negative) After submitting, the page starts a new assessment, not the old test → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; click css "[role='dialog'] button:has-text('Submit test')"; wait 20s; open "/apps/skill-assessment"; not see "Question 1 of 30"

## Signed in: real uploads [local] [signed in]
Local only, and only for an account with **no** resume on My Profile: picking a file then also saves it to My Profile (and fills My Profile's empty parts). After one run the account has a profile resume, so the page skips the upload box from then on.
1. With no profile resume, an uploaded resume gives assessment cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; see "Assessments matched to your resume"
2. With no profile resume, a refused file is still refused signed in → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"
3. With no profile resume, a file over 5 MB is still refused signed in → forget "skill-assessment"; upload "files/big-resume.pdf"; see "File is too large"

## API [desktop] [local] [test]
1. Generating from a resume is one call, in under 60 s → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; api "/dashboard/generate" under 60s; api "/dashboard/generate" at most 1 time

## API signed in [desktop] [signed in]
1. The history is read once, in under 3 s → forget "skill-assessment"; wait 30s; api "/dashboard/reports/" status 200; api "/dashboard/reports/" under 3s; api "/dashboard/reports/" at most 1 time

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Page header → forget "skill-assessment"; ui "Header" around "Skill Assessment"
2. Report not found → open "/apps/skill-assessment/qa-bot-no-such-report"; ui "Report not found" around "Go to Skill Assessment"

## UI signed out [desktop] [signed out]
1. Resume card → forget "skill-assessment"; ui "Resume card" around "Upload your resume"
2. Resume card with an error → forget "skill-assessment"; upload "files/photo.png"; see "Unsupported file format"; ui "Resume error" around "Upload your resume"

## UI flow [desktop] [signed out] [local] [test]
1. Skills cards → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; ui "Skills" around "Assessments matched to your resume"
2. One skill card → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; ui "Skill card" css "[role='radiogroup'] label"
3. Assessment details → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; ui "Details" around "Before you start"
4. Login box at Start → forget "skill-assessment"; send "/dashboard/generate"; upload "resumes/Manikandan_Resume.pdf"; wait 30s; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; ui "Login box" around "Log in to start the assessment"

## UI signed in [desktop] [signed in]
1. Assessment History → forget "skill-assessment"; wait 30s; ui "History" around "Assessment History"
2. One report card → forget "skill-assessment"; wait 30s; ui "Report card" css "a[href^='/apps/skill-assessment/']"

## UI test [desktop] [signed in] [local]
1. Question card → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question" around "Question 1 of 30"
2. Question list and Submit → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; ui "Question list" css "nav[aria-label='Questions']"
3. Submit box → forget "skill-assessment"; send "/dashboard/generate"; wait 30s; see "Assessments matched to your resume"; click css "[role='radiogroup'] label" #1; click "Continue"; click "Start assessment"; wait 30s; click "Submit test"; ui "Submit box" css "[role='dialog']"

## UI [mobile] [signed out]
1. Page header → forget "skill-assessment"; ui "Header (mobile)" around "Skill Assessment"
2. Resume card → forget "skill-assessment"; ui "Resume card (mobile)" around "Upload your resume"
3. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. The test submits itself when the 30-minute timer runs out (and the timer turns red in the last 5 minutes)
2. Signed out, Start assessment then logging in starts the test by itself (needs a real login in the middle of a condition)
3. Every answer right and wrong in the answer review matches the explanation
4. A profile resume replaced on My Profile while on the skills or details step starts the flow over with the new one
5. The skill-preparing errors ("Your questions are taking longer than usual. Please try again in a minute." / "We couldn't load your questions. Please try again.") need a slow or broken API
6. "We couldn't find any skills on this resume. Please try another one." needs a resume the API reads but finds no skills in
7. A signed-in account that hasn't finished its profile gets the complete-profile box at Start instead of the login box
8. On a phone, reaching the last question and submitting from there (29 Skips, then Submit test): local only and slow, check by hand
9. Signed in on test / prod without letting the generate call through, the profile resume step stays on "Analysing your skills…" (the bot's empty answer); the real API error path needs a broken API
10. The add-a-skill box ("Add another skill", 150 characters max, empty or spaces-only ignored, a skill already listed is picked instead of added) is hidden in the code for now, so its empty, too long, spaces, emoji and duplicate checks can't run until it is shown
11. Dropping a file on the drop zone with the mouse (the bot puts the file in the file box instead)
