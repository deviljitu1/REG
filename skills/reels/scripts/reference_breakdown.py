#!/usr/bin/env python
"""Measure a reference video so its style can be copied for any brand, and compare our version against it. Local & free.

  python reference_breakdown.py <video or link> --out <folder> [--no-words] [--brand "<Brand Name>"]
  python reference_breakdown.py <video> --out <folder> --frames 1.8 2.8
  python reference_breakdown.py --compare <reference.mp4> <ours.mp4> --out <folder>

Writes: breakdown.json (size, fps, shots, colours, motion, text on screen, sound hits, words), energy.json,
sheets/sheet-NN.jpg (4 frames/sec with timestamps), shots/shot-NN.jpg (first/mid/last frames), and style-spec.md.
Links use yt-dlp for local study only; never repost a third-party reference clip.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # type: ignore[union-attr]
except Exception:
    pass

W = 180  # analysis thumbnail width


def run(*a: object, **k) -> bytes:
    return subprocess.run([str(x) for x in a], capture_output=True, check=True, **k).stdout


def font(n: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for f in (
        'C:/Windows/Fonts/arialbd.ttf',
        'C:/Windows/Fonts/arial.ttf',
        'arialbd.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        'DejaVuSans-Bold.ttf',
    ):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def fetch(src: str, out: Path) -> Path:
    if not src.startswith(('http://', 'https://')):
        p = Path(src)
        if p.is_file():
            return p
        sys.exit(f'No such video: {src}')
    subprocess.run([
        sys.executable, '-m', 'yt_dlp', '-q', '--no-playlist', '-f', 'mp4/best', '--max-filesize', '200M',
        '-o', str(out / 'reference.%(ext)s'), '--', src,
    ], timeout=300)
    p = next((x for x in out.glob('reference.*') if x.suffix.lower() in ('.mp4', '.webm', '.mkv', '.mov')), None)
    if p is None:
        sys.exit('Could not download that link (it may be private). Ask the owner for the local video file.')
    return p


def probe(p: Path) -> dict:
    j = json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', p))
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a, b = v['avg_frame_rate'].split('/')
    rot = next((abs(int(d['rotation'])) for d in v.get('side_data_list', []) if 'rotation' in d), 0)
    w, h = (int(v['height']), int(v['width'])) if rot in (90, 270) else (int(v['width']), int(v['height']))
    return dict(
        width=w, height=h, fps=round(float(a) / float(b or 1), 3),
        duration=round(float(j['format']['duration']), 3),
        audio=any(s['codec_type'] == 'audio' for s in j['streams']),
    )


def frames(p: Path, m: dict, fps: float) -> np.ndarray:
    h = max(2, round(W * m['height'] / m['width'] / 2) * 2)
    raw = run('ffmpeg', '-v', 'error', '-i', p, '-vf', f'fps={fps},scale={W}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-')
    return np.frombuffer(raw, np.uint8).reshape(-1, h, W, 3)


def find_cuts(f: np.ndarray) -> tuple[list[int], np.ndarray]:
    s = f[:, ::3, ::3].astype(np.int16)
    d = np.array([0.0] + [float(np.abs(s[i] - s[i - 1]).mean()) / 255 for i in range(1, len(s))])
    cuts: list[int] = []
    for i in range(1, len(d)):
        near = np.r_[d[max(1, i - 5):i], d[i + 1:i + 6]]
        if d[i] > 0.07 and d[i] > 3 * (near.mean() if len(near) else 0) + 0.02 and (not cuts or i - cuts[-1] > 2):
            cuts.append(i)
    return cuts, d


def palette(im: np.ndarray, n: int = 5) -> list[dict]:
    q = Image.fromarray(im).quantize(n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette() or []
    colors = q.getcolors() or []
    tot = q.width * q.height
    return [
        dict(hex='#%02X%02X%02X' % (pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2]), share=round(c / tot, 2))
        for c, i in sorted(colors, reverse=True) if isinstance(i, int) and i * 3 + 2 < len(pal)
    ]


def sound(p: Path) -> dict:
    x = np.frombuffer(run('ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'), np.int16) / 32768
    n = 800  # 50 ms
    trimmed = x[:len(x) // n * n]
    if len(trimmed) == 0:
        return dict(hits=[], silences=[])
    r = np.sqrt((trimmed.reshape(-1, n) ** 2).mean(1) + 1e-10)
    db = 20 * np.log10(r)
    hits: list[float] = []
    for i in range(3, len(db)):
        if db[i] > -38 and db[i] - db[i - 3:i].mean() > 9 and (not hits or i * 0.05 - hits[-1] > 0.15):
            hits.append(round(i * 0.05, 2))
    quiet: list[list[float]] = []
    st: int | None = None
    for i, q in enumerate(list(db < -45) + [False]):
        if q and st is None:
            st = i
        if not q and st is not None:
            if i - st >= 6:
                quiet.append([round(st * 0.05, 2), round(i * 0.05, 2)])
            st = None
    return dict(hits=hits, silences=quiet)


def words(p: Path) -> dict:
    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
        x = np.frombuffer(run('ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'), np.int16).astype(np.float32) / 32768
        seg, info = WhisperModel('base', device='cpu', compute_type='int8').transcribe(x, word_timestamps=True, vad_filter=True)
        w = [dict(t=round(wd.start, 2), end=round(wd.end, 2), w=wd.word.strip()) for s in seg for wd in (s.words or [])]
        rate = round(len(w) / max(0.1, w[-1]['end'] - w[0]['t']), 2) if w else 0
        return dict(language=info.language, words=w, per_second=rate)
    except Exception as e:
        return dict(words=[], note=f'not transcribed: {e}')


def texts(p: Path, tmp: Path) -> dict:
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-not-found]
    except ImportError:
        return dict(items=[], note='OCR not installed: read on-screen text and timings from sheets/.')
    run('ffmpeg', '-v', 'error', '-y', '-i', p, '-vf', 'fps=2,scale=540:-2', '-q:v', '3', tmp / 'o%05d.jpg')
    fs = sorted(tmp.glob('o*.jpg'))
    todo: list[int] = []
    prev: np.ndarray | None = None
    for i, fpath in enumerate(fs):
        with Image.open(fpath) as im:
            iw, ih = im.size
            g = np.asarray(im.convert('L').resize((90, 160)), np.int16)
        if prev is None or np.abs(g - prev).max() >= 14:
            todo.append(i)
            prev = g
    local, lock = threading.local(), threading.Lock()
    try:
        import rapidocr_onnxruntime.utils as ru  # type: ignore[import-not-found]
        if hasattr(ru, 'SessionOptions'):
            import onnxruntime as ort  # type: ignore[import-not-found]

            def opts():
                o = ort.SessionOptions()
                o.intra_op_num_threads = 2
                o.inter_op_num_threads = 1
                return o

            ru.SessionOptions = opts
    except Exception:
        pass

    def read_ocr(i: int) -> tuple[int, list]:
        if not hasattr(local, 'e'):
            with lock:
                local.e = RapidOCR()
        return i, local.e(str(fs[i]))[0] or []

    with ThreadPoolExecutor(max(1, min(5, (os.cpu_count() or 4) // 3))) as ex:
        got = dict(ex.map(read_ocr, todo))

    items: list[dict] = []
    live: list[dict] = []
    ih_ref = 960
    iw_ref = 540
    if fs:
        with Image.open(fs[0]) as im0:
            iw_ref, ih_ref = im0.size
    for i in range(len(fs)):
        t = i / 2
        if i not in got:
            for k in live:
                k['to'] = t
            continue
        live = []
        for box, w, conf in got[i]:
            if float(conf) < 0.6 or len(w.strip()) < 2:
                continue
            ys = [q[1] for q in box]
            xs = [q[0] for q in box]
            if max(ys) - min(ys) > 0.35 * ih_ref:
                continue
            old = next((k for k in items if t - k['to'] <= 0.5 and difflib.SequenceMatcher(None, k['text'].lower(), w.lower()).ratio() > 0.8), None)
            if old:
                old['to'] = t
                live.append(old)
                continue
            entry = {
                'text': w, 'from': t, 'to': t,
                'x': round(sum(xs) / 4 / iw_ref, 2),
                'y': round(sum(ys) / 4 / ih_ref, 2),
                'height': round((max(ys) - min(ys)) / ih_ref, 3),
            }
            items.append(entry)
            live.append(entry)
    for fpath in fs:
        fpath.unlink()
    return dict(items=items, step=0.5)


def sheets(f: np.ndarray, fps: float, out: Path) -> None:
    d = out / 'sheets'
    d.mkdir(exist_ok=True)
    for old in d.glob('sheet-*.jpg'):
        old.unlink()
    pick = [round(i * fps / 4) for i in range(int(len(f) / fps * 4) + 1) if round(i * fps / 4) < len(f)]
    c, r = 8, 4
    h, ft = f.shape[1], font(16)
    for n in range(0, len(pick), c * r):
        part = pick[n:n + c * r]
        S = Image.new('RGB', (c * (W + 6), -(-len(part) // c) * (h + 24)), 'white')
        dr = ImageDraw.Draw(S)
        for k, i in enumerate(part):
            x, y = k % c * (W + 6), k // c * (h + 24)
            S.paste(Image.fromarray(f[i]), (x, y + 22))
            dr.text((x + 3, y + 2), f'{i / fps:.2f}s', fill='black', font=ft)
        S.save(d / f'sheet-{n // (c * r) + 1:02d}.jpg', quality=85)


def every_frame(p: Path, a: float, b: float, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    m = probe(p)
    b = min(b, a + 3, m['duration'])
    h = round(W * m['height'] / m['width'] / 2) * 2
    raw = run('ffmpeg', '-v', 'error', '-ss', a, '-i', p, '-t', b - a, '-vf', f'scale={W}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-')
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, W, 3)
    c = 8
    ft = font(16)
    S = Image.new('RGB', (c * (W + 6), -(-len(f) // c) * (h + 24)), 'white')
    dr = ImageDraw.Draw(S)
    for k, im in enumerate(f):
        x, y = k % c * (W + 6), k // c * (h + 24)
        S.paste(Image.fromarray(im), (x, y + 22))
        dr.text((x + 3, y + 2), f"{a + k / m['fps']:.3f}s", fill='black', font=ft)
    o = out / f'frames-{a:.2f}-{b:.2f}.jpg'
    S.save(o, quality=88)
    print(len(f), 'frames', o)


def write_spec(b: dict, out: Path, brand_name: str = 'Brand') -> None:
    e = b['energy']
    cell = lambda s: str(s).replace('|', '/')
    lines = [
        f"# Style spec: {Path(b['file']).name}",
        '',
        f"{b['width']}x{b['height']}, {b['fps']} fps, {b['duration']} s. {len(b['shots'])} shots, average {e['average_shot']} s, "
        f"{e['cuts_per_second']} cuts/s. Cuts on a sound: {e['cuts_on_a_sound']}. Speech: {b['speech'].get('per_second', 0)} words/s.",
        '',
        'Numbers are measured. Fill every `?` by inspecting `sheets/` in order and adjust wrong/missed cuts by eye.',
        '',
        '## Shots',
        '',
        '| # | Time | Length | Motion | Main colours | What is on screen | Layout and type | Enter, hold, exit | Transition | Role | Our brand version |',
        '|' + '---|' * 11,
    ]
    lines += [
        f"| {s['n']} | {s['start']}-{s['end']} | {s['length']} s | {s['motion']} | "
        f"{' '.join(c['hex'] for c in s['colours'][:3])} | ? | ? | ? | ? | ? | ? |"
        for s in b['shots']
    ]
    lines += [
        '',
        '## Text on screen',
        '',
        b['text'].get('note', 'Times rounded to 0.5 s; x and y are centre (0..1); height is share of frame height.'),
        '',
        '| Time | Text | x | y | Height | Font look | Animation |',
        '|' + '---|' * 7,
    ]
    lines += [
        f"| {t['from']}-{t['to']} | {cell(t['text'])} | {t['x']} | {t['y']} | {t['height']} | ? | ? |"
        for t in b['text']['items']
    ]
    lines += [
        '',
        '## Sound',
        '',
        f"Hits: {', '.join(map(str, e['sound_hits'])) or 'none'}",
        '',
        f"Silences: {e['silences'] or 'none'}",
        '',
        'Music, voice and SFX notes (by ear or transcript): ?',
        '',
        '## Style in 8 lines',
        '',
        *[f'- {k}: ?' for k in (
            'Background and texture', 'Colour balance', 'Typography', 'Layout and negative space',
            'Imagery and objects', 'Camera and motion', 'Transitions', 'Sound',
        )],
        '',
        '## Colour map',
        '',
        f'| Reference colour | Where it is used | {brand_name} colour |',
        '|---|---|---|',
        '| ? | ? | ? |',
        '',
        '## Never copied',
        '',
        'Source footage, faces, third-party logos, verbatim copy, voice recordings, and music are replaced with our own brand assets.',
        '',
    ]
    (out / 'style-spec.md').write_text('\n'.join(lines), encoding='utf-8')


def measure(src: str, out: Path, do_words: bool, brand_name: str = 'Brand') -> dict:
    out.mkdir(parents=True, exist_ok=True)
    p = fetch(src, out)
    m = probe(p)
    fps = min(m['fps'], 30.0)
    tmp = out / '_tmp'
    tmp.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        ff = ex.submit(frames, p, m, fps)
        tx = ex.submit(texts, p, tmp)
        sn = ex.submit(sound, p) if m['audio'] else None
        wd = ex.submit(words, p) if m['audio'] and do_words else None
        f = ff.result()
        cuts, d = find_cuts(f)
        sheets(f, fps, out)
        tx_res = tx.result()
        sn_res = sn.result() if sn else dict(hits=[], silences=[])
        wd_res = wd.result() if wd else dict(words=[])
    try:
        tmp.rmdir()
    except OSError:
        pass
    sd = out / 'shots'
    sd.mkdir(exist_ok=True)
    for old in sd.glob('shot-*.jpg'):
        old.unlink()
    shots: list[dict] = []
    edge = [0] + cuts + [len(f)]
    for n, (a, b) in enumerate(zip(edge, edge[1:]), 1):
        mid = min(len(f) - 1, (a + b) // 2)
        last = max(0, min(len(f) - 1, b - 1))
        mv = float(d[a + 1:b].mean()) if b - a > 1 else 0.0
        shots.append(dict(
            n=n, start=round(a / fps, 2), end=round(b / fps, 2), length=round((b - a) / fps, 2),
            motion='still' if mv < 0.004 else 'soft' if mv < 0.015 else 'medium' if mv < 0.04 else 'fast',
            motion_score=round(mv, 4), colours=palette(f[mid]),
        ))
        S = Image.new('RGB', (W * 3 + 12, f.shape[1]), 'white')
        for k, i in enumerate((min(a, len(f) - 1), mid, last)):
            S.paste(Image.fromarray(f[i]), (k * (W + 6), 0))
        S.save(sd / f'shot-{n:02d}.jpg', quality=88)
    per = [round(float(d[int(s * fps):int((s + 1) * fps)].mean()), 4) for s in range(int(np.ceil(len(f) / fps)))]
    ct = [round(c / fps, 2) for c in cuts]
    near = lambda t: any(abs(t - h) <= 0.1 for h in sn_res['hits'])
    en = dict(
        cuts=ct, cuts_per_second=round(len(ct) / max(m['duration'], 0.01), 2),
        average_shot=round(m['duration'] / max(len(shots), 1), 2),
        motion_per_second=per, sound_hits=sn_res['hits'], silences=sn_res['silences'],
        cuts_on_a_sound=f'{sum(map(near, ct))} of {len(ct)}',
    )
    b_doc = dict(source=src, file=str(p), **m, energy=en, shots=shots, text=tx_res, speech=wd_res)
    (out / 'breakdown.json').write_text(json.dumps(b_doc, indent=1, ensure_ascii=False), encoding='utf-8')
    (out / 'energy.json').write_text(json.dumps(en, indent=1), encoding='utf-8')
    write_spec(b_doc, out, brand_name=brand_name)
    print(
        f"{m['width']}x{m['height']} {m['fps']} fps {m['duration']} s | {len(shots)} shots, average {en['average_shot']} s | "
        f"{len(tx_res['items'])} text items | {len(sn_res['hits'])} sound hits | {len(wd_res['words'])} words\n{out / 'style-spec.md'}"
    )
    return b_doc


@dataclass
class _VideoStats:
    f: np.ndarray
    fps: float
    cuts: int
    avg: float
    motion: float


def compare(ref: Path, ours: Path, out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    R: list[_VideoStats] = []
    for p in (ref, ours):
        p = Path(p)
        m = probe(p)
        fps = min(float(m['fps']), 30.0)
        f = frames(p, m, fps)
        c, d = find_cuts(f)
        R.append(_VideoStats(f=f, fps=fps, cuts=len(c), avg=m['duration'] / (len(c) + 1), motion=float(d.mean())))
    n, ft = 10, font(16)
    H = max(int(r.f.shape[1]) for r in R)
    S = Image.new('RGB', (n * (W + 6), 2 * (H + 26)), 'white')
    dr = ImageDraw.Draw(S)
    for row, (r, nm) in enumerate(zip(R, ('REFERENCE', 'OURS'))):
        for k in range(n):
            i = min(len(r.f) - 1, int(len(r.f) * (k + 0.5) / n))
            x, y = k * (W + 6), row * (H + 26)
            S.paste(Image.fromarray(r.f[i]), (x, y + 24))
            dr.text((x + 3, y + 3), f'{nm if not k else ""} {i / r.fps:.1f}s', fill='black', font=ft)
    S.save(out / 'side-by-side.jpg', quality=88)
    a, b = R
    bad = 0
    for k, x_val, y_val, tol in (('Average shot length (s)', a.avg, b.avg, 0.25), ('Motion', a.motion, b.motion, 0.35)):
        ok = abs(y_val - x_val) <= tol * max(x_val, 1e-6)
        bad += not ok
        print(f"{'OK  ' if ok else 'LOOK'} {k}: reference {x_val:.3f}, ours {y_val:.3f} (allowed difference {tol:.0%})")
    print(f"Cuts: reference {a.cuts}, ours {b.cuts}\n{out / 'side-by-side.jpg'}\nNumbers check pace only. Judge layout, type and colour by eye.")
    return 1 if bad else 0


def main() -> None:
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument('video', nargs='?')
    q.add_argument('--out', required=True)
    q.add_argument('--no-words', action='store_true')
    q.add_argument('--brand', default='Brand', help='Brand label for Colour map table header in style-spec.md')
    q.add_argument('--compare', nargs=2, metavar=('REFERENCE', 'OURS'))
    q.add_argument('--frames', nargs=2, type=float, metavar=('FROM', 'TO'))
    a = q.parse_args()
    if a.compare:
        sys.exit(compare(Path(a.compare[0]), Path(a.compare[1]), Path(a.out)))
    elif a.video and a.frames:
        every_frame(Path(a.video), a.frames[0], a.frames[1], Path(a.out))
    elif a.video:
        measure(a.video, Path(a.out), not a.no_words, brand_name=a.brand)
    else:
        q.error('give a video path/URL or --compare REFERENCE OURS')


if __name__ == '__main__':
    main()
