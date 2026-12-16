"""KİM HAKLI? - günlük otomasyon (8 Aralık 2026 yeni format): "iki kader, tek ekran". Üstte A, altta B çöp adam,
sayaç, kapanış sözü, sonda "birine gönder" çağrısı. Video kader/uret.py ile kodla çizilir (yapay zekâ görsel yok).
Eski hukuk/dava formatı arsiv_hukuk/ klasöründe. Paylaşım saati: kanal/slotlar.txt (her sabah 06:45)."""
import argparse
import datetime as dt
import saat_kapisi
import glob
import json
import re
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "state", "posted.json")
AI_NOTE = "Animasyon yapay zekâ ile üretildi. Anlatılanlar genel bir benzetmedir; finansal ya da hukuki tavsiye değildir."


import time as _t
_SURECIN_BASI = _t.time()

def today_tr():
    return (dt.datetime.utcnow() + dt.timedelta(hours=3)).date().isoformat()


def set_output(key, val):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"{key}={val}\n")
    print(f"{key}={val}")


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding="utf-8"))
    return {"posted": []}


def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def queue():
    st = load_state()
    done = {p["id"] for p in st["posted"]} | set(st.get("atlanan", []))
    eps = []
    for path in sorted(glob.glob(os.path.join(ROOT, "episodes", "[0-9]*.json"))):
        ep = json.load(open(path, encoding="utf-8"))
        if ep["id"] not in done and not ep.get("skip"):
            eps.append((os.path.relpath(path, ROOT), ep))
    eps.sort(key=lambda x: 0 if x[1].get("oncelik") else 1)  # "oncelik": true olan öne geçer (sıralama kararlı)
    return eps


def find(eid):
    for path in glob.glob(os.path.join(ROOT, "episodes", f"{eid}_*.json")):
        return path, json.load(open(path, encoding="utf-8"))
    sys.exit(f"bölüm yok: {eid}")


def ready_ids():
    return set(os.environ.get("READY", "").split())


OZEL_SLOT = "21:00"  # yabancı sesli videolar: yalnız bu vakitte, "slot": "21:00" alanlı bölümler


def cmd_status(_):
    q = queue()
    print(f"Sırada {len(q)} bölüm var.")
    for path, ep in q[:10]:
        print(f"  {ep['id']}  {ep['title']}")
    if len(q) < 5:
        print("::warning::Sırada 5'ten az bölüm kaldı - yeni senaryolar eklenmeli!")


def cmd_pick_prepare(_):
    forced = os.environ.get("FORCE_ID", "").split()
    if forced:
        path, ep = find(forced[0])
        set_output("id", ep["id"])
        set_output("path", os.path.relpath(path, ROOT))
        set_output("rest", " ".join(forced[1:]))
        return
    ready = ready_ids()
    if saat_kapisi.slotlar() == [OZEL_SLOT]:  # yalnız 21:00 kaldı: sadece 21:00 videoları hazırlanır
        for path, ep in queue():
            if ep.get("slot") == OZEL_SLOT and ep["id"] not in ready:
                set_output("id", ep["id"])
                set_output("path", path)
                return
        set_output("id", "")
        return
    ahead = int(os.environ.get("AHEAD", "4"))  # 14 Kasım: günde 3 paylaşım -> 2 günlük stok
    q = queue()
    for path, ep in q:  # 21:00 bölümleri stok sayısına bakılmadan hazırlanır
        if ep.get("slot") == OZEL_SLOT and ep["id"] not in ready:
            set_output("id", ep["id"])
            set_output("path", path)
            return
    q = [x for x in q if x[1].get("slot") != OZEL_SLOT]
    if sum(1 for _, ep in q if ep["id"] in ready) >= ahead:
        print(f"Önceden hazır {ahead} bölüm var, yeni üretim gerekmiyor.")
        set_output("id", "")
        return
    for path, ep in q:
        if ep["id"] not in ready:
            set_output("id", ep["id"])
            set_output("path", path)
            return
    print("::warning::Hazırlanacak bölüm kalmadı!")
    set_output("id", "")


