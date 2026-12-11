# Kim Haklı? senaryo formatı (8 Aralık 2026)

Her bölüm `episodes/<id>_<slug>.json`; id 3 haneli ve artan (101, 102 ...). Dosya adı ASCII.
Süre 25-27 sn: 0-2.6 kanca, 2.8-14.5 sayaç + iki şerit, 14.5-18 final değerleri, 18.4+ kapanış sözü ve CTA.

## Alanlar
- `id`, `title`, `caption` (kanca + durum; soru sorma, A/B yok — sonuna "birine gönder" satırını ve etiketleri robot ekler), `hashtags` (4-5 KONUYA ÖZEL etiket; #keşfet #reels #viral gibi genelleri robot ekler).
- `kanca`: 2 kısa satır (ekranda ilk 2.6 sn). Herkesin kendini bulacağı an: "Aynı maaşla / başladılar."
- `sure`: 26-27. `sayac`: `{"etiket":"GÜN|YAŞ|AY|YIL|DENEME","bas":..,"son":..,"t":[2.8,14.5]}`.
- `A`, `B` (iki şerit): `ad` (BÜYÜK HARF, ≤ 14 harf), `parca` (zaman dilimleri), `deger` (şerit altı sayaç), isteğe `engeller`, `kutla`, `para_yigini`.
- `parca` öğesi: `{"t":[t0,t1],"poz":..,"p":[p0,p1],"yuz":..,"balon":".."}`. p = yoldaki konum 0..1 (1 = bayrak).
  Pozlar: `dur`, `yuru`, `kos`, `it` (kayayı iter), `dus` (düşer, kalkar), `dusun` (tabure + düşünce, balon kullan), `otur`, `cok` (çökmüş ayakta), `sev` (kutlama, p=1).
  Yüzler: `duz`, `gulumse`, `sevinc`, `uzgun`, `kizgin`, `sasirmis`, `dusunuyor`.
  `balon`: ≤ 22 karakter, parça 3 sn'den uzunsa. Parçalar t'de kesintisiz birbirine eklenmeli (0'dan 30'a).
- `deger`: `{"etiket":"BAKİYE","on":"₺","son":"%","anahtar":[[t,değer],...],"maks":..}`; para yığını için `para_yigini:true` + `maks`.
- `engeller`: `[[p, kaybolma_t, görünme_t]]` yoldaki kaya (görünme_t isteğe bağlı).
- `alt`: `[[t0,t1,"metin"]]` alt yazı; satır kırmak için `|`. En fazla 28 karakter/satır.
- `son`: `{"t":18.4,"satirlar":[[["metin ","n"]],[["vurgu.","a"]],...]}`; her satır parça listesi `[metin, renk]`, renk `n` beyaz, `a` kırmızı (A), `b` mavi (B), `g` altın. 3-4 satır, satır ≤ 16 harf. A vurgusu kırmızı, B vurgusu mavi.

## İçerik kuralları
- Aynı başlangıç, iki farklı tutum: A genelde kaybeden/yanlış gidenin, B yol alanın tutumu; ama bazen A kazansın (çeşitlilik) ve bazen cevap net olmasın, yorum gelsin.
- Konular: para/birikim, iş/kariyer, aile/ebeveynlik, ilişkiler, alışkanlıklar, kaynana-gelin, patron-çalışan, düşünen-yapan.
- Tartışmalı siyaset, din, sağlık tavsiyesi, kişi/marka adı yok. Finansal tavsiye vermiyoruz: genel benzetme.
- Söz tek cümle, sade, akılda kalır. Sayılar gerçekçi ve görünür biçimde artar/azalır.
- Her yeni bölümde bir önceki 5 bölümden farklı tema ve farklı poz dizisi seç.

## Müzik (10 Aralık)
Her bölüme `"duygu"` alanı yaz: `sevgi` | `duygusal` | `motivasyon` | `dusunceli`. Paylaşımda bu duyguya uygun Instagram kütüphane müziği eklenir (kanal/ig_ses.json, dönüşümlü). Alan yoksa başlık/etiketten tahmin edilir.

## Tarzlar
- Varsayılan: iki şeritli "iki kader" (kader/uret.py).
- `"stil": "gece"`: tek sahne, siyah zemin, yansıma, daktilo üst yazı (kader/sahne.py; örnek episodes/112). Sırada iki tarz dönüşümlü olsun.

## "gece" tarzı: katmanlı arka plan + çizgi açılışı (11 Aralık, ZORUNLU)

Kullanıcı kararı: bundan sonraki TÜM "gece" bölümleri katmanlı kompozisyon ve çizgi açılışıyla yapılır (örnek: episodes/114_karanlikta_yuru.json).

- `"katman": [...]` uzaktan yakına (`derinlik` 0..1) sırasıyla: `yildiz`, `ay` (x,y,r), `dag` (y, amp), `sehir` (y, hmin, hmax), `agac` (x listesi, y, uz). Her katmanın `ciz: [t0,t1]` açılış süresi (çizgi çizilir gibi belirir), `kayma` px/sn (yavaş yatay kayma = derinlik), `tohum` vardır.
- `"kor": 16` ön planda bulanık ateşböcekleri.
- Oyuncuda `"belir": [t0,t1]` ile figür aşağıdan yukarı ışık çizgisiyle belirir.
- Konuya göre katman seç: yürüme/umut -> ay+şehir+dağ; yalnızlık -> yıldız+dağ+ağaç; hepsi ZEMIN çizgisinin (y=1230) üstünde kalsın, üst yazı (y 290-420) boş kalsın.
- Ses: ses2 müziği artık yumuşak uzun akorlarla çalar (sekizlik piyano arpeji "dit dit" gibi itici bulunduğu için kaldırıldı). Adım sesleri -16 dB civarı, `like_twinkle` gibi tiz tıngırtıları arka plana koyma.
