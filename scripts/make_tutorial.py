"""錄製網站操作教學短片（site/media/tutorial.webm + 封面 tutorial-poster.jpg）。
需先啟動本機網站（python -m http.server 8765 --directory site），再執行：python -I scripts/make_tutorial.py
用 Playwright 開瀏覽器實際操作網站，畫面上加字幕與游標圓點。
"""
import pathlib, shutil, time, sys, subprocess, wave, json
from playwright.sync_api import sync_playwright
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "media"; OUT.mkdir(parents=True, exist_ok=True)
TMP = ROOT / "data" / "inbox" / "video_tmp"; shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(parents=True)
URL = "http://localhost:8765/"
W, H = 1280, 720
LINES = [
    "歡迎來到台灣選舉觀測站。打開網站，先看總覽：賴清德的連任機率，以及決定勝負的三個關鍵。",
    "點任一個對決情境，下方的縣市地圖會跟著切換。",
    "在地方版圖，可以用選單選縣市，或直接點地圖，再切換不同圖層。",
    "點任一個鄉鎮市區，就能看到各級選舉的政黨比例和候選人姓名。",
    "切換分頁，可以看里長、各里得票和政黨票。點任一個里，就能看所有候選人在這個里的得票。",
    "立委、議員、政黨票和原住民選區都有地圖，點選區就能看各里得票。",
    "右上角可以看使用說明、切換深色模式，或把網站下載成App；左側目錄可以快速跳到各章節。",
    "資料每天自動更新，歡迎多加利用。",
]
def tts(text, path):
    ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          "$s.SelectVoice('Microsoft Hanhan Desktop'); $s.Rate = 1; "
          "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono); "
          f"$s.SetOutputToWaveFile('{path}', $f); $s.Speak([Console]::In.ReadToEnd()); $s.Dispose()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=text.encode("utf-8"), check=True)
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()
CLIPS = []
for i, line in enumerate(LINES):
    f = TMP / f"n{i}.wav"; CLIPS.append((f, tts(line, f)))
print("narration seconds", round(sum(d for _, d in CLIPS), 1))
MARKS = []

OVERLAY = """
(() => {
  if (document.getElementById('tut-cap')) return;
  const cap = document.createElement('div'); cap.id = 'tut-cap';
  cap.style.cssText = 'position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;background:rgba(20,20,24,.88);color:#fff;font:600 26px/1.4 "Noto Sans TC","Microsoft JhengHei",sans-serif;padding:12px 26px;border-radius:14px;max-width:86%;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.25);transition:opacity .3s';
  document.body.appendChild(cap);
  const dot = document.createElement('div'); dot.id = 'tut-dot';
  dot.style.cssText = 'position:fixed;left:-50px;top:-50px;width:28px;height:28px;border-radius:50%;background:rgba(180,87,43,.35);border:3px solid #b4572b;z-index:99998;pointer-events:none;transition:left .6s ease,top .6s ease,transform .15s';
  document.body.appendChild(dot);
})();
"""
STEP = {"i": -1, "t": 0}
def step(page, text):
    """進入下一段旁白：先補足上一段旁白的長度，再記錄這段的開始時間。"""
    if STEP["i"] >= 0:
        left = CLIPS[STEP["i"]][1] + 0.5 - (time.time() - STEP["t"])
        if left > 0: time.sleep(left)
    STEP["i"] += 1; STEP["t"] = time.time()
    MARKS.append(STEP["t"] - T0)
    cap(page, text)
def cap(page, text):
    page.evaluate("t => { const c = document.getElementById('tut-cap'); c.style.opacity = 0; setTimeout(() => { c.textContent = t; c.style.opacity = 1; }, 250); }", text)
    time.sleep(0.6)
def point(page, sel, click=True, pause=1.0):
    el = page.locator(sel).first
    el.scroll_into_view_if_needed()
    b = el.bounding_box()
    if not b: return
    x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
    page.evaluate("([x, y]) => { const d = document.getElementById('tut-dot'); d.style.left = (x - 14) + 'px'; d.style.top = (y - 14) + 'px'; }", [x, y])
    time.sleep(0.8)
    if click:
        page.evaluate("() => { const d = document.getElementById('tut-dot'); d.style.transform = 'scale(.7)'; setTimeout(() => d.style.transform = '', 150); }")
        page.mouse.click(x, y)
    time.sleep(pause)
def scroll_to(page, sel, offset=-70):
    page.evaluate("([s, o]) => { const e = document.querySelector(s); window.scrollTo({ top: e.getBoundingClientRect().top + scrollY + o, behavior: 'smooth' }); }", [sel, offset])
    time.sleep(1.3)

