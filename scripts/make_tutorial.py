"""錄製網站操作教學短片（site/media/tutorial.mp4 + 封面 tutorial-poster.jpg）。
模擬真人操作：滑鼠游標平滑移動、停留出現提示框、點擊有漣漪、滾輪捲動；畫面下方短字幕；配上程式合成的原創背景音樂。
需先啟動本機網站（python -m http.server 8765 --directory site），再執行：python -I scripts/make_tutorial.py
"""
import pathlib, shutil, time, sys, subprocess, random
from playwright.sync_api import sync_playwright
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "media"; OUT.mkdir(parents=True, exist_ok=True)
TMP = ROOT / "data" / "inbox" / "video_tmp"; shutil.rmtree(TMP, ignore_errors=True); TMP.mkdir(parents=True)
URL = "http://localhost:8765/"
W, H = 1280, 720
random.seed(7)

OVERLAY = r"""
(() => {
  if (document.getElementById('tut-cap')) return;
  const cap = document.createElement('div'); cap.id = 'tut-cap';
  cap.style.cssText = 'position:fixed;left:50%;bottom:26px;transform:translateX(-50%);z-index:99999;background:rgba(20,20,24,.86);color:#fff;font:600 24px/1.4 "Noto Sans TC","Microsoft JhengHei",sans-serif;padding:10px 24px;border-radius:12px;max-width:86%;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.25);transition:opacity .35s;opacity:0';
  document.body.appendChild(cap);
  const cur = document.createElement('div'); cur.id = 'tut-cur';
  cur.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30"><path d="M2 2 L2 24 L8 18 L12 28 L16 26 L12 16 L21 16 Z" fill="#111" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>';
  cur.style.cssText = 'position:fixed;left:0;top:0;z-index:100000;pointer-events:none;transform:translate(640px,360px);filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))';
  document.body.appendChild(cur);
  document.addEventListener('mousemove', e => { cur.style.transform = `translate(${e.clientX - 2}px,${e.clientY - 2}px)`; }, true);
  document.addEventListener('mousedown', e => {
    const r = document.createElement('div');
    r.style.cssText = `position:fixed;left:${e.clientX - 18}px;top:${e.clientY - 18}px;width:36px;height:36px;border-radius:50%;border:3px solid #b4572b;z-index:99999;pointer-events:none;transition:transform .45s ease,opacity .45s ease`;
    document.body.appendChild(r); requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; }); setTimeout(() => r.remove(), 500);
  }, true);
})();
"""
POS = [W / 2, H / 2]
def cap(page, text, hold=0.0):
    page.evaluate("t => { const c = document.getElementById('tut-cap'); c.style.opacity = 0; setTimeout(() => { c.textContent = t; c.style.opacity = t ? 1 : 0; }, 300); }", text)
    time.sleep(0.5 + hold)
def move(page, x, y, steps=None):
    """像人一樣移動：略帶弧度、先快後慢。"""
    sx, sy = POS; dist = ((x - sx) ** 2 + (y - sy) ** 2) ** .5
    steps = steps or max(12, int(dist / 18))
    bend = random.uniform(-0.12, 0.12)
    for i in range(1, steps + 1):
        k = i / steps; e = 1 - (1 - k) ** 3; arc = bend * 4 * k * (1 - k)
        page.mouse.move(sx + (x - sx) * e - (y - sy) * arc, sy + (y - sy) * e + (x - sx) * arc); time.sleep(0.012)
    POS[:] = [x, y]
def target(page, sel):
    el = page.locator(sel).first
    try:
        el.scroll_into_view_if_needed(timeout=3000)
    except Exception:
        return None
    time.sleep(0.2); b = el.bounding_box()
    return (b["x"] + b["width"] * random.uniform(.4, .6), b["y"] + b["height"] * random.uniform(.4, .6)) if b else None
def click(page, sel, wait=1.0, linger=0.35):
    p = target(page, sel)
    if not p: return
    move(page, *p); time.sleep(linger)
    page.mouse.down(); time.sleep(0.07); page.mouse.up(); time.sleep(wait)
def hover(page, sel, wait=1.2):
    p = target(page, sel)
    if p: move(page, *p); time.sleep(wait)
def wheel_to(page, sel, offset=90):
    """用滑鼠滾輪分段捲到目標，像人滾動。"""
    for _ in range(60):
        top = page.evaluate("s => document.querySelector(s).getBoundingClientRect().top", sel)
        delta = top - offset
        if abs(delta) < 30: break
        page.mouse.wheel(0, max(-240, min(240, delta))); time.sleep(0.16)
    time.sleep(0.5)

