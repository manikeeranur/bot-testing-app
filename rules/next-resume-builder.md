# Resume builder (candidate side): test conditions

Run: `qa-bot next <env> /apps/resume-builder/templates/navy-data --conditions=next-resume-builder.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
On test / prod nothing is ever submitted (non-GET requests are answered by the bot), so no resume is generated, downloaded or saved.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], and [local] for what really sends data (download, import, photo upload, analyser). On test / prod those are never sent, so they run only on local.
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png, big-photo.png over 5 MB, big-resume.pdf over 5 MB).
The editor keeps its draft in the browser, so a condition that needs an empty form starts with `forget "resumeBuilder"` (clears only the builder's saved draft, never the sign-in).

What the report shows besides pass / fail:
- **Each screenshot** has a numbered box round everything a step checked (box 3 = step 3). The result lists every step in plain words with ✓ / ✗.
- **API calls tab**: every API call each condition made, with status and time in ms and seconds. Calls are grouped by endpoint, with a "Same call more than once" list, and a curl with Copy buttons for each call.
- **UI tab**: each `ui "Name" css "…"` step gives one picture of that component with every part numbered. Its box (background, border, radius, padding, shadow) is listed, and each part's text, colours (hex) and font.

Page: `/apps/resume-builder/templates/navy-data`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only the signed-out run; [signed in] sections are skipped.
- `Auth: signed in`: only the signed-in run; [signed out] sections are skipped. A Chrome window opens and waits for you to log in yourself (OTP too); every signed-in run asks again (the login box opens by itself), so you always test with the account you log in with.
- `Auth: both`: signed out first, then signed in (you log in once, as above).
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line; "As the conditions file says" in the app uses it.


## Templates page
1. The heading and line are shown → open "/apps/resume-builder/templates"; see "Choose a template"; see "Ask only for the basics now. Let the editor handle the rest."
2. Six templates are listed → open "/apps/resume-builder/templates"; count css "a[aria-label^='Use the ']" is 6
3. Each template shows its name and tier → open "/apps/resume-builder/templates"; see "Navy Data"; see "Coral Minimal"; see "Blue Serif"; see "Classic Serif"; see "Clean Sans"; see "Formal Underline"; see "Standard"
4. The hidden Modern Sidebar template is not listed → open "/apps/resume-builder/templates"; not see "Modern Sidebar"
5. The first card opens its editor → open "/apps/resume-builder/templates"; click css "a[aria-label='Use the Navy Data template']"; url has "/templates/navy-data"; see "Navy Data template"
6. The last card opens its editor → open "/apps/resume-builder/templates"; click css "a[aria-label^='Use the ']" #-1; url has "/templates/formal-underline"; see "Formal Underline template"
7. Go back returns to the page before → open "/apps/resume-builder/templates/navy-data"; open "/apps/resume-builder/templates"; click css "[aria-label='Go back']"; url has "/templates/navy-data"

## Template not found
1. An unknown template says so → open "/apps/resume-builder/templates/nope"; see "Template not found"; see "This template doesn't exist or is no longer available."; see "Browse templates"
2. Browse templates goes to the list → open "/apps/resume-builder/templates/nope"; click "Browse templates"; url has "/apps/resume-builder/templates"; see "Choose a template"

## Editor toolbar [desktop]
1. The toolbar has Auto Saved, Resume analyser and Download Resume → see "Auto Saved"; see "Resume analyser"; see "Download Resume"

## Editor layout
1. The import banner is shown on an empty form → forget "resumeBuilder"; see "Already have a resume?"; see "Import a PDF or DOCX and we'll fill in the form for you."; see "Import resume"
2. Every section is there → see "Personal Details"; see "Professional Summary"; see "Education"; see "Work Experience"; see "Key Projects"; see "Skills"; see "Certification"; see "Language"
3. A new resume starts at 0% → forget "resumeBuilder"; see "0%"; see "Resume completeness"
4. The preview names the template → see "Navy Data template"; see "Change Template"
5. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## Personal details
1. Every field is there → forget "resumeBuilder"; see "Job Target"; see "Photo"; see "First Name"; see "Last Name"; see "City, State"; see "Country"; see "Email ID"; see "Mobile number"; see "Postal Code"; see "Portfolio / Website (optional)"; see "LinkedIn (optional)"; see "GitHub (optional)"
2. Mobile number keeps digits only → forget "resumeBuilder"; type "98ab76543210" in "Mobile number"; value "Mobile number" is "9876543210"
3. Mobile number stops at 10 digits → forget "resumeBuilder"; type "123456789012" in "Mobile number"; value "Mobile number" is "1234567890"
4. A +91 number keeps its last 10 digits → forget "resumeBuilder"; type "+91 98765 43210" in "Mobile number"; value "Mobile number" is "9876543210"
5. A LinkedIn box with another site is flagged → forget "resumeBuilder"; type "https://example.com/me" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"
6. A GitHub box with plain text is flagged → forget "resumeBuilder"; type "my github" in "GitHub (optional)"; press "Tab"; see "Enter a valid GitHub URL"
7. A website without http is flagged → forget "resumeBuilder"; type "portfolio" in "Portfolio / Website (optional)"; press "Tab"; see "Enter a valid URL"
8. A real LinkedIn link is accepted → forget "resumeBuilder"; type "https://www.linkedin.com/in/qa-bot" in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
9. Filling a field raises the completeness → forget "resumeBuilder"; remember number "Resume completeness"; type "Qa" in "First Name"; type "Bot" in "Last Name"; wait 1s; number "Resume completeness" is not remembered
10. What you type is kept after a reload (Auto Saved) → forget "resumeBuilder"; type "QaBotName" in "First Name"; wait 2s; reload; value "First Name" is "QaBotName"

## Sections
1. Education has an entry with its fields → forget "resumeBuilder"; see "School"; see "Degree"; see "I currently study here"; see "Grade (optional)"; see "Add new education"
2. Add new education adds a second entry → forget "resumeBuilder"; count css "button[aria-label='Delete New education']" is 1; click "Add new education"; count css "button[aria-label='Delete New education']" is 2
3. Delete removes an education entry → forget "resumeBuilder"; click "Add new education"; click css "button[aria-label='Delete New education']" #-1; count css "button[aria-label='Delete New education']" is 1
4. Work experience has its fields → forget "resumeBuilder"; see "Job Title"; see "Employer"; see "I currently work here"; see "Add new Work experience"
5. Add new Work experience adds an entry → forget "resumeBuilder"; click "Add new Work experience"; count css "button[aria-label='Delete New work experience']" is 2
6. Key projects has its fields → forget "resumeBuilder"; see "Activity name, Job title, etc..."; see "Organisation (optional)"; see "Your role (optional)"; see "Add new project"
7. A section collapses and opens again → forget "resumeBuilder"; click css "[aria-label='Collapse Education']"; not see "Enter school or college"; click css "[aria-label='Expand Education']"; see "School"
8. A custom section can be added → forget "resumeBuilder"; click "+ Add Custom section"; see "Custom section"
9. The summary box has its toolbar → see "Professional Summary"; count css "[aria-label='Bold']" at least 1; count css "[aria-label='Bulleted list']" at least 1

## Preview and templates
1. Change Template lists the templates → click "Change Template"; see "Choose a template"; see "Your details stay the same. Only the layout changes."; not see "Change Template"
2. The current template is marked → click "Change Template"; count css "[aria-label='Navy Data (current template)']" is 1
3. Picking another template switches the editor → click "Change Template"; click css "[aria-label='Choose the Coral Minimal template']"; url has "/templates/coral-minimal"; see "Coral Minimal template"
4. Your details stay when the template changes → forget "resumeBuilder"; type "KeepMe" in "First Name"; wait 2s; click "Change Template"; click css "[aria-label='Choose the Coral Minimal template']"; url has "coral-minimal"; value "First Name" is "KeepMe"

## Download and analyser [signed out]
1. Download asks you to create an account → click "Download Resume"; see "Create an account to download resume"
2. Resume analyser asks you to log in → click "Resume analyser"; see "Log in to use Resume analyser"

## Download and analyser [signed in]
1. Download with missing details asks first → forget "resumeBuilder"; type "Qa" in "First Name"; type "Bot" in "Last Name"; click "Download Resume"; see "Some details are missing"; see "Is it OK to download it as it is?"; see "Customise template"; see "Download resume"
2. Customise template goes back to the form → forget "resumeBuilder"; type "Qa" in "First Name"; click "Download Resume"; see "Some details are missing"; click "Customise template"; not see "Some details are missing"
3. Download with an empty form asks for details first → forget "resumeBuilder"; click "Download Resume"; see "Add your details first, then download your resume"
4. Download with a bad link asks to fix it → forget "resumeBuilder"; type "Qa" in "First Name"; type "bad link" in "LinkedIn (optional)"; click "Download Resume"; see "Fix the highlighted links, then download your resume"
5. The analyser with an empty form has nothing to check → forget "resumeBuilder"; click "Resume analyser"; see "Nothing to check yet"; see "Add your details on the left, then run the resume analyser."
6. Back to preview closes the analyser → click "Resume analyser"; click "Back to preview"; see "Change Template"; not see "Back to preview"

## Import resume
1. A file that is not a resume type is refused → forget "resumeBuilder"; click "Import resume"; upload "files/photo.png"; see "Unsupported file format"; see "Choose another file"
2. A file over 5 MB is refused → forget "resumeBuilder"; click "Import resume"; upload "files/big-resume.pdf"; see "File is too large"; see "File size must be less than 5MB"
3. Import resume opens the upload box → forget "resumeBuilder"; click "Import resume"; see "Import resume"; see "5 MB max"
4. Escape does not close the upload box (only Close does) → forget "resumeBuilder"; click "Import resume"; see "5 MB max"; press "Escape"; see "5 MB max"
5. Close closes the upload box → forget "resumeBuilder"; click "Import resume"; see "5 MB max"; click css "[aria-label='Close']"; not see "5 MB max"

## Photo
1. Choosing a photo opens the crop box → forget "resumeBuilder"; upload "files/photo.png"; see "Crop your photo"; see "Save photo"; see "Cancel"
2. Cancel closes the crop box and adds no photo → forget "resumeBuilder"; upload "files/photo.png"; click "Cancel"; not see "Crop your photo"; see "Upload photo"
3. A photo over 5 MB is refused → forget "resumeBuilder"; upload "files/big-photo.png"; see "File must be 5 MB or smaller."; not see "Crop your photo"

## Reorder
1. Education starts above Work Experience → forget "resumeBuilder"; order "Education" before "Work Experience"
2. Arrow down on its handle moves Education below Work Experience → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; order "Work Experience" before "Education"
3. Arrow up moves it back → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; press "ArrowUp"; order "Education" before "Work Experience"
4. The new order is kept after a reload → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; wait 2s; reload; order "Work Experience" before "Education"

## Photo upload [local]
1. Save photo puts it on the resume → forget "resumeBuilder"; upload "files/photo.png"; click "Save photo"; not see "Crop your photo"; see "Change photo"

## Import a real resume [local]
1. Importing a PDF fills the form → forget "resumeBuilder"; click "Import resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "Resume imported. Check the details, then download."; value "First Name" is not ""
2. Importing a DOCX fills the form → forget "resumeBuilder"; click "Import resume"; upload "resumes/Swathi_Resume.docx"; click "Proceed"; see "Resume imported. Check the details, then download."; value "First Name" is not ""
3. The import hides the banner and raises the completeness → forget "resumeBuilder"; remember number "Resume completeness"; click "Import resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "Resume imported"; not see "Already have a resume?"; number "Resume completeness" is not remembered

## Download a real resume [local] [signed in]
1. Download as it is gives a PDF → forget "resumeBuilder"; type "Qa" in "First Name"; type "Bot" in "Last Name"; type "qa.bot@example.com" in "Email ID"; click "Download Resume"; download "Download resume" ".pdf"
2. The download shows in Resume History → forget "resumeBuilder"; type "Qa" in "First Name"; type "Bot" in "Last Name"; click "Download Resume"; download "Download resume" ".pdf"; open "/apps/resume-builder"; see "Latest download"; see "View resume"; see "1 Resume"
3. After a download, leaving gives no warning → forget "resumeBuilder"; type "Qa" in "First Name"; click "Download Resume"; download "Download resume" ".pdf"; click "Jobs"; not see "Download your resume before you leave?"; url has "/apps/jobs"

## Resume analyser [local] [signed in]
1. Run resume analyser gives an ATS score → forget "resumeBuilder"; click "Import resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "Resume imported"; click "Resume analyser"; click "Run resume analyser"; wait 15s; see "ATS score"; see "What an ATS reads from your PDF"
2. Changing the resume marks the check as old → forget "resumeBuilder"; click "Import resume"; upload "resumes/Manikandan_Resume.pdf"; click "Proceed"; see "Resume imported"; click "Resume analyser"; click "Run resume analyser"; wait 15s; see "ATS score"; type "Changed" in "Job Target"; see "You've changed your resume since this check."; see "Check again"

## Leave warning
1. Leaving with changes asks to download first → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; see "Download your resume before you leave?"; see "Leave without downloading"; see "Download resume"
2. Leave without downloading goes on → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; click "Leave without downloading"; url has "/apps/jobs"

## Resume builder home [signed out]
1. Signed out, the home opens (it is not sent to the templates) → open "/apps/resume-builder"; wait 2s; url not has "/templates"; see "Resume builder"; see "Create resume"

## Resume builder home [signed in]
1. The home shows its heading and buttons → open "/apps/resume-builder"; see "Resume builder"; see "Create a resume from a template, or upload the one you already have."; see "Upload Resume"; see "Create resume"
2. Resume History is shown → open "/apps/resume-builder"; see "Resume History"
3. Create resume opens the templates → open "/apps/resume-builder"; click "Create resume"; url has "/apps/resume-builder/templates"; see "Choose a template"
4. Upload Resume opens the upload box → open "/apps/resume-builder"; click "Upload Resume"; see "Import resume"; see "PDF, DOCX or DOC (5 MB max)"
5. An old ?template= link opens that editor → open "/apps/resume-builder?template=clean-sans"; url has "/templates/clean-sans"

## API [desktop]
On test / prod the preview call (POST …/resume/generate) is answered by the bot, so only repeats are checked for it; its time and status come from local.
1. Opening the editor asks for the preview once → forget "resumeBuilder"; wait 3s; api "/resume/generate" at most 1 time
2. Typing does not send the same preview twice → forget "resumeBuilder"; type "Qa" in "First Name"; wait 3s; api "/resume/generate" at most 1 time
3. The templates page makes no failing call → open "/apps/resume-builder/templates"; not see "Something went wrong"

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab). `around "Heading"` finds the card round that heading.
1. Templates page heading → open "/apps/resume-builder/templates"; ui "Templates heading" around "Choose a template"
2. Template card → open "/apps/resume-builder/templates"; ui "Template card" css "a[aria-label='Use the Navy Data template']"
3. Template not found → open "/apps/resume-builder/templates/nope"; ui "Template not found" around "Template not found"
4. Editor toolbar → ui "Toolbar" around "Auto Saved"
5. Import banner → forget "resumeBuilder"; ui "Import banner" around "Already have a resume?"
6. Resume completeness → forget "resumeBuilder"; ui "Completeness" around "Resume completeness"
7. Personal Details card → forget "resumeBuilder"; ui "Personal Details" around "Personal Details"
8. A link field with its error → forget "resumeBuilder"; type "bad link" in "LinkedIn (optional)"; press "Tab"; ui "LinkedIn error" around "Enter a valid LinkedIn URL"
9. Professional Summary card with its text toolbar → forget "resumeBuilder"; ui "Professional Summary" around "Professional Summary"
10. Education card → forget "resumeBuilder"; ui "Education" around "Education"
11. Month picker → forget "resumeBuilder"; click "Select month"; ui "Month picker" css "[role='dialog']"
12. Work Experience card → forget "resumeBuilder"; ui "Work Experience" around "Work Experience"
13. Key Projects card → forget "resumeBuilder"; ui "Key Projects" around "Key Projects"
14. Skills card → forget "resumeBuilder"; ui "Skills" around "Skills"
15. Certification card → forget "resumeBuilder"; ui "Certification" around "Certification"
16. Language card → forget "resumeBuilder"; ui "Language" around "Language"
17. Custom section → forget "resumeBuilder"; click "+ Add Custom section"; ui "Custom section" around "Custom section"
18. Preview panel → ui "Preview" around "Navy Data template"
19. Template chooser → click "Change Template"; ui "Template chooser" around "Your details stay the same. Only the layout changes."
20. Import resume box → forget "resumeBuilder"; click "Import resume"; ui "Import resume box" css "[role='dialog']"
21. Import error → forget "resumeBuilder"; click "Import resume"; upload "files/photo.png"; ui "Import error" css "[role='dialog']"
22. Photo crop box → forget "resumeBuilder"; upload "files/photo.png"; see "Crop your photo"; ui "Crop box" css "[role='dialog']"
23. Leave warning → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; see "Download your resume before you leave?"; ui "Leave warning" css "[role='alertdialog'], [role='dialog']"

## UI signed out [desktop] [signed out]
1. Create-account prompt from Download → click "Download Resume"; see "Create an account to download resume"; ui "Download sign-in prompt" css "[role='dialog']"
2. Log-in prompt from Resume analyser → click "Resume analyser"; see "Log in to use Resume analyser"; ui "Analyser sign-in prompt" css "[role='dialog']"

## UI signed in [desktop] [signed in]
1. Builder home header → open "/apps/resume-builder"; ui "Home header" around "Resume builder"
2. Resume History → open "/apps/resume-builder"; ui "Resume History" around "Resume History"
3. Missing details box → forget "resumeBuilder"; type "Qa" in "First Name"; click "Download Resume"; see "Some details are missing"; ui "Missing details" css "[role='dialog']"
4. Analyser panel, empty → forget "resumeBuilder"; click "Resume analyser"; ui "Analyser (empty)" around "Nothing to check yet"

## UI [mobile]
1. Template card → open "/apps/resume-builder/templates"; ui "Template card (mobile)" css "a[aria-label='Use the Navy Data template']"
2. Import banner → forget "resumeBuilder"; ui "Import banner (mobile)" around "Already have a resume?"
3. Personal Details card → forget "resumeBuilder"; ui "Personal Details (mobile)" around "Personal Details"
4. Education card → forget "resumeBuilder"; ui "Education (mobile)" around "Education"
5. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. Dragging with the mouse (the arrow keys on the same handle are checked above)
2. Reordering entries inside a section (two entries both named "New education" can't be told apart)
