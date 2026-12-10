"""Instagram müzik kütüphanesinde arama (yalnız okur, paylaşmaz). SORGULAR="nostalji|90lar|..." AUDIO_TYPE=music"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import publisher

tip = os.environ.get("AUDIO_TYPE", "music") or "music"
sorgular = [s.strip() for s in os.environ.get("SORGULAR", "").split("|")] or [""]
tum = {}
for q in sorgular:
    try:
        d = publisher.search_audio(q or None, tip)
    except publisher.PublishError as e:
        print(f"[{q or 'TREND'}] HATA: {e}")
        continue
    print(f"\n=== [{q or 'TREND'}] {len(d)} sonuç")
    for x in d:
        sn = round((x.get("duration_in_ms") or 0) / 1000)
        print(f"  {x.get('audio_id')} | {x.get('title')} – {x.get('display_artist') or x.get('ig_username')} | {sn} sn"
              f" | {x.get('on_platform_audio_preview_link', '')}")
        tum[str(x.get("audio_id"))] = {"audio_id": str(x.get("audio_id")), "title": x.get("title"),
                                       "artist": x.get("display_artist") or x.get("ig_username"), "sorgu": q}
print("=====SESLER_BASLA=====")
print(json.dumps(list(tum.values()), ensure_ascii=False))
print("=====SESLER_BITTI=====")
