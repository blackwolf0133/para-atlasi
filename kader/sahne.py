"""KİM HAKLI? — "gece" tarzı tek sahne videosu (siyah sahne, parlayan beyaz figürler, zeminde yansıma,
üstte daktilo yazısı). Bölüm JSON'unda "stil": "gece" olanlar bu motorla çizilir.
Kullanım: python kader/sahne.py episodes/1xx.json cikti.mp4 [--onizleme T]

Alanlar (docs/senaryo_formati.md "gece" bölümü):
  sure, ust: [[t0, t1, "YAZI"]]  (üstte, harf harf yazılır; "|" satır kırar)
  oyuncular: {ad: {renk: a|b|g|n, etiket: "YAZI", olcek: 1, iz: [[t0, t1, poz, x0, x1, yuz, yon]]}}
     poz: dur yuru kos cok sev otur yat it saril bagir atla dus ; x: 0..1080 ; yon: 1 sağ, -1 sol
  nesneler: [{tur: duvar|tas|sandalye|masa|kule|su|zincir|kalp, ...}]
  isik: [[x, t0, t1]] tepeden spot ışığı ; son: kapanış (uret.py ile aynı) ; muzik: {bpm, anahtar, minor}
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cizim import *  # noqa
import cizim as cz
import ses as kses
import ses2
import ses3
import ses4
import uret
uret.BG1 = (0.0, 0.0, 0.0)  # gece: kapanış da simsiyah

FPS = 30
ZEMIN = 1230          # sahne zemini
SIYAH = (0.0, 0.0, 0.0)
GRI = (0.62, 0.64, 0.70)
RENKLER = {"a": RENK_A, "b": RENK_B, "g": ALTIN, "n": (0.85, 0.87, 0.92)}


def _iz_bul(iz, t):
    for i, p in enumerate(iz):
        if p[0] <= t < p[1]:
            return p, (t - p[0]) / max(1e-6, p[1] - p[0])
    if t < iz[0][0]:
        return iz[0], 0.0
    return iz[-1], 1.0


def poz_saril(t):
    return poz_taban(torso=10, ua_f=70, fa_f=150, ua_b=66, fa_b=140, kalca=108)


def poz_bagir(t):
    z = math.sin(t * 14) * 4
    return poz_taban(torso=14, ua_f=60 + z, fa_f=40 + z, ua_b=-30, fa_b=-10, kalca=108)


def poz_topla(t):
    """çömelip yerden taş alıp kaldırma döngüsü (1.3 sn)."""
    w = 0.5 - 0.5 * math.cos(2 * math.pi * (t % 1.3) / 1.3)   # 0: yerde, 1: kaldırdı
    return poz_taban(torso=lerp(52, 22, w), ua_f=lerp(18, 70, w), fa_f=lerp(8, 150, w),
                     ua_b=lerp(30, 60, w), fa_b=lerp(20, 140, w),
                     th_f=lerp(82, 60, w), sh_f=lerp(-12, -6, w), th_b=lerp(70, 50, w), sh_b=lerp(-30, -20, w),
                     kalca=lerp(60, 76, w))


def poz_yat(t):
    return poz_taban(torso=0, ua_f=-170, fa_f=-175, ua_b=170, fa_b=175, kalca=108)


def oyuncu_ciz(c, ad, o, t, ayna=False):
    p, u = _iz_bul(o["iz"], t)
    t0, t1, poz, x0, x1 = p[:5]
    yuz = p[5] if len(p) > 5 else "duz"
    yon = p[6] if len(p) > 6 else (1 if x1 >= x0 else -1)
    s = o.get("olcek", 1.0) * 1.45
    yg = o.get("zemin", ZEMIN)
    yuru = poz in ("yuru", "kos", "it")
    x = lerp(x0, x1, u if yuru else ease(u))
    tepe, rot = 0.0, 0.0
    tl = t - t0
    if poz == "yuru":
        pz = poz_yuru(tl)
    elif poz == "kos":
        pz = poz_kos(tl)
    elif poz == "it":
        pz = poz_it(tl)
    elif poz == "cok":
        pz = poz_cok(tl)
        pz["bas"] = 18
    elif poz == "sev":
        pz = poz_sev(tl)
        tepe = abs(math.sin(tl * 5)) * 26
    elif poz == "otur":
        pz = poz_otur(tl, bas_egik=8)
    elif poz == "topla":
        pz = poz_topla(tl + (0.4 if o.get("renk") == "g" else 0))
    elif poz == "saril":
        pz = poz_saril(tl)
    elif poz == "bagir":
        pz = poz_bagir(tl)
    elif poz == "yat":
        pz = poz_yat(tl)
        rot = -90 * yon
        tepe = -18
    elif poz == "dus":
        pz = poz_cok(tl)
        k = ease(min(1, u * 3))
        rot = -80 * k * yon
    elif poz == "atla":
        # (x0,zemin) -> (x1, zemin2) parabol; p[7] = varış zemini
        y2 = p[7] if len(p) > 7 else yg
        yg = lerp(yg, y2, u)
        tepe = 260 * 4 * u * (1 - u) / s
        rot = 200 * u * yon
        pz = poz_taban(torso=20, ua_f=150, fa_f=160, ua_b=140, fa_b=150, th_f=40, sh_f=10, th_b=30, sh_b=0)
    else:
        pz = poz_dur(tl)
    # zemin kotu: "kule" üstündeyse
    if len(p) > 8:
        yg = p[8]
    if o.get("kale_ust"):
        yg = kale_ust_y(_EP[0], t)
    renk = RENKLER.get(o.get("renk", "n"), RENKLER["n"])
    if ayna:
        return x, yg, s, pz, yuz, renk, yon, rot, tepe
    kisi(c, x, yg, s, pz, yuz=yuz, skarf=renk, yon=yon, rot=rot, tepe=tepe)
    # etiket (başın üstünde, küçük harf aralıklı)
    if o.get("etiket"):
        a = ease((t - o.get("etiket_t", 0.6)) / 0.4)
        if a > 0:
            metin(c, o["etiket"], x, yg - (tepe + 290) * s, 26, renk, aralik=5, alpha=a)
    return x, yg


def duvar(c, n, x=540, yg=ZEMIN, kolon=2, tug_w=70, tug_h=40, renk=(0.42, 0.42, 0.46)):
    n = int(n)
    for i in range(n):
        r, k = divmod(i, kolon)
        ofs = (tug_w / 2) * (r % 2)
        bx = x - kolon * tug_w / 2 + k * tug_w + ofs - (tug_w / 4)
        by = yg - (r + 1) * tug_h
        c.rectangle(bx + 2, by + 2, tug_w - 4, tug_h - 4)
        c.set_source_rgb(*renk)
        c.fill_preserve()
        c.set_source_rgb(0.16, 0.16, 0.19)
        c.set_line_width(3)
        c.stroke()


def kule(c, x, yust, yg=ZEMIN, w=170):
    c.set_source_rgb(*GRI)
    c.set_line_width(6)
    for dx in (-w / 2 + 10, w / 2 - 10):
        c.move_to(x + dx, yust)
        c.line_to(x + dx, yg + 200)
        c.stroke()
    yy = yust
    while yy < yg + 180:
        c.move_to(x - w / 2 + 10, yy)
        c.line_to(x + w / 2 - 10, yy + 60)
        c.move_to(x + w / 2 - 10, yy)
        c.line_to(x - w / 2 + 10, yy + 60)
        c.stroke()
        yy += 60
    c.set_line_width(12)
    c.move_to(x - w / 2 - 20, yust)
    c.line_to(x + w / 2 + 160, yust)
    c.stroke()


def su(c, t, y):
    c.set_source_rgba(0.08, 0.10, 0.14, 1)
    c.rectangle(0, y, W, H - y)
    c.fill()
    c.set_source_rgba(0.7, 0.75, 0.85, 0.25)
    c.set_line_width(3)
    for k in range(6):
        yy = y + 20 + k * 38
        c.move_to(0, yy)
        for xx in range(0, W + 40, 40):
            c.line_to(xx, yy + 5 * math.sin(xx / 60 + t * 2 + k))
        c.stroke()


def kalp(c, x, y, r, a=1.0):
    c.save()
    c.translate(x, y)
    c.move_to(0, r * 0.9)
    c.curve_to(-r * 1.6, -r * 0.2, -r * 0.6, -r * 1.4, 0, -r * 0.5)
    c.curve_to(r * 0.6, -r * 1.4, r * 1.6, -r * 0.2, 0, r * 0.9)
    c.set_source_rgba(*RENK_A, a)
    c.fill()
    c.restore()


def zincir(c, x0, y0, x1, y1, a=1.0):
    n = max(3, int(math.hypot(x1 - x0, y1 - y0) / 22))
    c.set_line_width(4)
    c.set_source_rgba(*RENK_A, a)
    for i in range(n):
        u = (i + 0.5) / n
        cx, cy = lerp(x0, x1, u), lerp(y0, y1, u)
        c.save()
        c.translate(cx, cy)
        c.rotate(math.atan2(y1 - y0, x1 - x0) + (math.pi / 2 if i % 2 else 0))
        c.scale(1.6, 1)
        c.arc(0, 0, 6, 0, 2 * math.pi)
        c.restore()
        c.stroke()


def deger_t(anahtar, t):
    return uret.deger_bul(anahtar, t)


def nesne_ciz(c, ep, t, konum):
    for n in ep.get("nesneler", []):
        g = n.get("gor", [0, 999])
        if not (g[0] <= t < g[1]):
            continue
        tur = n["tur"]
        if tur == "duvar":
            duvar(c, deger_t(n["tugla"], t), x=n.get("x", 540), kolon=n.get("kolon", 2))
        elif tur == "tas":
            x = deger_t(n["x"], t) if isinstance(n["x"], list) else n["x"]
            tas(c, x, ZEMIN, n.get("r", 70), dondur=x / 90.0)
            if n.get("yazi"):
                metin(c, n["yazi"], x, ZEMIN - n.get("r", 70) + 10, 24, KOYU, aralik=3)
        elif tur == "sandalye":
            tabure(c, n["x"], ZEMIN, renk=(0.75, 0.2, 0.2) if n.get("renk") == "a" else (0.5, 0.5, 0.55))
        elif tur == "masa":
            masa(c, n["x"], ZEMIN, w=n.get("w", 260))
        elif tur == "kule":
            kule(c, n["x"], n["y"])
        elif tur == "kale":
            kale_ciz(c, ep, t, n)
        elif tur == "gunes":
            gunes_ciz(c, ep, t, n)
        elif tur == "kalp":
            a = ease((t - g[0]) / 0.4)
            kalp(c, n["x"], n["y"] - 20 * a, 34 * (0.6 + 0.4 * a), a)
        elif tur == "zincir":
            o1, o2 = konum.get(n["bir"]), konum.get(n.get("iki"))
            p1 = o1 if o1 else (n["x1"], ZEMIN - 40)
            p2 = o2 if o2 else (deger_t(n["x2"], t) if isinstance(n.get("x2"), list) else n.get("x2", 540), ZEMIN - 40)
            zincir(c, p1[0], p1[1] - 40, p2[0], p2[1] - 40)


def ust_yazi(c, ep, t):
    for t0, t1, m in ep.get("ust", []):
        if t0 <= t < t1:
            a = 1 - ease((t - (t1 - 0.3)) / 0.3)
            n = int((t - t0) * 28)
            satirlar = m.split("|")
            kalan = n
            for i, sr in enumerate(satirlar):
                parca = sr[:max(0, kalan)]
                kalan -= len(sr)
                if parca:
                    metin(c, parca, W / 2, 290 + i * 66, 44, BEYAZ, aralik=4, alpha=a)



# ------------------------------------------------------------------ "taşlardan kale" nesneleri
KALE = dict(x=740, w=440, hw=380, kw=110, kh=520)


def kale_ust_y(ep, t):
    """Kale surunun o anki üst kotu (oyuncu 'kale_ust' ise üstünde durur)."""
    for n in ep.get("nesneler", []):
        if n["tur"] == "kale":
            u = deger_t(n["ilerle"], t)
            return ZEMIN - min(KALE["hw"], u * KALE["kh"])
    return ZEMIN


def _kale_yol(c):
    x0 = KALE["x"] - KALE["w"] / 2
    x1 = KALE["x"] + KALE["w"] / 2
    kw, hw, kh = KALE["kw"], KALE["hw"], KALE["kh"]
    pts = [(x0, ZEMIN)]
    # sol kule
    def dis(xa, xb, y, n):
        out = []
        st = (xb - xa) / n
        for i in range(n):
            a = xa + i * st
            if i % 2 == 0:
                out += [(a, y - 26), (a + st, y - 26)]
            else:
                out += [(a, y), (a + st, y)]
        return out
    pts += [(x0, ZEMIN - kh)] + dis(x0, x0 + kw, ZEMIN - kh, 5) + [(x0 + kw, ZEMIN - hw)]
    pts += dis(x0 + kw, x1 - kw, ZEMIN - hw, 9)
    pts += [(x1 - kw, ZEMIN - kh)] + dis(x1 - kw, x1, ZEMIN - kh, 5) + [(x1, ZEMIN)]
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)
    c.close_path()


def kale_ciz(c, ep, t, n):
    u = deger_t(n["ilerle"], t)
    if u <= 0.001:
        return
    ytop = ZEMIN - u * KALE["kh"]
    c.save()
    c.rectangle(0, ytop - 30, W, H)
    c.clip()
    _kale_yol(c)
    c.set_source_rgb(0.13, 0.14, 0.18)
    c.fill_preserve()
    c.save()
    c.clip()
    # taş örgüsü
    x0 = KALE["x"] - KALE["w"] / 2 - 10
    c.set_line_width(2.2)
    c.set_source_rgba(0.55, 0.58, 0.68, 0.55)
    y = ZEMIN
    r = 0
    while y > ZEMIN - KALE["kh"] - 40:
        c.move_to(x0, y)
        c.line_to(x0 + KALE["w"] + 20, y)
        c.stroke()
        xx = x0 + (34 if r % 2 else 0)
        while xx < x0 + KALE["w"] + 20:
            c.move_to(xx, y)
            c.line_to(xx, y - 38)
            c.stroke()
            xx += 68
        y -= 38
        r += 1
    # kule kenar gölgesi
    for xa in (KALE["x"] - KALE["w"] / 2 + KALE["kw"], KALE["x"] + KALE["w"] / 2 - KALE["kw"]):
        c.set_source_rgba(0, 0, 0, 0.35)
        c.rectangle(xa - 6, ZEMIN - KALE["hw"], 12, KALE["hw"])
        c.fill()
    c.restore()
    # kapı kemeri + mazgallar
    gx, gw, gh = KALE["x"], 110, 170
    c.move_to(gx - gw / 2, ZEMIN)
    c.line_to(gx - gw / 2, ZEMIN - gh + gw / 2)
    c.arc(gx, ZEMIN - gh + gw / 2, gw / 2, math.pi, 0)
    c.line_to(gx + gw / 2, ZEMIN)
    c.close_path()
    c.set_source_rgb(0.02, 0.02, 0.03)
    c.fill_preserve()
    c.set_source_rgba(0.85, 0.88, 0.95, 0.8)
    c.set_line_width(3)
    c.stroke()
    for xa in (KALE["x"] - KALE["w"] / 2 + KALE["kw"] / 2, KALE["x"] + KALE["w"] / 2 - KALE["kw"] / 2):
        for yy in (ZEMIN - 300, ZEMIN - 440):
            c.rectangle(xa - 8, yy, 16, 44)
            c.set_source_rgb(0.02, 0.02, 0.03)
            c.fill()
    # parlak kontur
    _kale_yol(c)
    c.set_source_rgba(0.88, 0.91, 0.98, 0.95)
    c.set_line_width(4)
    c.stroke()
    c.restore()
    # yükselen kenarda ışık çizgisi (inşa sürerken)
    if u < 0.999 and deger_t(n["ilerle"], t + 0.05) > u + 1e-4:
        c.set_source_rgba(1, 0.95, 0.8, 0.7)
        c.set_line_width(3)
        xa = KALE["x"] - KALE["w"] / 2
        c.move_to(xa, ytop)
        c.line_to(xa + KALE["w"], ytop)
        c.stroke()


def kucuk_tas(c, x, y, r, rot, a=1.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.move_to(r, 0)
    for i in range(1, 7):
        aa = i / 7 * 2 * math.pi
        rr = r * (0.8 + 0.25 * math.sin(i * 2.7))
        c.line_to(math.cos(aa) * rr, math.sin(aa) * rr * 0.8)
    c.close_path()
    c.set_source_rgba(0.50, 0.52, 0.60, a)
    c.fill_preserve()
    c.set_source_rgba(0.88, 0.90, 0.96, a)
    c.set_line_width(2.5)
    c.stroke()
    c.restore()


def atis_konum(at, t):
    """atış: {t, s(süre), x0,y0,x1,y1, r, yay, kaybol?, sek?:[sure,x2,y2]} -> (x,y,durum)"""
    t0, s = at["t"], at["s"]
    if t < t0:
        return None
    if t < t0 + s:
        u = (t - t0) / s
        x = lerp(at["x0"], at["x1"], u)
        y = lerp(at["y0"], at["y1"], u) - at.get("yay", 260) * 4 * u * (1 - u)
        return x, y, "ucus", u
    sek = at.get("sek")
    if sek:
        if t < t0 + s + sek[0]:
            u = (t - t0 - s) / sek[0]
            x = lerp(at["x1"], sek[1], u)
            y = lerp(at["y1"], sek[2], u) - 220 * 4 * u * (1 - u)
            return x, y, "ucus", u
        return None
    if at.get("carp"):
        return None
    if at.get("kaybol") is not None and t >= at["kaybol"]:
        return None
    return at["x1"], at["y1"], "yerde", 1.0


def atis_ciz(c, ep, t):
    for at in ep.get("atislar", []):
        k = atis_konum(at, t)
        r = at.get("r", 16)
        if k is None:
            # çarpma kıvılcımı
            tc = at["t"] + at["s"]
            if at.get("carp") and tc <= t < tc + 0.35:
                u = (t - tc) / 0.35
                c.set_source_rgba(1, 0.95, 0.8, 1 - u)
                c.set_line_width(3)
                for i in range(6):
                    aa = i / 6 * 2 * math.pi + 0.3
                    c.move_to(at["x1"] + math.cos(aa) * 10 * (1 + 3 * u), at["y1"] + math.sin(aa) * 10 * (1 + 3 * u))
                    c.line_to(at["x1"] + math.cos(aa) * 22 * (1 + 3 * u), at["y1"] + math.sin(aa) * 22 * (1 + 3 * u))
                    c.stroke()
            continue
        x, y, durum, u = k
        if durum == "ucus":
            kucuk_tas(c, x, y, r, (t - at["t"]) * 9)
        else:
            a = 1.0
            if at.get("kaybol") is not None:
                a = 1 - ease((t - (at["kaybol"] - 0.25)) / 0.25)
            kucuk_tas(c, x, y - r * 0.7, r, at["x1"] * 0.1, a)


def kalabalik_ciz(c, ep, t):
    k = ep.get("kalabalik")
    if not k:
        return
    vucut = tuple(k.get("vucut", (0.36, 0.37, 0.43)))
    for i, (x, olc) in enumerate(k["kisiler"]):
        s = olc * 1.45
        # atış animasyonu: bu kişinin en yakın atışı
        pz = poz_dur(t + i)
        yuz = "kizgin"
        firl = [a["t"] for a in ep.get("atislar", []) if a.get("kim") == i]
        for ta in firl:
            d = t - ta
            if -0.45 <= d < 0:          # geri çekme
                w = ease((d + 0.45) / 0.45)
                pz = poz_taban(torso=lerp(4, -8, w), ua_f=lerp(-8, 200, w), fa_f=lerp(10, 230, w), ua_b=-30, fa_b=-20)
            elif 0 <= d < 0.5:          # fırlatma
                w = ease(d / 0.18) * (1 - ease((d - 0.25) / 0.25))
                pz = poz_taban(torso=lerp(4, 16, w), ua_f=lerp(-8, 95, w), fa_f=lerp(10, 80, w), ua_b=-30, fa_b=-20)
        rot = 0.0
        if t >= k.get("sok", 999):
            yuz = "sasirmis"
            w = ease((t - k["sok"]) / 0.5)
            pz = poz_taban(torso=-4 * w, ua_f=lerp(-8, 30, w), fa_f=lerp(10, -40, w), ua_b=lerp(8, -30, w), fa_b=lerp(18, 40, w))
        dus = k.get("dus")
        if dus and dus[0] == i and t >= dus[1]:
            w = ease((t - dus[1]) / 0.45)
            rot = -78 * w
            yuz = "uyku" if w > 0.9 else "sasirmis"
            pz = poz_cok(0)
        arka = olc < 0.65
        vc = tuple(v * 0.72 for v in vucut) if arka else vucut
        kisi(c, x, ZEMIN - (38 if arka else 0), s, pz, yuz=yuz, skarf=(0.24, 0.25, 0.30), yon=1, vucut=vc, rot=rot)


def gunes_ciz(c, ep, t, n):
    a = ease((t - n["t"]) / 1.6)
    if a <= 0:
        return
    x, y = n["x"], n["y"]
    g = cairo.RadialGradient(x, y, 0, x, y, 760)
    g.add_color_stop_rgba(0, 1.0, 0.86, 0.55, 0.85 * a)
    g.add_color_stop_rgba(0.18, 1.0, 0.70, 0.35, 0.45 * a)
    g.add_color_stop_rgba(1, 0.6, 0.25, 0.10, 0.0)
    c.set_source(g)
    c.rectangle(0, 0, W, ZEMIN)
    c.fill()
    c.set_source_rgba(1, 0.93, 0.75, a)
    c.arc(x, y + (1 - a) * 80, 110, 0, 2 * math.pi)
    c.fill()


def isik_ciz(c, ep, t):
    for x, t0, t1 in ep.get("isik", []):
        a = ease((t - t0) / 0.6) * (1 - ease((t - t1) / 0.6))
        if a <= 0:
            continue
        g = cairo.LinearGradient(0, 380, 0, ZEMIN + 40)
        g.add_color_stop_rgba(0, 1, 0.95, 0.85, 0.34 * a)
        g.add_color_stop_rgba(1, 1, 0.95, 0.85, 0.05 * a)
        c.set_source(g)
        c.move_to(x - 40, 380)
        c.line_to(x + 40, 380)
        c.line_to(x + 330, ZEMIN)
        c.line_to(x - 330, ZEMIN)
        c.close_path()
        c.fill()
        c.set_source_rgba(1, 0.95, 0.85, a)
        c.rectangle(x - 46, 372, 92, 10)
        c.fill()


# ------------------------------------------------------------------ katmanlı kompozisyon (arka plan)
# ep["katman"] = [{tur: yildiz|ay|dag|sehir|agac, derinlik: 0(uzak)..1(yakın), y: taban, ciz: [t0,t1], kayma: px/sn, tohum}]
# Uzaktan yakına çizilir; uzak katmanlar daha açık/sisli, yakın katmanlar simsiyah siluet. Çizgi açılışı: kenar
# çizgisi uzunluğu boyunca "çizilir" (dash kaydırma), siluet dolgusu ardından belirir.
import random as _rnd

_KG = {}


def _dolgu(d):
    return (0.075 - 0.062 * d, 0.095 - 0.078 * d, 0.16 - 0.13 * d)


def _kenar(d):
    return (0.40 + 0.30 * d, 0.46 + 0.29 * d, 0.64 + 0.26 * d)


def _kayma_x(k, t):
    return -k.get("kayma", 0) * t


def _katman_geo(k, ep):
    key = id(k)
    if key in _KG:
        return _KG[key]
    r = _rnd.Random(k.get("tohum", 1))
    pad = abs(k.get("kayma", 0)) * ep["sure"] + 160
    x0, x1 = -pad, W + pad
    g = {"x0": x0, "x1": x1}
    tur = k["tur"]
    if tur == "dag":
        amp = k.get("amp", 150)
        f = [r.uniform(110, 170), r.uniform(50, 80), r.uniform(22, 36)]
        ph = [r.uniform(0, 6.28) for _ in range(3)]
        pts = []
        x = x0
        while x <= x1:
            v = 0.5 * math.sin(x / f[0] + ph[0]) + 0.3 * math.sin(x / f[1] + ph[1]) + 0.2 * math.sin(x / f[2] + ph[2])
            pts.append((x, k["y"] - amp * (0.55 + 0.45 * v)))
            x += 14
        g["pts"] = pts
    elif tur == "sehir":
        b = []
        x = x0
        while x < x1:
            w = r.uniform(54, 118)
            h = r.uniform(k.get("hmin", 110), k.get("hmax", 380))
            pen = [(wx, wy) for wx in range(int(x + 12), int(x + w - 10), 22) for wy in range(int(k["y"] - h + 22), int(k["y"] - 14), 30)
                   if r.random() < 0.22]
            b.append({"x": x, "w": w, "h": h, "pen": [(a, c_, r.random(), r.uniform(0.5, 1.0)) for a, c_ in pen]})
            x += w + r.uniform(0, 10)
        g["b"] = b
    elif tur == "yildiz":
        g["y"] = [(r.uniform(0, W), r.uniform(k.get("y0", 120), k.get("y1", 900)), r.uniform(1.2, 3.2), r.uniform(0, 6.28)) for _ in range(k.get("n", 70))]
    _KG[key] = g
    return g


def _agac(c, x, y, ang, uz, kal, g, r):
    """çıplak ağaç: g (0..1) büyüme; dallar seviye seviye uzar."""
    if kal <= 0 or uz < 6:
        return
    lv = 6 - kal
    gr = max(0.0, min(1.0, g * 7 - lv))
    if gr <= 0:
        return
    x2 = x + math.sin(ang) * uz * gr
    y2 = y - math.cos(ang) * uz * gr
    c.set_line_width(max(2.0, kal * 3.2))
    c.move_to(x, y)
    c.line_to(x2, y2)
    c.stroke()
    if gr < 1:
        return
    n = 2 if kal > 2 else r.choice((2, 3))
    for i in range(n):
        da = r.uniform(0.35, 0.8) * (1 if i % 2 else -1) + r.uniform(-0.12, 0.12)
        _agac(c, x2, y2, ang + da, uz * r.uniform(0.66, 0.78), kal - 1, g, r)


def katman_ciz(c, ep, t):
    for k in sorted(ep.get("katman", []), key=lambda z: z["derinlik"]):
        d = k["derinlik"]
        t0, t1 = k.get("ciz", [0, 1.5])
        u = max(0.0, min(1.0, (t - t0) / max(1e-6, t1 - t0)))
        if u <= 0:
            continue
        ue = ease(u)
        ox = _kayma_x(k, t)
        tur = k["tur"]
        c.save()
        c.translate(ox, 0)
        if tur == "dag":
            g = _katman_geo(k, ep)
            pts = g["pts"]
            L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
            # siluet dolgusu (kenar çizildikten sonra belirir)
            fa = max(0.0, (ue - 0.45) / 0.55)
            if fa > 0:
                c.move_to(pts[0][0], ZEMIN)
                for px, py in pts:
                    c.line_to(px, py)
                c.line_to(pts[-1][0], ZEMIN)
                c.close_path()
                c.set_source_rgba(*_dolgu(d), fa)
                c.fill()
                # taban sisi
                hz = cairo.LinearGradient(0, k["y"] - k.get("amp", 150), 0, k["y"] + 40)
                hz.add_color_stop_rgba(0, 0.45, 0.55, 0.8, 0)
                hz.add_color_stop_rgba(1, 0.45, 0.55, 0.8, 0.10 * (1 - d) * fa)
                c.set_source(hz)
                c.rectangle(g["x0"], k["y"] - k.get("amp", 150), g["x1"] - g["x0"], k.get("amp", 150) + 40)
                c.fill()
            c.set_dash([L, L], L * (1 - ue))
            c.set_line_width(3.0 + 2.0 * d)
            c.move_to(*pts[0])
            for px, py in pts[1:]:
                c.line_to(px, py)
            c.set_source_rgba(*_kenar(d), 0.85)
            c.stroke()
            c.set_dash([])
        elif tur == "sehir":
            g = _katman_geo(k, ep)
            n = len(g["b"])
            for i, b in enumerate(g["b"]):
                # soldan sağa sırayla yükselir
                bu = max(0.0, min(1.0, ue * (n + 6) / n * 1.0 - (i / n) * 1.0 * 1.0 + 0.0))
                bu = max(0.0, min(1.0, (ue * 1.25 - (i / n) * 0.9) / 0.35))
                if bu <= 0:
                    continue
                h = b["h"] * ease(bu)
                x, w, y = b["x"], b["w"], k["y"]
                c.rectangle(x, y - h, w, h)
                c.set_source_rgba(*_dolgu(d), 1)
                c.fill_preserve()
                c.set_source_rgba(*_kenar(d), 0.55)
                c.set_line_width(2.5)
                c.stroke()
                if bu >= 1:
                    for wx, wy, ph, br in b["pen"]:
                        a = br * (0.55 + 0.45 * math.sin(t * 0.9 + ph * 12)) * min(1.0, (ue - 0.6) / 0.4)
                        if a > 0:
                            c.set_source_rgba(1.0, 0.82, 0.5, 0.75 * a)
                            c.rectangle(wx, wy, 7, 11)
                            c.fill()
        elif tur == "yildiz":
            g = _katman_geo(k, ep)
            for x, y, rr, ph in g["y"]:
                a = ue * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 1.6 + ph)))
                c.set_source_rgba(0.85, 0.9, 1.0, 0.8 * a)
                c.arc(x, y, rr, 0, 2 * math.pi)
                c.fill()
        elif tur == "ay":
            x, y, r_ = k["x"], k["y"], k.get("r", 100)
            gl = cairo.RadialGradient(x, y, r_ * 0.7, x, y, r_ * 4.2)
            gl.add_color_stop_rgba(0, 0.75, 0.85, 1.0, 0.30 * ue)
            gl.add_color_stop_rgba(1, 0.75, 0.85, 1.0, 0.0)
            c.set_source(gl)
            c.arc(x, y, r_ * 4.2, 0, 2 * math.pi)
            c.fill()
            if ue > 0.55:
                fa = (ue - 0.55) / 0.45
                c.set_source_rgba(0.93, 0.96, 1.0, 0.92 * fa)
                c.arc(x, y, r_, 0, 2 * math.pi)
                c.fill()
                # krater lekeleri
                for dx, dy, rr in ((-0.3, -0.2, 0.22), (0.25, 0.25, 0.3), (0.1, -0.45, 0.14)):
                    c.set_source_rgba(0.72, 0.78, 0.9, 0.5 * fa)
                    c.arc(x + dx * r_, y + dy * r_, rr * r_, 0, 2 * math.pi)
                    c.fill()
            c.set_source_rgba(1, 1, 1, 0.95)
            c.set_line_width(5)
            c.arc(x, y, r_, -math.pi / 2, -math.pi / 2 + 2 * math.pi * ue)
            c.stroke()
        elif tur == "agac":
            c.set_source_rgba(*_dolgu(d), 1)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            for j, ax in enumerate(k["x"]):
                r = _rnd.Random(k.get("tohum", 1) * 31 + j)
                c.set_source_rgba(*_dolgu(d), 1)
                _agac(c, ax, k["y"] + 30, r.uniform(-0.08, 0.08), k.get("uz", 200), 6, ue, r)
        c.restore()


def kor_ciz(c, ep, t):
    """ön plan: bulanık, büyük, hızlı süzülen ateşböcekleri/toz (en yakın katman, figürün önünde)."""
    n = ep.get("kor", 0)
    if not n:
        return
    r = _rnd.Random(77)
    a_in = ease(t / 2.0)
    for i in range(n):
        bx, by = r.uniform(0, W), r.uniform(500, 1500)
        hz = r.uniform(20, 70)
        rr = r.uniform(4, 11)
        ph = r.uniform(0, 6.28)
        x = (bx - hz * t * 0.6 + 40 * math.sin(t * 0.7 + ph)) % (W + 200) - 100
        y = by - 14 * t * (0.4 + (i % 3) * 0.3) + 26 * math.sin(t * 0.9 + ph * 2)
        y = 500 + (y - 500) % 1000
        a = a_in * (0.25 + 0.4 * (0.5 + 0.5 * math.sin(t * 1.8 + ph)))
        gl = cairo.RadialGradient(x, y, 0, x, y, rr * 3.2)
        gl.add_color_stop_rgba(0, 1.0, 0.92, 0.65, 0.9 * a)
        gl.add_color_stop_rgba(1, 1.0, 0.92, 0.65, 0.0)
        c.set_source(gl)
        c.arc(x, y, rr * 3.2, 0, 2 * math.pi)
        c.fill()


_EP = [None]


def sahne(c, ep, t):
    _EP[0] = ep
    isik_ciz(c, ep, t)
    konum = {}
    for ad, o in ep["oyuncular"].items():
        konum[ad] = uret_konum(o, t)
    nesne_ciz(c, ep, t, konum)
    kalabalik_ciz(c, ep, t)
    for ad, o in ep["oyuncular"].items():
        g = o.get("gor", [0, 999])
        if not (g[0] <= t < g[1]):
            continue
        bel = o.get("belir")  # [t0, t1]: ışıkla çizilerek (aşağıdan yukarı) belirir
        if bel and t < bel[1]:
            u = max(0.0, min(1.0, (t - bel[0]) / max(1e-6, bel[1] - bel[0])))
            if u <= 0:
                continue
            ts, tc = yeni()
            xx, yy = oyuncu_ciz(tc, ad, o, t)
            ye = (yy + 40) - 470 * ease(u)
            c.save()
            c.rectangle(0, ye, W, H)
            c.clip()
            c.set_source_surface(ts, 0, 0)
            c.paint()
            c.restore()
            c.set_source_rgba(1, 1, 1, 0.9)
            c.set_line_width(4)
            c.move_to(xx - 90, ye)
            c.line_to(xx + 90, ye)
            c.stroke()
            lg = cairo.LinearGradient(0, ye - 26, 0, ye + 2)
            lg.add_color_stop_rgba(0, 1, 1, 1, 0)
            lg.add_color_stop_rgba(1, 0.7, 0.85, 1, 0.10)
            c.set_source(lg)
            c.rectangle(xx - 90, ye - 26, 180, 28)
            c.fill()
        else:
            oyuncu_ciz(c, ad, o, t)
    atis_ciz(c, ep, t)


def uret_konum(o, t):
    p, u = _iz_bul(o["iz"], t)
    yuru = p[2] in ("yuru", "kos", "it")
    return (lerp(p[3], p[4], u if yuru else ease(u)), p[8] if len(p) > 8 else ZEMIN)


_VIG = None


def vinyet():
    global _VIG
    if _VIG is None:
        import numpy as np
        y, x = np.mgrid[0:H, 0:W].astype("float32")
        r = ((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.47) / (H * 0.62)) ** 2
        _VIG = (1.0 - 0.55 * np.clip(r, 0, 1) ** 1.3).astype("float32")[:, :, None]
    return _VIG


def tema_arka(c, ep, t):
    """ep["tema"]: "neon" (synthwave) | "mavi" (mavi baskı). Katmanların yerine geçer."""
    tm = ep.get("tema")
    if tm == "neon":
        g = cairo.LinearGradient(0, 0, 0, ZEMIN)
        g.add_color_stop_rgb(0, 0.03, 0.0, 0.10)
        g.add_color_stop_rgb(0.55, 0.30, 0.02, 0.38)
        g.add_color_stop_rgb(1, 0.85, 0.12, 0.45)
        c.set_source(g)
        c.rectangle(0, 0, W, ZEMIN)
        c.fill()
        # yıldızlar
        import random
        rg = random.Random(5)
        for i in range(70):
            x, y = rg.uniform(0, W), rg.uniform(120, 760)
            a = 0.35 + 0.45 * abs(math.sin(t * 1.3 + i))
            c.set_source_rgba(1, 1, 1, a * min(1, t / 1.0))
            c.arc(x, y, rg.uniform(1.2, 2.6), 0, 6.3)
            c.fill()
        # güneş (yatay dilimli)
        sy = ZEMIN - 330 + 14 * math.sin(t * 0.6)
        ap = ease(t / 1.6)
        c.save()
        c.arc(W / 2, sy, 300 * ap, 0, 6.3)
        c.clip()
        g = cairo.LinearGradient(0, sy - 300, 0, sy + 300)
        g.add_color_stop_rgb(0, 1.0, 0.85, 0.15)
        g.add_color_stop_rgb(0.5, 1.0, 0.30, 0.45)
        g.add_color_stop_rgb(1, 0.75, 0.05, 0.75)
        c.set_source(g)
        c.paint()
        c.set_operator(cairo.OPERATOR_CLEAR)
        for k in range(9):
            yy = sy + 20 + k * 30 + (t * 14) % 30
            c.rectangle(0, yy, W, 3 + k * 2.2)
            c.fill()
        c.restore()
        # zemin: koyu + perspektif ızgara
        c.set_source_rgb(0.04, 0.0, 0.10)
        c.rectangle(0, ZEMIN, W, H - ZEMIN)
        c.fill()
        c.set_line_width(3)
        hy = ZEMIN
        for i in range(-14, 15):
            c.set_source_rgba(0.1, 0.9, 1.0, 0.75)
            c.move_to(W / 2 + i * 38, hy)
            c.line_to(W / 2 + i * 260, H)
            c.stroke()
        for k in range(10):
            u = ((k + (t * 0.55) % 1.0) / 10.0)
            y = hy + (H - hy) * u * u
            c.set_source_rgba(0.1, 0.9, 1.0, 0.25 + 0.6 * u)
            c.move_to(0, y)
            c.line_to(W, y)
            c.stroke()
    elif tm == "mavi":
        c.set_source_rgb(0.035, 0.16, 0.40)
        c.paint()
        a = ease(t / 1.2)
        for step, lw, al in ((45, 1.0, 0.13), (225, 2.0, 0.26)):
            c.set_source_rgba(0.75, 0.88, 1.0, al * a)
            c.set_line_width(lw)
            for x in range(0, W + 1, step):
                c.move_to(x, 0); c.line_to(x, H); c.stroke()
            for y in range(0, H + 1, step):
                c.move_to(0, y); c.line_to(W, y); c.stroke()
        # çerçeve + künye
        c.set_source_rgba(0.85, 0.93, 1.0, 0.8 * a)
        c.set_line_width(3)
        c.rectangle(40, 60, W - 80, H - 120)
        c.stroke()
        metin(c, "PROJE: KİM HAKLI?   ÖLÇEK 1:1", W - 330, H - 84, 22, (0.85, 0.93, 1.0), aralik=3, alpha=0.8 * a)
        # zemin çizgisi + ölçü okları
        c.set_source_rgba(1, 1, 1, 0.9 * a)
        c.set_line_width(3)
        c.move_to(80, ZEMIN); c.line_to(W - 80, ZEMIN); c.stroke()
        for xx in (200, 880):
            c.set_line_width(2)
            c.set_source_rgba(0.85, 0.93, 1.0, 0.7 * a)
            c.move_to(xx, ZEMIN + 40); c.line_to(xx, ZEMIN + 110); c.stroke()
        c.set_source_rgba(0.85, 0.93, 1.0, 0.7 * a)
        c.move_to(200, ZEMIN + 90); c.line_to(880, ZEMIN + 90); c.stroke()
        metin(c, "%d MM" % int(680 + 8 * math.sin(t)), 540, ZEMIN + 80, 24, (0.85, 0.93, 1.0), aralik=3, alpha=0.8 * a)


def dunya(ep, t):
    """sahne + zemin yansıması (yazısız); kamera bunu kaydırıp yakınlaştırır."""
    sf, c = yeni()
    c.set_source_rgb(*SIYAH)
    c.paint()
    tema_arka(c, ep, t)
    if ep.get("katman"):
        katman_ciz(c, ep, t)
    ss, sc = yeni()
    sahne(sc, ep, t)
    c.set_source_surface(ss, 0, 0)
    c.paint()
    kor_ciz(c, ep, t)
    if ep.get("tema") == "mavi":
        pass
    elif not ep.get("su_y"):
        c.save()
        c.rectangle(0, ZEMIN, W, H - ZEMIN)
        c.clip()
        c.translate(0, 2 * ZEMIN)
        c.scale(1, -1)
        c.set_source_surface(ss, 0, 0)
        g = cairo.LinearGradient(0, ZEMIN, 0, ZEMIN - 420)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.32)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
        c.mask(g)
        c.restore()
        g = cairo.LinearGradient(0, 0, W, 0)
        for k, a in ((0, 0), (0.5, 0.35), (1, 0)):
            g.add_color_stop_rgba(k, 1, 1, 1, a)
        c.set_source(g)
        c.rectangle(80, ZEMIN, W - 160, 2)
        c.fill()
    else:
        su(c, t, ep["su_y"])
    return sf


def kamera(ep, t):
    """(zoom, dx, dy): yavaş yaklaşma + olaylarda sarsıntı. ep["kamera"] = [[t0,t1,zoom0,zoom1,odak_x],...]"""
    z, ox = 1.0, W / 2
    for t0, t1, z0, z1, fx in ep.get("kamera", [[0, ep["sure"], 1.0, 1.07, W / 2]]):
        if t0 <= t <= t1:
            u = ease((t - t0) / max(1e-6, t1 - t0))
            z, ox = lerp(z0, z1, u), fx
        elif t > t1:
            z, ox = z1, fx
    dx = dy = 0.0
    for t0, gen, sure in ep.get("sarsinti", []):
        if t0 <= t < t0 + sure:
            u = (t - t0) / sure
            a = gen * (1 - u) ** 2
            dx += a * math.sin(t * 95)
            dy += a * math.cos(t * 83)
    return z, dx, dy, ox


def kare_ciz(ep, t, son_islem=True):
    import numpy as np
    sf, c = yeni()
    c.set_source_rgb(*SIYAH)
    c.paint()
    z, dx, dy, ox = kamera(ep, t)
    d = dunya(ep, t)
    c.save()
    # odak noktası: yatayda ilgilenilen x, düşeyde zemine yakın
    fy = ZEMIN - 380
    c.translate(W / 2 + dx, H / 2 + dy)
    c.scale(z, z)
    c.translate(-(W / 2 + (ox - W / 2) * (1 - 1 / z) * 0.0), -H / 2)
    c.set_source_surface(d, 0, 0)
    c.paint()
    c.restore()
    ust_yazi(c, ep, t)
    metin(c, ep.get("handle", "@kim.hakli.tr"), W / 2, 1830, 26, (0.35, 0.36, 0.40), aralik=4)
    ep.setdefault("son", None)
    if ep["son"]:
        uret.kapanis(c, ep, t)
    if son_islem:
        sf.flush()
        a = np.frombuffer(sf.get_data(), np.uint8).reshape(H, W, 4)
        f = a[:, :, :3].astype(np.float32)
        tm = ep.get("tema")
        if tm == "mavi":
            f *= 0.55 + 0.45 * vinyet()
        else:
            f *= vinyet()
        if tm == "neon":
            import cv2
            sm = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            bl = cv2.GaussianBlur(np.clip(sm - 90, 0, 255), (0, 0), 7)
            bl2 = cv2.GaussianBlur(np.clip(sm - 60, 0, 255), (0, 0), 22)
            glow = cv2.resize(bl * 0.9 + bl2 * 0.8, (W, H), interpolation=cv2.INTER_LINEAR)
            f = f + glow
        # ince film greni (her karede farklı)
        rg = np.random.default_rng(int(t * 1000) + 11)
        gr = rg.normal(0, 2.0 if tm == "mavi" else 4.0, (H // 2, W // 2, 1)).astype(np.float32)
        f += np.repeat(np.repeat(gr, 2, 0), 2, 1)
        # açılış/kapanış kararması + olay flaşı
        k = min(1.0, t / 0.5) * min(1.0, (ep["sure"] - t) / 0.5)
        fl = 0.0
        for t0, gen in ep.get("flas", []):
            if t0 <= t < t0 + 0.35:
                fl = max(fl, gen * (1 - (t - t0) / 0.35) ** 2)
        f = f * k + 255 * fl
        a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
    return sf


def olaylar(ep):
    o = list(ep.get("efekt", []))
    o.append((0.2, "pop"))
    if ep.get("son"):
        o.append((ep["son"]["t"], "whoosh"))
        for i in range(len(ep["son"]["satirlar"])):
            o.append((ep["son"]["t"] + 0.5 + i * 0.7, "pop"))
        o.append((ep["son"]["t"] + 0.5 + len(ep["son"]["satirlar"]) * 0.7 + 0.9, "ding"))
    return [tuple(x) for x in o]


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    if "--onizleme" in sys.argv:
        kare_ciz(ep, float(sys.argv[sys.argv.index("--onizleme") + 1])).write_to_png(out)
        return
    wav = out.rsplit(".", 1)[0] + ".wav"
    if ep.get("ses4"):
        _, lu, tp = ses4.uret(wav, ep["sure"], [tuple(x) for x in ep.get("sfx", [])], dict(ep["ses4"]))
        print(f"ses: {lu:.1f} LUFS, tepe {tp:.1f} dBTP", flush=True)
    elif ep.get("ses3"):
        _, lu, tp = ses3.uret(wav, ep["sure"], [tuple(x) for x in ep.get("sfx", [])], dict(ep["ses3"]))
        print(f"ses: {lu:.1f} LUFS, tepe {tp:.1f} dBTP", flush=True)
    elif ep.get("ses2"):
        sec = dict(ep["ses2"])
        _, lu, tp = ses2.uret(wav, ep["sure"], [tuple(x) for x in ep.get("sfx", [])], sec)
        print(f"ses: {lu:.1f} LUFS, tepe {tp:.1f} dBTP", flush=True)
    else:
        kses.uret(wav, ep["sure"], olaylar(ep), ep.get("muzik", {"bpm": 70, "minor": True}))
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
