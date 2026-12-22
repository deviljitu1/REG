---
name: content-calendar
description: "Plan Monthly, Weekly, or Daily content calendars for any brand using REG brand profiles, fact-checked research, Instagram feed rotation, and ready-to-generate REG post briefs."
---

# Content Calendar: Monthly, Weekly, and Daily Planning

Builds research-backed **Monthly**, **Weekly**, or **Daily** content calendars and ready-to-generate post briefs for any business stored in `BRANDS/<SLUG>/` via the [REG skill](../reg/SKILL.md), which must be installed next to this one.

In the commands below, `<skill>` is this skill's folder (where this `SKILL.md` is) and `<reg>` is the `reg` folder beside it. Run them from the owner's workspace, the folder that holds `BRANDS/`.

## 1. Mandatory Cadence Choice (Ask First)

Whenever the user asks to plan content, build a calendar, or create a batch of posts (never for a single post) without naming the timeframe (`monthly`, `weekly`, or `daily`), **always ask this question first** with reply buttons (plus free text) before drafting the schedule:

> **Do you want Monthly, Weekly, or Daily content?**
> - **Monthly** — Full 4-week calendar (`12–30` posts) mapped across dates, content pillars, formats (`carousel` / `single`), Instagram feed theme rotation, and seasonal hooks.
> - **Weekly** — 7-day sprint calendar (`4–7` posts, **always a balanced mix of single-image posts and 4:5 carousels**) with deep topic/asset research, exact verified product/menu facts, feed theme roles, and ready `Building/<post>/` briefs and captions.
> - **Daily** — Today's single post or focused daily batch (`1–3` posts/carousels) routed straight into REG artwork briefs and generation.

Only skip this question if the current request already named `monthly`, `weekly`, or `daily`.

## 2. Brand Gate, Research & Timing/Date Agent

1. **Load the brand:** Run `python <reg>/scripts/brand.py show <brand>`. If no profile exists yet, run REG [brand setup](../reg/references/brand-setup.md) first.
2. **Read existing brand strategy:** Inspect `BRANDS/<SLUG>/CLIENT.md`, `Strategy/audience.md`, `Strategy/brand-voice.md`, `Strategy/offer-and-claims.md`, and `Strategy/rejected-and-preferences.md`.
3. **Never invent brand facts:** Only use `facts` marked `confirmed: true` in `brand.json`, confirmed prices/amounts (`owner_supplied_amounts`), or approved brand assets in `Brand/` and `Research/`. Respect `never_claim`, `banned_words`, `prices_policy`, `name_on_art`, `art_bans`, and palette bans.
4. **Run the Timing, Date & Day Research Agent ([timing and date research](references/timing-and-date-research.md)):** Before locking posting dates, weekdays, or times:
   - Audit `BRANDS/<SLUG>/` (`research` subagent or direct read) for operating hours, market timezone, audience routine, and any Instagram Insights (`Most Active Times`).
   - Verify exact dates, weekdays, local holidays/events, and weather/seasonal context for the planned window.
   - Open and verify primary industry posting-time benchmarks (never cite unverified search snippets as proof), tailoring times by industry (`cafe`, `saas`, `gym`, `other`), format (`carousel` vs `single`), and day of week.
   - Label each time slot honestly in `Research/` as `Account-verified`, `Primary-benchmark-verified`, or `Contextual-estimate`.
5. **Run the Optional Trend & News Remix Check ([trend and news research](references/trend-and-news-research.md)):** Research widely followed mainstream trends or news in the brand's target market (e.g., India/city or industry niche) that naturally fit the brand without copyright/face/policy violations. **Always present `1–3` vetted trend-mix options plus a `Skip trends` choice to the maker before generating artwork.**
6. **Ask for Instagram Insights Monthly & Between Weeks ([analytics feedback](references/analytics-feedback.md)):** Whenever starting a **Monthly** calendar or a **subsequent Weekly** calendar (`Output/feed-log.json` or an earlier `Strategy/*content-calendar*.md` exists), ask the owner upfront for an **Instagram Insights screenshot** (`Most Active Times`, saves/shares, reach, top posts) or summary (with a `Skip` option). Analyze what worked, save notes in `Research/instagram-insights.md` (template: [instagram insights template](references/templates/instagram-insights.md)), update `Strategy/rejected-and-preferences.md` (plus `brand.json` via `"update brand"` if rules/times change), and double down on winning topics, formats, and `Account-verified` hours.
7. **Verify external facts:** Any weather, holiday, local event, trend/news claim, timing benchmark, market stat, or platform claim must follow REG [fact-check](../reg/references/fact-check.md) (open source, check date and wording, cite source URL + checked date in `Research/`, never put URLs/citations on artwork).

## 3. Choose Grid Pattern, Build Calendar Scaffold & Grid Preview

- **Grid pattern selection (ask the user):** Before locking a Monthly or Weekly schedule or generating a grid preview, list matching patterns with `python <skill>/scripts/content_calendar.py grids <brand>` (and `Brand/feed/previews/all-patterns.svg` from `feed_preview.py`), and ask with reply buttons + free text:
  > **"Which Instagram grid pattern do you want to select?"**
  Put the brand's current `feed_theme.pattern` (or *Soft rotation*) first as recommended, alongside valid options for that brand's 2–4 colours (`content-rhythm`, `photo-first`, `checkerboard`, `row-stripes`, `balanced-rows`, `split-tiles`, `brand-type`, `one-pop`, etc.). Pass `--pattern <id>` if the user picks a different grid for this cycle (or run `"update brand"` to save it permanently in `brand.json`).