def cmd_pick_publish(_):
    if os.environ.get("FORCE") != "1" and not os.path.exists(os.path.join(ROOT, "assets", "yayinda")):
        print("Kanal henüz yayında değil (assets/yayinda yok).")
        set_output("id", "")
        return
    _git, _slot, _neden = saat_kapisi.karar()
    if not _git:
        print(_neden)
        set_output("id", "")
        return
    ready = ready_ids()
    ozel = _slot == OZEL_SLOT
    q = [x for x in queue() if (x[1].get("slot") == OZEL_SLOT) == ozel]
    if not q and ozel:
        print("21:00 için sırada yabancı video yok.")
        set_output("id", "")
        return
    if not q:
        print("::error::Sırada bölüm yok!")
        sys.exit(1)
    eid = q[0][1]["id"]
    if q[0][1].get("dal"):
        eid = dal_sec(q)
    if eid not in ready:
        print(f"::error::Sıradaki bölüm ({eid}) henüz hazır değil.")
        set_output("id", "")
        sys.exit(1)
    set_output("id", eid)


def kardesler(q, ep):
    """Aynı gecenin dalları (ör. 102A ve 102B): sayısal önek aynı, "dal" alanı dolu."""
    on = re.match(r"\d+", ep["id"]).group(0)
    return [e for _, e in q if e.get("dal") and re.match(r"\d+", e["id"]).group(0) == on]


def dal_sec(q):
    """Önceki paylaşılan bölümün yorumlarındaki A/B oylarına göre bu gecenin dalını seç."""
    ep = q[0][1]
    dallar = {e["dal"]: e["id"] for e in kardesler(q, ep)}
    st = load_state()
    onceki = st["posted"][-1] if st["posted"] else None
    sonuc = None
    if onceki and onceki.get("media_id") and os.environ.get("IG_ACCESS_TOKEN"):
        try:
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            import oy_say
            sonuc = oy_say.oylar(onceki["media_id"])
            print(f"Oylar ({onceki['id']}): A={sonuc['A']} B={sonuc['B']} (toplam yorum {sonuc['toplam_yorum']})")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::Oylar okunamadı: {e}")
    if sonuc and sonuc["A"] != sonuc["B"]:
        harf = "A" if sonuc["A"] > sonuc["B"] else "B"
    else:
        harf = ep.get("varsayilan", "A")
        print(f"Oy yok/berabere: varsayılan dal {harf}")
    if harf not in dallar:
        harf = sorted(dallar)[0]
    secilen = dallar[harf]
    set_output("atlanan", " ".join(v for k, v in dallar.items() if v != secilen))
    set_output("oy", json.dumps(sonuc or {}, ensure_ascii=False))
    print(f"Seçilen dal: {secilen}")
    return secilen


def tr_baslik(s):
    """Türkçe doğru büyük/küçük harf ('TEMİZLENEN' -> 'Temizlenen'); str.title() İ harfini bozar."""
    out = []
    for w in s.split():
        alt = w.replace("İ", "i").replace("I", "ı").lower()
        ilk = alt[0].replace("i", "İ").replace("ı", "I").upper()
        out.append(ilk + alt[1:])
    return " ".join(out)


# Instagram Aralık 2025'ten beri gönderi/Reel başına EN FAZLA 5 etiket kabul ediyor.
# Dağılım: 2 konu etiketi (bölümden) + 2 çöp adam/anime viral etiketi + 1 genel (#keşfet).
STIL_ETIKET = ["#çöpadam", "#animasyon"]
GENEL_ETIKET = []

GENEL_ETIKETLER = {"#keşfet", "#kesfet", "#keşfetteyiz", "#keşfetbeniöneçıkar", "#viral", "#fyp", "#foryou", "#foryoupage", "#explore",
                   "#explorepage", "#reels", "#reel", "#instagood", "#trend"}


def konu_etiketleri(etiketler):
    """Genel (erişime katkısı olmayan) etiketleri at, tekrarları sil, en çok 5 konu etiketi bırak (16 Aralık keşfet kuralları)."""
    out = []
    for h in etiketler:
        if h.lower() in GENEL_ETIKETLER or h.lower() in [x.lower() for x in out]:
            continue
        out.append(h)
    return out[:5]


