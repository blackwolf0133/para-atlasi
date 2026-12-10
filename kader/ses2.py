"""KİM HAKLI? — profesyonel ses motoru (v2).
Katmanlar: (1) kodla üretilen duygusal müzik (piyano + pad + alt bas, akor ilerlemesi, hacimli yankı),
(2) earshot (MIT) ile üretilmiş gerçekçi efektler (kader/sfx/*.flac), (3) müzik efekte göre kısılır (ducking),
(4) hedef -14 LUFS, tepe sınırlayıcı. Telif yok: her şey kodla/earshot ile üretildi.
Kullanım: ses2.uret(yol, sure, olaylar, secenek)
  olaylar: [(t, "sfx_adi", kazanc_dB)]  (sfx_adi = kader/sfx içindeki dosya adı, uzantısız)
  secenek: {"duygu": "sevgi|duygusal|motivasyon|dusunceli", "bolumler": [[t0, t1, "minor|major", enerji]], "muzik": True}
"""
import os
import numpy as np
import soundfile as sf
from scipy import signal

import dsp
from dsp import SR, ns, dbg

HERE = os.path.dirname(os.path.abspath(__file__))
SFX = os.path.join(HERE, "sfx")
NOTA = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# akor ilerlemeleri (kök nota MIDI, tür)
PROG = {
    "minor": [(57, "m"), (53, "M"), (48, "M"), (55, "M")],    # Am F C G
    "major": [(48, "M"), (55, "M"), (57, "m"), (53, "M")],    # C G Am F
    "dark": [(57, "m"), (52, "m"), (53, "M"), (52, "m")],     # Am Em F Em
}
TUR = {"M": (0, 4, 7), "m": (0, 3, 7)}


def piyano(f, dur, vel=0.7, seed=0):
    """yumuşak 'felt' piyano: ses tonu harmonikleri farklı hızda söner + çekiç gürültüsü."""
    r = np.random.default_rng(seed)
    n = ns(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)
        if fk > 9000:
            break
        a = (1.0 / k ** 1.25) * (1.0 if k < 5 else 0.6)
        y += a * np.sin(2 * np.pi * fk * t + r.uniform(0, 6.28)) * np.exp(-t * (1.1 + 0.55 * k) / max(0.4, dur * 0.8))
    h = r.standard_normal(ns(0.03))
    h = dsp.lp(h, 1800, 2) * np.exp(-np.arange(len(h)) / SR * 90)
    y[:len(h)] += 0.12 * h
    y *= (1 - np.exp(-t * 900))                       # saldırı
    y *= np.minimum(1, (dur - t) / 0.12 + 0.0).clip(0, 1) if dur > 0.2 else 1
    return y * vel


def pad(f, dur, seed=0):
    r = np.random.default_rng(seed)
    n = ns(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for det in (-0.07, 0.0, 0.07):
        ph = r.uniform(0, 1)
        y += 2 * ((f * 2 ** (det / 12) * t + ph) % 1.0) - 1
    y = dsp.lp(y, 650 + 250 * np.sin(2 * np.pi * 0.11 * t), 2) if False else dsp.lp(y, 780, 2)
    e = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.5)
    return y * e * 0.33


