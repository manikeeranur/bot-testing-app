# Jobs (candidate side): test conditions

Run: `qa-bot next <env> /apps/jobs --conditions=next-jobs-user.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …` — see qa_bot/conditions.py. Each condition starts on a fresh load of `Page:`.
On test / prod nothing is ever submitted (non-GET requests are answered by the bot).

What the report shows besides pass / fail:
- **API calls tab**: every API call each condition made, with status and time in ms and seconds, grouped by endpoint (calls, average, slowest, errors), and a "Same call more than once" list for any call made twice in one page visit. Each call is tagged with its condition (`#6.3` = section 6, condition 3).
- **UI tab**: each `ui "Name" css "…"` step gives one picture of that component with every part numbered (title, company, location, buttons…), its box (background, border, radius, padding, shadow), and for each part: text, text colour, background, border (hex), font size, weight and font.

Page: `/apps/jobs`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only the signed-out run; [signed in] sections are skipped.
- `Auth: signed in`: only the signed-in run; [signed out] sections are skipped. A Chrome window opens and waits for you to log in yourself (OTP too); every signed-in run asks again (the login box opens by itself), so you always test with the account you log in with.
- `Auth: both`: signed out first, then signed in (you log in once, as above).
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line; "As the conditions file says" in the app uses it.


## Page load
1. Heading Jobs is shown → see "Jobs"
2. The count line reads "N jobs found" → see "jobs found"
3. At most 10 job cards per page → count css "button.line-clamp-2" at most 10
4. At least one job card → count css "button.line-clamp-2" at least 1
5. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"

## Tabs [signed out]
1. Only the Search tab when signed out → see "Search"; not see "Applied"; not see "Saved"
2. Saved asks to sign in → open "/apps/jobs?tab=saved"; see "Sign in to see your jobs"; see "Sign in"
3. Applied asks to sign in → open "/apps/jobs?tab=applied"; see "Sign in to see your jobs"
4. Clicking Search goes back to the list → open "/apps/jobs?tab=saved"; click "Search"; see "jobs found"; url not has "tab="

## Tabs [signed in]
1. Search, Applied and Saved are shown → see "Search"; see "Applied"; see "Saved"
2. Saved tab opens → click "Saved"; url has "tab=saved"
3. Applied tab opens → click "Applied"; url has "tab=applied"

## Job card [desktop]
1. Card titles are 16px → style css "button.line-clamp-2" font-size is "16px"
2. Card titles are semibold → style css "button.line-clamp-2" font-weight is "600"
3. Each card has a Save button → count css "button[aria-label='Save job']" at least 1

## Search [desktop]
1. A word that matches nothing shows the empty state → type "zzqxw" in "Search"; press "Enter"; see "No jobs match these filters"; see "Try a different search or clear a filter."; see "Clear filters"
2. The search goes into the URL → type "zzqxw" in "Search"; press "Enter"; url has "zzqxw"
3. Clear filters brings the list back → type "zzqxw" in "Search"; press "Enter"; click "Clear filters"; see "jobs found"

## Filters [desktop]
1. Experience: every card's "N-M yrs" overlaps the 1st band (outlined green / red) → pick "Experience" #1; every css "li:has(button.line-clamp-2)" in range picked
2. Experience: the 2nd band too → pick "Experience" #2; every css "li:has(button.line-clamp-2)" in range picked
3. Location: every card shows the 1st location → pick "Location" #1; every css "li:has(button.line-clamp-2)" has picked
4. Location: the 2nd location too → pick "Location" #2; every css "li:has(button.line-clamp-2)" has picked
5. Job type: every card shows the 1st type → pick "Job type" #1; every css "li:has(button.line-clamp-2)" has picked
6. Company: every card shows the 1st company → pick "Company" #1; every css "li:has(button.line-clamp-2)" has picked
7. A filter goes into the URL → pick "Job type" #1; url has "job_type="
8. A picked filter shows its count on the button → pick "Job type" #1; see "Job type"; count css "button span[class*='badge'], button [class*='Badge']" at least 0
9. A filter never shows more jobs than before → remember number "jobs found"; pick "Location" #1; number "jobs found" is at most remembered
10. Two filters never show more than one → pick "Location" #1; remember number "jobs found"; pick "Job type" #1; number "jobs found" is at most remembered
11. Clear brings the full list back → remember number "jobs found"; pick "Location" #1; number "jobs found" is not remembered; clear "Location"; number "jobs found" is remembered
12. Clear on Experience too → remember number "jobs found"; pick "Experience" #1; clear "Experience"; number "jobs found" is remembered
13. Reload keeps the filter → pick "Job type" #1; reload; url has "job_type="; every css "li:has(button.line-clamp-2)" has picked
14. All Filter opens the full list with Industry → click "All Filter"; see "Filters"; see "Industry"; see "Show jobs"; see "Clear all"