def etiketler(ep):
    """En çok 5 etiket, tekrarsız: konu(2) + stil(2) + genel(1); eksik kalırsa konu etiketleriyle doldurulur."""
    if ep.get("etiket_sabit"):
        return " ".join(konu_etiketleri(ep.get("hashtags", [])))
    out = []

    def ekle(h):
        if h.lower() not in [x.lower() for x in out]:
            out.append(h)

    konu = list(ep.get("hashtags", []))
    for h in konu[:2] + STIL_ETIKET + GENEL_ETIKET + konu[2:]:
        ekle(h)
    return " ".join(konu_etiketleri(out))


def caption(ep):
    if ep.get("slot") == OZEL_SLOT and not ep.get("hashtags"):  # 21:00 videoları etiketsiz çıkmasın
        ep = {**ep, "hashtags": ['#facts', '#lifelessons', '#motivation', '#mindset', '#stickman'], "etiket_sabit": True}
    ek = "\n\nBunu görmesi gereken birine gönder 👇"
    return f"{ep['caption']}{ek}\n\n{ep.get('not', AI_NOTE)}\n\n{etiketler(ep)}"


def cmd_caption(a):
    print(caption(find(a.id)[1]))



def guvenli_kodla(video_path):
    """14 Kasım: Meta bazen 'Video Transcoding Error' / 2207082 verip videoyu hiç işleyemiyor.
    Videoyu Instagram'ın en sorunsuz kabul ettiği biçime yeniden kodlar (H.264 Main, sabit 30 fps,
    AAC 48 kHz stereo, faststart). ffmpeg yoksa ya da hata olursa None döner."""
    import shutil, subprocess
    if not video_path or not os.path.exists(video_path) or not shutil.which("ffmpeg"):
        return None
    out = os.path.splitext(video_path)[0] + "_guvenli.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video_path,
           "-c:v", "libx264", "-profile:v", "main", "-level", "4.1", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-b:v", "2000k", "-maxrate", "2600k", "-bufsize", "5200k",
           "-r", "30", "-g", "60", "-bf", "0", "-vf", "scale=1080:1920:flags=lanczos,setsar=1",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", out]
    try:
        subprocess.run(cmd, check=True, timeout=600)
        print(f"Video güvenli biçimde yeniden kodlandı: {out}", flush=True)
        return out
    except Exception as e:
        print(f"::warning::Yeniden kodlama olmadı: {e}", flush=True)
        return None


def guvenli_yukle(path, video_url):
    """Yeniden kodlanmış videoyu aynı GitHub sürümüne koyar, herkese açık adresini döndürür (olmazsa None).
    Meta en güvenilir şekilde videoyu adresten çekiyor; doğrudan dosya yükleme bu hesaplarda sık 400 veriyor."""
    import subprocess, time
    m = re.search(r"/releases/download/([^/]+)/([^/?]+)$", video_url or "")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not (m and repo and os.environ.get("GH_TOKEN") and path):
        return None
    tag, ad = m.group(1), os.path.splitext(m.group(2))[0] + "_g.mp4"
    hedef = os.path.join(os.path.dirname(path) or ".", ad)
    try:
        if os.path.abspath(hedef) != os.path.abspath(path):
            import shutil
            shutil.copy(path, hedef)
        subprocess.run(["gh", "release", "upload", tag, hedef, "--clobber", "--repo", repo], check=True, timeout=300)
        url = video_url.rsplit("/", 1)[0] + "/" + ad
        print(f"Yeniden kodlanmış video yüklendi: {url}", flush=True)
        time.sleep(20)
        return url
    except Exception as e:
        print(f"::warning::Yeniden kodlanmış video sürüme konamadı: {e}", flush=True)
        return None


DUYGU_KELIME = {
    "sevgi": ["ilişki", "evlilik", "sevgi", "aşk", "sarıl", "duvar"],
    "duygusal": ["anne", "baba", "ebeveyn", "çocuk", "aile", "yalnız", "bağır", "kaynana"],
    "motivasyon": ["motivasyon", "erteleme", "başla", "yapan", "pes", "deneme", "spor", "hedef", "disiplin"],
    "dusunceli": ["para", "birik", "harca", "gelir", "esnaf", "ticaret", "taksit", "maaş", "satan"],
}


