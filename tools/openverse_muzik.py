"""Openverse (api.openverse.org) üzerinden telifsiz müzik adayı indirir.
Yalnızca TİCARİ kullanıma ve DEĞİŞTİRMEYE izin veren lisanslar (CC0, PDM, CC BY, CC BY-SA). Her dosyanın künyesi
(eser, sahibi, lisans, kaynak sayfa, hazır atıf satırı) kunye.json'a yazılır; CC BY/BY-SA eserlerde atıf ZORUNLU.

  python tools/openverse_muzik.py "romantic piano" --adet 6 --min 30 --max 240 --cikis muzik_aday
"""
import argparse
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/audio/"
UA = {"User-Agent": "kim-hakli-muzik/1.0 (github.com/blackwolf0133)"}


def ara(sorgu, sayfa=1, boyut=20):   # anonim istekte en çok 20 (fazlası 401 verir)
    q = {"q": sorgu, "license_type": "commercial,modification", "category": "music",
         "page_size": boyut, "page": sayfa}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sorgu")
    ap.add_argument("--adet", type=int, default=6)
    ap.add_argument("--min", type=float, default=30)
    ap.add_argument("--max", type=float, default=240)
    ap.add_argument("--cikis", default="muzik_aday")
    ap.add_argument("--sozlu", dest="enstrumantal", action="store_false", help="sözlü şarkıları da al")
    a = ap.parse_args()
    os.makedirs(a.cikis, exist_ok=True)
    kunye, n = [], 0
    for sayfa in (1, 2, 3, 4):
        try:
            res = ara(a.sorgu, sayfa)
        except Exception as e:                       # noqa: BLE001
            print("::warning::arama hatası", e)
            break
        for r in res.get("results", []):
            if n >= a.adet:
                break
            sure = (r.get("duration") or 0) / 1000
            lis = (r.get("license") or "").lower()
            if not (a.min <= sure <= a.max) or lis not in ("cc0", "pdm", "by", "by-sa"):
                continue
            url = r.get("url")
            if not url:
                continue
            uz = (r.get("filetype") or os.path.splitext(urllib.parse.urlparse(url).path)[1].lstrip(".") or "mp3").lower()
            uz = {"mp32": "mp3", "mpeg": "mp3"}.get(uz, uz)
            etk = " ".join(t.get("name", "") for t in (r.get("tags") or [])).lower()
            if a.enstrumantal and any(k in etk for k in ("vocal", "vocals", "singer", "song", "voice", "rap", "lyrics")) \
                    and "instrumental" not in etk:
                continue
            ad = f"{n + 1:02d}_" + re.sub(r"[^a-z0-9]+", "_", (r.get("title") or "parca").lower())[:40].strip("_") + "." + uz
            try:
                req = urllib.request.Request(url, headers=UA)
                data = urllib.request.urlopen(req, timeout=120).read()
            except Exception as e:                   # noqa: BLE001
                print("  indirilemedi:", r.get("title"), e)
                continue
            if len(data) < 50_000:
                continue
            open(os.path.join(a.cikis, ad), "wb").write(data)
            k = {"dosya": ad, "eser": r.get("title"), "sahibi": r.get("creator"), "lisans": lis,
                 "lisans_surum": r.get("license_version"), "lisans_url": r.get("license_url"), "sure_sn": round(sure, 1),
                 "kaynak": r.get("source"), "sayfa": r.get("foreign_landing_url"), "atif": r.get("attribution"),
                 "etiketler": [t.get("name") for t in (r.get("tags") or [])][:12]}
            kunye.append(k)
            n += 1
            print(f"  {ad}  {sure:.0f} sn  {lis}  {r.get('creator')}  ({r.get('source')})")
        if n >= a.adet:
            break
    json.dump({"sorgu": a.sorgu, "parcalar": kunye}, open(os.path.join(a.cikis, "kunye.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{n} parça indirildi -> {a.cikis}")


if __name__ == "__main__":
    main()