## All Filter [desktop]
1. Every group has options → click "All Filter"; tick "Experience" #1; tick "Location" #1; tick "Job type" #1; tick "Company" #1; tick "Industry" #1; ticked "Experience" #1; ticked "Location" #1; ticked "Job type" #1; ticked "Company" #1; ticked "Industry" #1
2. Every group ticked, Show jobs puts all five in the URL → click "All Filter"; tick "Experience" #1; tick "Location" #1; tick "Job type" #1; tick "Company" #1; tick "Industry" #1; click "Show jobs"; url has "experience="; url has "location="; url has "job_type="; url has "company="; url has "industry="; not see "undefined"
3. The picks are still ticked when the panel opens again → click "All Filter"; tick "Location" #1; tick "Job type" #1; click "Show jobs"; click "All Filter"; ticked "Location" #1; ticked "Job type" #1
4. Clear all takes every filter off and brings the full list back → remember number "jobs found"; click "All Filter"; tick "Experience" #1; tick "Location" #1; tick "Job type" #1; tick "Company" #1; tick "Industry" #1; click "Show jobs"; click "All Filter"; click "Clear all"; not see "Clear all"; url not has "experience="; url not has "location="; url not has "job_type="; url not has "company="; url not has "industry="; number "jobs found" is remembered
5. Closing without Show jobs changes nothing → click "All Filter"; tick "Location" #1; press "Escape"; url not has "location="
6. Experience from the panel: every card overlaps the band → click "All Filter"; tick "Experience" #1; click "Show jobs"; every css "li:has(button.line-clamp-2)" in range picked
7. Location from the panel: every card shows it → click "All Filter"; tick "Location" #1; click "Show jobs"; every css "li:has(button.line-clamp-2)" has picked
8. Job type from the panel: every card shows it → click "All Filter"; tick "Job type" #1; click "Show jobs"; every css "li:has(button.line-clamp-2)" has picked
9. Company from the panel: every card shows it → click "All Filter"; tick "Company" #1; click "Show jobs"; every css "li:has(button.line-clamp-2)" has picked
10. Industry from the panel never shows more jobs → remember number "jobs found"; click "All Filter"; tick "Industry" #1; click "Show jobs"; url has "industry="; number "jobs found" is at most remembered
11. A group's search with no match says so → click "All Filter"; type "zzqxw" in "Search location"; see "No matches"

## Pagination [desktop]
1. The current page is brand blue → style css "[aria-label*='agination'] [aria-current='page']" background-color is "rgb(70, 77, 229)"
2. Page 2 updates the URL → click "2"; url has "page=2"
3. Page 1 comes back → click "2"; url has "page=2"; click "1"; url not has "page=2"
4. The last page opens with 1 to 10 jobs → click css "[aria-label^='Page ']" #-1; url has "page="; see "jobs found"; count css "button.line-clamp-2" at least 1; count css "button.line-clamp-2" at most 10; not see "No jobs match these filters"
5. The last page is the current page → click css "[aria-label^='Page ']" #-1; count css "[aria-label^='Page '][aria-current='page']" is 1; style css "[aria-label^='Page '][aria-current='page']" background-color is "rgb(70, 77, 229)"
6. The page before the last is full (10 jobs) → click css "[aria-label^='Page ']" #-1; click "Previous"; url has "page="; count css "button.line-clamp-2" is 10

## Job details [desktop]
1. Clicking a card opens it in the right panel → click css "button.line-clamp-2" #2; url has "job="; see "About job"
2. The panel has the apply button and Save / Share → click css "button.line-clamp-2" #1; see "About job"; count css "button[aria-label='Share']" at least 1
3. Share offers WhatsApp and Copy link → click css "button.line-clamp-2" #1; click css "button[aria-label='Share']"; see "Share on WhatsApp"; see "Copy link"

