#!/usr/bin/env python
"""Film-style sound shaping & contrast tools: rise | hit | phone | map.

See references/film-sound-and-voice.md for acoustic placement rules.
Requires ffmpeg and numpy (+ scipy for rise / hit / phone).
"""

import argparse
import re
import subprocess
import sys

import numpy as np

SR = 48000


def _require_scipy():
    try:
        from scipy.io import wavfile  # type: ignore[import-not-found]
        from scipy.signal import butter, sosfilt  # type: ignore[import-not-found]
        return wavfile, butter, sosfilt
    except ImportError as exc:
        raise RuntimeError('scipy is required for audio synthesis/filtering (pip install scipy).') from exc


def db(x: float | np.ndarray):
    return 10.0 ** (x / 20.0)


def rms(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))


def load_mono(p: str) -> np.ndarray:
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def save_wav(p: str, x: np.ndarray) -> None:
    wavfile, _, _ = _require_scipy()
    wavfile.write(p, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def bandpass(x: np.ndarray, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    _, butter, sosfilt = _require_scipy()
    if lo:
        x = np.asarray(sosfilt(butter(4, lo, 'high', fs=SR, output='sos'), x))
    if hi:
        x = np.asarray(sosfilt(butter(4, hi, 'low', fs=SR, output='sos'), x))
    return x


def rise(secs: float, octaves_per_sec: float = 0.12, lo: float = 55.0, n: int = 6) -> np.ndarray:
    """Shepard-tone riser: octave layers glide up smoothly while fading in/out."""
    t = np.arange(int(secs * SR)) / SR
    out = np.zeros(len(t))
    for detune in (0.0, 0.006):
        for k in range(n):
            pos = (k + octaves_per_sec * t + detune) % n
            f = lo * 2 ** pos
            amp = np.sin(np.pi * pos / n) ** 4
            ph = 2 * np.pi * np.cumsum(f) / SR
            out += amp * (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
    out = bandpass(np.tanh(out * 0.6), 60, 3500) * db(-26 * (1 - t / secs))
    fade = min(len(out), int(0.02 * SR))
    if fade > 0:
        out[-fade:] *= np.linspace(1, 0, fade)
    return out / (np.abs(out).max() + 1e-9) * 0.7


def body(x: np.ndarray) -> np.ndarray:
    """Add upper harmonics to a sub impact so it still lands cleanly on phone speakers."""
    low = bandpass(x, None, 160)
    low = low / (np.abs(low).max() + 1e-9)
    h = bandpass(np.tanh(low * 5) + 0.5 * np.abs(low), 180, 1200)
    h = h / (np.abs(h).max() + 1e-9)
    y = 0.4 * bandpass(x, 45) / (np.abs(x).max() + 1e-9) + h
    return y / (np.abs(y).max() + 1e-9) * 0.85


def phone_loss(x: np.ndarray) -> float:
    return rms(x) - rms(bandpass(bandpass(x, 200), 200))


def loud_curve(p: str) -> tuple[list[tuple[float, float]], float]:
    e = subprocess.run(
        ['ffmpeg', '-hide_banner', '-i', p, '-map', '0:a', '-af', 'ebur128', '-f', 'null', '-'],
        capture_output=True, text=True, encoding='utf-8', errors='replace',
    ).stderr
    points = [(float(a), float(b)) for a, b in re.findall(r't:\s*([\d.]+)\s.*?M:\s*(-?[\d.]+)', e)]
    lras = re.findall(r'LRA:\s+([\d.]+)', e)
    return points, float(lras[-1]) if lras else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['rise', 'hit', 'phone', 'map'])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--secs', type=float, default=5.0)
    ap.add_argument('--at', type=float)
    a = ap.parse_args()
    try:
        if a.cmd == 'rise':
            save_wav(a.files[0], rise(a.secs))
            print('made', a.files[0])
        elif a.cmd == 'hit':
            x = load_mono(a.files[0])
            y = body(x)
            save_wav(a.files[1], y)
            print('lost on a phone: %.1f dB before, %.1f dB after' % (phone_loss(x), phone_loss(y)))
        elif a.cmd == 'phone':
            loss = phone_loss(load_mono(a.files[0]))
            print('lost on a phone: %.1f dB -> %s' % (loss, 'OK' if loss < 6 else 'too deep, run: hit'))
        else:
            m, lra = loud_curve(a.files[0])
            print('loudness range %.1f LU (contrast targets: 4-9 LU for tension/overwhelm)' % lra)
            if a.at is not None:
                before = [v for t, v in m if a.at - 1 <= t < a.at - 0.05]
                after = [v for t, v in m if a.at <= t < a.at + 0.8]
                if before and after:
                    print('big moment at %.1f s: %.1f dB jump (aim for 8+ dB)' % (a.at, max(after) - min(before)))
    except RuntimeError as err:
        sys.stderr.write(f'{err}\n')
        sys.exit(2)


if __name__ == '__main__':
    main()
