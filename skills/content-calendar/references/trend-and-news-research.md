# Trend & News Remix Research (Optional Maker Opt-In)

Before generating artwork for a Monthly, Weekly, or Daily calendar (or a timely standalone post), check whether any **widely recognized current trend or mainstream news in the brand's target market** (`brand.json -> markets`, e.g., India, city, or global segment) naturally pairs with the brand's content.

Always **present candidate ideas to the maker first with a Skip option** — never force or auto-inject trends into generated artwork.

## 1. The 4-Part Trend-Fit Filter (What Passes vs Skip)

Every trend or news hook must pass **all four** checks before reaching the maker:

1. **Broadly Recognized:** Famous or widely followed in the brand's actual market right now (mainstream seasonal moments, major cultural releases, cricket/sports finals, big public festivals, widely known meme phrasing, verified consumer trends across multiple major outlets). Skip niche 24-hour internet drama that customers won't recognize.
2. **Natural Brand Fit:** Connects cleanly to a confirmed product, price, occasion, or customer mood in `BRANDS/<SLUG>/brand.json` and fits the brand's `tone`. Never shoehorn unrelated breaking news onto a business just for clicks.
3. **Copyright, Face & Brand Safety:**
   - Strictly obey `art_bans`, `never_claim`, and `banned_words`.
   - **Never generate celebrity faces, movie stills, third-party trademarks/logos, or copyrighted meme screenshots** on artwork.
   - Adapt the trend using **original wordplay in the headline/caption, approved brand objects, and REG's selected house style** instead.
   - Exclude divisive politics, sensitive controversies, tragedies, and unverified rumours.
4. **Fact-Checked Provenance:** Verify real dates, news facts, or named events using [fact-check](../../reg/references/fact-check.md) (record source URL + checked date in `Research/`; keep URLs and citations off artwork).

## 2. How to Present Options to the Maker (Before Generating)

Present **`1–3` vetted trend/news remix ideas** alongside a clear **`Skip trends (stick to core brand plan)`** button/option, showing for each:
- **Trend / News & Source:** What it is and why people are following it right now (plus market + checked date).
- **Brand Mix:** Exact headline/carousel/single concept tying it naturally to this brand.
- **Which Calendar Slot It Updates:** e.g., Day 4 Thu (`Single`) or standalone post.

Wait for the maker to pick a candidate (or choose **Skip**) before running `prepare_plan.py` and ImageGen.

## 3. Research Examples by Brand Industry (Posts & Reels)

- **`cafe`:** Local weather waves (chilled vs warm drink trends), viral food cravings/cafe aesthetics (e.g., cozy winter cafe photo dumps, thick hot chocolate/coffee formats), festive holiday weeks, major city/sports watch-party evenings. **Reels:** fast `1.2–1.6s` pour/sizzle/steam cuts, "what ₹X gets you" price-verified food tours, POV table setup clips, and cozy stop-motion dish transitions.
- **`saas`:** Major platform policy changes, creator economy news, seasonal tax/contract/fiscal deadlines, viral industry pain-point formats. **Reels:** crisp `25–30s` blur-whip essays, contrarian opening claims (`"Stop signing X until..."`), UI workflow demos, and `15–20s` story shorts.
- **`gym`:** New Year / seasonal fitness resets, marathon/city fitness events, viral myth-busting formats (backed by primary evidence). **Reels:** quick myth-vs-proof split screens, morning prep montage cuts, and posture/warm-up checklists.
- **`other`:** Widely shared seasonal moments, consumer habits, and mainstream cultural formats directly relevant to `CLIENT.md`.

## 4. Reels Trend & Reference Cloning Rules

- **Find trending formats & sound moods, never steal footage/audio:** When planning Reel slots (`--include-reels`), research widely recognized short-form hook shapes, cut rhythms, and licensed audio moods for that industry and record source links/dates in `Research/<cadence>-calendar-research-<YYYY-MM-DD>.md`.
- **Optional reference cloning:** If the maker provides a trending Reel link or MP4 to match in style, route that slot to `copy-a-reference` via [copy a reference](../../reels/references/copy-a-reference.md) (`reference_breakdown.py`) — copying shot timing, motion, and typography feel strictly with the brand's own colors, logos, copy, and local/licensed sound.
