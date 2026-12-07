"""KİM HAKLI? — "iki kader, tek ekran" videosu üretici.
Kullanım: python kader/uret.py episodes/001_xxx.json cikti.mp4 [--onizleme T]
Ses: yalnızca kodla üretilen müzik + efektler (kader/ses.py). Konuşma yok; metin ekranda."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cizim import *  # noqa
import ses as kses

FPS = 30
PX, PW = 60, 960            # panel x ve genişlik
LANE_H = 580
LANE_Y = {"A": 430, "B": 1050}
HESAP = {"A": RENK_A, "B": RENK_B}
X0, X1 = 200, 790           # ilerleme yolu (figür x)
BAYRAK_X = 880

_bg = {}


def arka_plan():
    if "sf" in _bg:
        return _bg["sf"]
    sf, c = yeni()
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *BG1)
    g.add_color_stop_rgb(1, *BG2)
    c.set_source(g)
    c.paint()
    _bg["sf"] = sf
    return sf


def _poz_kal(x):
    return x


def lane_bul(parcalar, t):
    """t anındaki parça ve yerel ilerleme (u)."""
    for i, p in enumerate(parcalar):
        if p["t"][0] <= t < p["t"][1]:
            return p, (t - p["t"][0]) / max(1e-6, p["t"][1] - p["t"][0]), i
    if t < parcalar[0]["t"][0]:
        return parcalar[0], 0.0, 0
    return parcalar[-1], 1.0, len(parcalar) - 1


def ilerleme(parcalar, t):
    """Parçaların p aralıklarından o anki konum (0..1), parçalar içinde yumuşak."""
    p, u, i = lane_bul(parcalar, t)
    p0, p1 = p.get("p", [0, 0])
    if p.get("poz") in ("yuru", "kos", "it"):
        w = u  # yürürken doğrusal
    else:
        w = ease(u)
    return lerp(p0, p1, w)


def deger_bul(anahtar, t):
    if t <= anahtar[0][0]:
        return anahtar[0][1]
    for (ta, va), (tb, vb) in zip(anahtar, anahtar[1:]):
        if ta <= t <= tb:
            return lerp(va, vb, ease((t - ta) / max(1e-6, tb - ta)))
    return anahtar[-1][1]


def lane_ciz(c, ad, L, t, ep):
    renk = HESAP[ad]
    y0 = LANE_Y[ad]
    giris = ease((t - (0.15 if ad == "A" else 0.4)) / 0.45)
    if giris <= 0:
        return
    c.save()
    c.translate(0, (1 - giris) * (-60 if ad == "A" else 60))
    # panel
    yuvarlak_dikdortgen(c, PX, y0, PW, LANE_H, 34)
    g = cairo.LinearGradient(0, y0, 0, y0 + LANE_H)
    g.add_color_stop_rgb(0, *(v * .22 + b * .78 for v, b in zip(renk, (0.07, 0.09, 0.16))))
    g.add_color_stop_rgb(1, 0.05, 0.06, 0.11)
    c.set_source(g)
    c.fill_preserve()
    c.set_source_rgba(*renk, .75)
    c.set_line_width(5)
    c.stroke()
    c.save()
    yuvarlak_dikdortgen(c, PX, y0, PW, LANE_H, 34)
    c.clip()
    yildizlar(c, PX, y0, PW, LANE_H, t, tohum=7 if ad == "A" else 9)
    yg = y0 + LANE_H - 118
    p, u, idx = lane_bul(L["parca"], t)
    pr = ilerleme(L["parca"], t)
    px = X0 + pr * (X1 - X0)
    zemin_cizgisi(c, PX + 14, PX + PW - 14, yg, renk, kayma=pr * 600)
    # engeller
    for eg in L.get("engeller", []):
        pe, tx, tb = (eg, 1e9, 0) if not isinstance(eg, list) else (list(eg) + [1e9, 0])[:3]
        if tb <= t < tx:
            tas(c, X0 + pe * (X1 - X0) + 70, yg, 36)
    # bayrak
    bay_p = L.get("bayrak_p", 1.0)
    ulast = pr >= 0.985
    bayrak(c, BAYRAK_X, yg, renk, dalga=t, boyut=1.0, parilti=(1.0 if (ulast and L.get("kutla")) else 0.0))
    # figür
    poz = p.get("poz", "dur")
    yuz_ = p.get("yuz", "duz")
    tl = t - p["t"][0]
    s = 1.32
    rot = 0.0
    tepe = 0.0
    yon = 1
    if poz == "yuru":
        pz = poz_yuru(t)
    elif poz == "kos":
        pz = poz_kos(t)
    elif poz == "it":
        pz = poz_it(t)
        tas(c, px + 118, yg, 44, dondur=t * 3)
    elif poz in ("dusun", "otur"):
        tabure(c, px, yg)
        pz = poz_otur(t, bas_egik=(14 if poz == "otur" else 0), el_cene=(poz == "dusun"))
    elif poz == "dus":
        pz = poz_dur(t)
        a = 90 * ease(u / 0.18) if u < 0.72 else 90 * (1 - ease((u - 0.72) / 0.28))
        rot = a
        yuz_ = "sasirmis" if u < 0.72 else "uzgun"
    elif poz == "sev":
        pz = poz_sev(t)
        tepe = abs(math.sin(t * 9)) * 20
        yuz_ = "sevinc"
    elif poz == "cok":
        pz = poz_cok(t)
    else:
        pz = poz_dur(t)
    kisi(c, px, yg, s, pz, yuz=yuz_, skarf=renk, yon=yon, rot=rot, tepe=tepe)
    # düşünce balonu
    if p.get("balon"):
        dusunce(c, px + 34, yg - 205 * s, p["balon"], tl)
    # para yığını
    if L.get("para_yigini") and "deger" in L:
        mx = L["deger"].get("maks", 1)
        v = deger_bul(L["deger"]["anahtar"], t)
        para_yigini(c, PX + PW - 56, yg, v / mx, max_kat=16)
    c.restore()
    # rozet
    pop = ease((t - (0.45 if ad == "A" else 0.7)) / 0.3)
    if pop > 0:
        etiket(c, f"{ad}  {L['ad']}", PX + 28, y0 + 24, renk, 34, olcek=0.6 + 0.4 * pop, alpha=min(1, pop * 2))
    # değer (zemin çizgisinin altındaki boş şeritte)
    if "deger" in L and t > 2.2:
        d = L["deger"]
        v = deger_bul(d["anahtar"], t)
        ya = ease((t - 2.2) / 0.5)
        yv = y0 + LANE_H - 118 + 86
        metin(c, d.get("etiket", ""), PX + 36, yv - 8, 28, (0.75, 0.78, 0.86), hizala="sol", aralik=3, alpha=ya)
        metin(c, d.get("on", "") + sayi_yaz(v) + d.get("son", ""), PX + PW - 36, yv + 6, 68, renk, hizala="sag", alpha=ya)
    c.restore()


def baslik(c, ep, t):
    sa = ep["sayac"]
    t_k = ep["kanca_bitis"]
    # kanca
    if t < t_k + 0.5:
        a = ease(t / 0.35) * (1 - ease((t - t_k) / 0.5))
        satirlar = ep["kanca"]
        for i, s in enumerate(satirlar):
            sz = 70 if len(s) < 24 else 58
            metin(c, s, W / 2, 262 + i * 92, sz, BEYAZ if i == 0 else ALTIN, alpha=a, golge=3)
    # sayaç
    if t > t_k:
        a = ease((t - t_k) / 0.5)
        t0, t1 = sa["t"]
        v = lerp(sa["bas"], sa["son"], ease((t - t0) / max(1e-6, t1 - t0)) ** 0.9 if t >= t0 else 0)
        metin(c, sa["etiket"], W / 2, 245, 34, ALTIN, aralik=8, alpha=a)
        metin(c, sayi_yaz(max(sa["bas"], min(sa["son"], v))), W / 2, 372, 150, BEYAZ, alpha=a, golge=4)


def altyazi(c, ep, t):
    for t0, t1, m in ep["alt"]:
        if t0 <= t < t1:
            a = ease((t - t0) / 0.25) * (1 - ease((t - (t1 - 0.25)) / 0.25))
            satir = m.split("|")
            y = 1745 if len(satir) == 1 else 1712
            for i, sr in enumerate(satir):
                gen = olc(c, sr, 50) + 56
                yuvarlak_dikdortgen(c, W / 2 - gen / 2, y + i * 74 - 52, gen, 70, 22)
                c.set_source_rgba(0, 0, 0, .55 * a)
                c.fill()
                metin(c, sr, W / 2, y + i * 74, 50, BEYAZ, alpha=a)
            return


def kapanis(c, ep, t):
    son = ep["son"]
    t0 = son["t"]
    a = ease((t - t0) / 0.6)
    if a <= 0:
        return
    c.set_source_rgba(*BG1, a)
    c.paint()
    # iki renkli söz
    satirlar = son["satirlar"]
    n = len(satirlar)
    if "_sz" not in ep:
        sz0 = 88
        for pr in satirlar:
            tam = "".join(p[0] for p in pr)
            while olc(c, tam, sz0) > 940 and sz0 > 40:
                sz0 -= 2
        ep["_sz"] = sz0
    y_ilk = 640 - (n - 1) * 40
    for i, parcalar in enumerate(satirlar):
        gi = ease((t - (t0 + 0.5 + i * 0.7)) / 0.45)
        if gi <= 0:
            continue
        tam = "".join(p[0] for p in parcalar)
        sz = ep["_sz"]
        gen = olc(c, tam, sz)
        x = W / 2 - gen / 2
        y = y_ilk + i * (sz + 34) + (1 - gi) * 24
        for tx, k in parcalar:
            col = {"a": RENK_A, "b": RENK_B, "g": ALTIN}.get(k, BEYAZ)
            x += metin(c, tx, x, y, sz, col, hizala="sol", alpha=gi, golge=3)
    # CTA
    ct = t0 + 0.5 + n * 0.7 + 0.9
    ca = ease((t - ct) / 0.5)
    if ca > 0:
        metin(c, "SEN HANGİSİSİN?", W / 2, 1210, 84, BEYAZ, alpha=ca, golge=3)
        wa = etiket(c, f"A  {ep['A']['ad']}", 0, -300, RENK_A, 40, alpha=0)  # ölçü için
        wb = etiket(c, f"B  {ep['B']['ad']}", 0, -300, RENK_B, 40, alpha=0)
        top = wa + wb + 40
        yy = 1275 + (1 - ca) * 20
        etiket(c, f"A  {ep['A']['ad']}", W / 2 - top / 2, yy, RENK_A, 40, alpha=ca)
        etiket(c, f"B  {ep['B']['ad']}", W / 2 - top / 2 + wa + 40, yy, RENK_B, 40, alpha=ca)
        metin(c, "Yorumlara A ya da B yaz", W / 2, 1480, 40, (0.8, 0.83, 0.9), alpha=ca)
        metin(c, "Birine gönder, kim haklı görelim", W / 2, 1540, 40, (0.8, 0.83, 0.9), alpha=ca)
        metin(c, "@kim.hakli.tr", W / 2, 1700, 44, ALTIN, alpha=ca, aralik=2)


def kare_ciz(ep, t):
    sf, c = yeni()
    c.set_source_surface(arka_plan(), 0, 0)
    c.paint()
    baslik(c, ep, t)
    for ad in ("A", "B"):
        lane_ciz(c, ad, ep[ad], t, ep)
    # VS rozeti
    va = ease((t - 0.8) / 0.3)
    if va > 0:
        c.set_source_rgb(*KOYU)
        c.arc(W / 2, 1030, 36 * va, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgb(*ALTIN)
        c.arc(W / 2, 1030, 31 * va, 0, 2 * math.pi)
        c.fill()
        metin(c, "VS", W / 2, 1042, 30 * va, KOYU, alpha=va)
    altyazi(c, ep, t)
    kapanis(c, ep, t)
    return sf


def olay_listesi(ep):
    """Ses efekti zamanları: (zaman, tür)."""
    o = [(0.15, "pop"), (0.4, "pop"), (0.8, "pop"), (ep["kanca_bitis"], "whoosh")]
    sa = ep["sayac"]
    t0, t1 = sa["t"]
    n = 14
    for i in range(n):
        o.append((t0 + (t1 - t0) * i / n, "tik"))
    for ad in ("A", "B"):
        for p in ep[ad]["parca"]:
            if p.get("poz") == "dus":
                o.append((p["t"][0] + 0.12, "whoosh"))
                o.append((p["t"][0] + 0.35, "dum"))
            if p.get("poz") == "sev":
                o.append((p["t"][0], "ding"))
    o.append((ep["son"]["t"], "whoosh"))
    for i in range(len(ep["son"]["satirlar"])):
        o.append((ep["son"]["t"] + 0.5 + i * 0.7, "pop"))
    o.append((ep["son"]["t"] + 0.5 + len(ep["son"]["satirlar"]) * 0.7 + 0.9, "ding"))
    return o


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    onizleme = None
    if "--onizleme" in sys.argv:
        onizleme = float(sys.argv[sys.argv.index("--onizleme") + 1])
    ep.setdefault("kanca_bitis", 2.6)
    if onizleme is not None:
        sf = kare_ciz(ep, onizleme)
        sf.write_to_png(out)
        return
    wav = out.rsplit(".", 1)[0] + ".wav"
    kses.uret(wav, ep["sure"], olay_listesi(ep), ep.get("muzik", {}))
    v = Video(out, FPS, ses=wav)
    n = int(ep["sure"] * FPS)
    for i in range(n):
        v.kare(kare_ciz(ep, i / FPS))
        if i % 90 == 0:
            print(f"kare {i}/{n}", flush=True)
    v.bitir()
    print("bitti:", out)


if __name__ == "__main__":
    main()
