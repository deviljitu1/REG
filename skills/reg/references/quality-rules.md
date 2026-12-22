# Quality rules: write like a sharp human

Shared REG rules for every brand's posts, slides and captions. `scripts/copy_lint.py` enforces the hard bans; each brand adds its own rules in `brand.json`.
Run the self-check (section 6) before any copy leaves an agent.

## Why this matters (the evidence in 4 lines)

- When readers only **suspect** AI, they rate the content 48% less trustworthy, 57% less authentic and 60% lower on emotional connection, whether or not AI wrote it. 3,000 US adults. ([Vendor] study, Raptive, 2025, B) https://raptive.com/blog/the-ai-stink-is-real-and-its-costing-brands/
- AI labels made viewers think the creator put in less effort, which cut engagement, and the hit carried to the creator's later posts. ~1M TikTok posts plus experiments. ([Primary] peer-reviewed, Carney, Riveros and Tully, Journal of Consumer Research, forthcoming, A) https://ssir.org/articles/entry/ai-disclosures-social-media-disengagement
- Ordinary readers detect AI text at about chance level, so they judge by surface **signals**. ([Community] Wikipedia "Signs of AI writing", citing a 2025 study, B) https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
- Instagram's head says perfection now reads as a red flag and raw, specific content reads as real. ([Press] on Mosseri's year-end memo, 2026-01-01, B) https://www.tomsguide.com/ai/instagram-says-ai-killed-the-curated-feed-now-its-scrambling-to-prove-whats-real

So: removing the signals is not cosmetic. It decides whether the post is trusted at all. But removing signals alone isn't enough. Wikipedia's editors warn that the signs are symptoms; the real fix is having something specific to say. Specificity is the cure; the word list is the smoke alarm.

## 1. Measured tells (what's actually over-used)

From Pangram's comparison of AI vs human text, per 10,000 words ([Vendor], detector company data, Nov 2026, B) https://www.pangram.com/signs-of-ai-writing

| Tell | AI vs human |
|---|---|
| Markdown, especially **bold** | 12x overall, bold 43x |
| Stock "AI words" | 12x ("delve into" 45x) |
| Em dashes | 10x |
| Bullet lists where a sentence would do | 9x |
| Groups of three (triads) | 4x |
| "Not just X, but Y" | 3x |
| Odd symbols: → ≈ ⚠ and box lines | 3x (→ 48x) |
| Emoji ✅ and 🚀 | ✅ 167x, 🚀 26x |

Wikipedia's list adds: significance puffery ("stands as a testament", "pivotal moment"), "serves as" instead of "is", "-ing" tails that add fake analysis (", highlighting its importance"), vague attribution ("experts say"), negative parallelism ("It's not X, it's Y"), "Despite these challenges" endings. ([Community], B)

## 2. Banned list

### Hard bans (0 allowed in posted copy)
**Words and phrases:** delve, tapestry, testament, pivotal, landscape (unless it's a photo), realm, navigate (for anything but a map), elevate, unlock, unleash, empower, seamless, leverage, harness, robust, game-changer, level up, supercharge, journey (unless it's travel), embark, foster, underscore, showcase, crucial, vital, intricate, ever-evolving, fast-paced world, in today's world, in a world where, let's dive in, dive deep, buckle up, here's the thing, here's the kicker, here's the truth, the truth is, let that sink in, read that again, plot twist, spoiler alert, game on, the secret, nobody talks about, hack (unless it's a real workaround), viral formula, the algorithm loves/hates, guaranteed, 10x, hey guys, in conclusion, in summary, to sum up, at the end of the day, it's important to note, it's worth noting, whether you're a X or a Y, imagine a world, the best part?, the result?, the catch?

**Patterns:**
- "It's not X. It's Y." / "This isn't about X. It's about Y." / "Not just X, but Y." (negative parallelism)
- Colon reveal used as a drumroll: "The answer: consistency."
- A rhetorical question answered right away: "The result? More deals."
- "-ing" tails that pretend to analyse: ", making it essential for creators."
- "serves as", "stands as", "acts as a" in place of "is"
- Vague attribution: "experts say", "studies show", "many creators find", "research suggests" with no name
- Fake stakes: "This changes everything", "You need to see this", "Most creators get this wrong" with no proof
- Emoji as bullets (✅ ✨ 🚀 💡 👉 🔥), arrows (→) in copy, ≈
- More than one **bold** phrase per slide or per caption paragraph
- Em dash (—) anywhere in posted copy. Use a full stop, comma or brackets. En dash (–) only for ranges ("₹20,000–₹40,000")
- Title Case Headlines Like This. `copy_lint.py` stops these; a real name with capitals goes in the brand's `allow_words`

