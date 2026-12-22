# Events (candidate side): test conditions

Run: `qa-bot next <env> /apps/events --conditions=next-events.md` (add `--both` for mobile, `--auth=both` for signed in).
The bot runs each condition's steps itself (no AI). Format: `N. description → step; step; …`. The step list is at the top of qa_bot/conditions.py.
Each condition starts on a fresh load of `Page:` (or of its own first `open`). On test / prod nothing is ever submitted (non-GET requests are answered by the bot).
Tags on a section: [signed in] / [signed out], [desktop] / [mobile], [local].

Every page under /apps/events is open signed out; sign-in only comes up on Register. The list keeps its tab, search, filters and page in
the page itself (no ?tab= / ?page=). Real events change every day, so the list checks click the first card instead of naming one.
The app's sample events (built into the frontend, e.g. `design-sprint-chennai`) can be opened at any stage with `?stage=` — used here for
the stages a real event may not be in today. Nothing in this file starts a test, submits, registers for real or cancels a registration.

Page: /apps/events
Auth: both

## Real user journeys [signed out]
1. A visitor browses events, opens one and comes back → see "Events"; see "found"; click css "section[aria-labelledby^='events-'] article h3 a" #1; url has "/apps/events/"; see "Challenge details"; see "About this challenge"; back; see "found"
2. A visitor searches for something that isn't there, then clears it → type "zzqxw" in "Search events"; see "No events match these filters"; see "Try a different search or clear a filter."; click "Clear filters"; see "found"; not see "No events match these filters"
3. A visitor wants to register for an open event and is asked to log in first → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; see "Log in to register for this event"; see "Create an account or log in to register."
4. A visitor opens an event link that doesn't exist → open "/apps/events/00000000-0000-0000-0000-000000000000"; see "Page not found"; see "Return to the homepage"
5. A visitor reads the FAQs on an event → click css "section[aria-labelledby^='events-'] article h3 a" #1; see "Frequently asked questions"; click "Who can take part?"; count css "[aria-expanded='true']" at least 1

## Events list
1. The page heading and sections show → see "Events"; see "found"
2. Each card shows its type, organiser and date → count css "section[aria-labelledby^='events-'] article" at least 1; every css "section[aria-labelledby^='events-'] article" has "By "; every css "section[aria-labelledby^='events-'] article" has "registered"
3. A card's whole title is a link to its detail page → count css "section[aria-labelledby^='events-'] article h3 a[href*='/apps/events/']" at least 1
4. Clicking the second card opens that event → click css "section[aria-labelledby^='events-'] article h3 a" #2; url has "/apps/events/"; see "Challenge details"
5. The detail page's Back returns to the list → click css "section[aria-labelledby^='events-'] article h3 a" #1; click css "nav[aria-label='Breadcrumb'] button, nav[aria-label='Breadcrumb'] a" #1; see "found"; url not has "/apps/events/"

## Events list: tabs [signed out]
1. Only the All events tab when signed out → count css "[role=tablist][aria-label='Events'] [role=tab]" is 1

## Events list: search and filters [desktop]
1. A visitor looks for online events only → pick "Event mode" "Online"; every css "section[aria-labelledby^='events-'] article" has "Online"
2. A visitor looks for solo events only → pick "Participation" "Solo"; every css "section[aria-labelledby^='events-'] article" has "Solo"
3. Search is the same in UPPER and lower case → type "event" in "Search events"; wait 1s; remember number "found"; type "EVENT" in "Search events"; wait 1s; number "found" is remembered
4. Search with spaces around the word finds the same → type "event" in "Search events"; wait 1s; remember number "found"; type "  event  " in "Search events"; wait 1s; number "found" is remembered
5. Special characters don't break the page → type "c++ & 'node.js'" in "Search events"; wait 1s; not see "Events didn’t load"
6. A 200-character search doesn't break the page (the API takes at most 100: this fails until the search box stops at 100) → type "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" in "Search events"; wait 1s; not see "Events didn’t load"; see "No events match these filters"
7. In person filter shows only in-person events → pick "Event mode" "In person"; every css "section[aria-labelledby^='events-'] article" has "In person"
8. Hybrid filter shows only hybrid events → pick "Event mode" "Hybrid"; every css "section[aria-labelledby^='events-'] article" has "Hybrid"
9. A category filter shows its events, or the no-match message when that category has none → pick "Category" #1; not see "Events didn’t load"; wait 1s; not see "No events yet"
10. Two filters together never show more than one alone → pick "Event mode" "Online"; remember number "found"; pick "Participation" "Solo"; number "found" is at most remembered
11. A filter with no matches shows the empty message and Clear filters → type "zzqxw" in "Search events"; pick "Event mode" "Online"; see "No events match these filters"; click "Clear filters"; see "found"

