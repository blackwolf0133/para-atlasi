"""Kim Haklı? ses katmanı: kodla üretilen müzik + efektler (telif yok)."""
import numpy as np
import sfx_ic as s


def uret(yol, sure, olaylar, secenek=None):
    secenek = secenek or {}
    x = s.muzik(sure + 0.5, bpm=secenek.get("bpm", 84), anahtar=secenek.get("anahtar", 0),
                minor=secenek.get("minor", True))[:int(sure * s.SR)]
    x = x * 0.55
    # son 1 sn yumuşak kapanış
    n = int(1.0 * s.SR)
    x[-n:] *= np.linspace(1, 0, n)
    for t, tur in olaylar:
        if tur == "pop":
            s.koy(x, s.pop(520, 1100, .1), t, .55)
        elif tur == "whoosh":
            s.koy(x, s.whoosh(.35), t - .1, .5)
        elif tur == "tik":
            s.koy(x, s.tik(), t, .6)
        elif tur == "dum":
            s.koy(x, s.dum(), t, .7)
        elif tur == "ding":
            s.koy(x, s.ding(880, 1.4), t, .6)
    tepe = float(np.max(np.abs(x))) or 1.0
    x = x / tepe * 0.85
    s.yaz(yol, x)
    return yol
