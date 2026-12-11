"""KİM HAKLI? — ses motoru v4: yavaş, duygulu, motive edici. Gerçek örnekli (soundfont) piyano + yaylı pad + çello.
Ritim yok, tını sıcak; akor ilerlemesi Am F C G -> C (son kartta çözülür). Kullanım: ses4.uret(yol, sure, olaylar, secenek)
secenek: {"son_t": kapanış zamanı, "muzik_db", "sfx_db"}"""
import numpy as np
import fluidsynth
import dsp
import ses2
from dsp import SR, ns, dbg

SF = "/usr/share/sounds/sf2/default-GM.sf2"
KOK = {"Am": (57, (0, 3, 7)), "F": (53, (0, 4, 7)), "C": (48, (0, 4, 7)), "G": (55, (0, 4, 7))}
# melodi: (ölçü, vuruş, süre(vuruş), MIDI)
MEL = [(0, 0, 3, 76), (0, 3, 1, 74), (1, 0, 3, 72), (1, 3, 1, 69), (2, 0, 2, 76), (2, 2, 2, 79),
       (3, 0, 3, 74), (3, 3, 1, 71), (4, 0, 6, 72)]


def render(olaylar_midi, sure):
    fs = fluidsynth.Synth(samplerate=float(SR))
    sf = fs.sfload(SF)
    for ch, prog in ((0, 0), (1, 49), (2, 42), (3, 0)):
        fs.program_select(ch, sf, 0, prog)
        fs.cc(ch, 91, 0)
        fs.cc(ch, 93, 0)
    fs.cc(0, 7, 105); fs.cc(1, 7, 85); fs.cc(2, 7, 80); fs.cc(3, 7, 90)
    n = ns(sure + 4.0)
    out = np.zeros((n, 2), np.float32)
    ev = sorted(olaylar_midi, key=lambda e: e[0])
    pos, i = 0, 0
    while pos < n:
        nxt = min(n, ns(ev[i][0])) if i < len(ev) else n
        if nxt > pos:
            a = fs.get_samples(nxt - pos).reshape(-1, 2)
            out[pos:nxt] = a.astype(np.float32) / 32768.0
            pos = nxt
        while i < len(ev) and ns(ev[i][0]) <= pos:
            _, tur, ch, a1, a2 = ev[i]
            if tur == "on":
                fs.noteon(ch, a1, a2)
            elif tur == "off":
                fs.noteoff(ch, a1)
            else:
                fs.cc(ch, a1, a2)
            i += 1
    fs.delete()
    return out.T.astype(np.float64)


def besteler(sure, son_t):
    bar = son_t / 4.0
    beat = bar / 4.0
    rg = np.random.default_rng(7)
    ev = []
    prog = ["Am", "F", "C", "G", "C"]
    for b, ad in enumerate(prog):
        kok, iv = KOK[ad]
        t0 = b * bar
        son = (b == 4)
        # piyano sol el: ölçü başında uzun kök + beşli
        ev.append((t0, "on", 0, kok - 12, 62)); ev.append((t0 + bar * (1.9 if son else 0.97), "off", 0, kok - 12, 0))
        if not son:
            ev.append((t0 + 2 * beat, "on", 0, kok + iv[2] - 12, 48)); ev.append((t0 + bar * 0.97, "off", 0, kok + iv[2] - 12, 0))
        # arpej (yarım notalar yerine seyrek, dolgun): 8 vuruş (sekizlik) - ilk ölçü sade
        if not son:
            desen = [0, 1, 2, 1] if b > 0 else [2, 1]
            adim = beat / 2 if b > 0 else beat
            m = int(bar / adim)
            for k in range(m):
                nt = kok + 12 + iv[desen[k % len(desen)]]
                vel = int(48 + 8 * (k % 4 == 0)) + int(rg.integers(-3, 4))
                tn = t0 + k * adim + float(rg.uniform(-0.012, 0.012)) + (0 if k else 0)
                ev.append((max(0, tn), "on", 3, nt, vel)); ev.append((max(0, tn) + adim * 1.8, "off", 3, nt, 0))
        else:
            for j, d in enumerate(iv):
                ev.append((t0 + j * 0.09, "on", 3, kok + 12 + d, 50)); ev.append((t0 + 4.2, "off", 3, kok + 12 + d, 0))
        # yaylılar: 1. ölçüden itibaren, yavaş yükselen
        if b >= 1:
            ev.append((t0 - 0.2, "cc", 1, 11, 40)); ev.append((t0 + bar * 0.6, "cc", 1, 11, 100))
            for d in iv:
                ev.append((t0 - 0.2, "on", 1, kok + 12 + d, 58)); ev.append((t0 + bar - 0.05 + (3 if son else 0), "off", 1, kok + 12 + d, 0))
            ev.append((t0, "on", 2, kok - 12, 58)); ev.append((t0 + bar - 0.05 + (3 if son else 0), "off", 2, kok - 12, 0))
    for b, bt, d, nt in MEL:
        t0 = b * bar + bt * beat + float(rg.uniform(0, 0.02))
        if b == 0 and bt == 0:
            t0 += 0.5
        ev.append((t0, "on", 0, nt, 74 if b == 4 else 66)); ev.append((t0 + d * beat * 0.97 + (1.0 if b == 4 else 0), "off", 0, nt, 0))
    return ev


def limit(x, tavan_db=-1.5):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    tavan = dbg(tavan_db)
    g = np.minimum(1.0, tavan / np.maximum(np.abs(x).max(axis=0), 1e-9))
    k = int(0.006 * SR)
    g = uniform_filter1d(minimum_filter1d(g, 2 * k + 1), 2 * k + 1)
    return x * g


def uret(yol, sure, olaylar, secenek=None):
    sc = secenek or {}
    son_t = sc.get("son_t", sure - 4.5)
    muz = render(besteler(sure, son_t), sure)
    # sıcaklık: tizleri yumuşat, hafif alçak vurgu
    muz = dsp.lp(muz, 8500, 1)
    muz = dsp.shelf(muz, 250, 1.5, "low")
    ir = dsp.make_ir(3.2, 5, hf=1.7)
    wet = dsp.convolve_st(muz, ir)
    muz = muz * 0.75 + wet * 0.55
    n = ns(sure + 0.3)
    muz = muz[:, :n] if muz.shape[1] >= n else np.pad(muz, ((0, 0), (0, n - muz.shape[1])))
    muz[:, :ns(1.5)] *= np.linspace(0, 1, ns(1.5))
    fx = np.zeros((2, n))
    for e in olaylar:
        try:
            x = ses2.sfx_yukle(e[1])
        except OSError:
            continue
        dsp.place(fx, x, e[0], dbg(e[2] if len(e) > 2 else 0.0))
    mix = muz * dbg(sc.get("muzik_db", 0.0)) + fx * dbg(sc.get("sfx_db", -3.0))
    f = ns(1.8)
    mix[:, ns(sure) - f:ns(sure)] *= np.linspace(1, 0, f)
    mix = mix[:, :ns(sure)]
    cur = dsp.integrated(mix)
    if np.isfinite(cur):
        mix = mix * dbg(sc.get("lufs", -15.0) - cur)
    mix = limit(mix)
    dsp.write_wav(yol, mix, 16)
    return yol, dsp.integrated(mix), dsp.true_peak(mix)