def muzik(sure, mod="minor", bpm=68, enerji=0.6, tohum=3):
    """tek bölümlük müzik (stereo). enerji 0..1: düşükte yalnız pad+tek nota, yüksekte arpej + bas + ritim."""
    n = ns(sure)
    out = np.zeros((2, n))
    bar = 4 * 60.0 / bpm
    prog = PROG[mod]
    nb = int(np.ceil(sure / bar))
    for b in range(nb):
        kok, tur = prog[b % len(prog)]
        t0 = b * bar
        iv = TUR[tur]
        notalar = [kok + i for i in iv]
        # pad (akorun üstü + bir oktav alt kök)
        for j, m in enumerate(notalar):
            p = pad(hz(m + 12), min(bar + 1.2, sure - t0 + 1.2), tohum + b * 7 + j)
            dsp.place(out, dsp.pan(p, (j - 1) * 0.35), t0, 0.5 + 0.5 * enerji)
        # alt bas
        sb = np.sin(2 * np.pi * hz(kok - 12) * np.arange(ns(bar)) / SR) * np.exp(-np.arange(ns(bar)) / SR * 0.9)
        dsp.place(out, dsp.st(sb), t0, 0.28 + 0.3 * enerji)
        # piyano: düşük enerjide her ölçüde tek uzun nota, yüksek enerjide sekizlik arpej
        if enerji < 0.45:
            for j, m in enumerate((notalar[0] + 12, notalar[2] + 12)):
                x = piyano(hz(m + (12 if j else 0)), 2.6, 0.5, tohum + b * 3 + j)
                dsp.place(out, dsp.pan(x, -0.2 + 0.4 * j), t0 + j * (bar / 2), 0.9)
        else:
            adim = 60.0 / bpm / 2
            desen = [0, 1, 2, 1, 2, 1, 2, 1] if enerji < 0.8 else [0, 1, 2, 3, 2, 1, 2, 3]
            ext = notalar + [notalar[0] + 12]
            for k, d in enumerate(desen):
                m = ext[d] + 12 + (12 if k % 4 == 3 else 0)
                x = piyano(hz(m), 1.1, 0.42 + 0.3 * enerji * (1 if k % 2 == 0 else 0.7), tohum + b * 11 + k)
                dsp.place(out, dsp.pan(x, -0.3 + 0.6 * (k % 3) / 2), t0 + k * adim, 0.9)
        # yüksek enerjide yumuşak vuruş (kick + hafif şaplak)
        if enerji >= 0.7:
            for q in range(4):
                tk = t0 + q * 60.0 / bpm
                tt = np.arange(ns(0.35)) / SR
                kick = np.sin(2 * np.pi * (48 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
                dsp.place(out, dsp.st(kick), tk, 0.55 * enerji)
    # hacimli yankı
    ir = dsp.make_ir(2.6, tohum, hf=1.4)
    wet = dsp.convolve_st(out, ir)
    out = out * 0.62 + wet * 0.55
    return out


def sfx_yukle(ad):
    x, sr = sf.read(os.path.join(SFX, ad + ".flac"), always_2d=True)
    x = x.T
    if sr != SR:
        import soxr
        x = np.stack([soxr.resample(c, sr, SR) for c in x])
    return x


def sidechain(muz, sfx, derinlik_db=-5.0, att=0.01, rel=0.35):
    """efektin zarfına göre müziği kıs."""
    env = np.abs(sfx).max(axis=0)
    env = signal.lfilter([1 - np.exp(-1 / (att * SR))], [1, -np.exp(-1 / (att * SR))], env)
    env = np.maximum.accumulate(env[::-1])[::-1] * 0 + env
    # yavaş bırakma: maks-izleyici
    k = np.exp(-1 / (rel * SR))
    y = np.zeros_like(env)
    acc = 0.0
    for i in range(0, len(env), 64):
        acc = max(env[i:i + 64].max(), acc * k ** 64)
        y[i:i + 64] = acc
    g = 1 + (dbg(derinlik_db) - 1) * np.clip(y / 0.25, 0, 1)
    return muz * g


def limiter(x, tavan_db=-1.2):
    tavan = dbg(tavan_db)
    tepe = np.abs(x).max(axis=0)
    gain = np.minimum(1.0, tavan / np.maximum(tepe, 1e-9))
    gain = np.minimum.accumulate(gain[::-1][: len(gain)])[::-1] if False else gain
    k = int(0.004 * SR)
    gain = -np.log(np.maximum(gain, 1e-6))
    gain = np.convolve(np.maximum.reduce([gain, np.roll(gain, k), np.roll(gain, -k)]), np.ones(k * 2 + 1) / (k * 2 + 1), "same")
    return x * np.exp(-gain)


def uret(yol, sure, olaylar, secenek=None):
    secenek = secenek or {}
    n = ns(sure + 0.3)
    muz = np.zeros((2, n))
    if secenek.get("muzik", True):
        bol = secenek.get("bolumler") or [[0, sure, "minor", 0.5]]
        for t0, t1, mod, en in bol:
            m = muzik(t1 - t0 + 1.5, mod, secenek.get("bpm", 68), en, tohum=int(t0 * 3) + 5)
            m[:, :ns(0.05)] *= np.linspace(0, 1, ns(0.05))   # tık olmasın
            # bölümler arası yumuşak geçiş
            cf = ns(0.9)
            m[:, :cf] *= np.linspace(0, 1, cf) if t0 > 0 else 1
            dsp.place(muz, m, t0, 1.0)
        i0 = ns(0)
        muz[:, :ns(1.2)] *= np.linspace(0, 1, ns(1.2))
    fx = np.zeros((2, n))
    for ev in olaylar:
        t, ad = ev[0], ev[1]
        g = ev[2] if len(ev) > 2 else 0.0
        try:
            x = sfx_yukle(ad)
        except OSError:
            continue
        dsp.place(fx, x, t, dbg(g))
    muz = sidechain(muz, fx, secenek.get("duck", -4.5))
    muz_db = secenek.get("muzik_db", -7.0)
    mix = muz * dbg(muz_db) + fx * dbg(secenek.get("sfx_db", -2.0))
    # kapanış
    f = ns(1.4)
    mix[:, ns(sure) - f:ns(sure)] *= np.linspace(1, 0, f)
    mix = mix[:, :ns(sure)]
    # hedef -14 LUFS
    cur = dsp.integrated(mix)
    if np.isfinite(cur):
        mix = mix * dbg(secenek.get("lufs", -14.0) - cur)
    mix = limiter(mix)
    dsp.write_wav(yol, mix, 16)
    return yol, dsp.integrated(mix), dsp.true_peak(mix)