## Job details [mobile]
1. A card opens a full-screen modal → click css "button.line-clamp-2" #1; see "Back to jobs"; see "About job"; url has "job="
2. Back to jobs closes the modal → click css "button.line-clamp-2" #1; click "Back to jobs"; not see "Back to jobs"; url not has "job="
3. The browser Back closes the modal → click css "button.line-clamp-2" #2; see "Back to jobs"; back; not see "Back to jobs"; url has "/apps/jobs"

## Mobile menu [mobile]
1. The bottom bar shows Home, Jobs, Programs, Menu → see "Home"; see "Jobs"; see "Programs"; see "Menu"
2. Menu opens the full menu → click "Menu"; see "Mentors"; see "Resume Builder"; see "Mock Interview"

## Mobile menu signed out [mobile] [signed out]
1. The menu ends with Signup and Login → click "Menu"; see "Signup"; see "Login"

## Save [signed out] [desktop]
1. Save asks to log in → click css "button[aria-label='Save job']"; see "Log in to save and apply for jobs"

## Apply [signed out] [desktop]
1. Apply asks to log in → click css "button.line-clamp-2" #1; see "About job"; click css "article button:has-text('pply')"; see "Log in to save and apply for jobs"

## API [desktop]
1. The job list loads with 200 → api "/jobs?" status 200
2. The job list answers in under 3 s → api "/jobs?" under 3s
3. The filter options load with 200 → api "/jobs/filters/options" status 200
4. The job list is not fetched twice on load → api "/jobs?" at most 1 time
5. The filter options are not fetched twice on load → api "/jobs/filters/options" at most 1 time
6. Page 2 loads with 200 → click "2"; api "page=2" status 200
7. A filter's search answers with 200 → pick "Location" #1; api "location=" status 200
8. Opening a job loads it with 200, in under 3 s → click css "button.line-clamp-2" #1; see "About job"; api "/jobs/" status 200; api "/jobs/" under 3s

## UI [desktop]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab).
1. Page header with the tabs → ui "Header" css "header:has([role='tablist'])"
2. Search and filter bar → ui "Filter bar" css "div.border-b:has(input[type='search'])"
3. Experience dropdown, open → click "Experience"; ui "Experience menu" css "[role='menu'], [role='listbox'], [role='dialog']"
4. Location dropdown with its search box → click "Location"; ui "Location menu" css "[role='menu'], [role='listbox'], [role='dialog']"
5. Job type dropdown → click "Job type"; ui "Job type menu" css "[role='menu'], [role='listbox'], [role='dialog']"
6. Company dropdown → click "Company"; ui "Company menu" css "[role='menu'], [role='listbox'], [role='dialog']"
7. A filter button with a pick → pick "Job type" #1; ui "Job type button (picked)" css "button:has-text('Job type')"
8. All Filter panel → click "All Filter"; see "Show jobs"; ui "All Filter panel" css "[role='dialog']"
9. Job card → ui "Job card" css "li:has(button.line-clamp-2)"
10. The selected job card → click css "button.line-clamp-2" #1; see "About job"; ui "Selected job card" css "li:has(button.line-clamp-2)"
11. Job details panel → click css "button.line-clamp-2" #1; see "About job"; ui "Job details" css "article"
12. Share menu → click css "button.line-clamp-2" #1; click css "button[aria-label='Share']"; see "Copy link"; ui "Share menu" css "[role='menu'], [role='dialog']"
13. Empty state (no match) → type "zzqxw" in "Search"; press "Enter"; ui "Empty state" around "No jobs match these filters"
14. Pagination → ui "Pagination" css "nav[aria-label='Pagination Navigation']"

## UI signed out [desktop] [signed out]
1. Log in prompt from Save → click css "button[aria-label='Save job']"; ui "Log in prompt" css "[role='dialog']"
2. Saved tab asks to sign in → open "/apps/jobs?tab=saved"; ui "Sign in to see your jobs" around "Sign in to see your jobs"

## UI signed in [desktop] [signed in]
1. Header with all three tabs → ui "Header (signed in)" css "header:has([role='tablist'])"
2. Saved tab list → click "Saved"; ui "Saved tab" css "header:has([role='tablist'])"

## UI [mobile]
1. Search and filter bar → ui "Filter bar (mobile)" css "div.border-b:has(input[type='search'])"
2. Job card → ui "Job card (mobile)" css "li:has(button.line-clamp-2)"
3. Full-screen job details → click css "button.line-clamp-2" #1; see "Back to jobs"; ui "Job details (mobile)" css "[role='dialog']"
4. Bottom menu bar → ui "Bottom bar" css "nav[aria-label='Main']"
5. Menu sheet → click "Menu"; see "Resume Builder"; ui "Menu sheet" css "[role='dialog']"
6. Pagination → ui "Pagination (mobile)" css "nav[aria-label='Pagination Navigation']"

