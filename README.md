# QA bot

Tests the two Impacteers frontends in a real browser and gives a result page with PASS / FAIL for every step, screenshots, and every API call's status, time and response.

- `astro`: astro-fe-impacteers
- `next`: impacteers-frontend-new (Next.js, `/apps`)

There are two ways to run it:

| | Runs without Claude | Use it for |
|---|---|---|
| `.venv/bin/qa-bot …` (this folder) | **Yes**: plain Python + Playwright | Every-day checks, before / after a deploy, Jenkins |
| `/qa-bot …` in Claude Code | No | New pages, plain-words conditions, "does this look right" judgment |

## The app (easiest)

```
cd ~/Projects/impacteers/qa-bot
.venv/bin/qa-bot-app   # opens http://localhost:4567
```

- **Run**: pick the project, environment(s), one page / every page / **any URL**, screen size, and **Test as**: signed out, signed in, or **before and after login** (the same checks twice, side by side in one report). Press Run and watch every step live; then Open the report, or download its PDF / ZIP.
- **Reports**: every run, newest first, with pass / fail bars and Open · PDF · ZIP.
- **Resumes**: drop test resumes in; every page with a file upload gets each one.
- **Rules**: edit `rules/*.yml` in the browser (checked before it's saved).

It only listens on your own machine (127.0.0.1) and runs the same `qa-bot` as the terminal; no Claude.

## Setup (once)

```
cd ~/Projects/impacteers/qa-bot
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e .
.venv/bin/playwright install chromium
```

## Run it (no Claude)

```
.venv/bin/qa-bot next test /apps/jobs              # one page
.venv/bin/qa-bot "https://frontend-test.impacteerstest.com/apps/jobs?experience=0-3" --auth=both   # any URL, before and after login
.venv/bin/qa-bot next local,test /apps/mentors     # same checks on local and test, side by side
.venv/bin/qa-bot next test all                     # every page reached from the site's menus
.venv/bin/qa-bot astro prod / --both               # desktop + mobile
.venv/bin/qa-bot next test /apps/jobs --signed-in  # you sign in by hand in the window that opens
.venv/bin/qa-bot next test all --module=candidate --signed-in   # every candidate module, signed in
.venv/bin/qa-bot next test all --module=employer --signed-in    # every employer page (sign in as an employer)
```

| Option | What it does |
|---|---|
| `--mobile` / `--both` | Phone size (390×844), or desktop and phone. Default desktop. |
| `--signed-in` | Opens a visible Chrome window; you log in / sign up there and type the OTP yourself. The login box opens by itself; the bot notices you're in and carries on (Enter alone doesn't skip the login). Every signed-in run clears the last login and asks again. Token refresh is let through so you stay signed in; every other write is still blocked on test / prod. |
| `--headed` | Show the browser (by default a run is in the background). A signed-in run always opens the one window you log in in, and every check runs in its one tab. |
| `--all-files` | Upload every file in `resumes/`. By default each upload is checked with one PDF and one Word file; another file of the same kind is tried only if one fails. (`uploadAllFiles: true` in the rules does the same for one page.) |
| `--only-page` | Only check the page as it opens (no clicking through). |
| `--max-steps=80` | Steps per page (default 80; 25 per page with `all`). |
| `--no-open` | Don't open the report at the end (for Jenkins). |

It prints each step as it goes, then the report path. **Exit code 1 if anything failed**, so Jenkins can mark the build.

## What it checks, on every page, with no rules

- **Open**: HTTP status, blank page, console errors, failed requests from the page's own site, sideways scroll, things spilling off-screen, broken images, `undefined` / `NaN` / `[object Object]` on screen.
- **Tabs**: clicks each one and checks it becomes active.
- **Search**: types a full title from the page, one word, part of a word, UPPER CASE, extra spaces, `c++`, a word that matches nothing, 200 characters, then clears it. Checks every result contains the word, there's an empty state for no results, and the count comes back after clearing.
- **Filters and dropdowns**: opens each one and tries every option (first, middle and last 5 when there are more than 15). Checks the results really match (with a rule), that the count never goes up, that page 2 keeps the filter, and that "no results" has an empty state.
- **Pagination**: page 2, the last page, the last-but-one, previous, next, page 1. Checks the right number is highlighted and the results change.
- **Buttons**: every button that isn't dangerous (it never presses apply / submit / pay / book / delete / sign up / log out…). Modals and menus must open, have content, and close with Escape. **Copy** buttons must show "Copied" and put the right thing on the clipboard.
- **Forms**: submit empty (errors must show), an invalid email, more than the max length.
- **Skeleton**: slows the page's API to 3.5 s in its own browser; a skeleton or "Loading…" must show, never a blank page or "no results".
- **API failure**: makes the page's API answer 500, then unreachable, in its own browser. A clear error with a working Try again must show, not "no results", not a blank page, and not advice to change filters.
- **UI**: reads the design tokens from the page itself (every CSS variable: `--color-*`, `--figma-font-size-*`, `--radius-*`, scoped ones like AccentScope too) and checks every visible element's **text colour, background, border colour, font size, font family, font weight and border radius** against them. One step per property: the values used, each with its token name, how many elements and examples; values that aren't tokens fail and are outlined red in the screenshot. `ui.expect` in the rules pins exact styles per element (e.g. `h1: { fontSize: 30px, color: "#171717" }`).
- **Field rules** (app → Field rules, or `rules/<project>.fields.yml`): what each kind of text box must allow — e.g. `phone|mobile` → digits only, 10–10; `first name|last name|…` → letters only. In every matching field the bot types letters and symbols into a phone, digits and symbols into a name, too short, too long, empty when required; each must be refused (not typed in) or show an error, then a valid value must clear it. Sign-in / sign-up forms are checked too, but their button is never pressed.
- **Every dropdown, radio group and checkbox**: picked / ticked like a user, with a screenshot of the open list and the chosen option.
- **API tests**, per page: calls made twice, failed calls, slowest; each GET endpoint's response (valid JSON, no HTML page instead of data, size); edge inputs on local / test only (`-1`, `0`, huge, letters for numbers, `<script>`, SQL quote, 2000 characters, Tamil + emoji, an id that doesn't exist) — never a 5xx, never the script sent back as HTML; signed in, the same call without the sign-in must answer 401 / 403. `apiTests: false` in a page's rules turns it off.
- **Fields from the code** (next): every form field the page's code renders (label, placeholder, required, file:line) must be seen on the page during the run, popups included. See below.
- **API calls**: every call the page makes, with method, URL, status, time (ms and seconds), request body and response (tokens and passwords hidden). Shown under each step and as one list with averages, the slowest calls and per-endpoint numbers. A call slower than 5 s fails its step. Calls the bot slowed or broke on purpose are tagged and left out of the numbers.