with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    ctx = br.new_context(viewport={"width": W, "height": H}, record_video_dir=str(TMP), record_video_size={"width": W, "height": H})
    page = ctx.new_page()
    page.add_init_script("localStorage.setItem('theme','light')")
    page.goto(URL); page.wait_for_load_state("networkidle"); time.sleep(1.0)
    page.evaluate(OVERLAY)
    page.mouse.move(*POS)
    cap(page, "先看總覽：連任機率與勝負三關鍵", 1.4)
    page.screenshot(path=str(OUT / "tutorial-poster.png"))
    hover(page, "#hero-donut", 1.0)
    wheel_to(page, "#keys3"); hover(page, "#keys3 .k3c:nth-child(2) .k3bar", 1.2)
    wheel_to(page, "#forecast"); cap(page, "點對決情境，地圖跟著切換")
    click(page, "#matchups .mu:nth-child(2)", 1.2)
    wheel_to(page, "#map"); cap(page, "選縣市或直接點地圖")
    click(page, "#map-sel", 0.4); page.select_option("#map-sel", "TPE"); page.dispatch_event("#map-sel", "change"); time.sleep(1.0)
    click(page, "#layer-tabs button[data-k='age65']", 1.0)
    hover(page, "#tilemap path[data-id='NTPC']", 1.0)
    wheel_to(page, "#district"); cap(page, "點任一區，看各級選舉與候選人姓名")
    click(page, "#district path.dt >> nth=5", 1.6)
    wheel_to(page, "#vblock", 110); cap(page, "切換分頁：里長、各里得票、政黨票")
    click(page, "#vblock [data-mode='pres']", 1.0)
    click(page, "#vblock .vrow >> nth=2", 1.6)
    wheel_to(page, "#legis-map"); cap(page, "立委、議員選區：點選區看各里得票")
    click(page, "#legis-map .lgzoom path[data-k] >> nth=1", 2.0)
    wheel_to(page, "#leg-vill", 110); hover(page, "#leg-vill .legvmap path >> nth=4", 1.2)
    wheel_to(page, "#partylist"); cap(page, "政黨票、原住民選區也都有地圖")
    click(page, "#partylist [data-p='TPP']", 1.4)
    page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})"); time.sleep(1.4)
    cap(page, "右上角：使用說明、深色模式、下載 App")
    hover(page, ".guide-btn", 1.0); hover(page, "#theme-btn", 1.2)
    cap(page, "資料每天自動更新", 1.8)
    vid = page.video.path()
    ctx.close(); br.close()
shutil.copy(vid, OUT / "tutorial.webm")
from PIL import Image
Image.open(OUT / "tutorial-poster.png").convert("RGB").save(OUT / "tutorial-poster.jpg", quality=82)
(OUT / "tutorial-poster.png").unlink()
shutil.rmtree(TMP, ignore_errors=True)

# 影片長度 → 合成背景音樂 → 合成 MP4（H.264＋AAC，可拖曳進度、iPhone 可播）
import imageio_ffmpeg, re
ff = imageio_ffmpeg.get_ffmpeg_exe()
info = subprocess.run([ff, "-hide_banner", "-i", str(OUT / "tutorial.webm")], capture_output=True).stderr.decode("utf-8", "replace")
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 75
music = OUT / "music.wav"
subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "make_music.py"), str(round(dur + 1, 1)), str(music)], check=True)
r = subprocess.run([ff, "-hide_banner", "-y", "-i", str(OUT / "tutorial.webm"), "-i", str(music), "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-r", "25",
                    "-c:a", "aac", "-b:a", "112k", "-af", f"afade=t=out:st={max(0, dur - 3):.1f}:d=3", "-movflags", "+faststart", "-shortest", str(OUT / "tutorial.mp4")], capture_output=True)
if r.returncode == 0:
    for f in ("tutorial.webm", "music.wav", "tutorial-cues.json", "tutorial-voice.wav"):
        (OUT / f).unlink(missing_ok=True)
    print("wrote", OUT / "tutorial.mp4", (OUT / "tutorial.mp4").stat().st_size // 1024, "KB,", round(dur, 1), "s")
else:
    print("ffmpeg failed:", r.stderr.decode("utf-8", "replace")[-500:])