## Search: positive [desktop]
1. Spaces round the word are trimmed in the URL → type "  zzqxw  " in "Search"; wait 1s; url has "q=zzqxw"; url not has "q=+"
2. A search link opens with the word in the box and its results → open "/apps/jobs?q=zzqxw"; value "Search" is "zzqxw"; see "No jobs match these filters"
3. Reload keeps the search → type "zzqxw" in "Search"; press "Enter"; see "No jobs match these filters"; reload; url has "q=zzqxw"; value "Search" is "zzqxw"; see "No jobs match these filters"
4. A new search starts again on page 1 → click "2"; url has "page=2"; type "zzqxw" in "Search"; wait 1s; url not has "page="
5. Clear filters also empties the search box → type "zzqxw" in "Search"; press "Enter"; click "Clear filters"; see "jobs found"; url not has "q="; value "Search" is ""
6. Emptying the box brings the full list back → remember number "jobs found"; type "zzqxw" in "Search"; see "No jobs match these filters"; type "" in "Search"; wait 1s; url not has "q="; number "jobs found" is remembered

## Search: negative [desktop]
1. One letter is not searched (2 letters needed): the full list stays → remember number "jobs found"; type "a" in "Search"; wait 1s; url has "q=a"; number "jobs found" is remembered
2. Only spaces is no search → type "   " in "Search"; wait 1s; url not has "q="; see "jobs found"
3. Symbols and markup don't break the page → type "<b>%$#&'" in "Search"; wait 2s; not see "We couldn't load jobs"; not see "undefined"; not see "NaN"; not see "[object Object]"
4. A 300-character search doesn't break the page → type "zzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxwzzqxw" in "Search"; wait 2s; see "No jobs match these filters"; not see "We couldn't load jobs"
5. No match: no pagination and no job in the right panel → type "zzqxw" in "Search"; press "Enter"; see "No jobs match these filters"; count css "[aria-label^='Page ']" is 0; see "Pick a job to see its details"; not see "About job"
6. No match: the count line is gone → type "zzqxw" in "Search"; press "Enter"; see "No jobs match these filters"; not see "jobs found"

## Filters: positive [desktop]
1. All Filter shows how many filters are picked → pick "Job type" #1; see "All Filter (1)"
2. Two picks count two → pick "Job type" #1; pick "Location" #1; see "All Filter (2)"
3. A filter starts again on page 1 → click "2"; url has "page=2"; pick "Job type" #1; url not has "page="
4. Clear filters takes off the search and every filter → open "/apps/jobs?q=zzqxw&job_type=zzqxw"; click "Clear filters"; see "jobs found"; url not has "q="; url not has "job_type="; see "All Filter"; not see "All Filter (1)"

## Filters: negative [desktop]
1. An unknown job type in the link finds nothing and offers Clear filters → open "/apps/jobs?job_type=zzqxw"; see "No jobs match these filters"; see "Try a different search or clear a filter."; see "Clear filters"; see "All Filter (1)"
2. An unknown location finds nothing → open "/apps/jobs?location=zzqxw"; see "No jobs match these filters"; see "Clear filters"
3. An unknown company finds nothing → open "/apps/jobs?company=zzqxw"; see "No jobs match these filters"; see "Clear filters"
4. An unknown industry finds nothing → open "/apps/jobs?industry=zzqxw"; see "No jobs match these filters"; see "Clear filters"
5. An unknown experience band doesn't break the page → open "/apps/jobs?experience=zzqxw"; not see "We couldn't load jobs"; not see "undefined"
6. Clear filters after an unknown value brings the full list back → open "/apps/jobs?job_type=zzqxw"; click "Clear filters"; see "jobs found"; url not has "job_type="
7. A location search with no match says so → click "Location"; type "zzqxw" in "Search location"; see "No matches"
8. A company search with no match says so → click "Company"; type "zzqxw" in "Search company"; see "No matches"