with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    ctx = br.new_context(viewport={"width": W, "height": H}, record_video_dir=str(TMP), record_video_size={"width": W, "height": H}, device_scale_factor=1)
    page = ctx.new_page()
    T0 = time.time()
    page.add_init_script("localStorage.setItem('theme','light')")
    page.goto(URL); page.wait_for_load_state("networkidle"); time.sleep(1.2)
    page.evaluate(OVERLAY)
    step(page, "① 打開網站先看「總覽」：連任機率與勝負三關鍵"); time.sleep(2.2)
    page.screenshot(path=str(OUT / "tutorial-poster.png"))
    scroll_to(page, "#keys3"); time.sleep(2.0)
    scroll_to(page, "#forecast"); step(page, "② 點任一個對決情境，下方地圖會跟著切換"); time.sleep(0.6)
    point(page, "#matchups .mu:nth-child(2)", pause=1.6)
    scroll_to(page, "#map"); step(page, "③ 地方版圖：選縣市（或直接點地圖），切換圖層")
    page.select_option("#map-sel", "TPE"); page.dispatch_event("#map-sel", "change"); time.sleep(1.4)
    point(page, "#layer-tabs button[data-k='age65']", pause=1.4)
    scroll_to(page, "#district"); step(page, "④ 點任一區，看各級選舉的政黨比例與候選人姓名")
    point(page, "#district path.dt >> nth=5", pause=2.0)
    scroll_to(page, "#vblock", -90); step(page, "⑤ 切換分頁：里長、各里得票、政黨票…")
    point(page, "#vblock [data-mode='pres']", pause=1.4)
    point(page, "#vblock .vrow >> nth=2", pause=1.8)
    scroll_to(page, "#legis-map"); step(page, "⑥ 立委、議員、政黨票、原住民選區：點選區看各里得票")
    point(page, "#legis-map .lgzoom path[data-k] >> nth=1", pause=2.2)
    scroll_to(page, "#leg-vill", -90); time.sleep(1.2)
    scroll_to(page, "#partylist"); time.sleep(1.4)
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})"); time.sleep(1.2)
    step(page, "⑦ 右上角：使用說明、深色模式、下載 App；左側目錄可跳章節")
    point(page, "#theme-btn", click=False, pause=2.4)
    step(page, "資料每天自動更新　台灣選舉觀測站"); time.sleep(CLIPS[-1][1] + 0.8)
    vid = page.video.path()
    ctx.close(); br.close()
src = pathlib.Path(vid)
# 旁白：依實際錄影時間點放置各段
rate = 16000
total = MARKS[-1] + CLIPS[-1][1] + 1.5
buf = bytearray(int(total * rate) * 2)
for (f, d), t in zip(CLIPS, MARKS):
    with wave.open(str(f)) as w:
        data = w.readframes(w.getnframes())
    st = int((t + 0.35) * rate) * 2
    buf[st:st + len(data)] = data[:max(0, len(buf) - st)]
with wave.open(str(OUT / "tutorial-voice.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(buf))
(OUT / "tutorial-cues.json").write_text(json.dumps({"cues": [round(m, 2) for m in MARKS], "lines": LINES}, ensure_ascii=False), encoding="utf-8")
shutil.copy(src, OUT / "tutorial.webm")
from PIL import Image
Image.open(OUT / "tutorial-poster.png").convert("RGB").save(OUT / "tutorial-poster.jpg", quality=82)
(OUT / "tutorial-poster.png").unlink()
shutil.rmtree(TMP, ignore_errors=True)
print("wrote", OUT / "tutorial.webm", (OUT / "tutorial.webm").stat().st_size // 1024, "KB")

# 合成：影片＋旁白 → MP4（H.264＋AAC，可拖曳進度、iPhone 可播），使用已安裝的 imageio_ffmpeg 內建 ffmpeg
try:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    r = subprocess.run([ff, "-hide_banner", "-y", "-i", str(OUT / "tutorial.webm"), "-i", str(OUT / "tutorial-voice.wav"),
                        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-r", "25",
                        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", str(OUT / "tutorial.mp4")], capture_output=True)
    if r.returncode == 0:
        for f in ("tutorial.webm", "tutorial-voice.wav"):
            (OUT / f).unlink(missing_ok=True)
        print("wrote", OUT / "tutorial.mp4", (OUT / "tutorial.mp4").stat().st_size // 1024, "KB")
    else:
        print("ffmpeg failed:", r.stderr.decode("utf-8", "replace")[-500:])
except ImportError:
    print("imageio_ffmpeg 未安裝：保留 webm＋wav")
