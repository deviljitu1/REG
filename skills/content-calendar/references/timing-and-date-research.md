# Timing, Date & Day Research Agent

Run this research step before finalizing posting dates, weekdays, or posting times in any Monthly, Weekly, or Daily content calendar.

## Goal

Ensure every **posting frequency decision (days/posts per week and per month)**, date, day-of-week choice, and posting time (`HH:MM` + local timezone) is backed by **brand context, asset bandwidth, real calendar/local events, and checked primary benchmark sources** — never guessed numbers or a one-size-fits-all 7-posts/week schedule.

## 0. Researched Posting Frequency (Days per Week & Month)

Before running `content_calendar.py schedule`, research and decide **how many days a week / posts per 28-day month** this specific brand should publish (`python <skill>/scripts/content_calendar.py frequency <brand>` prints the starting baseline):

| Industry | Researched Weekly Target | Researched 28-Day Monthly Target | Why & When to Adjust Up / Down (`--posts N`) |
|---|---|---|---|
| **`cafe`** | **`4–6` feed days/week** (`5` default; up to `7` only with abundant fresh dish/drink photos + Reels) + daily Stories | **`18–24` posts** (`20` default) | Food & cafe impulse demand benefits from frequent visual reminders, but quality drops if forced daily without real photos/clips in `Research/media/`. |
| **`saas`** | **`3–4` feed days/week** (`3` default, spaced e.g. Mon/Wed/Fri or Tue/Thu/Sat) | **`12–16` posts** (`12` default) | B2B buyers have slower evaluation cycles; Sprout Social & Buffer benchmarks show consistent `3–5` posts/week beats noisy daily graphics that trigger audience fatigue. |
| **`gym`** | **`4–5` feed days/week** (`5` default) + daily class/member Stories | **`16–20` posts** (`20` default) | Training habits reward steady coaching Reels & workout carousels across active weeknights/mornings. |
| **`other`** | **`3–5` feed days/week** (`4` default) | **`12–18` posts** (`16` default) | Buffer's `3–5/week` reach curve shows rising returns up to ~5 posts/week with diminishing marginal return past 5 if production quality dips. |

**Checklist to finalize this brand's exact count:**
1. Open current primary frequency benchmarks (Buffer frequency/reach data & Sprout Social industry cadence guides) and record the exact figures, URLs, and checked date in `Research/`.
2. Check brand capacity (`CLIENT.md`, `Research/media/` photo/video count, active Instagram Insights engagement vs drop-offs): adjust `--posts N` down if creative quality or photo supply is tight, or up (and optionally save `"posting_frequency": {"weekly_posts": N, "monthly_posts": M}` in `brand.json`) when the brand has strong daily assets and positive Insights retention.
3. Track **Instagram Stories** (`1–2` quick behind-the-scenes/specials daily) separately from feed grid frequency.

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
   - Research current Instagram/social posting-time studies tailored specifically to **`brand.json -> industry`** and **format (`carousel` vs `single` vs `reel`)** — never reuse SaaS/corporate office hours for a cafe, or cafe meal hours for a gym/SaaS.
   - **Rule:** Search snippets or summaries alone do not count as primary evidence. Fetch and read the primary study page (e.g., Sprout Social industry tables, Buffer reports, platform docs) and record the exact verified quote/numbers, URL, and checked date.
   - **Reels Asset & Hook Audit (`--include-reels`):** Run `python ../reels/scripts/reels.py inspect-footage <brand>` first to confirm whether `Research/media/` already holds usable `.mov`/`.mp4` clips and local licensed audio, or if Reel slots should use `code-motion` / `story-short` via `../reels/references/craft-guide.md`.

## Playbook by Brand Industry (`brand.json -> industry`)

| Industry | What to Research Specifically (Posts + Reels) | Typical Behavioral Windows & Reel Hook Moments |
|---|---|---|
| **`cafe`** | Cafe / coffee shop / food & beverage Instagram timing & Reels data, cafe opening-closing hours, campus/office crowd patterns, local weather (hot vs iced drinks/soups), public/school holidays, Thu–Sun hangout & brunch peaks | Pre-morning coffee rush, pre-lunch (`11 a.m.–1 p.m.`), after-class/evening tea & dinner prep (`30–60 min` pre-service); **Reels:** evening discovery (`6–8 p.m.`) opening with `0–2s` pour/steam/plate close-ups |
| **`saas`** | Software / tech / creator B2B Instagram & social data, user timezone spread, workday commute & mid-morning desk breaks, midweek (`Tue–Thu`) decision cycles, end-of-month/billing milestones | Weekday morning work starts, midday breaks, midweek launches/proof; **Reels:** midday scroll break (`11 a.m.–1 p.m.`) with `0–2s` contrarian claim or workflow blur-whip demo |
| **`gym`** | Fitness & wellness timing studies, studio class schedules, pre-work morning vs post-work evening training traffic, Monday habit-reset spikes, New Year / seasonal challenges | Early-morning prep (`6–8 a.m.`), post-work gym rush (`5–7 p.m.`), Sunday prep / Monday motivation; **Reels:** early-morning rhythm cuts & form-check hooks before gym hours |
| **`other`** | Exact buyer/customer vertical from `CLIENT.md` and `one_liner`, local operating hours, local events & industry benchmarks for that specific niche | Match the customer's exact decision moment before purchase or visit across both `4:5` saves and `9:16` discovery Reels |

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

> Inspect `BRANDS/<SLUG>/brand.json`, `CLIENT.md`, `Brand/`, `Strategy/`, and `Research/` (including `Research/media/` clips/audio and `Research/footage-audit.md`). Extract confirmed markets, timezone, operating hours, audience schedule, content pillars, approved products/prices, existing media assets (photos, raw video clips, audio tracks), and any Instagram Insights / Reel retention or follower active-hour data. Recommend how many days per week and per month this brand should post based on industry benchmarks, operating days, and available media assets, then output a structured frequency, timing, date, and Reel-readiness brief covering `YYYY-MM-DD` to `YYYY-MM-DD`, separating verified brand facts from missing account analytics.
