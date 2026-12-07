"""Ücretsiz, kodla üretilen ses efektleri ve hafif müzik (telif sorunu yok)."""
import subprocess
import numpy as np

SR = 48000
rng = np.random.default_rng(3)


def _env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def pop(f0=420, f1=980, sure=0.09):
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / sure)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .002, sure * .45) * .5).astype(np.float32)


def whoosh(sure=0.28, f_bas=300, f_son=2200):
    n = int(SR * sure)
    x = rng.standard_normal(n)
    t = np.arange(n) / SR
    fc = f_bas + (f_son - f_bas) * (t / sure) ** 1.5
    # tek kutuplu alçak geçiren, kesim frekansı zamanla artar
    y = np.zeros(n)
    s = 0.0
    for i in range(n):
        a = min(0.99, 2 * np.pi * fc[i] / SR)
        s += a * (x[i] - s)
        y[i] = s
    y -= np.convolve(y, np.ones(400) / 400, "same") * .8
    env = np.sin(np.pi * np.clip(t / sure, 0, 1)) ** 1.5
    return (y * env * 1.6).astype(np.float32)


def clink(f=2600):
    n = int(SR * .5)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * f * 1.52 * t) + .3 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t / .09)
    return (y * .25).astype(np.float32)


def ding(f=880, sure=1.2):
    n = int(SR * sure)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2 * t) + .25 * np.sin(2 * np.pi * f * 3.01 * t)) * np.exp(-t / .45)
    return (y * .3).astype(np.float32)


def pluck(f, sure=0.5, parlak=.996):
    """Karplus-Strong tel sesi."""
    n = int(SR * sure)
    N = int(SR / f)
    buf = rng.uniform(-1, 1, N)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]
        buf[i % N] = parlak * .5 * (buf[i % N] + buf[(i + 1) % N])
    out *= np.minimum(1, np.arange(n) / (SR * .004)) * np.exp(-np.arange(n) / SR / (sure * .55))
    return out.astype(np.float32)


def dun(f, sure=.45):
    n = int(SR * sure)
    t = np.arange(n) / SR
    y = (np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t)) * np.exp(-t / .16) * _env(n, .004, 1e9)
    return (y * .3).astype(np.float32)


def sess_buyuk(sure):
    return np.zeros(int(SR * sure), np.float32)


def koy(hedef, ses, t, kazanc=1.0):
    i = int(t * SR)
    if i < 0:
        ses = ses[-i:]
        i = 0
    if i >= len(hedef) or len(ses) == 0:
        return
    j = min(len(hedef), i + len(ses))
    hedef[i:j] += ses[:j - i] * kazanc


def tik():
    n = int(SR * 0.035)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.008) * .22).astype(np.float32)


def dum():
    n = int(SR * 0.35)
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 7) + 45
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12) * .8).astype(np.float32)


def pad(f, sure, kazanc=.12):
    n = int(SR * sure)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 2.003 * t) + .2 * np.sin(2 * np.pi * f * 3.01 * t))
    env = np.minimum(1, t / 0.9) * np.minimum(1, (sure - t) / 0.9)
    return (y * env * kazanc).astype(np.float32)


def muzik(sure, bpm=84, kazanc=1.0, anahtar=0, minor=True):
    """Sakin, hafif hüzünlü: yumuşak pad akorları + seyrek tel arpej. Konuşma olmadığı için biraz öne çıkar."""
    out = np.zeros(int(sure * SR), np.float32)
    kok = 110.0 * 2 ** (anahtar / 12)               # A2
    prog = [(0, (0, 3, 7)), (-4, (0, 4, 7)), (3, (0, 4, 7)), (-2, (0, 4, 7))] if minor else \
           [(0, (0, 4, 7)), (-3, (0, 3, 7)), (-7, (0, 4, 7)), (-5, (0, 4, 7))]
    beat = 60 / bpm
    bar_s = 4 * beat
    t, bar = 0.0, 0
    while t < sure - .3:
        d, ch = prog[bar % 4]
        f = kok * 2 ** (d / 12)
        for k in ch:
            koy(out, pad(f * 2 ** (k / 12), min(bar_s + .6, sure - t)), t, 1.0)
        koy(out, pad(f / 2, min(bar_s + .6, sure - t), .16), t, 1.0)
        for k in range(8):
            nota = ch[(0, 1, 2, 1, 2, 1, 0, 1)[k]] + 12
            koy(out, pluck(f * 2 ** (nota / 12), .8, .997), t + k * beat / 2 + (0.01 if k % 2 else 0), .5 if k % 2 == 0 else .3)
        t += bar_s
        bar += 1
    return out * kazanc


def yaz(yol, x):
    x = np.clip(x, -1, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", yol],
                   input=(x * 32767).astype("<i2").tobytes(), check=True)


def oku(yol):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
