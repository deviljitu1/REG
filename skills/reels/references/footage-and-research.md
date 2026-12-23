# Footage Sourcing, Clip Audits & Research

## 1. Local Footage Audit Before Writing Cuts

Never guess what happens at `00:02` of a `.MOV` or `.mp4` clip. Always run:

```sh
python <skill>/scripts/reels.py inspect-footage <brand>
```

It inspects every video/audio file under `BRANDS/<SLUG>/Research/media/`, prints true pixel dimensions, orientation, fps, duration, rotation tags, and audio presence, generates `BRANDS/<SLUG>/Research/footage-contact-sheet.jpg`, and saves `Research/footage-audit.md`.

## 2. Stock Footage & Royalty-Free Audio Sourcing (No APIs / No Watermarks)

When a brand lacks raw video clips or needs filler b-roll or background music:
- Use commercial-safe, attribution-clean sources that the owner downloads locally into `BRANDS/<SLUG>/Research/media/stock-footages/` or `Research/media/audio/`:
  - **Video:** Pexels Videos, Pixabay Videos, Mixkit (verify per-file license allows commercial social use).
  - **Music / SFX:** Pixabay Music, Mixkit, YouTube Audio Library, Openverse, or owner-recorded audio stored inside `Research/media/audio/` (suffix filenames like `__mixkit`, `__pixabay`, `__self`).
  - **Reference reels:** Save study clips strictly inside `Research/media/reference-reels/` and never repost third-party clips.
- **License log (`Research/media/stock-licenses.md`) & piece `credits.md`:** Record filename, source URL, creator, license type, and download date. Copy active cues/tracks into `Building/<reel-slug>/credits.md`. **Never put credits or URLs on video frames.**
- **Reject immediately:** Any clip with TikTok/CapCut/Stock watermarks, competing brand logos, unapproved faces (if `art_bans` bans people/faces), or blurry sub-720p upscales.

## 3. Hook, Trend & Timing Alignment

- Follow [content calendar timing research](../../content-calendar/references/timing-and-date-research.md) and [trend remix](../../content-calendar/references/trend-and-news-research.md) when planning Reel days and music mood.
- Keep `owner_supplied_amounts` verified against `brand.json` and confirmed pricing notes in `Research/`, never use `never_claim` / `banned_words`, and log claim checks inside `Building/<reel-slug>/review.md`.
