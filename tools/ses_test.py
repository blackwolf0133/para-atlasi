"""Ses eklemeyi PAYLAŞMADAN dener: sadece Reels kapsayıcısı oluşturur (media_publish ÇAĞRILMAZ; kapsayıcı 24 saatte silinir).
SESLER="id1 id2 ..." VIDEO_URL=herkese açık mp4"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publisher as P

tok = os.environ["IG_ACCESS_TOKEN"]; mode = P.detect_mode(tok); uid = P.resolve_user_id(tok, mode)
base = f"https://graph.facebook.com/{P.API_VERSION}"
url = os.environ["VIDEO_URL"]
for aid in os.environ.get("SESLER", "").split():
    for bicim in ("json", "json_vol"):
        cfg = {"audio_id": aid} if bicim == "json" else {"audio_id": aid, "audio_volume": 100, "video_volume": 0}
        try:
            r = P._request("POST", f"{base}/{uid}/media", {"media_type": "REELS", "video_url": url, "caption": "test",
                                                           "share_to_feed": "false", "audio_configuration": json.dumps(cfg),
                                                           "access_token": tok})
            print(f"{aid} [{bicim}] OK kapsayıcı {r.get('id')}")
        except P.PublishError as e:
            print(f"{aid} [{bicim}] HATA {str(e)[:900]}")
    try:
        m = P._request("GET", f"{base}/{aid}", {"user_id": uid, "access_token": tok})
        print(f"{aid} bilgi: {json.dumps(m, ensure_ascii=False)[:300]}")
    except P.PublishError as e:
        print(f"{aid} bilgi HATA {str(e)[:300]}")