## Event detail [signed out]
1. The detail page has its header, side card and sections → see "found"; click css "section[aria-labelledby^='events-'] article h3 a" #1; see "Challenge details"; see "About this challenge"; see "Frequently asked questions"; count css "button[aria-label='Share'], button:has-text('Share')" at least 1
2. The title in the breadcrumb is the event's own → click css "section[aria-labelledby^='events-'] article h3 a" #1; count css "[aria-current='page']" at least 1
3. An open event offers Register for free → open "/apps/events/design-sprint-chennai?stage=open"; see "Register for free"; see "Registration closes"
4. A closed event says so and has no Register → open "/apps/events/design-sprint-chennai?stage=closed"; see "Registrations closed on"; not see "Register for free"
5. A registered event shows the confirmation banner → open "/apps/events/design-sprint-chennai?stage=registered"; see "You’re registered for"
6. A submitted event says it's done → open "/apps/events/design-sprint-chennai?stage=submitted"; see "Submitted. Nice work!"
7. A ranked event shows the result → open "/apps/events/design-sprint-chennai?stage=ranked"; see "Results are out"
8. A missed round says so → open "/apps/events/design-sprint-chennai?stage=missed"; see "You didn’t take Round 1"
9. A project event's submitted stage uses its own words → open "/apps/events/build-for-bharat-genai-2027?stage=submitted"; see "Your submission has been sent"

## Event detail: negative [signed out]
1. An unknown event id shows Page not found → open "/apps/events/00000000-0000-0000-0000-000000000000"; see "Page not found"
2. A made-up text id shows Page not found → open "/apps/events/not-a-real-event"; see "Page not found"
3. An unknown stage on a sample event falls back to a real stage (no blank page) → open "/apps/events/design-sprint-chennai?stage=zzz"; see "Challenge details"
4. Register signed out never opens the registration form → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; not see "Confirm registration"; not see "Experience level"
5. A test page of an unknown event doesn't open a test → open "/apps/events/00000000-0000-0000-0000-000000000000/assessment"; not see "Question 1 of"; not see "Submit test"

## Event detail on a phone [mobile]
1. A live round says to use a laptop instead of a Start button → open "/apps/events/design-sprint-chennai?stage=live"; see "The assessment is live"; see "Open this on a laptop or desktop to take the test"; not see "Start assessment"
2. The phone header has an icon-only Share → see "found"; click css "section[aria-labelledby^='events-'] article h3 a" #1; count css "button[aria-label='Share']" at least 1
3. The list shows "All" as its tab on a phone → see "All"; see "found"

## Signed in: tabs [signed in]
1. All events and Registered tabs both show → count css "[role=tablist][aria-label='Events'] [role=tab]" is 2; see "Registered"
2. Registered loads the account's events (or its empty message) → click css "[role=tablist][aria-label='Events'] [role=tab]" #2; not see "Events didn’t load"
3. Back on All events the full list returns → click css "[role=tablist][aria-label='Events'] [role=tab]" #2; click css "[role=tablist][aria-label='Events'] [role=tab]" #1; see "found"

