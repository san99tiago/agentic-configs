"""Procedural soundtrack: modern ambient music that changes per act + synthesized SFX + narration, auto-ducked.

Usage: python src/audio.py <scene_durations.json> <out.wav>
scene_durations.json maps scene name -> real rendered duration (s), so every
narration beat and SFX lands exactly on the rendered frames.

A 30-minute video needs more than one loop: each act gets its own progression,
tempo and arpeggio pattern (sections cross-fade at act boundaries), the felt
kick only plays in the dense middle acts, and everything stays float32 so the
whole mix fits in memory.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import lfilter, oaconvolve, resample_poly

sys.path.insert(0, str(Path(__file__).parent))
import script  # noqa: E402
from script import ORDER  # noqa: E402

SR = 48000
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(42)
F32 = np.float32

# music preset per act: script.ACT_START maps the first scene of each act to a preset index of ACT_MUSIC
# (an empty ACT_START gives the whole video preset 0; presets 0..5 go from calm opening to resolution)
ACT_START = getattr(script, "ACT_START", None) or {ORDER[0]: 0}  # first scene of each act -> preset index

# per act: chord voicings (MIDI, first note = bass root), bpm, arpeggio pattern (chord-tone indexes) and the
# modern groove layer: felt kick, swung closed hats, claps on 2 and 4, sidechain-style pumping of the pads
# (pump = depth) and a plucked bass on 8th notes. Everything stays soft: the voice ducks it by 55%.
ACT_MUSIC = {
    0: dict(prog=[[50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [41, 53, 57, 60, 65], [48, 55, 60, 64, 67]],
            bpm=84, arp=[2, 3, 4, 3, 4, 2, 3, 4], kick=False, hats=False, clap=False, pump=0.0,
            pluck_bass=False),                                   # Dm Bb F C (cinematic opening)
    1: dict(prog=[[41, 57, 60, 64, 69], [48, 55, 60, 64, 67], [50, 57, 60, 65, 69], [46, 53, 58, 62, 65]],
            bpm=92, arp=[2, 4, 3, 4, 2, 4, 3, 1], kick=True, hats=True, clap=False, pump=0.22,
            pluck_bass=True),                                    # Fmaj7 C Dm7 Bb (lo-fi groove)
    2: dict(prog=[[45, 52, 57, 60, 64], [41, 53, 57, 60, 65], [48, 55, 60, 64, 67], [43, 55, 59, 62, 67]],
            bpm=96, arp=[2, 3, 4, 3, 2, 3, 4, 4], kick=True, hats=True, clap=True, pump=0.28,
            pluck_bass=True),                                    # Am F C G (uplifting)
    3: dict(prog=[[50, 57, 60, 64, 65], [43, 55, 58, 62, 65], [46, 53, 57, 60, 65], [45, 52, 57, 61, 64]],
            bpm=90, arp=[4, 3, 2, 3, 4, 3, 2, 1], kick=True, hats=True, clap=False, pump=0.25,
            pluck_bass=True),                                    # Dm9 Gm7 Bbmaj9 A (techy)
    4: dict(prog=[[40, 55, 59, 62, 64], [48, 55, 60, 64, 67], [43, 55, 59, 62, 67], [50, 57, 62, 66, 69]],
            bpm=100, arp=[2, 3, 4, 2, 3, 4, 3, 2], kick=True, hats=True, clap=True, pump=0.32,
            pluck_bass=True),                                    # Em7 C G D (drive)
    5: dict(prog=[[50, 57, 62, 66, 69], [45, 57, 61, 64, 69], [47, 54, 59, 62, 66], [43, 55, 59, 62, 67]],
            bpm=88, arp=[2, 3, 4, 3, 4, 2, 3, 4], kick=True, hats=True, clap=False, pump=0.2,
            pluck_bass=False),                                   # D A Bm G (resolution)
}


def t_axis(d):
    return (np.arange(int(d * SR)) / SR).astype(F32)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def onepole_lp(x, a):
    """Simple one-pole low-pass; `a` can be scalar or per-sample array (0..1)."""
    if np.isscalar(a):
        return lfilter([a], [1, a - 1], x).astype(F32)
    y = np.empty_like(x)
    acc = 0.0
    a = np.broadcast_to(a, x.shape)
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def reverb_ir(seconds=2.8, decay=3.2):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.normal(size=(n, 2)) * np.exp(-decay * t)[:, None]
    ir[:, 0] = onepole_lp(ir[:, 0], 0.25)
    ir[:, 1] = onepole_lp(ir[:, 1], 0.25)
    return (ir / np.abs(ir).sum(axis=0).max() * 18).astype(F32)


IR = reverb_ir()


# ------------------------------------------------------------------ music
def pad_voice(freq, d, harmonics=6):
    t = t_axis(d)
    out = np.zeros_like(t)
    for det in (-0.07, 0.0, 0.06):
        f = freq * 2 ** (det / 12)
        ph = rng.uniform(0, 2 * np.pi)
        for k in range(1, harmonics + 1):
            out += (np.sin(2 * np.pi * f * k * t + ph * k) / k ** 1.6).astype(F32)
    return out


def section(total, act, intro):
    """Music for one act: chord pads + sub-bass + arpeggio plucks (+ groove layer), with reverb on the tonal bus."""
    m = ACT_MUSIC[act]
    n = int(total * SR)
    L = np.zeros((n, 2), F32)      # tonal bus (pads, bass, arps): reverb + pumping
    D = np.zeros((n, 2), F32)      # drum bus (kick, hats, clap): mostly dry
    beat = 60 / m["bpm"]
    chord_len = 8 * beat  # two bars per chord
    t0, k = 0.0, 0
    sub_gain = 0.10 if m["pluck_bass"] else 0.16
    while t0 < total:
        ch = m["prog"][k % 4]
        d = min(chord_len + 1.5, total - t0)
        if d <= 0.2:
            break
        tt = t_axis(d)
        env = np.minimum(1, tt / 1.4) * np.minimum(1, np.maximum(0, (d - tt) / 1.5))
        s_ = sum(pad_voice(midi(x), d) for x in ch[1:]) * 0.05
        bass = np.sin(2 * np.pi * midi(ch[0] - 12) * tt) * sub_gain + np.sin(2 * np.pi * midi(ch[0]) * tt) * 0.05
        seg = ((s_ + bass) * env).astype(F32)
        i0 = int(t0 * SR)
        seg = seg[:n - i0]
        pan = 0.5 + 0.15 * np.sin(k)
        L[i0:i0 + len(seg), 0] += seg * (1 - pan) * 1.4
        L[i0:i0 + len(seg), 1] += seg * pan * 1.4
        if t0 >= (6 if intro else 2.0):  # arpeggio plucks (8th notes)
            for j in range(int(chord_len / (beat / 2))):
                st = t0 + j * beat / 2
                if st >= total - 0.5:
                    break
                idx = m["arp"][j % len(m["arp"])]
                note = ch[idx] + (12 if j % 8 < 6 else 24)
                f = midi(note)
                pt = t_axis(0.9)
                pl = (np.sin(2 * np.pi * f * pt) + 0.3 * np.sin(4 * np.pi * f * pt)) * np.exp(-6 * pt)
                pl = (pl * 0.042 * (0.75 + 0.25 * np.sin(j * 1.7))).astype(F32)
                a_ = int(st * SR)
                b_ = min(n, a_ + len(pl))
                side = 0.3 if j % 2 else 0.7
                L[a_:b_, 0] += pl[:b_ - a_] * (1 - side)
                L[a_:b_, 1] += pl[:b_ - a_] * side
        if m["pluck_bass"] and t0 >= 8.0:  # plucked bass on 8th notes: root, root, octave, root ...
            pat = [0, 0, 12, 0, 0, 12, 0, 7]
            for j in range(int(chord_len / (beat / 2))):
                st = t0 + j * beat / 2
                if st >= total - 8.0:
                    break
                f = midi(ch[0] + pat[j % 8])
                pt = t_axis(0.42)
                wav = sum(np.sin(2 * np.pi * f * h * pt) / h ** 1.3 for h in range(1, 6))
                pl = (onepole_lp(wav.astype(F32), 0.18) * np.exp(-7 * pt) * np.minimum(1, pt / 0.004) * 0.05)
                pl = pl.astype(F32) * (1.0 if j % 2 == 0 else 0.7)
                a_ = int(st * SR)
                b_ = min(n, a_ + len(pl))
                L[a_:b_, 0] += pl[:b_ - a_]
                L[a_:b_, 1] += pl[:b_ - a_]
        t0 += chord_len
        k += 1
    groove = total > 30
    lo, hi = 8.0, total - 8.0  # leave 8 s of air at both ends of the section
    if m["kick"] and groove:  # felt kick on every beat
        pt = t_axis(0.35)
        f = 55 + 60 * np.exp(-25 * pt)
        kk = (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-9 * pt) * 0.07).astype(F32)
        for st in np.arange(lo, hi, beat):
            a_ = int(st * SR)
            D[a_:a_ + len(kk)] += kk[:min(len(kk), n - a_), None]
    if m["hats"] and groove:  # swung closed hats on 8th notes, off-beats accented
        pt = t_axis(0.045)
        for j, st in enumerate(np.arange(lo, hi, beat / 2)):
            nz = rng.normal(size=len(pt)).astype(F32)
            hh = (nz - onepole_lp(nz, 0.45)) * np.exp(-70 * pt) * (0.016 if j % 2 else 0.009)
            st = st + (0.055 * beat if j % 2 else 0.0)
            a_ = int(st * SR)
            b_ = min(n, a_ + len(hh))
            D[a_:b_, 0] += hh[:b_ - a_] * 0.8
            D[a_:b_, 1] += hh[:b_ - a_]
    if m["clap"] and groove:  # soft claps on beats 2 and 4
        pt = t_axis(0.22)
        for st in np.arange(lo + beat, hi, 2 * beat):
            cl = np.zeros(len(pt), F32)
            for dly in (0.0, 0.009, 0.018):
                nz = rng.normal(size=len(pt)).astype(F32)
                bp = onepole_lp(nz - onepole_lp(nz, 0.06), 0.5)
                sh = np.maximum(0, pt - dly)
                cl += (bp * np.exp(-38 * sh) * (pt >= dly)).astype(F32)
            cl *= 0.012
            a_ = int(st * SR)
            b_ = min(n, a_ + len(cl))
            D[a_:b_, 0] += cl[:b_ - a_]
            D[a_:b_, 1] += cl[:b_ - a_] * 0.9
    if m["pump"] and m["kick"] and groove:  # sidechain-style pumping of the tonal bus on each kick
        tt = t_axis(total)
        inside = (tt >= lo) & (tt < hi)
        pump = 1 - m["pump"] * np.exp(-((tt - lo) % beat) * 9) * inside
        L *= pump[:, None].astype(F32)
    wet = oaconvolve(L, IR, axes=0)[:n].astype(F32)
    dwet = oaconvolve(D, IR[: int(0.6 * SR)] * 0.5, axes=0)[:n].astype(F32)
    return 0.65 * L + 0.55 * wet + D + 0.12 * dwet


def music(durs):
    """Concatenate one section per act with 3 s cross-fades at act boundaries."""
    total = sum(durs[s] for s in ORDER)
    out = np.zeros((int(total * SR) + SR, 2), F32)
    starts, off = [], 0.0
    for s in ORDER:
        if s in ACT_START:
            starts.append((off, ACT_START[s]))
        off += durs[s]
    xf = 3.0
    for i, (st, act) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else total
        a = max(0.0, st - (xf / 2 if i else 0))
        b = min(total, end + (xf / 2 if i + 1 < len(starts) else 0))
        seg = section(b - a, act % len(ACT_MUSIC), intro=(i == 0))
        tt = t_axis(b - a)
        fin = 2.5 if i == 0 else xf
        fout = 6.0 if i + 1 == len(starts) else xf
        env = np.minimum(1, tt / fin) * np.minimum(1, np.maximum(0, (b - a - tt) / fout))
        i0 = int(a * SR)
        seg = seg[:len(env)] * env[:len(seg), None]
        out[i0:i0 + len(seg)] += seg[:len(out) - i0]
        print(f"  music act {act}: {a:7.1f}s -> {b:7.1f}s")
    return out[:int(total * SR)]


# ------------------------------------------------------------------ sfx
def sfx(kind):
    if kind == "whoosh":
        d = 1.0; t = t_axis(d)
        env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
        cut = 0.02 + 0.25 * env
        x = onepole_lp(rng.normal(size=len(t)).astype(F32), cut) * env * 0.9
        pan = np.linspace(0.2, 0.8, len(t))
        return np.stack([x * (1 - pan), x * pan], 1)
    if kind == "riser":
        d = 2.0; t = t_axis(d)
        env = (t / d) ** 2
        f = 180 + 700 * (t / d) ** 2
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
        x = (onepole_lp(rng.normal(size=len(t)).astype(F32), 0.12) * 0.6 + tone) * env
        x[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
        return np.stack([x, x], 1) * 0.8
    if kind == "shimmer":
        d = 2.2; out = np.zeros((int(d * SR), 2), F32)
        for m in [86, 89, 93, 98, 101, 105]:
            st = rng.uniform(0, 0.6); pt = t_axis(d - st)
            tone = np.sin(2 * np.pi * midi(m) * pt) * np.exp(-3 * pt) * np.minimum(1, pt / 0.01) * 0.07
            a = int(st * SR); side = rng.uniform(0.2, 0.8)
            out[a:a + len(tone), 0] += tone * (1 - side)
            out[a:a + len(tone), 1] += tone * side
        return out
    if kind == "chime":
        d = 2.5; t = t_axis(d); f = midi(81)
        x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-dc * t)
                for a, r, dc in [(1, 1, 2.2), (0.5, 2.76, 3.5), (0.25, 5.4, 6), (0.12, 8.93, 9)])
        x *= np.minimum(1, t / 0.004) * 0.16
        return np.stack([x * 0.9, x], 1)
    if kind == "pop":
        d = 0.14; t = t_axis(d)
        f = 300 + 500 * np.exp(-40 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-28 * t) * 0.35
        return np.stack([x, x], 1)
    if kind == "tick":
        d = 0.03; t = t_axis(d)
        x = rng.normal(size=len(t)) * np.exp(-200 * t) * 0.25
        x = x - onepole_lp(x.astype(F32), 0.3)
        return np.stack([x, x], 1)
    if kind == "boom":
        d = 2.2; t = t_axis(d)
        f = 42 + 70 * np.exp(-6 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-2.2 * t) * 0.6
        x += onepole_lp(rng.normal(size=len(t)).astype(F32), 0.05) * np.exp(-14 * t) * 0.5
        return np.stack([x, x], 1)
    if kind == "scribble":
        d = 0.9; t = t_axis(d)
        mod = (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t)) ** 2
        n = rng.normal(size=len(t)).astype(F32)
        x = (onepole_lp(n, 0.35) - onepole_lp(n, 0.05)) * mod * np.sin(np.pi * t / d) * 0.35
        return np.stack([x, x * 0.9], 1)
    if kind == "rewind":
        d = 1.6; t = t_axis(d)
        f = 900 * np.exp(-1.6 * t) + 120
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) * 0.15
        return np.stack([x, x], 1)
    if kind == "alarm":  # soft two-tone warning, three pulses (risks, failures)
        d = 1.3; t = t_axis(d)
        f = np.where((t * 4.6).astype(int) % 2 == 0, 880.0, 659.0)
        gate = np.sin(np.pi * ((t * 4.6) % 1.0)) ** 0.6
        x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * gate
        x *= np.minimum(1, (d - t) / 0.2) * 0.12
        return np.stack([x, x * 0.95], 1)
    if kind == "lock":  # metallic latch: click + short resonant ping (guards, conditions)
        d = 0.35; t = t_axis(d)
        click = rng.normal(size=len(t)) * np.exp(-260 * t) * 0.35
        ping = np.sin(2 * np.pi * 2200 * t) * np.exp(-22 * t) * 0.12 + np.sin(2 * np.pi * 1320 * t) * np.exp(-16 * t) * 0.08
        x = click + ping
        return np.stack([x, x], 1)
    if kind == "type":  # keyboard: 9 soft key clicks over ~0.7 s (code being typed)
        d = 0.8; out = np.zeros((int(d * SR), 2), F32)
        for k in range(9):
            st = k * 0.075 + rng.uniform(0, 0.02); pt = t_axis(0.03)
            nz = rng.normal(size=len(pt)).astype(F32)
            x = (nz - onepole_lp(nz, 0.2)) * np.exp(-150 * pt) * rng.uniform(0.12, 0.2)
            x += np.sin(2 * np.pi * rng.uniform(1800, 2600) * pt) * np.exp(-220 * pt) * 0.05
            a = int(st * SR); side = rng.uniform(0.35, 0.65)
            out[a:a + len(x), 0] += x * (1 - side)
            out[a:a + len(x), 1] += x * side
        return out
    if kind == "success":  # two rising bell notes (a check passes, a build goes green)
        d = 1.2; out = np.zeros((int(d * SR), 2), F32)
        for st, m in ((0.0, 76), (0.11, 83)):
            pt = t_axis(d - st)
            x = (np.sin(2 * np.pi * midi(m) * pt) + 0.25 * np.sin(4 * np.pi * midi(m) * pt)) * np.exp(-4.5 * pt)
            x *= np.minimum(1, pt / 0.003) * 0.13
            a = int(st * SR)
            out[a:a + len(x)] += np.stack([x, x * 0.95], 1)
        return out
    if kind == "glitch":  # digital stutter (chaos, data, scanning)
        d = 0.45; t = t_axis(d); x = np.zeros_like(t)
        for k in range(7):
            a = int(rng.uniform(0, d - 0.05) * SR); L_ = int(rng.uniform(0.01, 0.035) * SR)
            f = rng.uniform(300, 2400)
            x[a:a + L_] += np.sign(np.sin(2 * np.pi * f * t[:L_])) * 0.07
        x = onepole_lp(x.astype(F32), 0.5)
        return np.stack([x, np.roll(x, 120)], 1)
    if kind == "sweep":  # rising filtered-noise sweep (transitions into a new idea)
        d = 0.9; t = t_axis(d)
        env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
        cut = 0.02 + 0.5 * (t / d) ** 2
        nz = rng.normal(size=len(t)).astype(F32)
        x = (onepole_lp(nz, cut) - onepole_lp(nz, cut * 0.25)) * env * 0.7
        return np.stack([x * 0.9, x], 1)
    if kind == "click":  # UI click (a button in an app mockup)
        d = 0.05; t = t_axis(d)
        x = np.sin(2 * np.pi * 1500 * t) * np.exp(-120 * t) * 0.2 + rng.normal(size=len(t)) * np.exp(-400 * t) * 0.1
        return np.stack([x, x], 1)
    if kind == "error":  # low double buzz (denied, drift, broken)
        d = 0.6; t = t_axis(d)
        gate = ((t < 0.22) | ((t > 0.3) & (t < 0.52))).astype(F32)
        x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sin(2 * np.pi * 220 * t) * 0.3
        x = onepole_lp((x * gate).astype(F32), 0.08) * 0.22
        return np.stack([x, x], 1)
    if kind == "sync":  # three quick rising notes (reconciled, in sync, deployed)
        d = 1.1; out = np.zeros((int(d * SR), 2), F32)
        for k, m in enumerate((72, 76, 79)):
            st = k * 0.085; pt = t_axis(d - st)
            x = (np.sin(2 * np.pi * midi(m) * pt) * 0.8 + np.sin(2 * np.pi * midi(m + 12) * pt) * 0.2) * np.exp(-5 * pt)
            x *= np.minimum(1, pt / 0.003) * 0.2
            a = int(st * SR); side = 0.35 + 0.15 * k
            out[a:a + len(x), 0] += x * (1 - side)
            out[a:a + len(x), 1] += x * side
        return out
    raise ValueError(kind)


SFX_CACHE = {}


def place(buf, clip, at, gain=1.0):
    a = int(at * SR)
    if a >= len(buf) or a + len(clip) <= 0:
        return
    if a < 0:
        clip, a = clip[-a:], 0
    b = min(len(buf), a + len(clip))
    buf[a:b] += clip[:b - a] * gain


def envelope(x, attack=0.03, release=0.45, hop=480):
    """Peak follower used to duck music under the voice (computed at 100 Hz, then upsampled)."""
    n = len(x) // hop
    lvl = np.abs(x[:n * hop]).max(axis=1).reshape(n, hop).max(axis=1)
    out = np.empty(n, F32)
    acc = 0.0
    up, down = 1 - np.exp(-hop / (attack * SR)), 1 - np.exp(-hop / (release * SR))
    for i, v in enumerate(lvl):
        acc += (up if v > acc else down) * (v - acc)
        out[i] = acc
    full = np.interp(np.arange(len(x)) / hop, np.arange(n), out).astype(F32)
    return full


def main(dur_json, out_wav):
    durs = json.loads(Path(dur_json).read_text())
    timings = json.loads((ROOT / "build" / "timings.json").read_text())
    total = sum(durs[s] for s in ORDER)
    n = int(total * SR) + SR
    voice = np.zeros((n, 2), F32)
    fx = np.zeros((n, 2), F32)
    off = 0.0
    for s in ORDER:
        for b in timings[s]["beats"]:
            a, sr = sf.read(b["file"], dtype="float32")
            a = resample_poly(a, SR, sr).astype(F32)
            place(voice, np.stack([a, a], 1), off + b["start"], 0.9)
        log = ROOT / "build" / "sfx" / f"{s}.json"
        for at, kind, gain in (json.loads(log.read_text()) if log.exists() else []):
            if kind not in SFX_CACHE:
                SFX_CACHE[kind] = sfx(kind).astype(F32)
            place(fx, SFX_CACHE[kind], off + at, gain * 0.55)
        if off > 0:  # transition swoosh between scenes
            if "whoosh" not in SFX_CACHE:
                SFX_CACHE["whoosh"] = sfx("whoosh").astype(F32)
            place(fx, SFX_CACHE["whoosh"], off - 0.45, 0.35)
        if off > 0 and s in ACT_START:  # act boundary: a soft rising sweep under the music cross-fade
            if "sweep" not in SFX_CACHE:
                SFX_CACHE["sweep"] = sfx("sweep").astype(F32)
            place(fx, SFX_CACHE["sweep"], off - 0.8, 0.45)
        off += durs[s]
    print("voice + sfx placed; synthesizing music ...")
    mus = music(durs)
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    env = envelope(voice)
    duck = 1 - 0.55 * np.clip(env / (env.max() * 0.25 + 1e-9), 0, 1)
    mus *= 0.85 * duck[:, None]
    mus += fx
    mus += voice
    peak = np.abs(mus).max()
    mus /= max(1.0, peak / 0.97)
    sf.write(out_wav, mus[:int(total * SR)], SR, subtype="PCM_24")
    print(f"wrote {out_wav}: {total:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
