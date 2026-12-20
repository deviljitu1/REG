# Brand setup

Run this when a request names a brand with no `BRANDS/<SLUG>/brand.json`, when no brand exists yet, or when the owner says "update brand". Ask with reply buttons and free text where the host supports them; otherwise show numbered choices. Ask one step at a time and only for what is still missing.

Never invent brand rules or facts. Everything is saved only through `python <skill>/scripts/brand.py save <answers.json>`, which adds the industry's starter rules, checks every field and writes `brand.json`, `CLIENT.md` and the `Strategy/` notes from fixed templates. It never overwrites notes that already exist.

## Step 1. Existing material first

Ask: **"Do you already have brand material?"** Buttons: *Upload files* / *Paste a website or Instagram link* / *Start fresh*.

- If `BRANDS/<SLUG>/client.json` already exists, pre-fill only `name`, `brand.palette`, `brand.tone`, `brand.logo` and `contact` from it. Ignore everything else in that file.
- **Research reads only the links and files the owner gives.** No open web search during setup. Where the host supports subagents, run this research step as a subagent; otherwise do it yourself.
- Save research notes, with the source of every fact, in `BRANDS/<SLUG>/Research/setup-research.md`. Put brand files the owner uploads (logo, fonts, brand guide) in `Brand/`.
- Every fact found goes in `facts` as `{"text": ..., "source": ..., "confirmed": false}` until the owner confirms it in step 5.
- Draft the answers from the material, then ask only for what is missing below.

## Step 2. Five basics (required)

1. Business name. The brand id is made from it: lowercase, spaces and symbols become single dashes ("Copper Kettle Cafe" gives `copper-kettle-cafe`; folder `BRANDS/COPPER-KETTLE-CAFE/`).
2. What you sell or do, in one line.
3. Who it is for, and which market(s).
4. What the content should achieve (goal).
5. The call to action posts should end with.

## Step 3. Look and voice

- **Industry** (buttons): *Tech / SaaS* (`saas`) / *Cafe / restaurant* (`cafe`) / *Gym / fitness* (`gym`) / *Other* (`other`). Read the matching guide in [industries](industries/industries.json) ([saas](industries/saas.md), [cafe](industries/cafe.md), [gym](industries/gym.md)).
- **Colours, logo, fonts** (or "not decided"). Colours as hex, primary first. Ask whether any colour must never fill a whole background (`avoid_full_canvas`) or never appear (`never_use`).
- **Tone** (buttons): *Friendly* / *Expert* / *Bold* / *Premium* / type your own.
- **House styles:** show the industry shortlist with its preview images from `assets/design-references/` and let the owner pick 2-3 (`house_styles`). `python <skill>/scripts/brand.py styles <brand>` lists all styles in the right order once the brand is saved.
- **Feed theme (Instagram):**
  1. Ask for the feed: screenshots of their Instagram grid, or images dropped in `Brand/feed/`. Measure them with `<skill>/scripts/analyze_reference.py <image>` and propose 2-4 colours with roles (L light, D dark, A brand accent, S secondary) from what is there plus the brand palette. With no feed, propose roles from the palette and the industry guide's look.
  2. Ask how many colours the feed should use: *2* (light + brand colour, calm and minimal) / *3* (light + dark + brand colour, the usual choice) / *4* (adds one secondary colour, more variety). Never more than 4.
  3. Save the brand first (step 5) so its folder exists, then run `python <skill>/scripts/feed_preview.py --brand <brand> --colours <n>` and show `Brand/feed/previews/all-patterns.svg`. Only patterns that work with that many colours are drawn, in the brand's colours.
  4. **Explicitly ask the owner with reply buttons + free text: *"Which Instagram grid pattern do you want to select?"*** List the patterns rendered for their colour count (`Soft rotation` first as recommended, plus options such as `Content rhythm`, `Photo first`, `Checkerboard`, `Row stripes`, `Split tiles`, `Brand type`, `One pop`). Save their chosen pattern as `"feed_theme": {"platform": "instagram", "colours": n, "pattern": "<id>", "roles": {...}, "accent_max_per_3": 1, "notes": ""}` and run `brand.py save` again.

## Step 4. Safety

- Claims the business must never make (`never_claim`) and words or topics to avoid (`banned_words`). The industry's starter rules are added automatically; show them and let the owner remove any.
- Prices (buttons): *Only amounts I give* (`owner_supplied_only`, default) / *Never show prices* (`never`) / *Any amount is fine* (`any`). Amounts that must never appear go in `banned_amounts`.
- **"Can artwork show people?"** Buttons: *Yes* / *No faces* / *No people*. No faces adds `faces` (and `hands` if they say so) to `art_bans`; no people adds `people`. Default: people allowed.
- **"Brand name on artwork?"** Buttons: *Yes* / *No* (`name_on_art`). Default: yes. Ask for other spellings of the name (`aliases`) when the answer is no.
- Anything else never to show on artwork (`art_bans`). The image generator never draws the logo.

## Step 5. Summary and save

Show a one-page summary: the basics, look, voice, safety rules and feed theme, then **each researched fact on its own line with its source**. Buttons: *Looks right* / *Edit*.

- *Looks right* confirms every fact shown (`confirmed: true`). Before that the owner can edit or delete any line, or mark it *not sure*, which keeps it `confirmed: false`.
- Fields the owner left as "please confirm" go in `unconfirmed`.
- Write the answers to a JSON file (for a new brand, in the system's temporary folder) and run `python <skill>/scripts/brand.py save <answers.json>`. It creates `BRANDS/<SLUG>/` with `Brand/`, `Strategy/`, `Research/`, `Building/` and `Output/`. Then keep a copy of the answers as `Research/setup-answers.json`.
- Run `python <skill>/scripts/brand.py check <brand>` and tell the owner what is still missing.

Optional fields (competitors, pillars, past winning posts) are not asked here. Ask when a post needs them.

## Update brand

"update brand" loads the current profile, shows unconfirmed facts again so they can be confirmed, folds in any newer notes in `Strategy/offer-and-claims.md` or `Strategy/rejected-and-preferences.md`, and saves through `brand.py save`. Starter rules the owner removed do not come back.

## Files other agents use

REG writes `brand.json`, `CLIENT.md` and the four notes in `Strategy/` (audience, brand-voice, offer-and-claims, rejected-and-preferences). It does not write `client.json`, persona tables, `research-topics.md`, `competitors.md` or `pillars.md`; the owner's own tools own those.
