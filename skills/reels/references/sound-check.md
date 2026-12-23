# Audio Loudness & Mix Check (`sound_check.py`)

Run this on every voiced, scored, or SFX-mixed Reel **before showing a final preview and before approving to `Output/`**. Any FAIL on a hard check should be fixed and re-checked.

## How to Run

```sh
python <skill>/scripts/sound_check.py BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4 [--vo vo.wav] [--music music.wav] [--sfx sfx.wav] [--platform instagram]
```

- Pass `--vo`, `--music`, and `--sfx` stems whenever separate stems exist so balance between voice, music, and SFX is verified accurately.
- Writes `sound-check.json` alongside the video and prints a PASS/WARN/FAIL table.

## Hard Checks (`FAIL` -> fix before delivery)

| Check | Target | Reason |
|---|---|---|
| Integrated loudness | `-14 LUFS ±1` (`instagram`, `linkedin`, `x`, `youtube`, `tiktok`) | Quiet mixes sound weak after normalization; hot mixes get crushed by platform limiters |
| True peak | `<= -1.0 dBTP` | Prevents inter-sample clipping distortion after MP4 re-encode |
| Clipping | `0` samples at full scale | Prevents harsh audible clicks |
| Voice over music (while speaking) | Voice `>= 10 dB` over music | Keeps spoken copy intelligible on phone speakers |
| Voice over SFX (while speaking) | Voice `>= 15 dB` over SFX bus (`~20 dB` overall target) | Stops bright foley from masking speech |
| First sound | Within `0.3 s` | Eliminates silent opening drop-off |
| Dead air inside | No silence `> 0.6 s` inside the cut | Prevents broken-audio perception |

## Soft Checks (`WARN` -> inspect by ear)

| Check | Target |
|---|---|
| Loudness range (`LRA`) | `4–9 LU` for spoken content (up to `11 LU` max) |
| Ending fade | Music tail fades smoothly over `>= 0.3 s` (or resolves cleanly on a final hit/chime) |
| SFX harsh highs | Low-pass sharp whooshes/clicks around `6–8 kHz` so phone playback stays smooth |
| Licensing | Every music track & SFX file is logged in `credits.md` / `Research/media/stock-licenses.md` |

## Common FFmpeg Fixes

- **Loudness / True Peak off target:** apply FFmpeg `loudnorm=I=-14:TP=-1.5:LRA=7`.
- **Music crowding voice:** sidechain-duck music under speech (`8–12 dB` dip) or trim bed level `-24` to `-28 LUFS` while speaking and lift only inside short speech gaps.
- **Harsh SFX:** apply `lowpass=f=7000` and reduce `-4` to `-6 dB`.
- **Dead air at head:** trim leading silence or start ambient room tone/music bed cleanly at `0.00s`.