- **Mandatory format & visual mix (avoid an all-graphics feed):**
  - Weekly and Monthly calendars mix **`carousel`** and **`single`** posts (plus optional **`reel`** via `--include-reels`).
  - Every slot ALSO chooses a **`visual_type`** based on `brand.json -> industry` so the Instagram grid stays natural instead of looking like an ad wall: **`cafe`** and **`gym`** default to **`alternating`** (`graphic` ↔ `original-photo`, where clean original photos keep zero/minimal headline overlay text so the grid breathes); **`saas`** defaults to `graphic-led`; **`other`** defaults to `balanced` (override anytime with `--visual-mix`).

Use `<skill>/scripts/content_calendar.py` to project exact dates, pillar rotation, `carousel`/`single` mix, style suggestions (`brand.py styles <brand>`), and Instagram `feed_theme` colour roles without colliding with `avoid_full_canvas`. Pass `--write` to save directly into `BRANDS/<SLUG>/Strategy/`, run `status` to track `Building/` and `Output/` readiness, and run `grid_preview.py` to render a real 3-column Instagram grid preview from all generated covers:

```sh
python <skill>/scripts/content_calendar.py grids <brand>
python <skill>/scripts/content_calendar.py schedule <brand> --cadence weekly --start YYYY-MM-DD --pattern soft-rotation --write
python <skill>/scripts/content_calendar.py schedule <brand> --cadence weekly --start YYYY-MM-DD --include-reels --write
python <skill>/scripts/content_calendar.py new-post <brand> <slot> "<post title>"
python <skill>/scripts/content_calendar.py status <brand>
python <skill>/scripts/grid_preview.py <brand>
```

Pass `--cadence monthly` (default `16` posts across 28 days, or `--posts 28` for daily), `--cadence weekly` (default `7` posts across 7 days, or `--posts N`), or `--cadence daily` (`1` post, or `--posts N`). See [cadence modes](references/cadence-modes.md).

- **Start every calendar post with `new-post`** (not `post_folders.py new`). It makes `Building/<post>/`, links it to that slot in the saved schedule, and prints the cover's `feed_role` and background. `status` and `grid_preview.py` only find linked posts.
- **Prepare the whole week up front.** For a linked post, REG's planner takes the feed role from the calendar, not from the last approved post. Keep `brief.json` in the post's own `Building/` folder and set its `feed_role` to the slot's `effective_feed_role`.
- **A saved calendar is never overwritten.** `--write` stops if one exists for that start date. Edit the saved files, or add `--replace` only when the owner wants a new plan: it drops their edits and the links to posts already started.
- **Two style columns.** `Style (ImageGen)` (`suggested_style`) needs a built-in image generator. Without one (Claude Code), use `Style (code)` (`code_style`), which the code library can render in that format. Follow [build routes](../reg/references/build-routes.md).
- **Topics rotate through both formats,** and a new calendar carries on from the ones already saved, so a topic that was a carousel last week can be a single this week. A week may therefore start with either format. At most 3 posts a day.
- `status`, `new-post` and `grid_preview.py` use the schedule with the latest start date. Pass `--schedule <file>` for another one.

## 4. Where Files Go

Keep `BRANDS/<SLUG>/` clean so `brand.py check <brand>` reports zero stray files:

- **Research notes:** `BRANDS/<SLUG>/Research/<cadence>-calendar-research-<YYYY-MM-DD>.md` and `BRANDS/<SLUG>/Research/instagram-insights.md`
- **Grid preview:** `BRANDS/<SLUG>/Brand/feed/grid-preview.jpg` (rendered by `grid_preview.py` from scheduled cover artwork)
- **Calendar plan:** `BRANDS/<SLUG>/Strategy/<cadence>-content-calendar-<YYYY-MM-DD>.md` (plus the `<cadence>-schedule-<YYYY-MM-DD>.json` schedule the scripts read) showing each post's exact **Scheduled Date (`YYYY-MM-DD`), Weekday, Posting Time (local timezone), Pillar, Format, Feed Role, and `Building/<post-slug>/` folder**.
- **Ready posts & drafts:** `BRANDS/<SLUG>/Building/<post-slug>/` via `content_calendar.py new-post` (above), containing `brief.json`, `caption.txt`, `review.md` (with `Scheduled for: YYYY-MM-DD (Weekday) at HH:MM TZ` at the top), and `plan.json` (validated via `prepare_plan.py` and `copy_lint.py`). Folder names never carry dates per REG rules; dates and times live in `Strategy/` and `review.md`.
- **Never copy to `Output/` without approval:** Only run `post_folders.py approve` after the owner explicitly approves a finished post.
- **Keep owner brands local (never push `BRANDS/`):** Everything under `BRANDS/<SLUG>/` (brand details, calendars, research, Insights, posts) stays local and git-ignored via `.gitignore`. Never copy real brand names, colours, or client assets into this skill's folder, and never `git add -f` or push `BRANDS/` to GitHub.

## 5. Quality & Verification

Before presenting a Weekly or Monthly calendar (or ready briefs):

1. Check every caption and slide headline/body with `<reg>/scripts/copy_lint.py` / `prepare_plan.py` (no banned AI clichés, no `!` on slides and at most one in a caption, no em dashes, no Title Case headlines (add a real name to the brand's `allow_words`), zero `never_claim` violations).
2. Confirm every price is verified under `prices_policy` and listed in `owner_supplied_amounts`.
3. Run `python <reg>/scripts/brand.py check <brand>` to verify folder hygiene.
4. Before generating artwork for any day in the calendar, honor REG's [design choice](../reg/references/design-choice.md) and [build routes](../reg/references/build-routes.md).
