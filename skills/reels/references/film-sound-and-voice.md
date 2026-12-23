# Film Sound Contrast, Voice Pace & SFX Hygiene

Short-form sound works through **contrast**, not constant high volume: quiet setup -> subtle build -> brief breath (`0.25–0.45s` soft room tone, never `>0.6s` total dead silence) -> crisp hit on the key beat -> settle so spoken words stay dominant.

---

## 1. Pick One Acoustic Mood per Reel

| Mood | Sound Shape | Best Fit |
|---|---|---|
| **Tension** | Gradual riser (`film_sound.py rise`) + accelerating soft ticks, music ducks/drops before the turn | Deadlines, mistakes to avoid, countdowns |
| **Reveal / Emphasis** | Subtle riser -> brief `0.3s` air gap -> single phone-safe impact hit -> calm hold | Major proof point or reveal |
| **Warm Lift** | Single gentle instrument opens; second texture enters at turnaround (+`3–5 dB` outside speech) | Brand story, hospitality, craft, behind-the-scenes |
| **Relief** | Tension drops into soft room air + crisp warm chord or chime | "Here's how to fix it" turning point |
| **Playful** | Dry, tactile pops & soft UI clicks strictly locked to visible motion | Quick tips, comparisons, light banter |

**Phone Speaker Rule:** Phone speakers drop frequencies below `~150–200 Hz`. Use [film_sound.py](../scripts/film_sound.py) to test low impacts and add upper-mid punch so hits remain audible on mobile:
```sh
python <skill>/scripts/film_sound.py phone impact.wav
python <skill>/scripts/film_sound.py hit impact.wav impact-phone.wav
python <skill>/scripts/film_sound.py rise riser.wav --secs 4
python <skill>/scripts/film_sound.py map BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4 --at 6.5
```

---

## 2. Voiceover Pace & Breathing Room

- **Target cadence:** Match reference pacing (`~2.3–3.2 words/sec`). Calm storytelling works around `2.3 w/s`; energetic explainers work around `3.0–3.2 w/s`.
- **Pauses:** Keep gaps between phrases `<= 0.4s` unless intentionally holding for a `0.5s` visual reveal (`sound_check.py` fails internal silences over `0.6s`).
- **Voice-before-final-cuts:** Record or lock the voiceover stem FIRST (`Building/<reel-slug>/stems/vo.wav`), measure word timings, then lock cut timestamps around the spoken beats instead of rushing/speeding up finished speech.
- **Zero-API clarity:** Voiceovers should be recorded locally or supplied by the owner inside `BRANDS/<SLUG>/Research/media/audio/` (or `Building/<reel-slug>/stems/`). Never call external TTS/audio APIs unless the owner explicitly configures them outside this offline skill.

---

## 3. SFX Sourcing, Naming & Cue Sheet Rules

Store any reused brand-approved SFX/music beds locally under `BRANDS/<SLUG>/Research/media/audio/` with source suffix tags:
- `<sound-name>__mixkit.mp3`, `<sound-name>__pixabay.mp3`, `<sound-name>__self.wav`
- Track every track's license URL and usage rights inside `BRANDS/<SLUG>/Research/media/stock-licenses.md` and copy active attributions into `BRANDS/<SLUG>/Building/<reel-slug>/credits.md`.

### Mixing & Cue Rules (`sfx-cues.md` inside `Building/<reel-slug>/`)
1. **Visible justification only:** Every cue must tie directly to an on-screen cut, movement, text pop, or transition. If nothing moves, don't add a sound.
2. **Restraint:** Average at most `~1 SFX per second`; keep secondary cuts silent so key moments stand out.
3. **Lead-in vs. Hit framing:** Start swooshes/whooshes `50–100 ms` before the landing frame; trim leading file silence so impacts land dead on the cut frame.
4. **Stay under speech:** Keep SFX `20–25 dB` below active VO (`sound_check.py` enforces `>= 15 dB`), low-passed at `6–8 kHz`.
5. **Music under speech:** Keep bed `>= 10 dB` below active VO and finish with a clean `>= 0.3s` tail fade or deliberate closing beat.