## Signed in: registration form [signed in]
Checks only: Confirm registration is pressed only with something missing, so nothing is sent.
1. Register for free opens the form with every field → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; see "Register for"; see "Full name"; see "Email"; see "Mobile number"; see "College or company"; see "Experience level"; see "Confirm registration"
2. Pressing Confirm with nothing filled shows every error → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "" in "Full name"; type "" in "Mobile number"; type "" in "College or company"; click "Confirm registration"; see "Enter your full name."; see "Enter your mobile number."; see "Enter your college or company."; see "Choose your experience level."; see "Agree to the rules to register."
3. A one-letter name is refused → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "A" in "Full name"; click "Confirm registration"; see "Enter your full name."
4. A 9-digit mobile is refused → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "987654321" in "Mobile number"; click "Confirm registration"; see "Enter all 10 digits of your mobile number."
5. A mobile starting with 5 is refused → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "5123456789" in "Mobile number"; click "Confirm registration"; see "Enter a valid mobile number starting with 6, 7, 8 or 9."
6. Letters in the mobile are not kept → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "abcdefghij" in "Mobile number"; value "Mobile number" is not "abcdefghij"
7. Fixing the name clears its error → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "" in "Full name"; click "Confirm registration"; see "Enter your full name."; type "QA Bot Test" in "Full name"; not see "Enter your full name."
8. Without ticking the rules box it isn't sent → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; type "QA Bot Test" in "Full name"; type "9876543210" in "Mobile number"; type "QA Bot College" in "College or company"; click "Confirm registration"; see "Agree to the rules to register."; not see "You’re registered"
9. Cancel closes the form → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; see "Confirm registration"; click "Cancel"; not see "Confirm registration"
10. Escape closes the form → open "/apps/events/design-sprint-chennai?stage=open"; click "Register for free"; see "Confirm registration"; press "Escape"; not see "Confirm registration"

## Signed in: starting a test [signed in] [desktop]
Never presses Start now (one attempt, the timer can't be paused).
1. Start assessment shows the rules first, with Start locked → open "/apps/events/design-sprint-chennai?stage=live"; click "Start assessment"; see "Before you start"; see "I’ve read the rules and I’m ready"; count css "button[disabled]:has-text('Start now'), button[data-disabled]:has-text('Start now')" is 1
2. Not now closes the rules and stays on the event → open "/apps/events/design-sprint-chennai?stage=live"; click "Start assessment"; see "Before you start"; click "Not now"; not see "Before you start"; see "Challenge details"
3. A live round shows the live banner → open "/apps/events/design-sprint-chennai?stage=live"; see "The assessment is live"
4. A project event's live round goes to the submission → open "/apps/events/build-for-bharat-genai-2027?stage=live"; see "Go to submission"

## Signed in: a registered event [signed in]
1. A registered event offers Add to calendar and Cancel registration → open "/apps/events/design-sprint-chennai?stage=registered"; see "You’re registered for"; see "Add to calendar"; see "Cancel registration"
2. Cancel registration asks first, and Keep it changes nothing → open "/apps/events/design-sprint-chennai?stage=registered"; click "Cancel registration"; see "Cancel your registration?"; see "Keep it"; click "Keep it"; not see "Cancel your registration?"; see "You’re registered for"

## API [desktop] [signed out]
1. The events list loads without errors → api "/events" status 200
2. The events list answers in time → api "/events" under 3s

## UI [desktop]
1. An event card → ui "Event card" css "section[aria-labelledby^='events-'] article"
2. The detail side card → click css "section[aria-labelledby^='events-'] article h3 a" #1; ui "Challenge details card" css "aside[aria-labelledby='side-card-title']"

## UI [mobile]
1. An event card on a phone → ui "Event card (phone)" css "section[aria-labelledby^='events-'] article"

## Not automated (checked by hand)
1. Register for a REAL open event all the way (local, test account): fill the form, tick the rules, Confirm registration, then the toast "You’re registered", the registered banner and the card on the Registered tab (no real event is open on local today)
2. Cancel that registration: "Cancel your registration?", then Cancel registration, then the toast "Your registration is cancelled"
3. Log in from the Register prompt and check the form opens by itself afterwards (needs a manual login)
4. Share on a desktop: copies the event link and shows "Link copied" (Chrome on a Mac opens its own share sheet instead)
5. The test pages: proctoring rules, camera check, questions, Submit test (one attempt, can't be undone)
6. Project submission form and the report page (the report only works for the sample coding events)
7. Past events paging: 12 per page; check page 2 and the last page show different events