**Test / prod are safe.** Every non-GET request from the page is answered by the bot itself and never reaches the server, so nothing can be submitted, saved or sent. Exception, on test only: POSTs that save nothing go through for real — the JD creator (`/v1/jd/create`, `/v1/jd/create/upload`, sent with `store=false`), so JD upload and "Generate with AI" are really checked. Slow and failing APIs are faked inside the bot's browser only. Files from other sites that don't load (company logos, trackers) are noted, not failed; a logo that really shows broken is caught by the broken-image check.

## Conditions from the code: `rules/next.auto.yml`

Before every `next` run the bot runs `qa_bot/sync_rules.py`, which reads impacteers-frontend-new (the repo in `targets.json`) and writes `rules/next.auto.yml`: every `/apps` page and every form field its code renders (`<Input>`, `<Select>`, `<TextArea>`, `<Checkbox>`, `<FileUpload>`…, labels resolved from `data.ts` constants), with the file:line. Add a page or a field in the code and the next run checks it — nothing to update by hand. Don't edit the generated file; `rules/next.yml` wins over it (`fields:` adds, `ignoreFields:` removes). `.venv/bin/qa-bot-sync --print` shows what it found.

## Testing rules: `rules/next.yml`, `rules/astro.yml`

The automatic checks run with no rules at all. Rules only add what the bot can't guess about a page. The full list of keys is at the top of `rules/next.yml`. For example:

```yaml
pages:
  /apps/jobs:
    count: jobs found          # the result count text
    api: /jobs/v1/             # this page's API (for the faked slow / failing checks)
    search: contains           # every card must contain the search word
    filters:
      Experience: range        # every card's "N yrs" must overlap the picked range
      Location: contains       # every card must contain the picked option
      Company: contains
      Job type: any            # just check it changes and doesn't break
    mustShow: [Search, Applied, Saved]
    mustNotShow: [Lorem ipsum]
```

Add a page by adding its path under `pages:`. A key ending in `/*` covers its sub-pages.

## Reports

Every run is kept in `reports/<date_time>-<project>-<envs>-<page>/`: `index.html` (the result page), `results.json`, `shots/`, plus two downloads that the page's top-right buttons point to:

- `qa-report-<folder>.pdf`: the whole report as one A4 PDF (problems, every step with its screenshot, failed and all API calls, notes), page numbers in the footer.
- `qa-report-<folder>.zip`: everything in the folder (the page, the PDF, `results.json`, every screenshot), to send to someone.

`.venv/bin/qa-bot-report <folder>` rebuilds the page and ZIP from `results.json`. No PDF by default; add `--pdf` (to the run or to qa-bot-report) for one.

## Files

| File | What |
|---|---|
| `qa_bot/runner.py`, `qa_bot/cli.py` | The standalone runner (`qa-bot`). |
| `rules/*.yml` | Testing rules per project. `rules/next.auto.yml` is generated from the code — don't edit. |
| `qa_bot/sync_rules.py` | Reads frontend-new's code into `rules/next.auto.yml` (runs by itself before every next run). |
| `targets.json` | Each project's address per environment. Edit here if one changes. |
| `qa_bot/report.py`, `qa_bot/report_template.html` | Turns `results.json` into `index.html`, PDF and ZIP (`qa-bot-report`). |
| `qa_bot/app.py`, `app/index.html` | The local web app (`qa-bot-app`). |
| `SKILL.md` | Link to the `/qa-bot` Claude Code command (`~/.claude/skills/qa-bot/SKILL.md`). |
