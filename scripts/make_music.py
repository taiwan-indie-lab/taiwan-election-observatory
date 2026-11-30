"""產生教學影片的背景音樂（程式合成的原創配樂，無版權問題）。
用法：python -I scripts/make_music.py <秒數> <輸出.wav>
C 大調 I–V–vi–IV（C–G–Am–F），每分鐘 84 拍；柔和襯底和弦＋輕撥琶音＋低音，前後淡入淡出。
"""
import sys, wave
import numpy as np

SR = 44100
dur = float(sys.argv[1]); out = sys.argv[2]
n = int(dur * SR); tt = np.arange(n) / SR
bpm = 84; beat = 60 / bpm; bar = beat * 4
def hz(m): return 440 * 2 ** ((m - 69) / 12)
CHORDS = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]   # C G Am F
BASS = [36, 43, 45, 41]
mix = np.zeros(n)
def env(length, a, r):
    e = np.ones(length); a_n = min(int(a * SR), length); r_n = min(int(r * SR), length - a_n)
    if a_n: e[:a_n] = np.linspace(0, 1, a_n)
    if r_n: e[-r_n:] = np.linspace(1, 0, r_n)
    return e
def tone(f, length, kind="pad"):
    x = np.arange(length) / SR
    if kind == "pad":   # 柔和：基音＋少量泛音、微顫
        vib = 1 + 0.002 * np.sin(2 * np.pi * 4.5 * x)
        return (np.sin(2 * np.pi * f * vib * x) + 0.25 * np.sin(2 * np.pi * 2 * f * x) + 0.08 * np.sin(2 * np.pi * 3 * f * x))
    if kind == "pluck":
        return (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * 2 * f * x)) * np.exp(-x * 5)
    return np.sin(2 * np.pi * f * x) * np.exp(-x * 1.2)
i = 0; t0 = 0.0
while t0 < dur:
    ch = CHORDS[i % 4]; s = int(t0 * SR); L = min(int(bar * SR), n - s)
    if L <= 0: break
    for m in ch:
        mix[s:s + L] += 0.10 * tone(hz(m), L) * env(L, 0.8, 0.9)
    mix[s:s + L] += 0.16 * tone(hz(BASS[i % 4]), L, "bass") * env(L, 0.02, 0.5)
    arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[2] + 12]
    for k, m in enumerate(arp):
        ps = s + int(k * beat / 2 * SR); PL = min(int(beat * 1.5 * SR), n - ps)
        if PL > 0 and (i > 0 or k >= 4):   # 第一小節後半才進琶音
            mix[ps:ps + PL] += 0.07 * tone(hz(m), PL, "pluck")
    i += 1; t0 += bar
# 簡單殘響（幾個延遲回聲）與柔化
for d, g in ((0.11, 0.25), (0.23, 0.15), (0.37, 0.08)):
    k = int(d * SR); mix[k:] += g * mix[:-k]
kernel = np.ones(6) / 6; mix = np.convolve(mix, kernel, mode="same")
mix *= env(n, 2.5, 3.5)
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.55
stereo = np.stack([mix, np.roll(mix, int(0.012 * SR))], axis=1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((stereo * 32767).astype("<i2").tobytes())
print("wrote", out, round(dur, 1), "s")