### Soft limits (allowed, but count them)
| Pattern | Limit per post |
|---|---|
| A list of exactly three things | 1. Use two or four when the content allows. Never three adjectives in a row |
| Bullet lists in a caption | 1 short list. Otherwise write sentences |
| "You" sentences in a row starting the same way | 2 |
| Questions | 2 (one hook, one real ending question) |
| Exclamation marks | 0 on slides, 1 in caption |
| Sentences of 8 to 14 words in a row | 3, then break the rhythm with a short one or a long one |
| "Simply", "just", "really", "actually", "truly" | 2 total |

## 3. Rewrite rules (what to do instead)

1. **Name the thing.** Clause names, platform names, button names, the month. "Usage rights" beats "terms". "Net-60" beats "slow payments". "Settings > Account Status" beats "check your account".
2. **Put a number on it, with a source or a label.** Sourced: "FTC says 'ad' or 'sponsored' work; 'sp' doesn't." Invented: "Example: ₹40,000 fee, 90 days usage." Never an unlabelled made-up number.
3. **Have one opinion, said plainly.** "We'd push back on any 'perpetual' clause. Every time." A human takes a side. AI hedges both ways.
4. **Make rhythm uneven.** Mix a 3-word line with a 20-word one. Read it aloud. If it sounds like a metronome, break one sentence in half and join two others.
5. **One idea per slide, one point per sentence.** If a sentence has "and" joining two ideas, split it or cut one.
6. **Earn the stakes with a scene.** Not "late payments hurt creators". Instead: "You posted on 3 Jan. Net-60. That's money in March, if they remember."
7. **Use plain words a 16-year-old knows.** "Use" not "utilise". "Help" not "empower". "Get" not "obtain".
8. **Cut the throat-clearing.** Delete the first sentence of any draft. It's usually a warm-up.
9. **Cut the summary ending.** Don't restate the slides. End on the tool or the CTA.
10. **Let one thing be a bit rough.** A real-looking DM with a typo ("hi can u share rates"), a crossed-out clause, a handwritten circle. Humans leave fingerprints. (Never fake a real person's message: label "Example".)
11. **Asymmetry is fine.** Slide 4 can be longer than slide 5. Not every list needs the same number of words per item.
12. **Say what you don't know.** "In testing", "reported, not confirmed", "check in your app". Honest limits read as human and match our voice.
13. **Write from a seat.** "We read 40 brand contracts" only if true. Otherwise, write as the friend who reads fine print, not as an oracle.

## 4. Before and after (examples from creator-education posts)

| # | Before (reads as AI) | After (reads as a person) | What changed |
|---|---|---|---|
| 1 | "In today's fast-paced creator economy, understanding brand contracts is crucial to unlocking your true earning potential. 🚀" | "Your contract has a line that says when you get paid. Most creators never read it." | Cut puffery, named the line, no emoji |
| 2 | "It's not about the fee. It's about the usage rights." | "The fee is ₹40,000. The usage rights decide if that's fair." (caption: "Example numbers.") | Killed negative parallelism, added a number labelled in the caption |
| 3 | "Late payments can be frustrating, stressful, and damaging to your business." | "You posted on 3 Jan. The contract says net-60. That's March." (caption: "Example dates.") | Triad of adjectives became a scene with dates |
| 4 | "Experts agree that disclosing partnerships is essential for building trust." | "In the US, the FTC says 'ad' or 'sponsored' work. 'Sp' and 'collab' alone don't. In India, ASCI wants the label upfront, not behind 'more'." | Vague attribution became named regulators, two markets |
| 5 | "Here's the thing: your rate card is holding you back." | "Your rate card has one price. Brands read that as the ceiling." | Cut drumroll, gave the reason |
| 6 | "Whitelisting serves as a powerful tool for brands, allowing them to amplify reach seamlessly." | "Whitelisting means the brand runs ads from your handle. Your face, their budget, their targeting. Ask how long." | "Serves as" became "means", plain words, ends on an action |
| 7 | "✅ Read the contract ✅ Check the terms ✅ Negotiate confidently" | "Before you sign, search the PDF for three words: perpetual, exclusive, net." | Empty checklist became a concrete action (three items allowed: it's the real number) |
| 8 | "The result? More brand deals, less stress, and a thriving creator business." | "You won't get every deal. You'll stop losing the ones that were already yours." | Cut Q-and-A reveal and triad; one honest, specific promise |
| 9 | "Save this post — you'll thank yourself later!" | "Save this for the next time a brand sends a PDF." | Em dash and cliché gone; named the moment of use |
| 10 | "Our app is a game-changing AI solution that seamlessly manages your inbox." | "The app puts the messages that might pay at the top. It drafts a reply. You decide if it sends." | Banned words out; only confirmed product facts, said plainly |

## 5. Visual slop (it counts too)

- Stock 3D blobs, purple-blue gradients with glowing orbs, generic "AI brain" art, robots, sparkle icons.
- Every slide identical in weight and length, perfectly centred, nothing drawn by hand.
- Fake-looking phones (see memory: drawn phones must look real: modern frame, island, status bar, real app content).
- Photoreal AI people. Not allowed (brand rule) and needs a label anyway.
- Icons for every bullet.
Fix: one drawn, specific object per slide (the clause, the DM, the calendar), a real UI, one small human mark (circle, underline, margin note).

## 6. Self-check an agent runs before handing over copy

### Step A: automatic scan (hard fails)
Run on the copy file (caption, slide text, thread). Any hit = fix before handover.

```bash
# from the workspace root; FILE = the copy file
grep -n -i -E "delve|tapestry|testament|pivotal|\brealm\b|elevate|unlock|unleash|empower|seamless|leverag|harness|robust|game.?changer|level up|supercharge|\bjourney\b|embark|foster|underscore|showcase|crucial|\bvital\b|intricate|ever.?evolving|fast.?paced|in today's|in a world where|dive (in|deep)|buckle up|here's the (thing|kicker|truth)|the truth is|let that sink in|read that again|plot twist|nobody talks about|viral formula|the algorithm (loves|hates)|guaranteed|\b10x\b|hey guys|in conclusion|in summary|to sum up|at the end of the day|it's (important|worth) (to note|noting)|whether you're|imagine a world|serves as|stands as" "$FILE"
grep -n -E "—|→|≈|✅|🚀|✨|💡|👉|🔥" "$FILE"
grep -n -i -E "(it'?s|this is)n'?t (just |about )?[^.]{1,40}\. (it'?s|this is)|not just [^,]{1,40}, but|the (result|catch|best part|answer)\?|experts (say|agree)|studies show|research (shows|suggests)" "$FILE"
```

(`hack` and `secret` are checked by hand: allowed only for a literal workaround or a quoted term.)

### Step B: human read (score 0 / 1 / 2)

| # | Question | 0 / 1 / 2 |
|---|---|---|
| 1 | Is there at least one proper noun or number per slide (clause, platform, date, ₹/$, regulator)? | |
| 2 | Are all numbers sourced, or labelled "Example" in the caption, never on the artwork? | |
| 3 | Is there one clear opinion a reader could disagree with? | |
| 4 | Read aloud: do sentence lengths vary (some under 5 words, some over 15)? | |
| 5 | Are there 1 or fewer three-item lists? | |
| 6 | Is there 1 or less bold phrase per slide, and no emoji bullets? | |
| 7 | Does the first line skip the warm-up and start with the point? | |
| 8 | Does it end on a tool or one CTA, not a summary? | |
| 9 | Would a creator friend say this out loud in a voice note without cringing? | |
| 10 | Is there one honest limit or label where it's true ("in testing", "not advice", "Example")? Labels and disclaimers go in the caption, never on the artwork. | |
| 11 | Smoothness check (9 Dec): name the smoothest, tidiest line and roughen it (or say why it stays). Fix one phrase; don't rewrite the post, and don't add exclamation marks or forced jokes to "sound human". | |
| 12 | Source detail (9 Dec): is there one detail only we could know: a real creator question (`platforms/<p>/questions.md`), a real or labelled contract line, a PRD or build-log fact? Name where it came from in the checks note. | |

Also banned in posted copy (9 Dec): engagement-bait openers like "the last one will shock you", "you won't believe", "wait for it".

**Pass:** Step A has zero hits **and** Step B is 19 or more out of 24, with no 0 on lines 1, 2 or 12.
Log the score in the piece folder's checks note. If it fails twice, rewrite from rule 6 (earn the stakes with a scene) instead of patching words.

## 7. What this file is not

- Not a ban on tools. Drafting with AI is fine. Shipping copy that reads like default AI output is not.
- Not a reason to fake roughness. Never invent a typo in a quote from a real person, never fake a "real DM", never fake a testimonial. In India, ASCI says AI can't fake testimonials even with a label (`platforms/instagram/PLATFORM.md` section 6). In the US, the FTC's Aug 2024 rule on fake reviews and testimonials applies (verify before citing in a post).
- Labels still apply: realistic AI voice, faces or scenes get the AI label (`rules.md`). The JCR study found specific labels ("voice made with AI") hurt less than generic ones, so be specific when we must label.
