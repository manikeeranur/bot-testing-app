# Resume builder (candidate side): test conditions

Run: `qa-bot next <env> /apps/resume-builder/templates/navy-data --conditions=next-resume-builder.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
On test / prod nothing is ever submitted (non-GET requests are answered by the bot), so no resume is generated, downloaded or saved.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], and [local] for what really sends data (download, import, photo upload, analyser). On test / prod those are never sent, so they run only on local.
Upload files are in the qa-bot folder: `resumes/` (real resumes) and `files/` (photo.png, big-photo.png over 5 MB, big-resume.pdf over 5 MB).
The editor keeps its draft in the browser, so a condition that needs an empty form starts with `forget "resumeBuilder"` (clears only the builder's saved draft, never the sign-in).

How this file is laid out:
- **Real user journeys come first**: what a person actually does in one sitting (fill the whole resume, make the usual typos, change their mind about the template, try to leave half-way, use a phone). The test data is one made-up person, Priya Sharma, with obvious test values (`priya.sharma@example.com`, `9876543210`).
- **Form rules run signed out only.** Signed in, an empty editor fills itself from the user's My Profile ("Filled from your profile…"), so "starts at 0%" or "empty form" checks can't hold there. The rules are the same either way, so running them once is enough. The signed-in run covers only what is different when signed in: the profile fill, download, the analyser, the builder home.
- Signed-in conditions don't assume what's in the account's My Profile; they only check what holds for any account. They wait 3 s after `forget` so the profile fill has finished before they type.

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


## Real user journeys [signed out]
A first-time user, start to finish, the way people really use it.
1. Filling every part of a resume reaches 100% → forget "resumeBuilder"; type "Priya" in "First Name"; type "Sharma" in "Last Name"; type "QA Engineer" in "Job Target"; type "priya.sharma@example.com" in "Email ID"; type "9876543210" in "Mobile number"; type "Chennai, Tamilnadu" in "City, State"; type "https://www.linkedin.com/in/priya-sharma" in "LinkedIn (optional)"; type "QA engineer with 3 years of testing web apps." in "Professional Summary"; type "QA Engineer" in "Job Title"; type "Infosys" in "Employer"; type "B.E. Computer Science" in "Degree"; type "Anna University" in "School"; type "Selenium" in "Type a skill and press Enter"; press "Enter"; see "100%"
2. The finished resume is all there after coming back (reload) → forget "resumeBuilder"; type "Priya" in "First Name"; type "Sharma" in "Last Name"; type "QA Engineer" in "Job Target"; type "priya.sharma@example.com" in "Email ID"; type "9876543210" in "Mobile number"; type "Chennai, Tamilnadu" in "City, State"; type "https://www.linkedin.com/in/priya-sharma" in "LinkedIn (optional)"; type "QA engineer with 3 years of testing web apps." in "Professional Summary"; type "QA Engineer" in "Job Title"; type "Infosys" in "Employer"; type "B.E. Computer Science" in "Degree"; type "Anna University" in "School"; type "Selenium" in "Type a skill and press Enter"; press "Enter"; wait 2s; reload; see "100%"; value "First Name" is "Priya"; value "Email ID" is "priya.sharma@example.com"; count css "[aria-label='Skills'] [role='row']" is 1
3. Starting to type hides the import banner (they chose to type, not import) → forget "resumeBuilder"; see "Already have a resume?"; type "Priya" in "First Name"; not see "Already have a resume?"
4. A filled job is named after its title and company → forget "resumeBuilder"; type "QA Engineer" in "Job Title"; type "Infosys" in "Employer"; see "QA Engineer at Infosys"; count css "button[aria-label='Delete QA Engineer at Infosys']" is 1
5. Adding a job by mistake and deleting it keeps the real one → forget "resumeBuilder"; type "QA Engineer" in "Job Title"; type "Infosys" in "Employer"; click "Add new Work experience"; click css "button[aria-label='Delete New work experience']"; count css "button[aria-label='Delete New work experience']" is 0; count css "button[aria-label='Delete QA Engineer at Infosys']" is 1
6. A current job shows "present" in its dates (shown on the folded entry; the editor writes it in small letters, the preview as "Present") → forget "resumeBuilder"; type "QA Engineer" in "Job Title"; click "Select month" #3; click "Previous year"; click "Previous year"; click css "[aria-label='March 2024']"; click css "label:has-text('I currently work here')"; click css "[aria-label='Collapse QA Engineer']"; see "Mar 2024 - present"
7. Changing their mind about the template after filling everything keeps it all → forget "resumeBuilder"; type "Priya" in "First Name"; type "Sharma" in "Last Name"; type "QA Engineer" in "Job Target"; type "priya.sharma@example.com" in "Email ID"; type "9876543210" in "Mobile number"; type "Chennai, Tamilnadu" in "City, State"; type "https://www.linkedin.com/in/priya-sharma" in "LinkedIn (optional)"; type "QA engineer with 3 years of testing web apps." in "Professional Summary"; type "QA Engineer" in "Job Title"; type "Infosys" in "Employer"; type "B.E. Computer Science" in "Degree"; type "Anna University" in "School"; type "Selenium" in "Type a skill and press Enter"; press "Enter"; wait 2s; click "Change Template"; click css "[aria-label='Choose the Classic Serif template']"; url has "/templates/classic-serif"; value "First Name" is "Priya"; see "QA Engineer at Infosys"; see "B.E. Computer Science at Anna University"; see "100%"
8. Half-way through, leaving for Jobs warns first, and Download from the warning asks to sign up → forget "resumeBuilder"; type "Priya" in "First Name"; wait 1s; click "Jobs"; see "Download your resume before you leave?"; click "Download resume"; see "Create an account to download resume"

## Real user typos [signed out]
What people really type: pasted links, spaces, dashes, capitals.
1. A LinkedIn link pasted with spaces round it is accepted → forget "resumeBuilder"; type "  https://www.linkedin.com/in/priya-sharma  " in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
2. A LinkedIn link typed without https:// is flagged (the code needs the full link) → forget "resumeBuilder"; type "linkedin.com/in/priya-sharma" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"
3. A LinkedIn link without www is accepted → forget "resumeBuilder"; type "https://linkedin.com/in/priya-sharma" in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
4. A mobile number typed with a dash keeps its 10 digits → forget "resumeBuilder"; type "98765-43210" in "Mobile number"; value "Mobile number" is "9876543210"
5. A mobile number typed with spaces keeps its 10 digits → forget "resumeBuilder"; type "98765 43210" in "Mobile number"; value "Mobile number" is "9876543210"
6. An email in capitals is kept as typed → forget "resumeBuilder"; type "Priya.Sharma@Example.com" in "Email ID"; value "Email ID" is "Priya.Sharma@Example.com"
7. A name in small letters is kept as typed → forget "resumeBuilder"; type "priya" in "First Name"; value "First Name" is "priya"
8. A skill typed again in capitals stays one chip → forget "resumeBuilder"; type "Selenium" in "Type a skill and press Enter"; press "Enter"; type "SELENIUM" in "Type a skill and press Enter"; press "Enter"; count css "[aria-label='Skills'] [role='row']" is 1

## Real user on a phone [mobile] [signed out]
1. The form comes first, the preview under it → forget "resumeBuilder"; order "Personal Details" before "Change Template"
2. The icon-only Download button works and asks to sign up → forget "resumeBuilder"; type "Priya" in "First Name"; click "Download Resume"; see "Create an account to download resume"
3. The icon-only analyser button works and asks to log in → click "Resume analyser"; see "Log in to use Resume analyser"
4. A name typed on a phone is kept after a reload → forget "resumeBuilder"; type "Priya" in "First Name"; wait 2s; reload; value "First Name" is "Priya"

## Signed in: starts from My Profile [signed in]
Needs an account whose My Profile has at least a name.
1. An empty editor fills itself from My Profile → forget "resumeBuilder"; see "Filled from your profile. Check the details, then download."; value "First Name" is not ""
2. The profile fill hides the import banner → forget "resumeBuilder"; see "Filled from your profile"; not see "Already have a resume?"
3. What the user typed is not replaced by the profile after a reload → forget "resumeBuilder"; wait 3s; type "MyOwnName" in "First Name"; wait 2s; reload; value "First Name" is "MyOwnName"; not see "Filled from your profile"
4. Clearing the job target puts it on the missing list at download → forget "resumeBuilder"; wait 3s; type "" in "Job Target"; click "Download Resume"; see "Some details are missing"; see "Job title"; see "Is it OK to download it as it is?"

## Templates page [signed out]
1. The heading and line are shown → open "/apps/resume-builder/templates"; see "Choose a template"; see "Ask only for the basics now. Let the editor handle the rest."
2. Six templates are listed → open "/apps/resume-builder/templates"; count css "a[aria-label^='Use the ']" is 6
3. Each template shows its name and tier → open "/apps/resume-builder/templates"; see "Navy Data"; see "Coral Minimal"; see "Blue Serif"; see "Classic Serif"; see "Clean Sans"; see "Formal Underline"; see "Standard"
4. The hidden Modern Sidebar template is not listed → open "/apps/resume-builder/templates"; not see "Modern Sidebar"
5. The first card opens its editor → open "/apps/resume-builder/templates"; click css "a[aria-label='Use the Navy Data template']"; url has "/templates/navy-data"; see "Navy Data template"
6. The last card opens its editor → open "/apps/resume-builder/templates"; click css "a[aria-label^='Use the ']" #-1; url has "/templates/formal-underline"; see "Formal Underline template"
7. Go back returns to the page before → open "/apps/resume-builder/templates/navy-data"; open "/apps/resume-builder/templates"; click css "[aria-label='Go back']"; url has "/templates/navy-data"

## Template not found [signed out]
1. An unknown template says so → open "/apps/resume-builder/templates/nope"; see "Template not found"; see "This template doesn't exist or is no longer available."; see "Browse templates"
2. Browse templates goes to the list → open "/apps/resume-builder/templates/nope"; click "Browse templates"; url has "/apps/resume-builder/templates"; see "Choose a template"

## Editor toolbar [desktop] [signed out]
1. The toolbar has Auto Saved, Resume analyser and Download Resume → see "Auto Saved"; see "Resume analyser"; see "Download Resume"

## Editor layout [signed out]
1. The import banner is shown on an empty form → forget "resumeBuilder"; see "Already have a resume?"; see "Import a PDF or DOCX and we'll fill in the form for you."; see "Import resume"
2. Every section is there → see "Personal Details"; see "Professional Summary"; see "Education"; see "Work Experience"; see "Key Projects"; see "Skills"; see "Certification"; see "Language"
3. A new resume starts at 0% → forget "resumeBuilder"; see "0%"; see "Resume completeness"
4. The preview names the template → see "Navy Data template"; see "Change Template"
5. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## Personal details [signed out]
1. Every field is there → forget "resumeBuilder"; see "Job Target"; see "Photo"; see "First Name"; see "Last Name"; see "City, State"; see "Country"; see "Email ID"; see "Mobile number"; see "Postal Code"; see "Portfolio / Website (optional)"; see "LinkedIn (optional)"; see "GitHub (optional)"
2. Mobile number keeps digits only → forget "resumeBuilder"; type "98ab76543210" in "Mobile number"; value "Mobile number" is "9876543210"
3. Mobile number stops at 10 digits → forget "resumeBuilder"; type "123456789012" in "Mobile number"; value "Mobile number" is "1234567890"
4. A +91 number keeps its last 10 digits → forget "resumeBuilder"; type "+91 98765 43210" in "Mobile number"; value "Mobile number" is "9876543210"
5. A LinkedIn box with another site is flagged → forget "resumeBuilder"; type "https://example.com/me" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"
6. A GitHub box with plain text is flagged → forget "resumeBuilder"; type "my github" in "GitHub (optional)"; press "Tab"; see "Enter a valid GitHub URL"
7. A website without http is flagged → forget "resumeBuilder"; type "portfolio" in "Portfolio / Website (optional)"; press "Tab"; see "Enter a valid URL"
8. A real LinkedIn link is accepted → forget "resumeBuilder"; type "https://www.linkedin.com/in/qa-bot" in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
9. What you type is kept after a reload (Auto Saved) → forget "resumeBuilder"; type "QaBotName" in "First Name"; wait 2s; reload; value "First Name" is "QaBotName"

## Personal details: positive [signed out]
1. A real GitHub link is accepted → forget "resumeBuilder"; type "https://github.com/qa-bot" in "GitHub (optional)"; press "Tab"; not see "Enter a valid GitHub URL"
2. A real website link is accepted → forget "resumeBuilder"; type "https://qa-bot.dev" in "Portfolio / Website (optional)"; press "Tab"; not see "Enter a valid URL"
3. A LinkedIn country sub-domain is accepted → forget "resumeBuilder"; type "https://in.linkedin.com/in/qa-bot" in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
4. A number starting with 0 keeps its last 10 digits → forget "resumeBuilder"; type "09876543210" in "Mobile number"; value "Mobile number" is "9876543210"
5. The mobile box shows India's dial code until a country is picked → forget "resumeBuilder"; see "+91"
6. First and last name make 10% → forget "resumeBuilder"; type "Qa" in "First Name"; type "Bot" in "Last Name"; see "10%"
7. Name, email, mobile and city make 40% → forget "resumeBuilder"; type "Qa" in "First Name"; type "Bot" in "Last Name"; type "qa.bot@example.com" in "Email ID"; type "9876543210" in "Mobile number"; type "Chennai, Tamilnadu" in "City, State"; see "40%"
8. Job Target is kept after a reload → forget "resumeBuilder"; type "QA Engineer" in "Job Target"; wait 2s; reload; value "Job Target" is "QA Engineer"

## Country [desktop] [signed out]
On a phone the bot scrolls the Country box only just into view, behind the bottom menu, so the list opens off-screen; that case is checked by hand (see the end).
1. Picking a country changes the dial code → forget "resumeBuilder"; type "Singapore" in "Country"; click "Singapore"; see "+65"

## Personal details: negative [signed out]
1. A link error waits until you leave the box → forget "resumeBuilder"; type "bad link" in "LinkedIn (optional)"; not see "Enter a valid LinkedIn URL"
2. An ftp link is flagged → forget "resumeBuilder"; type "ftp://qa-bot.dev" in "Portfolio / Website (optional)"; press "Tab"; see "Enter a valid URL"
3. A link without a domain ending is flagged → forget "resumeBuilder"; type "https://localhost" in "Portfolio / Website (optional)"; press "Tab"; see "Enter a valid URL"
4. A look-alike LinkedIn domain is flagged → forget "resumeBuilder"; type "https://linkedin.com.evil.io/in/qa" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"
5. A GitHub link in the LinkedIn box is flagged → forget "resumeBuilder"; type "https://github.com/qa-bot" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"
6. A LinkedIn link in the GitHub box is flagged → forget "resumeBuilder"; type "https://www.linkedin.com/in/qa-bot" in "GitHub (optional)"; press "Tab"; see "Enter a valid GitHub URL"
7. Fixing a flagged link clears the error → forget "resumeBuilder"; type "bad link" in "LinkedIn (optional)"; press "Tab"; see "Enter a valid LinkedIn URL"; type "https://www.linkedin.com/in/qa-bot" in "LinkedIn (optional)"; press "Tab"; not see "Enter a valid LinkedIn URL"
8. Emptying a flagged link clears the error (links are optional) → forget "resumeBuilder"; type "portfolio" in "Portfolio / Website (optional)"; press "Tab"; see "Enter a valid URL"; type "" in "Portfolio / Website (optional)"; press "Tab"; not see "Enter a valid URL"
9. Letters only leave the mobile box empty → forget "resumeBuilder"; type "abcdefghij" in "Mobile number"; value "Mobile number" is ""
10. Spaces only do not count as a name → forget "resumeBuilder"; remember number "Resume completeness"; type "   " in "First Name"; type "   " in "Last Name"; wait 1s; number "Resume completeness" is remembered
11. An email without @ is kept with no message (the code has no email check) → forget "resumeBuilder"; type "not-an-email" in "Email ID"; press "Tab"; value "Email ID" is "not-an-email"; not see "valid email"
12. A 150-character first name is kept in full (the code sets no max length) → forget "resumeBuilder"; type "QabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabot" in "First Name"; value "First Name" is "QabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabotQabot"

## Sections [signed out]
1. Education has an entry with its fields → forget "resumeBuilder"; see "School"; see "Degree"; see "I currently study here"; see "Grade (optional)"; see "Add new education"
2. Add new education adds a second entry → forget "resumeBuilder"; count css "button[aria-label='Delete New education']" is 1; click "Add new education"; count css "button[aria-label='Delete New education']" is 2
3. Delete removes an education entry → forget "resumeBuilder"; click "Add new education"; click css "button[aria-label='Delete New education']" #-1; count css "button[aria-label='Delete New education']" is 1
4. Work experience has its fields → forget "resumeBuilder"; see "Job Title"; see "Employer"; see "I currently work here"; see "Add new Work experience"
5. Add new Work experience adds an entry → forget "resumeBuilder"; click "Add new Work experience"; count css "button[aria-label='Delete New work experience']" is 2
6. Key projects has its fields → forget "resumeBuilder"; see "Activity name, Job title, etc..."; see "Organisation (optional)"; see "Your role (optional)"; see "Add new project"
7. A section collapses and opens again → forget "resumeBuilder"; click css "[aria-label='Collapse Education']"; not see "Enter school or college"; click css "[aria-label='Expand Education']"; see "School"
8. A custom section can be added → forget "resumeBuilder"; click "+ Add Custom section"; see "Custom section"
9. The summary box has its toolbar → see "Professional Summary"; count css "[aria-label='Bold']" at least 1; count css "[aria-label='Bulleted list']" at least 1

## Sections: positive [signed out]
1. An education entry is named after its degree and school → forget "resumeBuilder"; type "B.Tech" in "Degree"; type "IIT Madras" in "School"; see "B.Tech at IIT Madras"; count css "button[aria-label='Delete B.Tech at IIT Madras']" is 1
2. Collapsing a named entry hides its fields → forget "resumeBuilder"; type "IIT Madras" in "School"; click css "[aria-label='Collapse IIT Madras']"; count css "input[placeholder='Enter school or college']" is 0; see "IIT Madras"
3. A start month can be picked → forget "resumeBuilder"; click "Select month"; click "Previous year"; click "Previous year"; click css "[aria-label='March 2024']"; count css "[aria-label='Start date: Mar 2024']" is 1
4. I currently work here makes the end date Present → forget "resumeBuilder"; click css "label:has-text('I currently work here')"; value "End date" is "Present"
5. A skill is added as a chip → forget "resumeBuilder"; type "React" in "Type a skill and press Enter"; press "Enter"; count css "[aria-label='Skills'] [role='row']" is 1; value "Type a skill and press Enter" is ""
6. A skill raises the completeness → forget "resumeBuilder"; remember number "Resume completeness"; type "React" in "Type a skill and press Enter"; press "Enter"; wait 1s; number "Resume completeness" is not remembered
7. A language is added as a chip → forget "resumeBuilder"; type "Tamil" in "Add a language"; press "Enter"; count css "[aria-label='Languages'] [role='row']" is 1
8. A summary raises the completeness → forget "resumeBuilder"; remember number "Resume completeness"; type "I build test bots." in "Professional Summary"; wait 1s; number "Resume completeness" is not remembered
9. The summary heading can be renamed → forget "resumeBuilder"; click css "[aria-label='Rename Professional Summary']"; type "About me" in "Section name"; press "Enter"; see "About me"; count css "[aria-label='Rename About me']" is 1
10. A custom section can be renamed → forget "resumeBuilder"; click "+ Add Custom section"; click css "[aria-label='Rename Custom section']"; type "Awards" in "Section name"; press "Enter"; see "Awards"; count css "[aria-label='Remove Awards']" is 1
11. A custom section can be removed → forget "resumeBuilder"; click "+ Add Custom section"; count css "[aria-label='Remove Custom section']" is 1; click css "[aria-label='Remove Custom section']"; count css "[aria-label='Remove Custom section']" is 0
12. Skills and a custom section are kept after a reload → forget "resumeBuilder"; type "React" in "Type a skill and press Enter"; press "Enter"; click "+ Add Custom section"; wait 2s; reload; count css "[aria-label='Skills'] [role='row']" is 1; count css "[aria-label='Remove Custom section']" is 1

## Sections: negative [signed out]
1. The same skill again in other letters stays one chip → forget "resumeBuilder"; type "React" in "Type a skill and press Enter"; press "Enter"; type "react" in "Type a skill and press Enter"; press "Enter"; count css "[aria-label='Skills'] [role='row']" is 1; value "Type a skill and press Enter" is "react"
2. An empty skill is not added → forget "resumeBuilder"; type "   " in "Type a skill and press Enter"; press "Enter"; count css "[aria-label='Skills'] [role='row']" is 0
3. A blank section name keeps the old name → forget "resumeBuilder"; click "+ Add Custom section"; click css "[aria-label='Rename Custom section']"; type "" in "Section name"; press "Enter"; count css "[aria-label='Remove Custom section']" is 1
4. Escape cancels a rename → forget "resumeBuilder"; click "+ Add Custom section"; click css "[aria-label='Rename Custom section']"; type "Nope" in "Section name"; press "Escape"; count css "[aria-label='Remove Custom section']" is 1; count css "[aria-label='Remove Nope']" is 0
5. Deleting the only education entry leaves none → forget "resumeBuilder"; click css "button[aria-label='Delete New education']"; count css "button[aria-label='Delete New education']" is 0; see "Add new education"
6. An end month before the start month is kept with no message (the code has no date-order check) → forget "resumeBuilder"; click "Select month"; click css "[aria-label='March 2026']"; click "Select month"; click css "[aria-label='January 2026']"; count css "[aria-label='Start date: Mar 2026']" is 1; count css "[aria-label='End date: Jan 2026']" is 1

## Preview and templates [signed out]
1. Change Template lists the templates → click "Change Template"; see "Choose a template"; see "Your details stay the same. Only the layout changes."; not see "Change Template"
2. The current template is marked → click "Change Template"; count css "[aria-label='Navy Data (current template)']" is 1
3. Picking another template switches the editor → click "Change Template"; click css "[aria-label='Choose the Coral Minimal template']"; url has "/templates/coral-minimal"; see "Coral Minimal template"
4. Your details stay when the template changes → forget "resumeBuilder"; type "KeepMe" in "First Name"; wait 2s; click "Change Template"; click css "[aria-label='Choose the Coral Minimal template']"; url has "coral-minimal"; value "First Name" is "KeepMe"
5. The last template in the chooser switches too → click "Change Template"; click css "[aria-label='Choose the Formal Underline template']"; url has "/templates/formal-underline"; see "Formal Underline template"
6. Skills stay when the template changes → forget "resumeBuilder"; type "React" in "Type a skill and press Enter"; press "Enter"; wait 2s; click "Change Template"; click css "[aria-label='Choose the Clean Sans template']"; url has "clean-sans"; count css "[aria-label='Skills'] [role='row']" is 1
7. The hidden Modern Sidebar template still opens from its link → open "/apps/resume-builder/templates/modern-sidebar"; see "Modern Sidebar template"; not see "Template not found"

## Template URLs: negative [signed out]
1. A slug in capitals is not found (slugs are exact) → open "/apps/resume-builder/templates/Navy-Data"; see "Template not found"; not see "Change Template"
2. A template name with spaces is not found → open "/apps/resume-builder/templates/navy%20data"; see "Template not found"

## Download and analyser [signed out]
1. Download asks you to create an account → click "Download Resume"; see "Create an account to download resume"
2. Resume analyser asks you to log in → click "Resume analyser"; see "Log in to use Resume analyser"

## Download and analyser [signed in]
1. Download with missing details asks first → forget "resumeBuilder"; wait 3s; type "" in "Job Target"; type "Qa" in "First Name"; type "Bot" in "Last Name"; click "Download Resume"; see "Some details are missing"; see "Is it OK to download it as it is?"; see "Customise template"; see "Download resume"
2. Customise template goes back to the form → forget "resumeBuilder"; wait 3s; type "" in "Job Target"; type "Qa" in "First Name"; click "Download Resume"; see "Some details are missing"; click "Customise template"; not see "Some details are missing"
3. Download with a bad link asks to fix it → forget "resumeBuilder"; wait 3s; type "Qa" in "First Name"; type "bad link" in "LinkedIn (optional)"; click "Download Resume"; see "Fix the highlighted links, then download your resume"
4. Back to preview closes the analyser → click "Resume analyser"; click "Back to preview"; see "Change Template"; not see "Back to preview"

## Import resume [signed out]
1. Escape does not close the upload box (only Close does) → forget "resumeBuilder"; click "Import resume"; see "5 MB max"; press "Escape"; see "5 MB max"
2. Close closes the upload box → forget "resumeBuilder"; click "Import resume"; see "5 MB max"; click css "[aria-label='Close']"; not see "5 MB max"

## Import resume: positive [signed out]
1. The upload box names the editor's formats → forget "resumeBuilder"; click "Import resume"; see "Upload your resume as a PDF or DOCX and we'll fill in the form for you."; see "PDF or DOCX (5 MB max)"
2. A PDF is accepted and listed → forget "resumeBuilder"; click "Import resume"; upload "resumes/Manikandan_Resume.pdf"; see "Manikandan_Resume.pdf"; see "Change resume"; not see "Unsupported file format"; not see "File is too large"
3. A DOCX is accepted and listed → forget "resumeBuilder"; click "Import resume"; upload "resumes/Swathi_Resume.docx"; see "Swathi_Resume.docx"; not see "Unsupported file format"

## Import resume: negative [signed out]
1. An image is refused and says which formats to use → forget "resumeBuilder"; click "Import resume"; upload "files/photo.png"; see "Unsupported file format"; see "Please upload your resume as a PDF or DOCX file."; see "Choose another file"
2. A text file is refused → forget "resumeBuilder"; click "Import resume"; upload "files/README.md"; see "Unsupported file format"
3. A good file after a refused one clears the error → forget "resumeBuilder"; click "Import resume"; upload "files/photo.png"; see "Unsupported file format"; upload "resumes/Manikandan_Resume.pdf"; not see "Unsupported file format"; see "Manikandan_Resume.pdf"
4. A file over 5 MB is refused and offers another file → forget "resumeBuilder"; click "Import resume"; upload "files/big-resume.pdf"; see "File is too large"; see "File size must be less than 5MB"; see "Choose another file"

## Photo [signed out]
1. Choosing a photo opens the crop box → forget "resumeBuilder"; upload "files/photo.png"; see "Crop your photo"; see "Save photo"; see "Cancel"
2. Cancel closes the crop box and adds no photo → forget "resumeBuilder"; upload "files/photo.png"; click "Cancel"; not see "Crop your photo"; see "Upload photo"
3. Escape closes the crop box and adds no photo → forget "resumeBuilder"; upload "files/photo.png"; see "Crop your photo"; press "Escape"; not see "Crop your photo"; see "Upload photo"
4. (negative) A photo over 5 MB is refused and leaves the photo empty → forget "resumeBuilder"; upload "files/big-photo.png"; see "File must be 5 MB or smaller."; not see "Crop your photo"; see "Upload photo"; not see "Change photo"
5. (negative) A PDF chosen as the photo is not refused (the code checks only the size; the type filter is only the file dialog's) → forget "resumeBuilder"; upload "resumes/Manikandan_Resume.pdf"; see "Crop your photo"

## Reorder [signed out]
1. Education starts above Work Experience → forget "resumeBuilder"; order "Education" before "Work Experience"
2. Arrow down on its handle moves Education below Work Experience → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; order "Work Experience" before "Education"
3. Arrow up moves it back → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; press "ArrowUp"; order "Education" before "Work Experience"
4. The new order is kept after a reload → forget "resumeBuilder"; focus css "[aria-label^='Reorder Education.']"; press "ArrowDown"; wait 2s; reload; order "Work Experience" before "Education"

## Photo upload [local] [signed out]
1. Save photo puts it on the resume → forget "resumeBuilder"; upload "files/photo.png"; click "Save photo"; not see "Crop your photo"; see "Change photo"

## Import a real resume [local] [signed out]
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

## Leave warning [signed out]
1. Leaving with changes asks to download first → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; see "Download your resume before you leave?"; see "Leave without downloading"; see "Download resume"
2. Leave without downloading goes on → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; click "Leave without downloading"; url has "/apps/jobs"
3. (negative) Nothing typed, leaving gives no warning → forget "resumeBuilder"; click "Jobs"; not see "Download your resume before you leave?"; url has "/apps/jobs"
4. Escape on the warning keeps you on the editor with your text → forget "resumeBuilder"; type "LeaveTest" in "First Name"; wait 1s; click "Jobs"; see "Download your resume before you leave?"; press "Escape"; not see "Download your resume before you leave?"; url has "/templates/navy-data"; value "First Name" is "LeaveTest"

## Back and reload [signed out]
1. (negative) Back with nothing typed leaves at once → open "/apps/resume-builder/templates"; forget "resumeBuilder"; open "/apps/resume-builder/templates/navy-data"; back; not see "Download your resume before you leave?"; url not has "/navy-data"
2. Back with changes asks first and stays on the editor → open "/apps/resume-builder/templates"; forget "resumeBuilder"; open "/apps/resume-builder/templates/navy-data"; type "BackTest" in "First Name"; wait 1s; back; see "Download your resume before you leave?"; url has "/templates/navy-data"
3. Leave without downloading after Back goes to the page before → open "/apps/resume-builder/templates"; forget "resumeBuilder"; open "/apps/resume-builder/templates/navy-data"; type "BackTest" in "First Name"; wait 1s; back; click "Leave without downloading"; url not has "/navy-data"; see "Choose a template"
4. A reload asks nothing and keeps the text → forget "resumeBuilder"; type "ReloadTest" in "First Name"; wait 2s; reload; not see "Download your resume before you leave?"; value "First Name" is "ReloadTest"

## Resume builder home [signed out]
1. Signed out, the home sends you to the templates (nothing to show without an account) → open "/apps/resume-builder"; wait 2s; url has "/apps/resume-builder/templates"; see "Choose a template"

## Resume builder home [signed in]
1. The home shows its heading and buttons → open "/apps/resume-builder"; see "Resume builder"; see "Create a resume from a template, or upload the one you already have."; see "Upload Resume"; see "Create resume"
2. Resume History is shown → open "/apps/resume-builder"; see "Resume History"
3. Create resume opens the templates → open "/apps/resume-builder"; click "Create resume"; url has "/apps/resume-builder/templates"; see "Choose a template"
4. Upload Resume opens the upload box → open "/apps/resume-builder"; click "Upload Resume"; see "Import resume"; see "PDF, DOCX or DOC (5 MB max)"
5. An old ?template= link opens that editor → open "/apps/resume-builder?template=clean-sans"; url has "/templates/clean-sans"

## API [desktop] [signed out]
On test / prod the preview call (POST …/resume/generate) is answered by the bot, so only repeats are checked for it; its time and status come from local.
1. Opening the editor asks for the preview once → forget "resumeBuilder"; wait 3s; api "/resume/generate" at most 1 time
2. Typing does not send the same preview twice → forget "resumeBuilder"; type "Qa" in "First Name"; wait 3s; api "/resume/generate" at most 1 time
3. The templates page makes no failing call → open "/apps/resume-builder/templates"; not see "Something went wrong"

## UI [desktop] [signed out]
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
3. Missing details box → forget "resumeBuilder"; wait 3s; type "" in "Job Target"; type "Qa" in "First Name"; click "Download Resume"; see "Some details are missing"; ui "Missing details" css "[role='dialog']"

## UI [mobile] [signed out]
1. Template card → open "/apps/resume-builder/templates"; ui "Template card (mobile)" css "a[aria-label='Use the Navy Data template']"
2. Import banner → forget "resumeBuilder"; ui "Import banner (mobile)" around "Already have a resume?"
3. Personal Details card → forget "resumeBuilder"; ui "Personal Details (mobile)" around "Personal Details"
4. Education card → forget "resumeBuilder"; ui "Education (mobile)" around "Education"
5. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"

## Not automated (checked by hand)
1. Dragging with the mouse (the arrow keys on the same handle are checked above)
2. Reordering entries inside a section (two entries both named "New education" can't be told apart)
3. Typed details showing on the preview: the preview is a generated PDF (POST …/resume/generate, answered by the bot on test / prod), so its text can't be read by a step
4. The month picker's year limits (1900 to 20 years ahead): reaching them takes dozens of clicks
5. Download and the analyser with an empty form ("Add your details first…", "Nothing to check yet"): signed out they ask to sign in first, and signed in the editor fills itself from My Profile. Check by hand with an account whose My Profile is empty.
6. Signing in from the Download prompt, then the download finishing by itself: needs a sign-in in the middle of a condition (the bot's sign-in is by hand, before the run).
7. On a phone, the country list opens where you can see it (not behind the bottom menu) and picking one changes the dial code.
8. A real photo upload on test / prod (the upload POST is answered by the bot); see "Photo upload [local]"
