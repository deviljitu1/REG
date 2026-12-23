# Cadence Modes (Monthly, Weekly, Daily)

Always ask the owner upfront whether they want **Monthly**, **Weekly**, or **Daily** content unless their prompt already specifies it. A request for one post needs no calendar and no question.

## 1. Monthly (`--cadence monthly`)

- **Horizon:** 4 weeks (28 days from `--start`).
- **Researched cadence per industry:** `content_calendar.py` picks a brand-researched default (`cafe`: `20` posts / 28d; `gym`: `20` / 28d; `saas`: `12` / 28d; `other`: `16` / 28d) — configurable anytime via `--posts N` or `brand.json -> posting_frequency`.
- **What to include:**
  - Researched frequency justification (`days/week` & `posts/month` backed by Buffer/Sprout Social benchmarks & asset inventory) in `Research/monthly-calendar-research-<date>.md`
  - Weekly themes mapped cleanly across all brand `pillars`
  - Seasonal, holiday, and local calendar research (`Research/monthly-calendar-research-<date>.md`)
  - Format balance (mix of `carousel` 4:5 and `single` 4:5)
  - Full 4-week Instagram `feed_theme` role schedule (`L/D/S/A`, respecting `accent_max_per_3`)
  - Brief production queue (`Building/<post>/`) prioritized starting with Week 1.

## 2. Weekly (`--cadence weekly`)

- **Horizon:** 7 consecutive days from `--start`.
- **Researched weekly post count:** Automatically sized per brand industry unless overridden with `--posts N` (or saved in `brand.json -> posting_frequency`): **`cafe` & `gym` default to `5` active days/week**, **`saas` defaults to `3` active days/week**, and **`other` defaults to `4` active days/week** — spread cleanly across the 7-day window so quality stays high and feeds never feel forced. Run `content_calendar.py frequency <brand>` to inspect the rationale.
- **Format mix rule:** **Always include a mix of single-image posts and carousels** (never all one format). Alternate `carousel` and `single` across the week (for example, `4 carousels + 3 singles` in a 7-day week, or `2–3 carousels + 2 singles` in a 4–5 post week). Pass `--include-reels` to weave `9:16` Reels (`carousel` -> `single` -> `reel`), rotating per-industry styles (`clean-footage-cut`, `editorial-poster`, `blur-whip-essay`, `story-short`, etc.) and auto-selecting `footage-edit` vs `code-motion` based on `Research/media/`.
- **Visual mix rule (`original-photo` vs `graphic` per brand):** Decide per industry and available photos (`Research/media/`) so the profile feed never feels saturated with heavy graphics: **`cafe` & `gym`** alternate **`graphic` ↔ clean `original-photo`** (`I`, real dishes/drinks/space with zero overlay headlines); **`saas`** leads with graphics/product UI (`graphic-led`); **`other`** uses `balanced` or custom `--visual-mix`.
- **Timing & Reel research rule (brand + trend):** Follow [timing and date research](timing-and-date-research.md) and [trend and news research](trend-and-news-research.md). Pair every scheduled day with a researched local posting time based on operating hours, target audience routine, format (`carousel` / `single` / `reel`), real calendar dates/holidays, trending short-form hooks, and primary benchmark studies saved in `Research/`.
- **Trend & news remix check (optional opt-in):** Follow [trend and news research](trend-and-news-research.md). Surface `1–3` widely recognized market trends/news fits (plus a `Skip` option) for maker approval before generating artwork.
- **Analytics feedback loop (Monthly & subsequent Weekly):** Follow [analytics feedback](analytics-feedback.md). Before planning Week 2+ or any Monthly cycle, ask for Instagram Insights screenshots (`Most Active Times`, saves, shares, reach) to refine winning content types, update `Strategy/`, and upgrade timings.
- **What to include:**
  - Complete researched brief in `Research/weekly-calendar-research-<date>.md` (brand product/menu inventory, confirmed prices, photo/video assets on disk, verified local weather/holiday context with URLs & checked dates)
  - Day-by-day calendar in `Strategy/weekly-content-calendar-<date>.md` covering all brand `pillars`
  - Alternating `carousel` / `single` formats, default `1080x1350` (`4:5`)
  - Ready-to-generate `Building/<post>/` folders for each planned day (`brief.json`, `caption.txt`, `review.md`, `plan.json`) verified with REG `prepare_plan.py` / `copy_lint.py`.

## 3. Daily (`--cadence daily`)

- **Horizon:** Single day (`--start`, 1 post by default, or `--posts 2..3`).
- **What to include:**
  - Next `feed_theme` role from `Output/feed-log.json` (`feed_theme.py next <brand>`)
  - Immediate post folder (`content_calendar.py new-post` when a schedule is saved, else `post_folders.py new`), fact-check in `review.md`, `prepare_plan.py`, and REG artwork generation in the owner's chosen route.

## Accent Colour Handling (`avoid_full_canvas`)

When a brand puts its accent colour (`A`) inside `palette.avoid_full_canvas` (because the bright accent must not fill an entire background), a projected `A` slot in a multi-day schedule is tagged `avoid_full_canvas: true` and paired with `effective_feed_role: "T"` (light background with brand-accent headline typography and small doodle highlights) + `feed_override: true` so `prepare_plan.py` never flags a full-canvas accent violation while preserving grid rhythm.
