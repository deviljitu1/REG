#!/usr/bin/env python
"""Sound check for any brand video (see references/sound-check.md).

Usage:
  python sound_check.py final.mp4 [--vo vo.wav] [--music music.wav] [--sfx sfx.wav] [--platform instagram]

Needs ffmpeg and ffprobe on PATH. Writes sound-check.json next to the video and
prints a PASS/WARN/FAIL table. Exit code is 1 when any hard check fails.
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys

try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # type: ignore[union-attr]
except Exception:
    pass

TARGETS = {'instagram': -14.0, 'x': -14.0, 'linkedin': -14.0, 'youtube': -14.0, 'tiktok': -14.0}


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return (p.stdout or '') + (p.stderr or '')


def ebur128(path: str) -> dict:
    out = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    summary = out[out.rfind('Summary:'):] if 'Summary:' in out else out

    def grab(label: str) -> float | None:
        m = re.search(label + r'\s*:?\s*(-?\d+(?:\.\d+)?|-inf)', summary)
        if not m:
            return None
        return -math.inf if m.group(1) == '-inf' else float(m.group(1))

    shorts = [float(x) for x in re.findall(r'\bS:\s*(-?\d+(?:\.\d+)?)', out)]
    return {'I': grab(r'I:'), 'LRA': grab(r'LRA:'), 'TP': grab(r'Peak:'), 'short_term': shorts}


def duration(path: str) -> float | None:
    out = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path])
    try:
        return float(out.strip().splitlines()[0])
    except Exception:
        return None


def silences(path: str, noise_db: float = -45, min_d: float = 0.6) -> list[tuple[float, float | None]]:
    out = run([
        'ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn',
        '-af', f'silencedetect=noise={noise_db}dB:d={min_d}', '-f', 'null', '-',
    ])
    starts = [float(x) for x in re.findall(r'silence_start:\s*(-?\d+(?:\.\d+)?)', out)]
    ends = [float(x) for x in re.findall(r'silence_end:\s*(-?\d+(?:\.\d+)?)', out)]
    pairs: list[tuple[float, float | None]] = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        pairs.append((max(s, 0.0), e))
    return pairs


def first_sound(path: str) -> float | None:
    out = run([
        'ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn',
        '-af', 'silencedetect=noise=-45dB:d=0.05', '-f', 'null', '-',
    ])
    m = re.search(r'silence_start:\s*(-?\d+(?:\.\d+)?)', out)
    if m and float(m.group(1)) <= 0.01:
        e = re.search(r'silence_end:\s*(-?\d+(?:\.\d+)?)', out)
        return float(e.group(1)) if e else None
    return 0.0


def clipped_samples(path: str) -> tuple[float | None, int]:
    out = run([
        'ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn',
        '-af', 'astats=measure_overall=Peak_count+Peak_level:measure_perchannel=none', '-f', 'null', '-',
    ])
    lvl = re.findall(r'Peak level dB:\s*(-?\d+(?:\.\d+)?|-inf)', out)
    cnt = re.findall(r'Peak count:\s*(\d+(?:\.\d+)?)', out)
    peak = None if not lvl else (-math.inf if lvl[-1] == '-inf' else float(lvl[-1]))
    count = int(float(cnt[-1])) if cnt else 0
    return peak, (count if peak is not None and peak >= -0.01 else 0)


def tail_fade(path: str, dur: float | None) -> float | None:
    if not dur or dur < 1.2:
        return None
    start = max(dur - 1.0, 0.0)
    out = run([
        'ffmpeg', '-hide_banner', '-nostats', '-ss', f'{start:.3f}', '-i', path, '-vn',
        '-af', 'astats=metadata=1:reset=0.1,ametadata=print:key=lavfi.astats.Overall.RMS_level', '-f', 'null', '-',
    ])
    vals = [float(x) for x in re.findall(r'RMS_level=(-?\d+(?:\.\d+)?)', out)]
    if len(vals) < 6:
        return None
    return sum(vals[-6:-3]) / 3 - sum(vals[-3:]) / 3


def speech_gated_level(stem: str, gate_from: str) -> tuple[float | None, int]:
    """Short-term loudness of `stem` measured only where `gate_from` (the VO) is active."""
    a = ebur128(stem)['short_term']
    g = ebur128(gate_from)['short_term']
    n = min(len(a), len(g))
    vals = [a[i] for i in range(n) if g[i] > -35 and a[i] > -70]
    return (sum(vals) / len(vals)) if vals else None, n


def check_sound(
    video: str,
    vo: str | None = None,
    music: str | None = None,
    sfx: str | None = None,
    platform: str = 'instagram',
    write_json: bool = True,
) -> dict:
    target = TARGETS.get(platform.lower(), -14.0)
    rows: list[dict] = []
    hard_fail = False

    def add(name: str, value: str, status: str, target_txt: str, hard: bool = True) -> None:
        nonlocal hard_fail
        if status == 'FAIL' and hard:
            hard_fail = True
        rows.append({'check': name, 'value': value, 'status': status, 'target': target_txt, 'hard': hard})

    dur = duration(video)
    m = ebur128(video)
    I, TP, LRA = m['I'], m['TP'], m['LRA']
    add('Integrated loudness', f'{I} LUFS', 'PASS' if I is not None and abs(I - target) <= 1 else 'FAIL', f'{target} +/-1 LUFS')
    add('True peak', f'{TP} dBTP', 'PASS' if TP is not None and TP <= -1.0 else 'FAIL', '<= -1.0 dBTP')
    _, clips = clipped_samples(video)
    add('Clipping', f'{clips} samples at full scale', 'PASS' if clips == 0 else 'FAIL', '0')
    add('Loudness range', f'{LRA} LU',
        'PASS' if LRA is not None and 4 <= LRA <= 9 else ('WARN' if LRA is not None and LRA <= 11 else 'FAIL'),
        '4-9 LU (speech)', hard=False)

    fs = first_sound(video)
    add('First sound', f'{fs:.2f} s' if fs is not None else 'no sound',
        'PASS' if fs is not None and fs <= 0.3 else 'FAIL', '<= 0.3 s')
    inner = [(s, e) for s, e in silences(video) if s > 0.3 and (e is None or (dur is not None and e < dur - 0.2))]
    add('Dead air inside', 'none' if not inner else '; '.join(f'{s:.1f}-{(e or 0):.1f}s' for s, e in inner),
        'PASS' if not inner else 'FAIL', 'no silence > 0.6 s')
    drop = tail_fade(video, dur)
    add('Ending fade', 'n/a' if drop is None else f'{drop:.1f} dB drop in last 0.3 s',
        'WARN' if drop is None else ('PASS' if drop >= 3 else 'WARN'), 'fades or ends on a beat', hard=False)

    if vo and music:
        vo_l, _ = speech_gated_level(vo, vo)
        mu_l, _ = speech_gated_level(music, vo)
        gap = None if vo_l is None or mu_l is None else vo_l - mu_l
        if gap is None:
            vo_i, mu_i = ebur128(vo)['I'], ebur128(music)['I']
            if vo_i is not None and mu_i is not None and mu_i != -math.inf:
                gap = vo_i - mu_i
        add('Voice over music (while speaking)', 'n/a' if gap is None else f'{gap:.1f} dB',
            'PASS' if gap is not None and gap >= 10 else 'FAIL', '>= 10 dB')
    else:
        add('Voice over music', 'not measured (no stems)', 'WARN', 'pass --vo and --music, or split with Demucs', hard=False)

    if vo and sfx:
        vo_l, _ = speech_gated_level(vo, vo)
        sf_l, _ = speech_gated_level(sfx, vo)
        gap = None if vo_l is None or sf_l is None else vo_l - sf_l
        if gap is None:
            vo_i, sf_i = ebur128(vo)['I'], ebur128(sfx)['I']
            if vo_i is not None and sf_i is not None and sf_i != -math.inf:
                gap = vo_i - sf_i
        add('Voice over SFX (while speaking)', 'n/a' if gap is None else f'{gap:.1f} dB',
            'PASS' if gap is None or gap >= 15 else 'FAIL', '>= 15 dB')
        sfx_I = ebur128(sfx)['I']
        vo_I = ebur128(vo)['I']
        if sfx_I is not None and vo_I is not None and sfx_I != -math.inf:
            d = vo_I - sfx_I
            add('SFX overall under voice', f'{d:.1f} dB', 'PASS' if d >= 17 else 'WARN', '~ 20 dB', hard=False)

    report = {
        'video': os.path.abspath(video),
        'platform': platform,
        'duration_s': dur,
        'result': 'FAIL' if hard_fail else 'PASS',
        'checks': rows,
    }
    if write_json:
        out_path = os.path.join(os.path.dirname(os.path.abspath(video)), 'sound-check.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video')
    ap.add_argument('--vo')
    ap.add_argument('--music')
    ap.add_argument('--sfx')
    ap.add_argument('--platform', default='instagram')
    a = ap.parse_args()

    report = check_sound(a.video, vo=a.vo, music=a.music, sfx=a.sfx, platform=a.platform)
    rows = report['checks']
    w = max(len(r['check']) for r in rows)
    v = max(len(r['value']) for r in rows)
    print(f'\nSound check: {os.path.basename(a.video)} ({report["platform"]}) -> {report["result"]}\n')
    for r in rows:
        print(f'  {r["status"]:<4}  {r["check"]:<{w}}  {r["value"]:<{v}}  (target: {r["target"]})')
    print()
    if report['result'] == 'FAIL':
        sys.exit(1)


if __name__ == '__main__':
    main()
