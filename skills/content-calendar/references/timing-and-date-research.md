# Timing, Date & Day Research Agent

Run this research step before finalizing posting dates, weekdays, or posting times in any Monthly, Weekly, or Daily content calendar.

## Goal

Ensure every date, day-of-week choice, and posting time (`HH:MM` + local timezone) is backed by **brand context, real calendar/local events, and checked primary benchmark sources** — never guessed numbers or generic defaults.

## Research Checklist (4 Inputs)

1. **Brand & Operating Reality (`BRANDS/<SLUG>/`)**
   - Read `brand.json`, `CLIENT.md`, `Strategy/`, and `Research/` for:
     - Markets, city, and local timezone (e.g., `Asia/Kolkata (IST)`)
     - Confirmed operating hours (e.g., `8:30 AM – 11:00 PM`)
     - Audience schedule (students, office workers, families, creators, founders)
     - Any existing **Instagram Professional Dashboard -> Insights -> Most Active Times**, historical posting logs, or analytics screenshots on disk.
   - If account-level Insights are missing on disk, record that gap explicitly and offer the owner the option to share a screenshot or confirm peak hours.

2. **Real Dates, Days & Local Calendar (`--start` to `--end`)**
   - Verify exact weekday mapping (`Mon`–`Sun`) for every planned date.
   - Check public/gazetted holidays, school/college schedules, festivals, paydays, and weather/seasonal conditions in the brand's city/country for the planned range.
   - Follow [fact-check](../../reg/references/fact-check.md): open actual sources, verify year and wording, record URL + checked date in `Research/`.

3. **Industry & Format Posting-Time Research (Primary Sources Only)**
   - Research current Instagram/social posting-time studies tailored specifically to **`brand.json -> industry`** and **format (`carousel` vs `single`)** — never reuse SaaS/corporate office hours for a cafe, or cafe meal hours for a gym/SaaS.
   - **Rule:** Search snippets or summaries alone do not count as primary evidence. Fetch and read the primary study page (e.g., Sprout Social industry tables, Buffer reports, platform docs) and record the exact verified quote/numbers, URL, and checked date.

## Playbook by Brand Industry (`brand.json -> industry`)

| Industry | What to Research Specifically | Typical Behavioral Windows to Verify |
|---|---|---|
| **`cafe`** | Cafe / coffee shop / food & beverage Instagram timing data, cafe opening-closing hours, campus/office crowd patterns, local weather (hot vs iced drinks/soups), public/school holidays, Thu–Sun hangout & brunch peaks | Pre-morning coffee rush, pre-lunch (`11 a.m.–1 p.m.`), after-class/evening tea & dinner prep (`30–60 min` pre-service), Thu–Fri weekend hangout planning, Sat–Sun brunch |
| **`saas`** | Software / tech / creator B2B Instagram & social data, user timezone spread, workday commute & mid-morning desk breaks, midweek (`Tue–Thu`) decision cycles, end-of-month/billing milestones | Weekday morning work starts, midday breaks, midweek launches/proof |
| **`gym`** | Fitness & wellness timing studies, studio class schedules, pre-work morning vs post-work evening training traffic, Monday habit-reset spikes, New Year / seasonal challenges | Early-morning prep (`6–8 a.m.`), post-work gym rush (`5–7 p.m.`), Sunday prep / Monday motivation |
| **`other`** | Exact buyer/customer vertical from `CLIENT.md` and `one_liner`, local operating hours, local events & industry benchmarks for that specific niche | Match the customer's exact decision moment before purchase or visit |

4. **Honest Evidence Labeling**
   Classify every scheduled time in `Research/<cadence>-calendar-research-<YYYY-MM-DD>.md` with one clear tag:
   - **`Account-verified`:** from owner's Instagram Insights / analytics / explicit rule.
   - **`Primary-benchmark-verified`:** directly verified in an opened study (URL + date cited).
   - **`Contextual-estimate`:** logical starting slot tailored from operating hours + meal/routine timing + search leads; marked as a baseline to refine against Instagram Insights after posting.

## Delegating as a Research Agent

When your host supports subagents:

- **Local files & analytics audit:** invoke a read-only `research` subagent (role: `Brand Calendar & Assets Researcher`) to scan `BRANDS/<SLUG>/Brand/`, `Strategy/`, and `Research/` for operating hours, audience, products/menu, existing analytics/Insights screenshots, and past post performance.
- **External date/weather/timing verification:** run live web lookups + primary URL verification (either directly or via a web-enabled research agent) to verify holidays, weather, and primary industry timing pages for the exact date window.

### Subagent Prompt Template

> Inspect `BRANDS/<SLUG>/brand.json`, `CLIENT.md`, `Brand/`, `Strategy/`, and `Research/`. Extract confirmed markets, timezone, operating hours, audience schedule, content pillars, approved products/prices, existing media assets, and any Instagram Insights / follower active-hour data. Then output a structured timing, date, and day brief covering `YYYY-MM-DD` to `YYYY-MM-DD`, separating verified brand facts from missing account analytics.