## URL params: negative [desktop]
1. A page past the end shows the empty state, without Clear filters or pagination → open "/apps/jobs?page=9999"; see "No jobs match these filters"; not see "Clear filters"; count css "[aria-label^='Page ']" is 0
2. A page that isn't a number opens page 1 → open "/apps/jobs?page=abc"; see "jobs found"; count css "[aria-label='Page 1'][aria-current='page']" is 1
3. A negative page opens page 1 → open "/apps/jobs?page=-3"; see "jobs found"; count css "[aria-label='Page 1'][aria-current='page']" is 1
4. Page 0 opens page 1 → open "/apps/jobs?page=0"; see "jobs found"; count css "[aria-label='Page 1'][aria-current='page']" is 1
5. An unknown tab opens Search → open "/apps/jobs?tab=zzqxw"; see "jobs found"; see "All Filter"; not see "Sign in to see your jobs"
6. An unknown parameter is ignored → remember number "jobs found"; open "/apps/jobs?zzqxw=1"; number "jobs found" is remembered
7. A one-letter q in the link is not searched → remember number "jobs found"; open "/apps/jobs?q=a"; number "jobs found" is remembered
8. A job id that doesn't exist (API 404) says so in the right panel → open "/apps/jobs?job=00000000-0000-0000-0000-000000000000"; see "jobs found"; see "This job isn't available any more"; see "Jobs"
9. A job page that doesn't exist (API 404) says so → open "/apps/jobs/00000000-0000-0000-0000-000000000000"; see "This job isn't available any more"
10. A malformed job id (API 422) in the right panel offers Try again, and the list still loads → open "/apps/jobs?job=zzqxw-0000"; see "We couldn't load this job"; see "Try again"; see "jobs found"
11. A malformed job id on its own page offers Try again → open "/apps/jobs/zzqxw-0000"; see "We couldn't load this job"; see "Try again"

## Reload and back [desktop]
1. Reload keeps page 2 → click "2"; url has "page=2"; reload; url has "page=2"; count css "[aria-label='Page 2'][aria-current='page']" is 1
2. Reload keeps the open job → click css "button.line-clamp-2" #2; url has "job="; reload; url has "job="; see "About job"
3. Reload keeps the filter count → pick "Job type" #1; reload; see "All Filter (1)"
4. Back from a job's own page returns to the board → open "/apps/jobs?q=zzqxw"; open "/apps/jobs/zzqxw-0000"; back; url has "q=zzqxw"; see "No jobs match these filters"

## Signed out access: negative [signed out] [desktop]
1. Saved hides the search and filters → open "/apps/jobs?tab=saved"; see "Sign in to see your jobs"; see "Your saved jobs and applications are kept on your account."; not see "All Filter"
2. Saved on a later page still asks to sign in → open "/apps/jobs?tab=saved&page=2"; see "Sign in to see your jobs"
3. Sign in on the Saved tab opens the login → open "/apps/jobs?tab=saved"; click "Sign in" #1; see "Log in to save and apply for jobs"
4. An apply link doesn't open the apply form signed out → click css "button.line-clamp-2" #1; see "About job"; open "/apps/jobs?applymodal=true"; see "About job"; not see "Submit application"; not see "Your details"
5. Save from the job panel asks to log in → click css "button.line-clamp-2" #1; see "About job"; click css "article button[aria-label='Save job']"; see "Log in to save and apply for jobs"

## Tabs: negative [signed in] [desktop]
1. Moving to Saved drops the search and filters → type "zzqxw" in "Search"; press "Enter"; pick "Job type" #1 ; click "Saved"; url has "tab=saved"; url not has "q="; url not has "job_type="
2. Back on Search the full list is shown → open "/apps/jobs?tab=saved&q=zzqxw"; click "Search"; see "jobs found"; url not has "q="
3. Saved past its last page moves back to a page that has jobs → open "/apps/jobs?tab=saved&page=9999"; url not has "page=9999"
4. Applied past its last page shows the empty message → open "/apps/jobs?tab=applied&page=9999"; see "You haven't applied to any jobs yet"; see "Jobs you apply to show up here with their status."

## Signed in: tabs [signed in] [desktop]
1. All shows the job list → click "All"; see "jobs found"; not see "Sign in to see your jobs"
2. Recommended jobs opens without asking to sign in → click "Recommended jobs"; url has "tab=recommended"; not see "Sign in to see your jobs"; not see "We couldn't load jobs"
3. Applied loads the account's applications → click "Applied"; url has "tab=applied"; not see "Sign in to see your jobs"; not see "We couldn't load jobs"
4. Saved loads the account's saved jobs → click "Saved"; url has "tab=saved"; not see "Sign in to see your jobs"; not see "We couldn't load jobs"
5. Reload keeps the Saved tab → click "Saved"; reload; url has "tab=saved"; not see "Sign in to see your jobs"

