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


def sahne(c, ep, t):
    isik_ciz(c, ep, t)
    konum = {}
    for ad, o in ep["oyuncular"].items():
        konum[ad] = uret_konum(o, t)
    nesne_ciz(c, ep, t, konum)
    for ad, o in ep["oyuncular"].items():
        g = o.get("gor", [0, 999])
        if g[0] <= t < g[1]:
            oyuncu_ciz(c, ad, o, t)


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


def dunya(ep, t):
    """sahne + zemin yansıması (yazısız); kamera bunu kaydırıp yakınlaştırır."""
    sf, c = yeni()
    c.set_source_rgb(*SIYAH)
    c.paint()
    ss, sc = yeni()
    sahne(sc, ep, t)
    c.set_source_surface(ss, 0, 0)
    c.paint()
    if not ep.get("su_y"):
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
        f *= vinyet()
        # ince film greni (her karede farklı)
        rg = np.random.default_rng(int(t * 1000) + 11)
        gr = rg.normal(0, 4.0, (H // 2, W // 2, 1)).astype(np.float32)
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
    if ep.get("ses2"):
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
