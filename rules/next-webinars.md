# Webinars (candidate side): test conditions

Run: `qa-bot next <env> /apps/webinars --conditions=next-webinars.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py.
Each condition starts on a fresh load of `Page:` (or of its own first `open`). On test / prod nothing is ever submitted (non-GET requests are answered by the bot).
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local].

Every page under /apps/webinars is open signed out; sign-in only comes up on Register. All webinars is split into the headings
Live now, Upcoming webinars and Past webinars; a heading with no webinar is not shown, and only Past has pages (4 a page).
The list keeps its search and filters in the page itself (only `?tab=registered` is read from the URL). Real webinars change every
day and there are no sample webinars built into the frontend, so the detail checks click the first card of a heading instead of
naming one: the Upcoming checks need at least one upcoming webinar whose registration is open. Save and Add to calendar are
switched off in the app for now (SHOW_SAVED, SHOW_ADD_TO_CALENDAR), so they are checked as not there.

Signed in, the form's checks press Confirm registration only after emptying Role, so nothing is sent: when the test account's
profile already has a role, Role is locked ("From your profile. Change it on My profile.") and that step fails before Confirm.
The same goes for Years of experience, Email and Mobile number: one the profile has is locked, so their checks need an account
without it. Verify is pressed only with a wrong value (no code is sent). Only the [local] section really registers and cancels.

Page: /apps/webinars
Auth: both

## Real user journeys [signed out]
1. A visitor browses webinars, opens one and comes back → see "Webinars"; see "found"; click css "section[aria-labelledby^='webinars-'] article h3 a" #1; url has "/apps/webinars/"; see "Session details"; see "About this webinar"; back; see "found"
2. A visitor searches for something that isn't there, then clears it → type "zzqxw" in "Search webinars"; see "No webinars match these filters"; see "Try a different search or clear a filter."; click "Clear filters"; see "found"; not see "No webinars match these filters"
3. A visitor wants to register for an upcoming webinar and is asked to log in first → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Log in to register for this webinar"; see "Create an account or log in to register. Your ticket and join link are sent to your account’s email."
4. A visitor opens a webinar link that doesn't exist → open "/apps/webinars/00000000-0000-0000-0000-000000000000"; see "Page not found"; see "Return to the homepage"
5. A visitor goes back to the list with the back arrow → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; click css "nav[aria-label='Breadcrumb'] [aria-label='Back to webinars']"; url not has "/apps/webinars/"; see "found"
6. A visitor follows the resume promo beside the list → click "Check resume score"; url has "/apps/resume-analyser"

## Real user journeys [signed in]
1. A candidate opens an upcoming webinar, starts registering and changes their mind → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Register for this webinar"; click "Cancel"; not see "Register for this webinar"; see "Session details"
2. A candidate checks the webinars they registered for, then goes back to all → click "Registered"; count css "input[aria-label='Search your registered webinars']" is 1; click css "[role=tablist][aria-label='Webinars'] [role=tab]" #1; see "found"

## Search box
1. An empty search shows every webinar → type "" in "Search webinars"; see "found"; not see "No webinars match these filters"
2. A real word finds webinars or says none match (never an error) → type "design" in "Search webinars"; wait 1s; not see "Webinars didn’t load"
3. Upper case finds the same webinars as lower case → type "webinar" in "Search webinars"; wait 1s; remember number "found"; type "WEBINAR" in "Search webinars"; wait 1s; number "found" is remembered
4. Spaces around the word find the same → type "ai" in "Search webinars"; wait 1s; remember number "found"; type "  ai  " in "Search webinars"; wait 1s; number "found" is remembered
5. Only spaces is the same as no search → remember number "found"; type "     " in "Search webinars"; wait 1s; number "found" is remembered; not see "No webinars match these filters"
6. Special characters don't break the page → type "c++ & 'node.js' <b>%_" in "Search webinars"; wait 1s; not see "Webinars didn’t load"
7. Emoji don't break the page → type "🚀🔥 AI" in "Search webinars"; wait 1s; not see "Webinars didn’t load"
8. A pasted 200-character search stops at 100 characters and doesn't break the page → type "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" in "Search webinars"; wait 1s; value "Search webinars" is "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"; not see "Webinars didn’t load"
9. A typo with nothing behind it shows the empty message, not an error → type "webinnnarzzq" in "Search webinars"; see "No webinars match these filters"; not see "Webinars didn’t load"
10. Clearing the box brings the list back → type "zzqxw" in "Search webinars"; see "No webinars match these filters"; type "" in "Search webinars"; see "found"; not see "No webinars match these filters"

## Filters [desktop]
1. Event mode: Online shows only online webinars → pick "Event mode" "Online"; every css "section[aria-labelledby^='webinars-'] article" has "Online"
2. Event mode: In person shows only in-person webinars → pick "Event mode" "In person"; every css "section[aria-labelledby^='webinars-'] article" has "In person"
3. Event mode: Hybrid shows only hybrid webinars → pick "Event mode" "Hybrid"; every css "section[aria-labelledby^='webinars-'] article" has "Hybrid"
4. Price: Free shows only free webinars → pick "Price" "Free"; every css "section[aria-labelledby^='webinars-'] article" has "Free"
5. Price: Paid shows no free webinar → pick "Price" "Paid"; not see "Webinars didn’t load"; count css "section[aria-labelledby^='webinars-'] article:has-text('Free')" is 0
6. Date: This week doesn't break the list → pick "Date" "This week"; not see "Webinars didn’t load"
7. Date: Next 2 weeks doesn't break the list → pick "Date" "Next 2 weeks"; not see "Webinars didn’t load"
8. Date: Next 30 days doesn't break the list → pick "Date" "Next 30 days"; not see "Webinars didn’t load"
9. Category: the first category doesn't break the list → pick "Category" "Software / SaaS"; not see "Webinars didn’t load"
10. Category: AI / ML products doesn't break the list → pick "Category" "AI / ML products"; not see "Webinars didn’t load"
11. Category: IT services & consulting doesn't break the list → pick "Category" "IT services & consulting"; not see "Webinars didn’t load"
12. Two filters together never show more than one alone → pick "Price" "Free"; remember number "found"; pick "Event mode" "Online"; number "found" is at most remembered
13. Each filter's Clear removes it → pick "Event mode" "Online"; clear "Event mode"; pick "Price" "Free"; clear "Price"; pick "Date" "This week"; clear "Date"; see "found"
14. A filter with no matches shows the empty message and Clear filters → type "zzqxw" in "Search webinars"; pick "Event mode" "Online"; see "No webinars match these filters"; click "Clear filters"; see "found"
15. On a wide screen the four filters sit beside the search, with no All Filter → see "Category"; see "Date"; see "Event mode"; see "Price"; not see "All Filter"

## Filters on a phone [mobile]
1. The tab reads "All" on a phone → see "Webinars"; see "All"; see "found"
2. All Filter opens the panel with every group → click "All Filter"; see "Filters"; see "Category"; see "Date"; see "Event mode"; see "Price"; see "Show webinars"; see "Clear all"
3. Online in the panel shows only online webinars → click "All Filter"; click "Online"; click "Show webinars"; see "All Filter (1)"; every css "section[aria-labelledby^='webinars-'] article" has "Online"
4. Free in the panel shows only free webinars → click "All Filter"; click "Free"; click "Show webinars"; every css "section[aria-labelledby^='webinars-'] article" has "Free"
5. Two picks show the count 2 → click "All Filter"; click "Online"; click "Next 30 days"; click "Show webinars"; see "All Filter (2)"
6. Clear all removes every filter → click "All Filter"; click "Online"; click "Show webinars"; click "All Filter (1)"; click "Clear all"; see "All Filter"; not see "All Filter (1)"
7. A pick left without Show webinars doesn't stay → click "All Filter"; click "Online"; press "Escape"; see "All Filter"; not see "All Filter (1)"
8. The resume promo is hidden on a phone → not see "Get your resume noticed 10x"

## Webinars list [signed out]
1. The heading, count and at least one section show → see "Webinars"; see "found"; count css "section[aria-labelledby^='webinars-']" at least 1
2. Each card shows the Webinar badge, organiser, date and place → count css "section[aria-labelledby^='webinars-'] article" at least 1; every css "section[aria-labelledby^='webinars-'] article" has "Webinar"; every css "section[aria-labelledby^='webinars-'] article" has "By "; count css "section[aria-labelledby^='webinars-'] article time" at least 1
3. A card's title is a link to its page → count css "section[aria-labelledby^='webinars-'] article h3 a[href*='/apps/webinars/']" at least 1
4. Clicking the second card opens that webinar → click css "section[aria-labelledby^='webinars-'] article h3 a" #2; url has "/apps/webinars/"; see "Session details"
5. Upcoming comes before Past → order "Upcoming webinars" before "Past webinars"
6. Past webinars say Ended → every css "section[aria-labelledby='webinars-past'] article" has "Ended"
7. The resume promo card is beside the list, not a webinar → see "Get your resume noticed 10x"; see "Check your resume score and discover exactly what to improve before you apply."; count css "aside article h3 a[href*='/apps/webinars/']" is 0
8. Only the All Webinars tab when signed out → count css "[role=tablist][aria-label='Webinars'] [role=tab]" is 1; see "All Webinars"
9. ?tab=registered signed out still shows All only → open "/apps/webinars?tab=registered"; count css "[role=tablist][aria-label='Webinars'] [role=tab]" is 1; see "found"; count css "input[aria-label='Search your registered webinars']" is 0

## Signed in: tabs [signed in]
1. All Webinars and Registered both show (Saved is switched off) → count css "[role=tablist][aria-label='Webinars'] [role=tab]" is 2; see "Registered"; not see "Saved webinars"
2. Registered loads the account's webinars (or its empty message) → click css "[role=tablist][aria-label='Webinars'] [role=tab]" #2; count css "input[aria-label='Search your registered webinars']" is 1; not see "Your webinars didn’t load"
3. A link with ?tab=registered opens the Registered tab → open "/apps/webinars?tab=registered"; count css "input[aria-label='Search your registered webinars']" is 1
4. ?tab=saved is ignored while Saved is off → open "/apps/webinars?tab=saved"; not see "Saved webinars"; count css "input[aria-label='Search webinars']" is 1

## Signed in: tabs on a phone [mobile] [signed in]
1. Both tabs fit on a phone → see "All"; see "Registered"

## Signed in: Registered search [signed in]
1. An empty search shows the account's webinars or its empty message → open "/apps/webinars?tab=registered"; type "" in "Search your registered webinars"; not see "No registered webinars match your search"
2. A search with nothing behind it offers Clear search, which brings the list back → open "/apps/webinars?tab=registered"; type "zzqxw" in "Search your registered webinars"; see "No registered webinars match your search"; see "Try a different title or host."; click "Clear search"; not see "No registered webinars match your search"
3. Only spaces is the same as no search → open "/apps/webinars?tab=registered"; type "     " in "Search your registered webinars"; wait 1s; not see "No registered webinars match your search"
4. Special characters don't break it → open "/apps/webinars?tab=registered"; type "c++ & 'node.js' <b>%_" in "Search your registered webinars"; wait 1s; not see "Your webinars didn’t load"
5. Emoji don't break it → open "/apps/webinars?tab=registered"; type "🚀🔥" in "Search your registered webinars"; wait 1s; not see "Your webinars didn’t load"
6. A pasted 200-character search stops at 100 characters → open "/apps/webinars?tab=registered"; type "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" in "Search your registered webinars"; value "Search your registered webinars" is "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"; not see "Your webinars didn’t load"

## Signed in: Registered search on a wide screen [desktop] [signed in]
1. The join-link and support cards show beside the list → open "/apps/webinars?tab=registered"; see "How you get your join link"; see "Confirmation and join link"; see "Don’t see a webinar?"; link "Contact support" has "/contact-us"

## Webinar detail [signed out]
1. The page has its banner, title, host, side card and About → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; see "Verified by Impacteers · Hosted by industry experts"; count css "h1#webinar-title" is 1; see "Hosted by"; see "Session details"; see "About this webinar"; see "Live session"
2. The breadcrumb shows the webinar's own title → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; count css "nav[aria-label='Breadcrumb'] [aria-current='page']" is 1
3. Share is in the header; Save and Add to calendar are switched off → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; count css "button[aria-label='Share'], button:has-text('Share')" at least 1; not see "Save"; not see "Add to calendar"
4. An upcoming webinar offers Register with when registration closes → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; count css "button:has-text('Register for free'), button:has-text('Register ·')" at least 1; see "Registration "
5. A past webinar can't be registered for → click css "section[aria-labelledby='webinars-past'] article h3 a" #1; not see "Register for free"; see "Registration closed"
6. No join controls for someone not registered → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; not see "Join webinar"; not see "Cancel registration"; not see "Copy join link"

## Webinar detail on a phone [mobile] [signed out]
1. Register sits in the bar at the bottom on a phone and asks to log in → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Log in to register for this webinar"
2. The phone header has an icon-only Share and Back → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; count css "button[aria-label='Share']" at least 1; count css "[aria-label='Back to webinars']" at least 1

## Webinar detail: negative [signed out]
1. An unknown webinar id shows Page not found → open "/apps/webinars/00000000-0000-0000-0000-000000000000"; see "Page not found"
2. A made-up text id shows Page not found → open "/apps/webinars/not-a-real-webinar"; see "Page not found"
3. A short hex id that isn't a webinar shows Page not found → open "/apps/webinars/ffffffff"; see "Page not found"
4. Register signed out never opens the registration form → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; not see "Register for this webinar"; not see "Confirm registration"

## Signed in: registration form [signed in]
Checks only: Role is emptied first and Confirm registration is pressed only with something missing, so nothing is sent.
1. Register opens the form with every field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Register for this webinar"; see "Confirm your details. Your join link will be sent here."; see "First name"; see "Last name"; see "Email"; see "Mobile number"; see "Role"; see "Years of experience"; see "Confirm registration"
2. Cancel closes the form → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Confirm registration"; click "Cancel"; not see "Confirm registration"
3. Escape closes the form → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Confirm registration"; press "Escape"; not see "Confirm registration"
4. The X closes the form → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Confirm registration"; click "Close"; not see "Confirm registration"

## Signed in: registration form on a phone [mobile] [signed in]
1. On a phone the form opens with Confirm above Cancel → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; see "Register for this webinar"; order "Confirm registration" before "Cancel"

## Signed in: First and Last name [signed in]
1. First name is filled from the profile and locked → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; value "First name" is not ""; count css "input#register-firstName[disabled], #register-firstName input[disabled]" at least 1
2. Last name is locked too → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; count css "input#register-lastName[disabled], #register-lastName input[disabled]" at least 1

## Signed in: Role [signed in]
1. Empty Role shows its error at the field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; see "Add your role"; not see "You’re registered!"
2. Only spaces counts as empty → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; type "     " in "Role"; see "Add your role"
3. A real role clears the error → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; see "Add your role"; type "Product designer" in "Role"; not see "Add your role"
4. A one-letter role is accepted → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; type "QA" in "Role"; not see "Add your role"
5. Special characters are kept → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; type "R&D / C++ dev (final-year)" in "Role"; value "Role" is "R&D / C++ dev (final-year)"; not see "Add your role"
6. Emoji don't break the field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; type "Designer 🎨" in "Role"; not see "Add your role"
7. Role stops at 100 characters → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" in "Role"; value "Role" is "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"

## Signed in: Years of experience [signed in]
1. Nothing picked shows its error at the field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; see "Select your years of experience"
2. The list has every level → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; click css "#register-experience button"; see "Fresher"; see "Less than 1 year"; see "1–3 years"; see "3–5 years"; see "5–10 years"; see "10+ years"
3. Picking Fresher clears the error → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; see "Select your years of experience"; click css "#register-experience button"; click "Fresher"; not see "Select your years of experience"
4. Picking 10+ years clears the error → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; click "Confirm registration"; click css "#register-experience button"; click "10+ years"; not see "Select your years of experience"

## Signed in: Email [signed in]
1. Empty email shows its error at the field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "" in "Email"; click "Confirm registration"; see "Enter a valid email address"
2. Without @ it is refused by Verify (no code sent) → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "qa.bot.example.com" in "Email"; click "Verify"; see "Enter a valid email address"
3. Without a domain ending it is refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "qa@bot" in "Email"; click "Verify"; see "Enter a valid email address"
4. Two dots in a row are refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "qa..bot@example.com" in "Email"; click "Verify"; see "Enter a valid email address"
5. Only spaces are refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "     " in "Email"; click "Verify"; see "Enter a valid email address"
6. Emoji are refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "qa😀@example.com" in "Email"; click "Verify"; see "Enter a valid email address"
7. A 260-character email is refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "qa@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.com" in "Email"; click "Verify"; see "Enter a valid email address"
8. A well-formed email that isn't verified blocks Confirm → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "qa.bot@example.com" in "Email"; click "Confirm registration"; see "Verify your email address to register"; not see "Enter a valid email address"
9. Fixing a wrong email changes the error once Confirm was pressed → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "qa@bot" in "Email"; click "Confirm registration"; see "Enter a valid email address"; type "qa.bot@example.com" in "Email"; not see "Enter a valid email address"
10. An email the profile has is locked with a Verified tick → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; count css "[aria-label='Verified']" at least 1; see "Your join link will be sent to this email."

## Signed in: Mobile number [signed in]
1. Empty mobile shows its error at the field → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "" in "Mobile number"; click "Confirm registration"; see "Enter a valid 10-digit mobile number"
2. 9 digits are refused by Verify (no code sent) → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "987654321" in "Mobile number"; click "Verify" #-1; see "Enter a valid 10-digit mobile number"
3. A number starting with 5 is refused → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "5123456789" in "Mobile number"; click "Verify" #-1; see "Enter a valid 10-digit mobile number"
4. More than 10 digits are cut to 10 → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "987654321099" in "Mobile number"; value "Mobile number" is "9876543210"
5. Letters are not kept → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "abcdefghij" in "Mobile number"; value "Mobile number" is ""
6. Spaces and dashes are dropped → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "98765-432 10" in "Mobile number"; value "Mobile number" is "9876543210"
7. A pasted number with +91 keeps the 10-digit number (the code says +91 is dropped) → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "+91 98765 43210" in "Mobile number"; value "Mobile number" is "9876543210"
8. Emoji and symbols are not kept → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "📱#*()" in "Mobile number"; value "Mobile number" is ""
9. A valid number that isn't verified blocks Confirm → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "9876543210" in "Mobile number"; click "Confirm registration"; see "Verify your mobile number to register"; not see "Enter a valid 10-digit mobile number"
10. Fixing a short number changes the error once Confirm was pressed → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; click css "button:has-text('Register for free'), button:has-text('Register ·')"; type "" in "Role"; type "98765" in "Mobile number"; click "Confirm registration"; see "Enter a valid 10-digit mobile number"; type "9876543210" in "Mobile number"; not see "Enter a valid 10-digit mobile number"

## Signed in: a registered webinar [signed in]
Needs the test account to be registered for at least one upcoming webinar.
1. A registered webinar shows the countdown, the checklist and Cancel registration, not Register → open "/apps/webinars?tab=registered"; click css "section[aria-labelledby='registered-upcoming'] article h3 a" #1; see "Registered"; see "Starts in"; see "Get ready for the session"; see "Registered as "; see "Cancel registration"; not see "Register for free"
2. Its card on the Registered tab shows the host → open "/apps/webinars?tab=registered"; count css "section[aria-labelledby='registered-upcoming'] article" at least 1; every css "section[aria-labelledby='registered-upcoming'] article" has "By "
3. Its card on All Webinars has the registered mark → see "found"; count css "section[aria-labelledby^='webinars-'] article .sr-only:has-text('Registered')" at least 1

## Register and cancel for real [local] [signed in]
Really registers the test account (its profile must have a verified email and mobile, a role and experience) for the first upcoming free webinar, then cancels it.
1. Register, see the confirmation, then open My registration → click css "section[aria-labelledby='webinars-upcoming'] article h3 a" #1; send "/registration"; click "Register for free"; click "Confirm registration"; see "You’re registered!"; see "How to join"; see "View my registration"; api "/registration" status 201; click "View my registration"; url has "tab=registered"; count css "section[aria-labelledby^='registered-'] article" at least 1
2. Cancel that registration (there is no "are you sure" step) → open "/apps/webinars?tab=registered"; click css "section[aria-labelledby='registered-upcoming'] article h3 a" #1; send "/registration"; click "Cancel registration"; see "Your registration is cancelled"; count css "button:has-text('Register for free'), button:has-text('Register ·')" at least 1

## API [desktop] [signed out]
1. The webinars list loads without errors → api "discover/events" status 200
2. The webinars list answers in time → api "discover/events" under 3s

## UI [desktop]
1. A webinar card → ui "Webinar card" css "section[aria-labelledby^='webinars-'] article"
2. The resume promo card → ui "Resume promo" around "Get your resume noticed 10x"
3. The detail side card → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; ui "Session details card" css "aside[aria-labelledby='booking-title']"
4. The detail hero → click css "section[aria-labelledby^='webinars-'] article h3 a" #1; ui "Webinar hero" css "section[aria-labelledby='webinar-title']"

## UI [mobile]
1. A webinar card on a phone → ui "Webinar card (phone)" css "section[aria-labelledby^='webinars-'] article"

## Not automated (checked by hand)
1. Past webinars paging: 4 per page, page 2 and the last page show different webinars (depends on how many past webinars exist today)
2. The sticky section tabs on a desktop webinar page (Overview, Speakers, FAQs, Organiser): hidden until the page is scrolled to the sections, then follow the section being read
3. Log in from the Register prompt and check the form opens by itself afterwards (needs a manual login)
4. Share on a desktop: copies the link and shows "Link copied" (Chrome on a Mac opens its own share sheet instead)
5. Verify on the form with a valid new email or mobile: sends a real code (never typed by the bot)
6. The webinar's own registration questions (set per webinar by the organiser): required, wrong answer and the message clearing once fixed
7. A live webinar: "Live now: register and join right away", the Join now button, "watching" on the card, and a full live webinar's "Full right now"
8. The last 30 minutes before a registered webinar: "Starts in N min", Copy join link and "Link copied"
9. After a webinar: recording, slides, certificate, "How was the session?" and Submit feedback
10. The reminder switches on the Registered tab's "How you get your join link" card (each change is saved at once)
11. Message organiser on the help card (a mail link; shown only when the organiser gave an email)
12. A cancelled webinar ("Cancelled by the organiser") and a full one ("Registration full"), which need such a webinar on the env
