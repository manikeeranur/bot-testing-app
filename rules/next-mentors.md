# Mentors (candidate side): test conditions

Run: `qa-bot next <env> /apps/mentors --conditions=next-mentors.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py. Each condition starts on a fresh load of `Page:` (or of its own first `open`).
On test / prod nothing is ever submitted (non-GET requests are answered by the bot), so no session is booked, paid, cancelled or reviewed.
Tags on a section: [signed in] / [signed out], [desktop] / [mobile].

How this file is laid out:
- **Real user journeys come first**: what a person really does here (look for a mentor by name or topic, make a typo, filter by language, open a profile, try to book, share the profile, come back), then the details.
- The profile checks use **Ponnisha M** (`/apps/mentors/mnt-thb23xn8`): on local and test she has open sessions (free and paid, instant and needs-approval) and reviews. If she is removed, change the code in this file to another mentor with sessions and reviews.
- A mentor's profile shows a one-time tip ("Book Ponnisha right here") on the first profile a browser opens. Conditions that click on a profile start with `click "Got it" if there`; the tip's own checks first `forget "mentor-sessions-intro"` so it shows again.
- Signed-in conditions don't assume what's in the account (bookings, mentor application); they only check what holds for any account, unless a line says otherwise.

What the report shows besides pass / fail:
- **Each screenshot** has a numbered box round everything a step checked (box 3 = step 3). The result lists every step in plain words with ✓ / ✗.
- **API calls tab**: every API call each condition made, with status and time.
- **UI tab**: each `ui "Name" …` step gives one picture of that component with every part numbered, its box and each part's colours (hex) and font.

Page: `/apps/mentors`
Auth: both

How it logs in (change the `Auth:` line above to one of these):
- `Auth: signed out`: only the signed-out run; [signed in] sections are skipped.
- `Auth: signed in`: only the signed-in run; [signed out] sections are skipped. A Chrome window opens and waits for you to log in yourself (OTP too).
- `Auth: both`: signed out first, then signed in (you log in once, as above).
The app's "Test as" (or `--auth=out|in|both` on the command) overrides this line.


## Real user journeys [signed out]
A visitor looking for someone to talk to, start to finish.
1. Looking for a tester and opening her profile → type "tester" in "Search mentors"; every css "article" has "tester"; click css "article a"; url has "/apps/mentors/mnt-"; see "Ratings & reviews"; see "Available sessions"
2. A name typed in small letters still finds the mentor → type "ponnisha" in "Search mentors"; see "Ponnisha M"; count css "article" is 1
3. A name pasted with spaces round it still finds the mentor → type "  Ponnisha  " in "Search mentors"; see "Ponnisha M"; count css "article" is 1
4. Part of a job title finds the mentors with it → type "Developer" in "Search mentors"; every css "article" has "Developer"
5. A typo finds nobody and says so; Clear filter brings everyone back → type "zzqxw" in "Search mentors"; see "No mentors match your search."; click "Clear filter"; not see "No mentors match your search."; count css "article" at least 1; value "Search mentors" is ""
6. Picking a topic marks it and offers Clear filter → click "Engineering"; count css "[role='group'][aria-label='Topics'] button[aria-pressed='true']" is 1; count css "button[aria-pressed='true']:has-text('Engineering')" is 1; see "Clear filter"
7. Picking a language narrows the list and offers Clear filter → click css "[aria-label='Language']"; click "Tamil"; see "Clear filter"; count css "article" at least 1
8. Topic and search together, then one Clear filter resets both → click "Engineering"; type "zzqxw" in "Search mentors"; see "No mentors match your search."; click "Clear filter"; count css "button[aria-pressed='true']:has-text('All')" is 1; value "Search mentors" is ""; not see "Clear filter"
9. Opening a mentor and pressing Back returns to the list → click css "article a"; url has "/apps/mentors/mnt-"; back; url not has "/mnt-"; count css "article" at least 1
10. (negative) Back after a search starts the list fresh (the search isn't kept in the URL) → type "tester" in "Search mentors"; click css "article a"; url has "/mnt-"; back; value "Search mentors" is ""
11. Wanting to be a mentor while signed out asks to log in → click "Be a mentor"; see "Welcome Impacteers"; see "Continue"
12. The Bookings tab while signed out asks to log in → click "Bookings"; url has "tab=bookings"; see "Log in to see the sessions you booked."; click "Log in"; see "Welcome Impacteers"
13. A reload on Bookings stays on Bookings → click "Bookings"; url has "tab=bookings"; reload; see "Log in to see the sessions you booked."
14. Going back to the Mentors tab shows the list again → click "Bookings"; see "Log in to see the sessions you booked."; click css "[role='tab']:has-text('Mentors')"; count css "article" at least 1; url not has "tab=bookings"

## Mentors list
1. The page has its title, tabs and the Be a mentor button → see "Mentors"; see "Bookings"; see "Be a mentor"
2. Search, language and topics are there → count css "[aria-label='Search mentors']" is 1; count css "[aria-label='Language']" at least 1; see "All"; see "Soft skill"; see "Design"; see "Product"; see "Engineering"; see "Marketing"; see "Data science"; see "Sales/BD"
3. All is picked to start with → count css "button[aria-pressed='true']:has-text('All')" is 1; not see "Clear filter"
4. A page shows at most 8 mentors → count css "article" at most 8
5. Every card links to a mentor's page → count css "article a[href^='/apps/mentors/mnt-']" at least 1
6. No broken values → not see "undefined"; not see "NaN"; not see "[object Object]"; not see "We couldn't load mentors right now. Please try again in a moment."
7. Mentor links are in small letters → count css "article a[href*='/MNT-']" is 0

## Mentors list: negative [signed out]
1. Only spaces in the search change nothing → type "     " in "Search mentors"; not see "No mentors match your search."; count css "article" at least 1
2. Special characters find nobody, without an error → type "c++ & 'x'" in "Search mentors"; see "No mentors match your search."; not see "Something went wrong"
3. A very long search finds nobody, without an error → type "abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij" in "Search mentors"; see "No mentors match your search."
4. Clicking All after a topic shows everyone again → click "Engineering"; click "All"; count css "button[aria-pressed='true']:has-text('All')" is 1; not see "Clear filter"

## Mentor profile: real user [signed out]
1. Booking a session while signed out asks to log in → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button[aria-label^='Book ']"; see "Welcome Impacteers"
2. The breadcrumb's Mentors goes back to the list → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "nav[aria-label='Breadcrumbs'] a[href='/apps/mentors']"; url not has "/mnt-"; count css "article" at least 1
3. A profile link someone typed in capitals still opens → open "/apps/mentors/MNT-THB23XN8"; see "Ponnisha M"; not see "Page not found"

## Booking tip and share [desktop] [signed out]
The tip is desktop only: phones and tablets book from the bottom bar.
1. The first profile visit shows a booking tip, and Got it closes it → open "/apps/mentors/mnt-thb23xn8"; forget "mentor-sessions-intro"; see "Book Ponnisha right here"; see "Pick a session to see Ponnisha's open times and book a 1:1 that fits your needs."; click "Got it"; not see "Book Ponnisha right here"
2. The tip shows only once → open "/apps/mentors/mnt-thb23xn8"; forget "mentor-sessions-intro"; see "Book Ponnisha right here"; reload; not see "Book Ponnisha right here"
3. Share copies the profile's link and says so → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click "Share"; see "Link copied"; clipboard has "/apps/mentors/mnt-thb23xn8"

## Mentor profile [signed out]
1. The profile shows who the mentor is → open "/apps/mentors/mnt-thb23xn8"; see "Ponnisha M"; see "Software tester at Impacteers"; count css "[aria-label='Verified by Impacteers']" is 1; count css "button[aria-label='Share'], button:has-text('Share')" at least 1; see "Book a session"
2. Every part of the profile is there → open "/apps/mentors/mnt-thb23xn8"; see "Overview"; see "Ratings & reviews"; see "Experience"; see "Education"; see "Skills"; see "Languages"; see "Available sessions"
3. The overview lists the key facts → open "/apps/mentors/mnt-thb23xn8"; see "Current company"; see "Mentors in"; see "Expertise"
4. Reviews show the average and how many → open "/apps/mentors/mnt-thb23xn8"; see "Based on"; see "5 ★"; see "1 ★"
5. Sessions show their length, price and how they're booked → open "/apps/mentors/mnt-thb23xn8"; see "Book 1:1 sessions from the options based on your needs"; see "minutes"; see "Free"; see "Instant booking"; see "Needs approval"; count css "button[aria-label^='Book ']" at least 1
6. A profile tab jumps to its part and is marked → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "[role='tab']:has-text('Experience')"; count css "[role='tab'][aria-selected='true']:has-text('Experience')" is 1
7. No broken values → open "/apps/mentors/mnt-thb23xn8"; not see "undefined"; not see "NaN"; not see "[object Object]"; not see "Invalid Date"

## Mentor profile: negative [signed out]
1. A mentor that doesn't exist says so → open "/apps/mentors/mnt-doesnotexist"; see "Page not found"; see "Return to the homepage"
2. A malformed code is not found (not a server error) → open "/apps/mentors/abc"; see "Page not found"; not see "Something went wrong"
3. A code with a stray quote is not found → open "/apps/mentors/mnt-thb23xn8'"; see "Page not found"
4. Return to the homepage leaves the not-found page → open "/apps/mentors/mnt-doesnotexist"; click "Return to the homepage"; url not has "/mnt-doesnotexist"

## Mentor profile on a phone [mobile] [signed out]
1. The booking bar sits at the bottom → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; see "Book a free or paid :"; see "1:1 Mentorship"
2. Book a session opens the sessions sheet → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button:has-text('Book a session')" #-1; see "Book 1:1 sessions from the options based on your needs"; see "Instant booking"
3. Booking from the sheet while signed out asks to log in → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button:has-text('Book a session')" #-1; click css "[role='dialog'] button[aria-label^='Book ']"; see "Welcome Impacteers"
4. The round Share button copies the profile's link (or opens the phone's share sheet) → open "/apps/mentors/mnt-thb23xn8"; click "Share"; clipboard has "/apps/mentors/mnt-thb23xn8"
5. The booking tip doesn't show on a phone → open "/apps/mentors/mnt-thb23xn8"; forget "mentor-sessions-intro"; wait 2s; not see "Book Ponnisha right here"
6. Search works on a phone → open "/apps/mentors"; type "ponnisha" in "Search mentors"; see "Ponnisha M"; count css "article" is 1

## Signed in: bookings [signed in]
1. The Bookings tab shows the user's own bookings, not a log-in prompt → click "Bookings"; see "My bookings"; not see "Log in to see the sessions you booked."
2. Bookings has its four filters → click "Bookings"; see "My bookings"; see "All"; see "Upcoming"; see "Completed"; see "Cancelled"
3. Each filter can be picked → click "Bookings"; see "My bookings"; click css "[role='tab']:has-text('Completed')"; count css "[role='tab'][aria-selected='true']:has-text('Completed')" is 1; click css "[role='tab']:has-text('Cancelled')"; count css "[role='tab'][aria-selected='true']:has-text('Cancelled')" is 1
4. A reload on Bookings stays on the user's bookings → click "Bookings"; see "My bookings"; reload; see "My bookings"

## Signed in: booking a session [signed in]
On test / prod the booking itself is never sent; these stop before Confirm / Pay.
1. Book opens the booking box at step 1 → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button[aria-label^='Book ']"; see "Book a session"; see "Step 1 of 2"; see "In your local timezone"
2. Cancel closes the booking box → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button[aria-label^='Book ']"; see "Step 1 of 2"; click "Cancel"; not see "Step 1 of 2"
3. The booking box looks for free times → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button[aria-label^='Book ']"; see "Step 1 of 2"; not see "Something went wrong"

## Signed in: be a mentor [signed in]
Needs an account that has not applied to be a mentor (one that has sees "Switch to mentor view" instead).
1. Be a mentor shows the guidelines and the terms → click "Be a mentor"; see "Welcome to the Impacteers mentor community!"; see "Commit at least 2 sessions/month"; see "I agree & continue"
2. I agree & continue stays off until the terms box is ticked → click "Be a mentor"; see "I agree & continue"; count css "[role=dialog] button[disabled]:has-text('I agree & continue'), [role=dialog] button[data-disabled]:has-text('I agree & continue')" is 1
3. Ticking the terms box, then I agree & continue, asks how to set up the profile → click "Be a mentor"; click css "[role=dialog] label:has(input[type=checkbox])"; click "I agree & continue"; see "How would you like to set up your mentor profile?"; see "Fill in manually"; see "Upload your resume"
4. Cancel on the guidelines keeps the user on the mentors list → click "Be a mentor"; see "I agree & continue"; click "Cancel"; not see "I agree & continue"; see "Be a mentor"; url not has "mentor-dashboard"
5. Escape closes the guidelines → click "Be a mentor"; see "I agree & continue"; press "Escape"; not see "I agree & continue"
6. Cancel on the set-up step closes it → click "Be a mentor"; click css "[role=dialog] label:has(input[type=checkbox])"; click "I agree & continue"; see "How would you like to set up your mentor profile?"; click "Cancel"; not see "How would you like to set up your mentor profile?"

## API [desktop] [signed out]
1. The list loads without a failure message → not see "We couldn't load mentors right now. Please try again in a moment."; count css "article" at least 1
2. A profile loads without a failure message → open "/apps/mentors/mnt-thb23xn8"; not see "Something went wrong"; see "Ponnisha M"

## UI [desktop] [signed out]
Each line gives one picture of that part of the page with every piece numbered, and its colours (hex), fonts, border and size (UI tab).
1. Mentor card → ui "Mentor card" css "article"
2. Search and language → ui "Search bar" css "[aria-label='Search mentors']"
3. Topic pills → ui "Topic pills" css "[role='group'][aria-label='Topics']"
4. No results → type "zzqxw" in "Search mentors"; ui "No results" around "No mentors match your search."
5. Bookings, signed out → click "Bookings"; ui "Bookings log-in prompt" around "Log in to see the sessions you booked."
6. Profile header → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; ui "Profile header" css "section[aria-labelledby='mentor-name']"
7. Booking tip → open "/apps/mentors/mnt-thb23xn8"; forget "mentor-sessions-intro"; see "Book Ponnisha right here"; ui "Booking tip" around "Book Ponnisha right here"
8. Available sessions → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; ui "Available sessions" around "Available sessions"
9. Ratings & reviews → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; ui "Ratings & reviews" around "Ratings & reviews"
10. Not found → open "/apps/mentors/mnt-doesnotexist"; ui "Not found" around "Page not found"

## UI [mobile] [signed out]
1. Mentor card → ui "Mentor card (mobile)" css "article"
2. Booking bar → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; ui "Booking bar" around "1:1 Mentorship"
3. Sessions sheet → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button:has-text('Book a session')" #-1; ui "Sessions sheet" css "[role='dialog']"

## UI signed in [desktop] [signed in]
1. My bookings → click "Bookings"; see "My bookings"; ui "My bookings" around "My bookings"
2. Booking box, step 1 → open "/apps/mentors/mnt-thb23xn8"; click "Got it" if there; click css "button[aria-label^='Book ']"; see "Step 1 of 2"; ui "Booking box" css "[role='dialog']"


## Note for the mentor dashboard and Be a mentor form sections
These need their own TEST accounts (signed in by hand): the "Be a mentor form" sections an account that has never applied (its Submit
section really applies, local only, so run it last), the "Mentor dashboard" sections an approved test mentor (its Saving sections really save, local only).

## Be a mentor form: Getting there [signed in]
1. Be a mentor → open "/apps/mentors/apply"; terms → Fill in manually opens the form at step 1 → open "/apps/mentors"; click "Be a mentor"; click css "[role=dialog] label:has(input[type=checkbox])"; click "I agree & continue"; click "Fill in manually"; url has "/apps/mentors/apply"; see "Become a mentor on Impacteers"; see "Step 1 of 4 : Personal details"

## Be a mentor form: Step 1: personal details [signed in]
1. The step shows every field → open "/apps/mentors/apply"; see "First name"; see "Last name"; see "Job title"; see "Topics"; see "Languages you know"; see "About yourself"; see "Skills"; see "Social media links"
2. Next with an empty form shows the errors → open "/apps/mentors/apply"; type "" in "First name"; type "" in "Job title"; type "" in "About yourself"; click "Next"; see "Enter your first name"; see "Enter your job title"; see "Write at least 30 characters"; see "Step 1 of 4 : Personal details"
3. Digits in the name are refused → open "/apps/mentors/apply"; type "Ravi123" in "First name"; click "Next"; see "Use letters only"
4. No topic picked is refused → open "/apps/mentors/apply"; click "Next"; see "Pick at least one topic"
5. A short About counts the characters → open "/apps/mentors/apply"; type "Too short" in "About yourself"; click "Next"; see "Write at least 30 characters (9 so far)"
6. Add a skill with Enter, then delete it with its × → open "/apps/mentors/apply"; type "QA Bot Skill" in "Skills"; press "Enter"; count css "[role=row]:has-text('QA Bot Skill')" is 1; click css "[role=row]:has-text('QA Bot Skill') button[aria-label='Remove this tag']"; count css "[role=row]:has-text('QA Bot Skill')" is 0
7. The same skill twice is added once → open "/apps/mentors/apply"; type "QA Bot Skill" in "Skills"; press "Enter"; type "qa bot skill" in "Skills"; press "Enter"; count css "[role=row]:has-text('QA Bot Skill')" is 1
8. A link that is not a web address is refused → open "/apps/mentors/apply"; type "not a link" in "LinkedIn"; click "Next"; see "Enter a valid link"
9. Other language asks for the language itself → open "/apps/mentors/apply"; click css "[role=group] :text-is('Others')" #-1; see "Your other languages"

## Be a mentor form: Step 2 and 3: education and experience [signed in]
Each condition first fills step 1 the same way, then goes on.
1. Education: Next without one is refused → open "/apps/mentors/apply"; type "Qa" in "First name"; type "Bot" in "Last name"; type "QA Engineer" in "Job title"; click "Design"; click "Tamil"; type "QA bot test: I help freshers prepare for their first job." in "About yourself"; type "Testing" in "Skills"; press "Enter"; click "Next"; see "Step 2 of 4 : Education details"; click "Next"; see "Add at least one education"
2. Education: add, edit and delete an entry → open "/apps/mentors/apply"; type "Qa" in "First name"; type "Bot" in "Last name"; type "QA Engineer" in "Job title"; click "Design"; click "Tamil"; type "QA bot test: I help freshers prepare for their first job." in "About yourself"; type "Testing" in "Skills"; press "Enter"; click "Next"; click "Add education"; type "B.E. QA Bot" in "Degree"; type "QA Bot College" in "Institution"; click css "[role=dialog] button:text-is('Save')"; see "B.E. QA Bot"; click css "button[aria-label='Edit B.E. QA Bot']"; type "M.E. QA Bot" in "Degree"; click css "[role=dialog] button:text-is('Save')"; see "M.E. QA Bot"; not see "B.E. QA Bot"; click css "button[aria-label='Edit M.E. QA Bot']"; click css "[role=dialog] button:text-is('Delete')"; not see "M.E. QA Bot"
3. Experience: a job with no dates is refused, then add, edit and delete one → open "/apps/mentors/apply"; type "Qa" in "First name"; type "Bot" in "Last name"; type "QA Engineer" in "Job title"; click "Design"; click "Tamil"; type "QA bot test: I help freshers prepare for their first job." in "About yourself"; type "Testing" in "Skills"; press "Enter"; click "Next"; click "Add education"; type "B.E. QA Bot" in "Degree"; type "QA Bot College" in "Institution"; click css "[role=dialog] button:text-is('Save')"; click "Next"; see "Step 3 of 4 : Work experience details"; click "Next"; see "Add at least one work experience"; click "Add work experience"; type "QA Bot Engineer" in "Job Title"; type "QA Bot Labs" in "Company"; click css "[role=dialog] button:text-is('Save')"; see "Choose a start month"; click "Select month"; click "Previous year"; click "Previous year"; click css "[aria-label='March 2024']"; click css "[role=dialog] button:text-is('Save')"; see "Choose an end month, or tick Present"; click css "[role=dialog] label:has-text('Present')"; click css "[role=dialog] button:text-is('Save')"; see "QA Bot Engineer"; click css "button[aria-label='Edit QA Bot Engineer']"; type "QA Bot Lead" in "Job Title"; click css "[role=dialog] button:text-is('Save')"; see "QA Bot Lead"; click css "button[aria-label='Edit QA Bot Lead']"; click css "[role=dialog] button:text-is('Delete')"; not see "QA Bot Lead"
4. Back keeps what was typed → open "/apps/mentors/apply"; type "Qa" in "First name"; type "Bot" in "Last name"; type "QA Engineer" in "Job title"; click "Design"; click "Tamil"; type "QA bot test: I help freshers prepare for their first job." in "About yourself"; type "Testing" in "Skills"; press "Enter"; click "Next"; see "Step 2 of 4 : Education details"; click "Back"; value "Job title" is "QA Engineer"; value "First name" is "Qa"

## Be a mentor form: Submit the application [signed in] [local]
Really submits: run last, with a throwaway test account.
1. Fill every step and Finish: the application is sent → open "/apps/mentors/apply"; type "Qa" in "First name"; type "Bot" in "Last name"; type "QA Engineer" in "Job title"; click "Design"; click "Tamil"; type "QA bot test: I help freshers prepare for their first job." in "About yourself"; type "Testing" in "Skills"; press "Enter"; type "https://github.com/qa-bot-test" in "GitHub"; click "Next"; click "Add education"; type "B.E. QA Bot" in "Degree"; type "QA Bot College" in "Institution"; click css "[role=dialog] button:text-is('Save')"; click "Next"; click "Add work experience"; type "QA Bot Engineer" in "Job Title"; type "QA Bot Labs" in "Company"; click "Select month"; click "Previous year"; click "Previous year"; click css "[aria-label='March 2024']"; click css "[role=dialog] label:has-text('Present')"; click css "[role=dialog] button:text-is('Save')"; click "Next"; see "Step 4 of 4 : Availability"; see "When are you usually free?"; click "Finish"; see "Application submitted. Our admin team will review it within 72 hours."; api "/cus/fe/mentor-application" status 200
2. After applying, Be a mentor says Switch to mentor view → open "/apps/mentors"; see "Switch to mentor view"; not see "Be a mentor"

## Mentor dashboard: Getting there [signed in]
1. A mentor's "Be a mentor" button says Switch to mentor view and opens the dashboard → open "/apps/mentors"; see "Switch to mentor view"; click "Switch to mentor view"; url has "/apps/mentor-dashboard"; see "Your profile"
2. Every dashboard tab is there → open "/apps/mentor-dashboard"; see "Dashboard"; see "Bookings"; see "Availability"; see "Sessions"; see "Payments"; see "Reviews"; see "Your profile"

## Mentor dashboard: Your profile [signed in]
1. Your profile shows the profile sections and the strength meter → open "/apps/mentor-dashboard"; click "Your profile"; see "Overview"; see "Experience"; see "Education"; see "Skills"; see "Languages"; see "Links"; see "Profile strength"
2. It says the profile is approved → open "/apps/mentor-dashboard"; click "Your profile"; see "Approved mentor"; not see "Editing opens once the admin team approves your profile."
3. View profile opens the public mentor page → open "/apps/mentor-dashboard"; click "Your profile"; click "View profile"; url has "/apps/mentors/"

## Mentor dashboard: Edit intro: checks, nothing saved [signed in]
1. Edit intro shows the name, job title and company fields → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; see "First name"; see "Last name"; see "Job title"; see "Save changes"; see "Cancel"
2. An empty first name is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "" in "First name"; click "Save changes"; see "Enter your first name"; not see "Profile updated"
3. An empty last name is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "" in "Last name"; click "Save changes"; see "Enter your last name"; not see "Profile updated"
4. Digits in the first name are refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "Ravi123" in "First name"; click "Save changes"; see "Use letters only"; not see "Profile updated"
5. A one-letter job title is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "A" in "Job title"; click "Save changes"; see "Enter your job title"; not see "Profile updated"
6. Fixing the name clears the error → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "" in "First name"; click "Save changes"; see "Enter your first name"; type "Ravi" in "First name"; not see "Enter your first name"
7. Cancel throws away a typed change → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "QA Changed" in "Job title"; click "Cancel"; not see "Save changes"; not see "QA Changed"
8. Escape closes Edit intro → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; see "Save changes"; press "Escape"; not see "Save changes"

## Mentor dashboard: Other sections: checks, nothing saved [signed in]
1. A short About is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit overview']"; type "Too short" in "About yourself"; click "Save changes"; see "Write at least 30 characters"; not see "Profile updated"
2. A typed About that is cancelled is not kept → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit overview']"; type "QA bot text, not saved, just cancelled." in "About yourself"; click "Cancel"; not see "QA bot text, not saved"
3. A link that is not a web address is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit links']"; type "not a link" in "GitHub"; click "Save changes"; see "Enter a valid link"; not see "Profile updated"
4. Edit skills opens and closes → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit skills']"; see "Type a skill and press Enter"; click "Cancel"; not see "Save changes"
5. Edit languages opens and closes → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit languages']"; see "Languages you know"; press "Escape"; not see "Save changes"
6. A new job with nothing filled in is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Add experience']"; click css "[role=dialog] button:text-is('Save')"; see "Required"; see "Choose a start month"; not see "Profile updated"
7. A new education with nothing filled in is refused → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Add education']"; click css "[role=dialog] button:text-is('Save')"; see "Required"; not see "Profile updated"
8. Cancel on a new job adds nothing → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Add experience']"; type "QA Not Saved Job" in "Job Title"; click css "[role=dialog] button:text-is('Cancel')"; not see "QA Not Saved Job"

## Mentor dashboard: Saving: intro and about [signed in] [local]
1. Saving a new job title shows it on the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; type "QA Bot Mentor" in "Job title"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; see "QA Bot Mentor"
2. The saved job title shows on the public profile too → open "/apps/mentor-dashboard"; click "Your profile"; click "View profile"; see "QA Bot Mentor"
3. Saving the About text shows it on the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit overview']"; type "QA bot check: I help freshers get their first job in tech." in "About yourself"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; see "QA bot check: I help freshers get their first job in tech."
4. The saved About is still there after a reload → open "/apps/mentor-dashboard"; click "Your profile"; reload; click "Your profile"; see "QA bot check: I help freshers get their first job in tech."

## Mentor dashboard: Saving: skills [signed in] [local]
1. Add a skill: it shows on the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit skills']"; type "QA Bot Skill" in "Skills"; press "Enter"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; see "QA Bot Skill"
2. Delete that skill: it's gone from the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit skills']"; click css "[role=dialog] [role=row]:has-text('QA Bot Skill') button[aria-label='Remove this tag']"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; not see "QA Bot Skill"

## Mentor dashboard: Saving: languages [signed in] [local]
Assumes the test mentor does not already speak German (the second condition removes it again).
1. Add a language: it shows on the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit languages']"; click css "[role=dialog] [role=group] :text-is('German')"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; count css "#your-profile-languages :text-is('German')" at least 1
2. Delete that language: it's gone from the profile → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit languages']"; click css "[role=dialog] [role=group] :text-is('German')"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; count css "#your-profile-languages :text-is('German')" is 0

## Mentor dashboard: Saving: links [signed in] [local]
1. Add a GitHub link: it shows under Links → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit links']"; type "https://github.com/qa-bot-test" in "GitHub"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; count css "a[href*='github.com/qa-bot-test']" at least 1
2. Edit the GitHub link: the new one shows → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit links']"; type "https://github.com/qa-bot-edited" in "GitHub"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; count css "a[href*='github.com/qa-bot-edited']" at least 1; count css "a[href*='github.com/qa-bot-test']" is 0
3. Delete the GitHub link: it's gone → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit links']"; type "" in "GitHub"; click "Save changes"; see "Profile updated. Mentees see the changes right away."; count css "a[href*='github.com/qa-bot-edited']" is 0

## Mentor dashboard: Saving: experience [signed in] [local]
1. Add a job: it shows under Experience → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Add experience']"; type "QA Bot Engineer" in "Job Title"; type "QA Bot Labs" in "Company"; click "Select month"; click "Previous year"; click "Previous year"; click css "[aria-label='March 2024']"; click css "[role=dialog] label:has-text('Present')"; click css "[role=dialog] button:text-is('Save')"; see "Profile updated. Mentees see the changes right away."; see "QA Bot Engineer"; see "QA Bot Labs"
2. Edit that job: the new title shows → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit QA Bot Engineer']"; type "QA Bot Lead" in "Job Title"; click css "[role=dialog] button:text-is('Save')"; see "Profile updated. Mentees see the changes right away."; see "QA Bot Lead"; not see "QA Bot Engineer"
3. Delete that job: it's gone from Experience → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit QA Bot Lead']"; click css "[role=dialog] button:text-is('Delete')"; see "Profile updated. Mentees see the changes right away."; not see "QA Bot Lead"; not see "QA Bot Labs"

## Mentor dashboard: Saving: education [signed in] [local]
1. Add an education: it shows under Education → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Add education']"; type "B.E. QA Bot" in "Degree"; type "QA Bot College" in "Institution"; click css "[role=dialog] button:text-is('Save')"; see "Profile updated. Mentees see the changes right away."; see "B.E. QA Bot"; see "QA Bot College"
2. Edit that education: the new degree shows → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit B.E. QA Bot']"; type "M.E. QA Bot" in "Degree"; click css "[role=dialog] button:text-is('Save')"; see "Profile updated. Mentees see the changes right away."; see "M.E. QA Bot"; not see "B.E. QA Bot"
3. Delete that education: it's gone → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit M.E. QA Bot']"; click css "[role=dialog] button:text-is('Delete')"; see "Profile updated. Mentees see the changes right away."; not see "M.E. QA Bot"; not see "QA Bot College"

## Mentor dashboard: Your profile on a phone [mobile] [signed in]
1. Edit intro fits the phone screen and closes → open "/apps/mentor-dashboard"; click "Your profile"; click css "button[aria-label='Edit intro']"; see "First name"; see "Save changes"; click "Cancel"; not see "Save changes"

## Not automated (checked by hand)
1. Pages of mentors (Previous / 1 / 2 / Next): they show only with more than 8 mentors; local and test have 4.
2. Booking for real: picking a time, adding a message, Confirm booking / Pay (Razorpay). Never on test / prod; on local it books a real session.
3. Reschedule, cancel (with a reason), join and review a booking: they need real bookings in the account.
4. Be a mentor for an account that already applied ("Switch to mentor view", which opens the mentor dashboard), and the onboarding form after "I agree & continue".
5. Signing in from the Book prompt, then landing back on the profile: needs a sign-in in the middle of a condition (the bot's sign-in is by hand, before the run).
6. Every card in a topic or language really has it: a card shows only its first topic and first language, so the others can't be read from the card.
7. Upload your resume on the start step (fills the form from a resume) (be a mentor form)
8. Changing the profile photo, email or phone from inside the form (needs OTP) (be a mentor form)
9. Availability: changing days and time ranges by hand (be a mentor form)
10. Put the job title and About text back by hand after the Saving sections (the bot can't remember the old values) (mentor dashboard)
11. Change photo: the upload and crop step (mentor dashboard)
12. Drag to reorder experience and education entries (mentor dashboard)
