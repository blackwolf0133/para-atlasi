"""KİM HAKLI? — "iki kader, tek ekran" çizim motoru (saf Python + pycairo, ücretsiz).
Çöp adam figürleri, iki şeritli (üst A / alt B) sahne, sayaçlar, kapanış sözü. 1080x1920, 9:16.
Yazı tipi: Poppins Bold (OFL, fonts/ klasöründe; Actions'ta ~/.fonts'a kopyalanır)."""
import math
import subprocess

import cairo

W, H = 1080, 1920
FONT = "Poppins"

BG1 = (0.055, 0.075, 0.13)
BG2 = (0.11, 0.07, 0.19)
KOYU = (0.04, 0.05, 0.09)
BEYAZ = (0.95, 0.96, 0.98)
ALTIN = (1.0, 0.78, 0.25)
RENK_A = (1.0, 0.36, 0.30)    # kırmızı-turuncu
RENK_B = (0.24, 0.62, 1.0)    # mavi


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def kisitla(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def yeni(w=W, h=H):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(sf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    return sf, c


def sayi_yaz(n):
    """12400 -> 12.400 (Türkçe binlik ayracı)."""
    return f"{int(round(n)):,}".replace(",", ".")


# ------------------------------------------------------------------ yazı
def _font(c, boyut):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(boyut)


def olc(c, s, boyut, aralik=0.0):
    _font(c, boyut)
    if not aralik:
        e = c.text_extents(s)
        return e.x_advance
    return sum(c.text_extents(ch).x_advance + aralik for ch in s) - aralik


def metin(c, s, x, y, boyut, col=BEYAZ, hizala="orta", aralik=0.0, alpha=1.0, golge=0.0, kontur=None):
    """x,y taban çizgisi. hizala: orta | sol | sag."""
    _font(c, boyut)
    gen = olc(c, s, boyut, aralik)
    bx = x - gen / 2 if hizala == "orta" else (x - gen if hizala == "sag" else x)
    if golge:
        c.set_source_rgba(0, 0, 0, 0.45 * alpha)
        _yaz_ham(c, s, bx + golge, y + golge, aralik)
    if kontur:
        c.set_source_rgba(*kontur, alpha)
        c.set_line_width(boyut * 0.14)
        c.save()
        c.move_to(bx, y)
        if aralik:
            xx = bx
            for ch in s:
                c.move_to(xx, y)
                c.text_path(ch)
                xx += c.text_extents(ch).x_advance + aralik
        else:
            c.text_path(s)
        c.stroke()
        c.restore()
    c.set_source_rgba(*col, alpha)
    _yaz_ham(c, s, bx, y, aralik)
    return gen


def _yaz_ham(c, s, x, y, aralik):
    if not aralik:
        c.move_to(x, y)
        c.show_text(s)
        return
    for ch in s:
        c.move_to(x, y)
        c.show_text(ch)
        x += c.text_extents(ch).x_advance + aralik


def yuvarlak_dikdortgen(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def etiket(c, s, x, y, renk, boyut=34, alpha=1.0, olcek=1.0):
    """Köşeli renkli rozet; x,y sol-üst."""
    c.save()
    c.translate(x, y)
    c.scale(olcek, olcek)
    gen = olc(c, s, boyut, 3) + 44
    yuvarlak_dikdortgen(c, 0, 0, gen, boyut + 30, 14)
    c.set_source_rgba(*renk, alpha)
    c.fill()
    metin(c, s, gen / 2, boyut + 11, boyut, KOYU, aralik=3, alpha=alpha)
    c.restore()
    return gen * olcek


# ------------------------------------------------------------------ çöp adam
GOVDE = dict(sin=58, uyluk=58, torso=92, ust_kol=50, on_kol=46, bas=31)


def _nokta(p, uz, a):
    """Aşağıdan (a=0) ileri (+x) doğru derece cinsinden açıyla uzat."""
    r = math.radians(a)
    return (p[0] + uz * math.sin(r), p[1] + uz * math.cos(r))


def _cizgi(c, pts, w, col, kontur=KOYU):
    c.set_source_rgb(*kontur)
    c.set_line_width(w + 8)
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)
    c.stroke()
    c.set_source_rgb(*col)
    c.set_line_width(w)
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)
    c.stroke()


def poz_taban(**kw):
    p = dict(torso=4, ua_f=-8, fa_f=10, ua_b=8, fa_b=18, th_f=6, sh_f=0, th_b=-6, sh_b=-4,
             kalca=108.0, bas=0.0)
    p.update(kw)
    return p


def kisi(c, x, yg, s, p, yuz="duz", skarf=RENK_A, yon=1, vucut=BEYAZ, rot=0.0, tepe=0.0):
    """x: ayak ortası, yg: zemin y. p: poz sözlüğü. rot: zemin etrafında dönüş (derece)."""
    c.save()
    c.translate(x, yg - tepe * s)
    c.scale(yon * s, s)
    c.rotate(math.radians(rot))
    G = GOVDE
    kalca = (0.0, -p["kalca"])
    # omuz
    tr = math.radians(p["torso"])
    omuz = (kalca[0] + G["torso"] * math.sin(tr), kalca[1] - G["torso"] * math.cos(tr))
    lw = 15

    def bacak(th, sh):
        diz = _nokta(kalca, G["uyluk"], th)
        ayak = _nokta(diz, G["sin"], sh)
        return [kalca, diz, ayak]

    def kol(ua, fa):
        dirsek = _nokta(omuz, G["ust_kol"], ua)
        el = _nokta(dirsek, G["on_kol"], fa)
        return [omuz, dirsek, el]

    _cizgi(c, kol(p["ua_b"], p["fa_b"]), lw - 2, tuple(v * 0.78 for v in vucut))
    _cizgi(c, bacak(p["th_b"], p["sh_b"]), lw, tuple(v * 0.78 for v in vucut))
    _cizgi(c, [kalca, omuz], lw + 2, vucut)
    _cizgi(c, bacak(p["th_f"], p["sh_f"]), lw, vucut)
    # ayakkabı
    for th, sh, k in ((p["th_b"], p["sh_b"], .78), (p["th_f"], p["sh_f"], 1.0)):
        ay = bacak(th, sh)[2]
        c.set_source_rgb(*skarf)
        c.save()
        c.translate(ay[0] + 7, ay[1] - 2)
        c.scale(1.5, 0.7)
        c.arc(0, 0, 9, 0, 2 * math.pi)
        c.restore()
        c.fill()
    # kafa
    hr = G["bas"]
    bx = omuz[0] + 14 * math.sin(tr) + math.sin(math.radians(p["bas"])) * 6
    by = omuz[1] - hr - 10 + abs(p["bas"]) * 0.12
    # eşarp
    c.set_source_rgb(*KOYU)
    c.set_line_width(lw + 12)
    c.move_to(omuz[0] - 10, omuz[1] + 2)
    c.line_to(omuz[0] + 10, omuz[1] + 2)
    c.stroke()
    c.set_source_rgb(*skarf)
    c.set_line_width(lw + 4)
    c.move_to(omuz[0] - 9, omuz[1] + 2)
    c.line_to(omuz[0] + 9, omuz[1] + 2)
    c.stroke()
    c.set_source_rgb(*KOYU)
    c.arc(bx, by, hr + 4, 0, 2 * math.pi)
    c.fill()
    c.set_source_rgb(*vucut)
    c.arc(bx, by, hr, 0, 2 * math.pi)
    c.fill()
    _yuz(c, bx, by, hr, yuz)
    _cizgi(c, kol(p["ua_f"], p["fa_f"]), lw - 2, vucut)
    c.restore()
    return (x, yg, s)


def _yuz(c, x, y, r, tur):
    c.set_source_rgb(*KOYU)
    gx = r * 0.38
    gy = y - r * 0.12
    if tur in ("uyku",):
        for dx in (gx - 2, gx + 14):
            c.set_line_width(4)
            c.move_to(x + dx - 6, gy)
            c.line_to(x + dx + 6, gy)
            c.stroke()
    else:
        for dx in (gx - 4, gx + r * 0.52):
            c.arc(x + dx, gy, 4.6, 0, 2 * math.pi)
            c.fill()
    c.set_line_width(4.5)
    mx, my = x + gx + 6, y + r * 0.42
    if tur == "gulumse" or tur == "sevinc":
        c.arc(mx, my - 4, 11, math.radians(15), math.radians(165))
        c.stroke()
        if tur == "sevinc":
            c.arc(mx, my - 2, 8, 0, math.pi)
            c.fill()
    elif tur == "uzgun":
        c.arc(mx, my + 9, 10, math.radians(200), math.radians(340))
        c.stroke()
    elif tur == "sasirmis" or tur == "agiz":
        c.arc(mx, my + 2, 6.5, 0, 2 * math.pi)
        c.stroke()
    elif tur == "kizgin":
        c.move_to(mx - 9, my + 3)
        c.line_to(mx + 9, my + 3)
        c.stroke()
        for dx, d in ((gx - 4, -1), (gx + r * 0.52, 1)):
            c.move_to(x + dx - 9 * d, gy - 15 + 5 * d)
            c.line_to(x + dx + 9 * d, gy - 15 - 5 * d)
            c.stroke()
    elif tur == "dusunuyor":
        c.move_to(mx - 6, my + 3)
        c.line_to(mx + 8, my)
        c.stroke()
        c.move_to(x + gx + r * 0.52 - 9, gy - 16)
        c.line_to(x + gx + r * 0.52 + 9, gy - 20)
        c.stroke()
    elif tur == "uyku":
        c.arc(mx, my + 2, 4, 0, 2 * math.pi)
        c.stroke()
    else:
        c.move_to(mx - 7, my + 2)
        c.line_to(mx + 7, my + 2)
        c.stroke()


# ------------------------------------------------------------------ pozlar
def poz_yuru(t, hiz=2.3, egim=6, genlik=1.0):
    ph = t * hiz * math.pi * 2 / 1.0 * 0.5
    sn, cs = math.sin(ph), math.cos(ph)
    th_f = 30 * sn * genlik
    th_b = -30 * sn * genlik
    sh_f = th_f - 38 * max(0.0, cs) * genlik
    sh_b = th_b - 38 * max(0.0, -cs) * genlik
    ua_f = -32 * sn * genlik
    ua_b = 32 * sn * genlik
    return poz_taban(torso=egim, th_f=th_f, sh_f=sh_f, th_b=th_b, sh_b=sh_b,
                     ua_f=ua_f, fa_f=ua_f + 30, ua_b=ua_b, fa_b=ua_b + 30,
                     kalca=106 - 3 * abs(cs))


def poz_kos(t):
    p = poz_yuru(t, hiz=3.4, egim=18, genlik=1.5)
    p["kalca"] -= 4
    return p


def poz_it(t):
    ph = t * 4.0
    sn = math.sin(ph)
    return poz_taban(torso=30, th_f=48 + 8 * sn, sh_f=24 + 8 * sn, th_b=-26, sh_b=-34,
                     ua_f=78, fa_f=84, ua_b=70, fa_b=78, kalca=96)


def poz_dur(t):
    n = math.sin(t * 2.2) * 1.5
    return poz_taban(torso=2 + n * .4, ua_f=-6 + n, fa_f=8, ua_b=6 - n, fa_b=14, kalca=109)


def poz_otur(t, bas_egik=0.0, el_cene=False):
    """Tabure üstünde oturma (tabure yüksekliği 66)."""
    sn = math.sin(t * 2.0)
    p = poz_taban(torso=6, th_f=84, sh_f=4, th_b=78, sh_b=-2, kalca=66 + 0,
                  ua_f=40, fa_f=118 if el_cene else 70, ua_b=22, fa_b=40, bas=bas_egik)
    if el_cene:
        p["ua_f"] = 62
        p["fa_f"] = 188
    p["torso"] = 6 + sn * 0.8
    return p


def poz_sev(t):
    z = math.sin(t * 9)
    return poz_taban(torso=-2, ua_f=140 + 8 * z, fa_f=152 + 8 * z, ua_b=-140 - 8 * z, fa_b=-152 - 8 * z,
                     th_f=8, sh_f=2, th_b=-8, sh_b=-6, kalca=108)


def poz_cok(t):
    return poz_taban(torso=-4, ua_f=-4, fa_f=4, ua_b=4, fa_b=10, th_f=4, sh_f=0, th_b=-4, sh_b=-2, kalca=100)


# ------------------------------------------------------------------ sahne parçaları
def zemin_cizgisi(c, x0, x1, y, renk, kayma=0.0):
    c.set_source_rgba(*renk, .9)
    c.set_line_width(6)
    c.move_to(x0, y)
    c.line_to(x1, y)
    c.stroke()
    c.set_source_rgba(*renk, .35)
    c.set_line_width(4)
    k = kayma % 60
    x = x0 + 20 - k
    while x < x1 - 20:
        if x > x0 + 6:
            c.move_to(x, y + 22)
            c.line_to(x + 22, y + 22)
            c.stroke()
        x += 60


def bayrak(c, x, y, renk, dalga=0.0, boyut=1.0, parilti=0.0):
    c.save()
    c.translate(x, y)
    c.scale(boyut, boyut)
    c.set_source_rgb(*KOYU)
    c.set_line_width(14)
    c.move_to(0, 0)
    c.line_to(0, -230)
    c.stroke()
    c.set_source_rgb(0.9, 0.9, 0.92)
    c.set_line_width(6)
    c.move_to(0, 0)
    c.line_to(0, -230)
    c.stroke()
    if parilti > 0:
        for i in range(10):
            a = i / 10 * 2 * math.pi + dalga
            c.set_source_rgba(*ALTIN, parilti * .8)
            c.arc(math.cos(a) * 80, -170 + math.sin(a) * 80, 4 + 3 * math.sin(a * 3 + dalga), 0, 2 * math.pi)
            c.fill()
    c.move_to(4, -228)
    for i in range(1, 9):
        c.line_to(4 + i * 9, -228 + math.sin(dalga * 3 + i * .7) * 4)
    for i in range(8, 0, -1):
        c.line_to(4 + i * 9, -228 + 66 + math.sin(dalga * 3 + i * .7) * 4)
    c.line_to(4, -162)
    c.close_path()
    c.set_source_rgb(*renk)
    c.fill_preserve()
    c.set_source_rgb(*KOYU)
    c.set_line_width(5)
    c.stroke()
    c.restore()


def tas(c, x, y, r, dondur=0.0, renk=(0.55, 0.57, 0.64)):
    """Zemine oturan kaya; y zemin."""
    c.save()
    c.translate(x, y - r * 0.95)
    c.rotate(dondur)
    c.move_to(-r, r * .4)
    for i in range(11):
        a = math.pi + i / 10 * math.pi
        rr = r * (1 + 0.07 * math.sin(i * 2.3))
        c.line_to(math.cos(a) * rr, math.sin(a) * rr * 0.95)
    c.line_to(r, r * .4)
    c.line_to(r * .8, r * .95)
    c.line_to(-r * .8, r * .95)
    c.close_path()
    c.set_source_rgb(*renk)
    c.fill_preserve()
    c.set_source_rgb(*KOYU)
    c.set_line_width(7)
    c.stroke()
    c.set_source_rgba(1, 1, 1, .16)
    c.arc(-r * .3, -r * .35, r * .3, 0, 2 * math.pi)
    c.fill()
    c.restore()


def tabure(c, x, y, renk=(0.5, 0.36, 0.25)):
    c.set_source_rgb(*KOYU)
    c.set_line_width(20)
    for dx in (-30, 30):
        c.move_to(x + dx, y - 62)
        c.line_to(x + dx, y)
        c.stroke()
    c.move_to(x - 44, y - 62)
    c.line_to(x + 44, y - 62)
    c.set_line_width(22)
    c.stroke()
    c.set_source_rgb(*renk)
    c.set_line_width(12)
    c.move_to(x - 44, y - 62)
    c.line_to(x + 44, y - 62)
    c.stroke()
    c.set_line_width(8)
    for dx in (-30, 30):
        c.move_to(x + dx, y - 56)
        c.line_to(x + dx, y)
        c.stroke()


def masa(c, x, y, w=150):
    c.set_source_rgb(*KOYU)
    c.set_line_width(16)
    c.move_to(x - w / 2, y - 98)
    c.line_to(x + w / 2, y - 98)
    c.stroke()
    for dx in (-w / 2 + 14, w / 2 - 14):
        c.move_to(x + dx, y - 98)
        c.line_to(x + dx, y)
        c.stroke()
    c.set_source_rgb(0.55, 0.40, 0.27)
    c.set_line_width(9)
    c.move_to(x - w / 2, y - 98)
    c.line_to(x + w / 2, y - 98)
    c.stroke()


def dusunce(c, x, y, s, t, alpha=1.0, boyut=34):
    """Düşünce balonu: (x,y) kafanın sağında, küçük baloncuklar sağa-yukarı, büyük balon yanda."""
    pop = ease(t / 0.25) if t < 0.25 else 1.0
    if pop <= 0:
        return
    c.save()
    c.translate(x, y)
    c.scale(pop, pop)
    for rr, dx, dy in ((8, 14, -8), (13, 40, -30)):
        c.set_source_rgba(*KOYU, alpha)
        c.arc(dx, dy, rr + 4, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgba(1, 1, 1, alpha)
        c.arc(dx, dy, rr, 0, 2 * math.pi)
        c.fill()
    gen = max(150, olc(c, s, boyut) + 50)
    bx, by = 62, -100
    if x + bx + gen > 990:  # panel sağına taşmasın: balonu kafanın üstüne/soluna kaydır
        bx = max(-gen + 40, 990 - x - gen)
        by = -150
    yuvarlak_dikdortgen(c, bx, by, gen, 76, 38)
    c.set_source_rgba(*KOYU, alpha)
    c.set_line_width(8)
    c.stroke_preserve()
    c.set_source_rgba(1, 1, 1, alpha)
    c.fill()
    metin(c, s, bx + gen / 2, by + 50, boyut, KOYU, alpha=alpha)
    c.restore()


def bozuk_para(c, x, y, r, a=1.0):
    c.set_source_rgba(*KOYU, a)
    c.arc(x, y, r + 4, 0, 2 * math.pi)
    c.fill()
    c.set_source_rgba(*ALTIN, a)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()
    c.set_source_rgba(1, 0.92, 0.6, a)
    c.arc(x, y, r * .68, 0, 2 * math.pi)
    c.set_line_width(max(2, r * .12))
    c.stroke()


def para_yigini(c, x, y, miktar, max_kat=14, r=24):
    """miktar 0..1: üst üste dizilmiş madeni paralar (zemin y)."""
    n = int(round(miktar * max_kat))
    for i in range(n):
        yy = y - i * 9 - 8
        c.set_source_rgb(*KOYU)
        c.save()
        c.translate(x, yy)
        c.scale(1, 0.38)
        c.arc(0, 0, r + 4, 0, 2 * math.pi)
        c.restore()
        c.fill()
        c.set_source_rgb(*ALTIN if i % 2 == 0 else (0.95, 0.68, 0.18))
        c.save()
        c.translate(x, yy)
        c.scale(1, 0.38)
        c.arc(0, 0, r, 0, 2 * math.pi)
        c.restore()
        c.fill()


def yildizlar(c, x0, y0, w, h, t, tohum=1):
    import random
    rr = random.Random(tohum)
    for _ in range(26):
        x = x0 + rr.random() * w
        y = y0 + rr.random() * h * 0.6
        a = 0.25 + 0.25 * math.sin(t * 2 + rr.random() * 6)
        c.set_source_rgba(1, 1, 1, a)
        c.arc(x, y, 1.6 + rr.random() * 1.6, 0, 2 * math.pi)
        c.fill()


class Video:
    def __init__(self, yol, fps=30, ses=None, w=W, h=H):
        self.w, self.h, self.fps = w, h, fps
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
        if ses:
            cmd += ["-i", ses]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(fps)]
        if ses:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-movflags", "+faststart", yol]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def kare(self, sf):
        sf.flush()
        self.p.stdin.write(bytes(sf.get_data()))

    def bitir(self):
        self.p.stdin.close()
        self.p.wait()
