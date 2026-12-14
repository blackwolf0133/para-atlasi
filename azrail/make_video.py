"""Kullanım: python make_video.py diyalog.json cikti.mp4
Gerekenler: ffmpeg (rubberband filtreli), pip install kokoro-onnx soundfile numpy playwright, playwright install chromium"""
import sys, json, base64, subprocess, tempfile, urllib.request
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')); out_path = sys.argv[2]
if 'sahne' in cfg:   # 902+ sahneli bölümler
    import runpy; runpy.run_path(str(Path(__file__).with_name('make_scene.py')), run_name='__main__'); sys.exit()
models = Path.home() / '.cache' / 'kokoro'; models.mkdir(parents=True, exist_ok=True)
base = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
for name in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
    if not (models / name).exists():
        urllib.request.urlretrieve(base + name, models / (name + '.part')); (models / (name + '.part')).rename(models / name)
tts = Kokoro(str(models / 'kokoro-v1.0.onnx'), str(models / 'voices-v1.0.bin'))

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); t = .5; cues = []; parts = []
    for who, en, tr in cfg['lines']:          # 'm' = adam, 'r' = Azrail
        clip, sr = tts.create(en, voice='am_michael' if who == 'm' else 'bm_george',
                              speed=1.0 if who == 'm' else .9, lang='en-us' if who == 'm' else 'en-gb')
        if who == 'r':
            sf.write(tmp / 'a.wav', clip, sr)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp / 'a.wav'), '-af',
                            'rubberband=pitch=0.8,aecho=0.8:0.7:55:0.25', str(tmp / 'b.wav')], check=True)
            clip, _ = sf.read(tmp / 'b.wav')
        clip = clip * .85 / max(abs(clip).max(), 1e-9)
        parts.append((t, clip, who)); cues.append((t, t + len(clip) / sr + .3, tr, who)); t += len(clip) / sr + .55
    son = cfg.get('son_soz')                 # videonun sonunda takip çağrısı kartı
    kart_bas = t + .5
    dur = round((kart_bas + 3.5 if son else t + 1.2) * 30) / 30; frames = round(dur * 30)
    audio = np.zeros(int(dur * sr)); mouth = {'m': np.zeros(frames), 'r': np.zeros(frames)}
    for start, clip, who in parts:
        i = int(start * sr); audio[i:i + len(clip)] += clip[:len(audio) - i]
        for n in range(int(len(clip) / sr * 30)):
            seg = clip[n * sr // 30:(n + 1) * sr // 30]; mouth[who][int(start * 30) + n] = min(1, np.sqrt(np.mean(seg ** 2)) * 5)
    x = np.arange(len(audio)) / sr
    pad = sum(np.sin(2 * np.pi * f * x) * a for f, a in [(55, .6), (82.4, .4), (110, .25), (130.8, .15)])
    pad *= (.7 + .3 * np.sin(2 * np.pi * x / 6)) * np.minimum(1, np.minimum(x / 1.2, (dur - x) / 1.2))
    sf.write(tmp / 'ses.wav', np.clip(audio + pad * .035, -.98, .98), sr)

    page = (here / 'page.js').read_text(encoding='utf-8')
    for key, val in [('__CUES__', cues), ('__MM__', mouth['m'].round(2).tolist()), ('__RM__', mouth['r'].round(2).tolist()),
                     ('__DUR__', dur), ('__TITLE__', cfg.get('video_basligi') or cfg.get('title', 'FACTS'))]:
        page = page.replace(key, json.dumps(val))
    with sync_playwright() as p:
        browser = p.chromium.launch(); pg = browser.new_page(); pg.evaluate(page)
        if son:
            pg.evaluate('''([S, T0]) => {
              const base = window.draw;
              window.draw = t => {
                const url = base(t); if (t < T0) return url;
                const k = Math.min(1, (t - T0) / .5);
                g.save(); g.globalAlpha = k; g.textAlign = 'center'; g.textBaseline = 'middle';
                g.fillStyle = 'rgba(8,8,12,.9)'; g.fillRect(0, 0, 1080, 1920);
                g.fillStyle = '#f4efe4'; g.font = 'bold 68px Georgia, serif';
                S.satirlar.forEach((l, i) => g.fillText(l, 540, 720 + i * 100, 980));
                let son = 720 + S.satirlar.length * 100;
                if (S.en) { g.fillStyle = '#b9c4cc'; g.font = 'italic 48px Georgia, serif';
                  S.en.forEach((l, i) => g.fillText(l, 540, son + 20 + i * 68, 980)); son += 20 + S.en.length * 68; }
                const y = son + 110;
                g.fillStyle = '#ffe27a'; g.beginPath(); g.roundRect(310, y - 66, 460, 132, 66); g.fill();
                g.fillStyle = '#14100e'; g.font = 'bold 62px "DejaVu Sans", sans-serif'; g.fillText(S.en ? 'TAKİP ET · FOLLOW' : 'TAKİP ET', 540, y + 3, 420);
                g.fillStyle = '#f4efe4'; g.font = '46px "DejaVu Sans", sans-serif'; g.fillText(S.hesap, 540, y + 150);
                g.restore(); return c.toDataURL('image/jpeg', .92);
              };
            }''', [son, kart_bas])
        enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-',
            '-i', str(tmp / 'ses.wav'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out_path], stdin=subprocess.PIPE)
        for n in range(frames):
            enc.stdin.write(base64.b64decode(pg.evaluate('t=>draw(t)', n / 30).split(',')[1]))
        enc.stdin.close(); assert enc.wait() == 0
        browser.close()
print(out_path, dur)
