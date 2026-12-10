"""YouTube Shorts yükleme (Data API v3, resumable upload). Sadece requests gerekir.

Ortam: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Hiçbiri yoksa sessizce atlanır.
Not: Doğrulanmamış (denetlenmemiş) API projelerinde Google videoyu 'özel' kilitler; YT_GIZLILIK=public olsa da.
Kullanım: python youtube.py <bolum_id> <video.mp4>
"""
import json
import os
import sys

import requests

import daily

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


def access_token():
    r = requests.post(TOKEN_URL, data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Token alınamadı: {r.status_code} {r.text[:300]}")
    return r.json()["access_token"]


def baslik_aciklama(ep):
    baslik = f"{ep['title']} #Shorts"
    if len(baslik) > 100:
        baslik = ep["title"][: 90].rstrip() + " #Shorts"
    etiket = [h for h in ep.get("hashtags", [])][:2] + ["#çöpadam", "#Shorts"]
    ac = f"{ep['caption']}\n\nBunu görmesi gereken birine gönder 📩\n\n{daily.AI_NOTE}\n\n" + " ".join(dict.fromkeys(etiket))
    return baslik, ac


def yukle(ep, path):
    baslik, ac = baslik_aciklama(ep)
    meta = {
        "snippet": {"title": baslik, "description": ac, "categoryId": "24",
                    "tags": [h.lstrip("#") for h in ep.get("hashtags", [])][:8] + ["shorts", "çöp adam"]},
        "status": {"privacyStatus": os.environ.get("YT_GIZLILIK", "public"), "selfDeclaredMadeForKids": False},
    }
    h = {"Authorization": f"Bearer {access_token()}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(os.path.getsize(path))}
    r = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers=h, data=json.dumps(meta), timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Yükleme başlatılamadı: {r.status_code} {r.text[:400]}")
    with open(path, "rb") as fh:
        r2 = requests.put(r.headers["Location"], data=fh, headers={"Content-Type": "video/mp4"}, timeout=600)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"Yükleme hatası: {r2.status_code} {r2.text[:400]}")
    vid = r2.json()["id"]
    return vid


def main():
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("YouTube anahtarları tanımlı değil, atlanıyor.")
        return
    eid, path = sys.argv[1], sys.argv[2]
    _, ep = daily.find(eid)
    vid = yukle(ep, path)
    print(f"YouTube'a yüklendi: https://www.youtube.com/shorts/{vid}")


if __name__ == "__main__":
    main()
