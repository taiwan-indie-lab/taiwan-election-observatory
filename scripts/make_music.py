"""產生教學影片的背景音樂（程式合成的原創配樂，無版權問題）。
用法：python -I scripts/make_music.py <秒數> <輸出.wav>
風格：輕快明亮。只用「一種音色」（類似電鋼琴／木琴的柔和敲擊音），全部大調和弦，不用長音襯底與回聲。
進行：C–F–G–C ｜ C–F–G–F（每分鐘 104 拍）；分解和弦＋簡單五聲音階旋律＋輕低音。
"""
import sys, wave
import numpy as np

SR = 44100
dur = float(sys.argv[1]); out = sys.argv[2]
n = int(dur * SR)
bpm = 104; beat = 60 / bpm; bar = beat * 4
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def note(m, length_s, vel):
    """同一種音色：基音＋八度泛音，快速起音、指數衰減（類似電鋼琴／木琴）。"""
    L = int(length_s * SR); x = np.arange(L) / SR; f = hz(m)
    tone = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) + 0.08 * np.sin(2 * np.pi * 3 * f * x)
    env = np.minimum(1, x / 0.006) * np.exp(-x * (2.2 + f / 900))
    return vel * tone * env

mix = np.zeros(n + SR * 2)
def put(t, m, length, vel):
    s = int(t * SR); y = note(m, length, vel); mix[s:s + len(y)] += y

PROG = [[48, 52, 55], [53, 57, 60], [55, 59, 62], [48, 52, 55], [48, 52, 55], [53, 57, 60], [55, 59, 62], [53, 57, 60]]  # C F G C | C F G F
MEL = [  # 每小節 8 個八分音符（None＝休止），C 大調五聲音階
    [76, None, 79, None, 81, 79, 76, None], [77, None, 81, None, 79, None, 77, 76],
    [74, None, 79, None, 83, 81, 79, None], [76, None, None, None, 72, None, None, None],
    [76, 79, 81, None, 84, None, 81, 79], [77, None, 81, 84, None, 81, 77, None],
    [79, None, 83, None, 86, 83, 79, None], [77, None, 76, None, 74, None, 72, None]]
t = 0.0; i = 0
while t < dur:
    ch = PROG[i % len(PROG)]
    put(t, ch[0] - 12, beat * 2, 0.20); put(t + beat * 2, ch[0] - 5, beat * 2, 0.14)          # 輕低音（根音、五度）
    pat = [ch[0], ch[2], ch[1] + 12, ch[2], ch[0] + 12, ch[2], ch[1] + 12, ch[2]]                  # 分解和弦
    for k, m in enumerate(pat):
        put(t + k * beat / 2, m, beat * 1.2, 0.085)
    if i >= 2:                                                                                    # 前兩小節只有伴奏，之後進旋律
        for k, m in enumerate(MEL[i % len(MEL)]):
            if m: put(t + k * beat / 2, m, beat * 1.4, 0.11)
    t += bar; i += 1
mix = mix[:n]
fade_in, fade_out = int(0.4 * SR), int(3.0 * SR)
mix[:fade_in] *= np.linspace(0, 1, fade_in); mix[-fade_out:] *= np.linspace(1, 0, fade_out)
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.6
stereo = np.stack([mix, mix], axis=1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((stereo * 32767).astype("<i2").tobytes())
print("wrote", out, round(dur, 1), "s")