def duygu_bul(ep):
    if ep.get("duygu"):
        return ep["duygu"]
    metin_ = (ep.get("title", "") + " " + " ".join(ep.get("hashtags", []))).lower()
    for d, kel in DUYGU_KELIME.items():
        if any(k in metin_ for k in kel):
            return d
    return "dusunceli"


def ig_ses_sec(ep):
    """kanal/ig_ses.json: videonun duygusuna göre Instagram müzik kütüphanesinden ses (dönüşümlü).
    Bölümde "ig_ses": audio_id ya da "yok" olabilir; "duygu": sevgi|duygusal|motivasyon|dusunceli."""
    try:
        k = json.load(open(os.path.join(ROOT, "kanal", "ig_ses.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not k.get("aktif") or ep.get("ig_ses") == "yok":
        return None
    d = duygu_bul(ep)
    liste = k.get("duygular", {}).get(d) or [x for v in k.get("duygular", {}).values() for x in v]
    if not liste:
        return None
    if ep.get("ig_ses"):
        sec = {"audio_id": ep["ig_ses"], "title": "?"}
    else:
        n = len([x for x in load_state().get("posted", []) if x.get("ig_ses_duygu") == d])
        sec = liste[n % len(liste)]
    return {"audio_id": str(sec["audio_id"]), "audio_volume": int(k.get("audio_volume", 100)),
            "video_volume": int(k.get("video_volume", 0)), "_ad": sec.get("title", "?"), "_duygu": d}


def paylas_tekrarli(publisher, video_path, video_url, caption, deneme=4, audio=None):
    """Meta videoyu arada bir işleyemiyor (ProcessingFailedError / Transcoding Error / 2207082).
    Hata yayınlamadan ÖNCEKİ aşamadaysa yeni bir yükleme kaydıyla tekrar dener:
    1. deneme: asıl video adresten; sonra Instagram'ın en sorunsuz kabul ettiği biçime yeniden kodlanmış video
    (önce adresten, olmazsa dosyadan). media_publish aşamasındaki hatalar tekrar denenmez (çift paylaşım olmasın)."""
    import time
    guvenli, g_url = None, None
    for n in range(deneme):
        path, url = video_path, video_url
        # 14 Kasım: Kayıp 006 asıl haliyle 3 kez reddedildi, yeniden kodlanmış hali adresten hemen geçti.
        # Bu yüzden ilk deneme de yeniden kodlanmış videoyla; 2. deneme asıl video.
        if n != 1:
            if guvenli is None:
                guvenli = guvenli_kodla(video_path) or ""
                if guvenli:
                    g_url = guvenli_yukle(guvenli, video_url)
            if guvenli:
                path = guvenli
                url = g_url if (g_url and n != 2) else None
        try:
            if audio:
                # Instagram sesi yalnız klasik (adresten) yolda kesin uygulanıyor (Bir Zamanlar Biz 8 Aralık dersi)
                u = g_url if (n in (0, 3) and g_url) else video_url
                cfg = {k: v for k, v in audio.items() if not k.startswith("_")}
                return publisher.publish_reel(video_path=None, video_url=u, caption=caption, klasik=True, audio=cfg)
            if n in (0, 3) and g_url:
                # Önce klasik yol: yeniden kodlanmış videoyu Meta adresten indirsin (15 Kasım testinde tek çalışan yol)
                return publisher.publish_reel(video_path=None, video_url=g_url, caption=caption, klasik=True)
            return publisher.publish_reel(video_path=path, video_url=url, caption=caption)
        except publisher.PublishError as e:
            if audio and "media_publish" not in str(e) and ("audio" in str(e).lower() or "517" in str(e)):
                print(f"::warning::Instagram sesi kabul edilmedi, kendi sesimizle devam: {str(e)[:200]}", flush=True)
                audio = None
                continue
            if "media_publish" in str(e) or n == deneme - 1:
                raise
            bekle = 60 * min(n + 1, 2)
            print(f"::warning::Paylaşım denemesi {n + 1} olmadı, {bekle} sn sonra yeni kayıtla tekrar: {str(e)[:200]}",
                  flush=True)
            time.sleep(bekle)

def hikaye_paylas(publisher, video_path, video_url):
    """Reel'den sonra aynı videoyu hikâyeye koyar. Hata olursa sadece uyarı verir:
    Reel zaten paylaşıldı ve kaydı yazıldı, hikâye yüzünden iş akışı ASLA başarısız olmamalı.
    14 Kasım: Instagram bazen videoyu işleyemiyor -> 3 deneme, ama süre bütçeli
    (iş zaman aşımına uğrarsa paylaşım kaydı yazılmaz ve ertesi gün aynı Reel tekrar paylaşılır!)."""
    import time
    if os.environ.get("HIKAYE_KAPALI") == "1":
        print("Hikâye paylaşımı kapalı (HIKAYE_KAPALI=1).")
        return None
    bitis = min(_SURECIN_BASI + 30 * 60, time.time() + 14 * 60)
    for deneme in range(1, 4):
        kalan = bitis - time.time()
        if kalan < 150:
            print(f"::warning::Hikâye için süre kalmadı, atlandı (deneme {deneme}).")
            return None
        try:
            r = publisher.publish_story(video_path=video_path, video_url=video_url,
                                        bekleme=int(min(420, kalan - 30)))
            print(f"Hikâye paylaşıldı: {r['media_id']} (deneme {deneme})")
            return r["media_id"]
        except Exception as e:
            print(f"::warning::Hikâye denemesi {deneme} olmadı (Reel etkilenmedi): {str(e)[:300]}")
            if deneme < 3:
                time.sleep(min(60 * deneme, max(0, bitis - time.time() - 150)))
    return None


def cmd_publish(a):
    import publisher
    _, ep = find(a.id)
    ses = ig_ses_sec(ep)
    if ses:
        print(f"Instagram müziği ({ses['_duygu']}): {ses['_ad']} ({ses['audio_id']})", flush=True)
    res = paylas_tekrarli(publisher, a.video_path, a.video_url, caption(ep), audio=ses)
    st = load_state()
    if ep.get("dal"):
        q = queue()
        st0 = load_state()
        st0.setdefault("atlanan", [])
        for e in kardesler(q, ep):
            if e["id"] != ep["id"] and e["id"] not in st0["atlanan"]:
                st0["atlanan"].append(e["id"])
        save_state(st0)
    st = load_state()
    st["posted"].append({"id": ep["id"], "title": ep["title"], "date": today_tr(), "slot": saat_kapisi.gecerli_slot()[0] or "",
                         "media_id": res["media_id"], "permalink": res.get("permalink"),
                         **({"ig_ses": ses["_ad"], "ig_ses_duygu": ses["_duygu"]} if ses else {})})
    save_state(st)
    print(f"Paylaşıldı: {ep['title']} -> {res.get('permalink')}")
    hid = hikaye_paylas(publisher, a.video_path, a.video_url)
    if hid:
        st = load_state()
        st["posted"][-1]["story_id"] = hid
        save_state(st)


def cmd_check(_):
    import publisher
    me, lim = publisher.check_account()
    print("Hesap:", me.get("username"), "| Paylaşım kotası:", lim)


def cmd_refresh(_):
    import publisher
    if os.environ.get("IG_ACCESS_TOKEN", "").startswith("EAA"):
        print("Bu anahtar türü süresiz, yenileme gerekmez.")
        return
    tok, exp = publisher.refresh_token()
    if not tok:
        print("::error::Token yenilenemedi")
        sys.exit(1)
    print(f"Token yenilendi, {(exp or 0) // 86400} gün geçerli.")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        print(f"::add-mask::{tok}")
        with open(out, "a") as fh:
            fh.write(f"token={tok}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("pick-prepare")
    sub.add_parser("pick-publish")
    p = sub.add_parser("caption"); p.add_argument("id")
    p = sub.add_parser("publish"); p.add_argument("id"); p.add_argument("--video-url"); p.add_argument("--video-path")
    sub.add_parser("check")
    sub.add_parser("refresh-token")
    a = ap.parse_args()
    {"status": cmd_status, "pick-prepare": cmd_pick_prepare, "pick-publish": cmd_pick_publish,
     "caption": cmd_caption, "publish": cmd_publish, "check": cmd_check, "refresh-token": cmd_refresh}[a.cmd](a)
