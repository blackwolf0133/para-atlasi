"""KİM HAKLI? — synthwave ses motoru (neon tema). Tamamen kodla: vurmalı + bas + arpej + pad, ritme kilitli, sidechain pompa.
Kullanım: ses3.uret(yol, sure, olaylar, secenek)  secenek: {bpm, vurus_t0, vurus_t1, muzik_db, sfx_db}"""
import numpy as np
from scipy import signal
import dsp
import ses2
from dsp import SR, ns, dbg

PROG = [(45, "m"), (41, "M"), (48, "M"), (43, "M")]          # Am F C G (bas oktavı)
TUR = {"M": (0, 4, 7), "m": (0, 3, 7)}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def testere(f, dur, det=0.0, ph=0.0, fmax=9000):
    t = np.arange(ns(dur)) / SR
    y = np.zeros_like(t)
    f2 = f * 2 ** (det / 12)
    for k in range(1, int(min(fmax, 20000) / f2) + 1):
        y += np.sin(2 * np.pi * f2 * k * t + ph * k) / k
    return y * (2 / np.pi)


def pluck(f, dur, kesim=2200, seed=0):
    y = testere(f, dur, 0.06, seed) + testere(f, dur, -0.06, seed + 1)
    t = np.arange(len(y)) / SR
    e = np.exp(-t * 11)
    y = dsp.lp(y, 700, 2) * (1 - e) + dsp.lp(y, kesim, 2) * e
    return y * np.exp(-t * 4.5) * np.minimum(1, t / 0.003) * 0.5


def bas(f, dur):
    y = testere(f, dur, 0.04, fmax=2500) + 0.6 * np.sin(2 * np.pi * f * np.arange(ns(dur)) / SR)
    t = np.arange(len(y)) / SR
    y = dsp.lp(y, 520, 2)
    return y * np.minimum(1, t / 0.006) * np.exp(-t * 3.2) * np.minimum(1, (dur - t) / 0.03)


def pad(f, dur):
    y = sum(testere(f, dur, d, ph=i, fmax=3500) for i, d in enumerate((-0.12, 0.0, 0.12)))
    y = dsp.lp(y, 900, 2)
    t = np.arange(len(y)) / SR
    return y * np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 1.2) * 0.25


def kick():
    t = np.arange(ns(0.42)) / SR
    y = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t * 28)) / SR) * np.exp(-t * 8.5)
    y += 0.25 * np.exp(-t * 400) * np.random.default_rng(1).standard_normal(len(t))
    return dsp.lp(y, 4500, 2)


def snare(seed=2):
    r = np.random.default_rng(seed)
    t = np.arange(ns(0.34)) / SR
    n = dsp.bp(r.standard_normal(len(t)), 1500, 8000, 2) * np.exp(-t * 17)
    tone = np.sin(2 * np.pi * (185 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 22)
    return 0.8 * n + 0.45 * tone


def hat(acc=1.0, seed=3):
    r = np.random.default_rng(seed)
    t = np.arange(ns(0.07)) / SR
    return dsp.hp(r.standard_normal(len(t)), 7500, 2) * np.exp(-t * 70) * 0.35 * acc


def uret(yol, sure, olaylar, secenek=None):
    sc = secenek or {}
    bpm = sc.get("bpm", 100)
    v0, v1 = sc.get("vurus_t0", 2.4), sc.get("vurus_t1", sure - 4.5)
    beat = 60.0 / bpm
    bar = 4 * beat
    n = ns(sure + 0.3)
    arp_b, bas_b, pad_b, drm, rev_b = (np.zeros((2, n)) for _ in range(5))
    kick_t = []
    nb = int(np.ceil(sure / bar)) + 1
    K, S = kick(), snare()
    for b in range(nb):
        kok, tur = PROG[b % 4]
        t0 = b * bar
        ch = [kok + i for i in TUR[tur]]
        # pad (üst oktavlar)
        for j, m in enumerate(ch):
            dsp.place(pad_b, dsp.pan(pad(hz(m + 24), bar + 1.3), (j - 1) * 0.5), t0, 1.0)
        dolu = v0 <= t0 < v1
        # arpej: 16'lık, akor sesleri (3 oktav tırmanış), çift yönlü ping-pong
        if t0 >= v0 - 0.01 and t0 < sure - 1:
            desen = [0, 1, 2, 1, 2, 1, 0, 1]
            for i in range(16):
                tn = t0 + i * beat / 4
                if tn >= sure - 1.2:
                    break
                m = ch[desen[i % 8] % 3] + 36 + (12 if (i // 8) % 2 else 0)
                vel = 0.85 if i % 4 == 0 else 0.55
                dsp.place(arp_b, dsp.pan(pluck(hz(m), 0.5, seed=b * 16 + i), -0.6 if i % 2 else 0.6), tn, vel)
        if dolu:
            # bas: sekizlikler (kök, kök, oktav, kök...)
            for i in range(8):
                tn = t0 + i * beat / 2
                m = kok + (12 if i in (3, 7) else 0)
                dsp.place(bas_b, dsp.st(bas(hz(m), beat * 0.48)), tn, 0.9)
            for i in range(4):          # dört vuruş kick
                tn = t0 + i * beat
                dsp.place(drm, dsp.st(K), tn, 0.9)
                kick_t.append(tn)
            for i in (1, 3):            # 2 ve 4'te snare
                dsp.place(drm, dsp.st(S), t0 + i * beat, 0.5)
                dsp.place(rev_b, dsp.st(S), t0 + i * beat, 0.7)
            for i in range(8):          # vuruş arası hi-hat
                dsp.place(drm, dsp.pan(hat(1.0 if i % 2 else 0.5, i), 0.2), t0 + i * beat / 2 + (beat / 4 if i % 2 else 0) * 0, 0.9 if i % 2 else 0.0)
    # yankı gönderimi
    ir = dsp.make_ir(1.8, 11, hf=1.6)
    gonder = rev_b + 0.35 * arp_b + 0.25 * pad_b
    yank = dsp.convolve_st(gonder, ir)
    # sidechain pompa: kick'te pad/arp/bas kısılır
    g = np.ones(n)
    for tk in kick_t:
        i = ns(tk)
        u = np.arange(min(ns(0.32), n - i)) / SR
        if len(u) > 0:
            g[i:i + len(u)] = np.minimum(g[i:i + len(u)], 0.35 + 0.65 * (1 - np.exp(-u * 11)))
    muz = (arp_b * 0.5 + bas_b * 1.0 + pad_b * 0.55) * g + drm * 0.9 + yank * 0.6
    # hafif doygunluk (sıcaklık) + giriş/çıkış
    muz = np.tanh(muz * 0.7) / 0.7
    muz[:, :ns(0.6)] *= np.linspace(0, 1, ns(0.6))
    fx = np.zeros((2, n))
    for ev in olaylar:
        try:
            x = ses2.sfx_yukle(ev[1])
        except OSError:
            continue
        dsp.place(fx, x, ev[0], dbg(ev[2] if len(ev) > 2 else 0.0))
    mix = muz * dbg(sc.get("muzik_db", -3.0)) + fx * dbg(sc.get("sfx_db", -2.0))
    f = ns(1.4)
    mix[:, ns(sure) - f:ns(sure)] *= np.linspace(1, 0, f)
    mix = mix[:, :ns(sure)]
    cur = dsp.integrated(mix)
    if np.isfinite(cur):
        mix = mix * dbg(sc.get("lufs", -14.0) - cur)
    mix = ses2.limiter(mix)
    dsp.write_wav(yol, mix, 16)
    return yol, dsp.integrated(mix), dsp.true_peak(mix)