## Signed in: save [signed in] [desktop] [local]
Saving is a real change on the account; each condition puts it back. Assumes the first job in the list isn't saved yet.
1. Save from the job panel, then unsave: the button flips both ways → click css "button.line-clamp-2" #1; see "About job"; click css "article button:has-text('Save job')"; count css "article button:has-text('Saved')" is 1; click css "article button:has-text('Saved')"; count css "article button:has-text('Save job')" is 1; not see "We couldn't update your saved jobs"
2. Saving in the panel also marks the card in the list → click css "button.line-clamp-2" #1; click css "article button:has-text('Save job')"; count css "button[aria-label='Remove from saved']" at least 1; click css "article button:has-text('Saved')"
3. A saved job is still saved after a reload → click css "button.line-clamp-2" #1; click css "article button:has-text('Save job')"; reload; click css "button.line-clamp-2" #1; count css "article button:has-text('Saved')" is 1; click css "article button:has-text('Saved')"
4. A saved job shows up on the Saved tab, and Remove from saved takes it out → click css "button.line-clamp-2" #1; click css "article button:has-text('Save job')"; click "Saved"; not see "You haven't saved any jobs yet"; click css "button[aria-label='Remove from saved']" #1; not see "We couldn't update your saved jobs"
5. Save from the card's bookmark, then unsave from the same card → click css "button[aria-label='Save job']" #1; count css "button[aria-label='Remove from saved']" at least 1; click css "button[aria-label='Remove from saved']" #-1; not see "We couldn't update your saved jobs"

## Signed in: quick apply form [signed in] [desktop]
Checks only, nothing is sent. Needs the first job in the list to be a Quick apply job (an "Apply on company site" one leaves these UNCLEAR).
1. Quick apply opens the form with the account's details → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; see "Your details"; see "Full name"; see "Email"; see "Mobile number"; see "Steps"
2. An empty name is refused → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "" in "Full name"; click "Next"; see "Enter your name."
3. A bad email is refused → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "qa.bot@" in "Email"; click "Next"; see "Enter a valid email address."
4. A 9-digit mobile is refused → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "900000000" in "Mobile number"; click "Next"; see "Enter a 10-digit mobile number."
5. Fixing the name clears its error → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "" in "Full name"; click "Next"; see "Enter your name."; type "QA Bot Test" in "Full name"; not see "Enter your name."
6. Valid details go on to the resume step, and Back returns → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "QA Bot Test" in "Full name"; type "qa.bot.test@example.com" in "Email"; type "9000000000" in "Mobile number"; click "Next"; see "Resume"; click "Back"; see "Your details"; value "Full name" is "QA Bot Test"
7. Close shuts the form → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; see "Your details"; click css "button[aria-label='Close']"; not see "Your details"
8. Escape shuts the form → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; see "Your details"; press "Escape"; not see "Your details"

## Signed in: apply for real [signed in] [desktop] [local]
Really applies (local only, test account). Needs the first job to be Quick apply (1) or Apply on company site (2); the other one is left UNCLEAR.
1. Quick apply all the way: success, then the job is on the Applied tab → click css "button.line-clamp-2" #1; click css "article button:has-text('Quick apply')"; type "QA Bot Test" in "Full name"; type "qa.bot.test@example.com" in "Email"; type "9000000000" in "Mobile number"; click "Next"; click "Next" if there; click "Submit application"; see "You have successfully applied"; see "Find it any time in the Applied tab."; click "Back to jobs"; click "Applied"; not see "You haven't applied to any jobs yet"
2. Apply on company site opens the employer's page, and the button turns into Applied → click css "button.line-clamp-2" #1; click css "article button:has-text('Apply on company site')" opens "http"; count css "article button:has-text('Applied'), article :text-is('Applied')" at least 1

## Signed in on a phone [mobile] [signed in]
1. The menu has no Signup or Login → click "Menu"; not see "Signup"; not see "Login"
2. A card opens the job, with Save → click css "button.line-clamp-2" #1; see "Back to jobs"; see "About job"; count css "button:has-text('Save job'), button:has-text('Saved')" at least 1

## Not automated (checked by hand)
1. Quick apply validation messages (name, email, 10-digit mobile, resume) — never submitted on live
2. Copy link puts the job's own /apps/jobs/<id> link on the clipboard
