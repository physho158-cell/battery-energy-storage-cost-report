"""
V2 MASTER FILM RENDERER — "စကားတောင်းစား" (The Word Beggar)
Complete 4-Act Myanmar Rainy Teashop Film with Locked-Head Audio-Driven 2D Lip-Sync!
  - Uses ALL 4 characters' locked-head 2D anime cels:
      * Min Khant (mk_closed/half/open/round + eye_blink_patch)
      * U Myat    (um_closed/half/open/round + eye_blink_patch)
      * Thiri     (th_closed/half/open/round + cry_smile + eye_blink_patch)
      * Nwe Oo    (nw_closed + eye_blink_patch)
  - Brand-new 2D anime Myanmar roadside teashop BGs:
      * teashop_rain_bg.jpg (Acts 1-2: crisp wide + soft DSLR bokeh close-ups)
      * teashop_dawn_bg.jpg (Act 3 sepia-cream nostalgia + Act 4 radiant sunrise!)
  - True RMS + FFT spectral-centroid Burmese lip-sync (on-2s = 12 FPS inside 24 FPS)
  - Independent overlaid blinking (characters blink naturally mid-sentence!)
  - Warm tungsten bulb glow, subtle rain outside tin awning, felt piano score, 11 real voices
"""
import os
import math
import wave
import argparse
import subprocess
from collections import Counter
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
DUR = 96.0
TOTAL_FRAMES = int(DUR * FPS)
SR = 44100

MK_UM_CELS = "word_beggar/lipsync20/cels"
TH_NW_CELS = "word_beggar/v2_film/cels"
AUDIO_DIR = "word_beggar/audio"
BG_RAIN = "word_beggar/v2_film/teashop_rain_bg.jpg"
BG_DAWN = "word_beggar/v2_film/teashop_dawn_bg.jpg"
OUT_ASS = "word_beggar/v2_film/v2_subs.ass"
OUT_WAV = "/tmp/v2_teashop_audio.wav"
OUT_QA = "word_beggar/v2_film/QA_v2_teashop.jpg"

# (key, file, start_s, gain, style, text, sub_t0, sub_t1)
DIALOGUE = [
    ("nar", "01_nar_open.mp3",           1.40, 0.96, "Nar", "ဒီမြို့မှာ မိုးရွာပြီဆိုရင် လူတွေဟာ ထီးအောက်မှာ ကိုယ့်မျက်နှာကို ဖွက်ထားတတ်ကြတယ်။", 1.40, 7.60),
    (None,  None,                        0.00, 0.00, "Nar", "ဘာလို့လဲဆိုတော့ မပြောဖြစ်ခဲ့တဲ့ စကားတွေကို ဘယ်သူ့ကိုမှ မမြင်စေချင်လို့ပါ။", 7.60, 13.70),
    ("mk",  "02_mk_scoff.mp3",          14.80, 1.00, "Mk",  "ဦးလေး… ဒီခေတ်ကြီးမှာ စကားအစစ်က ထမင်းဝလို့လား။ အလကား ပေးရင်တောင် ဘယ်သူမှ ယူချင်ကြတာ မဟုတ်ဘူး။", 14.80, 23.05),
    ("um",  "03_umyat_reply.mp3",       23.70, 1.02, "Um",  "ထမင်းတော့ မဝဘူးပေါ့ သားရယ်။ ဒါပေမဲ့ မပြောဖြစ်တဲ့ စကားကို ရင်ထဲသိမ်းထားရင် နှလုံးသားက ပိုဆာတတ်တယ်ကွ။", 23.70, 31.98),
    ("mk",  "04_mk_ask.mp3",            32.60, 1.00, "Mk",  "…ဘာစကားမဆိုလား?", 32.60, 34.40),
    ("um",  "05_umyat_one.mp3",         34.90, 1.02, "Um",  "တစ်ခွန်းပဲ။ စိတ်ထဲက အစစ်အမှန်ဆို ရပြီ။", 34.90, 38.55),
    ("mk",  "06_mk_sorry.mp3",          39.15, 1.08, "Mk",  "မေမေ့ကို ဖုန်းပြန်မဆက်မိတဲ့အတွက်… ကျွန်တော် တကယ် အားနာနေတယ်။", 39.15, 43.45),
    ("th",  "act02_01_thiri_a.mp3",     49.60, 1.02, "Th",  "ကျွန်မ မနေ့က လူတိုင်းကို အဆင်ပြေပါတယ်လို့ပဲ ပြုံးပြီး ဖြေခဲ့တယ်။ ဒါပေမဲ့… အမေ့ဆီက စာမလာတော့တာ သုံးနှစ်ရှိပြီ။", 49.60, 58.96),
    ("th",  "act02_02_thiri_b.mp3",     59.30, 1.04, "Th",  "ကျွန်မ အရမ်း ပင်ပန်းနေပြီ ဦးလေး။ တစ်ခါလောက်ပဲ… သမီး မောနေပြီလားလို့ ဘယ်သူမှ မမေးကြဘူး။", 59.30, 68.02),
    ("um",  "act02_03_umyat.mp3",       68.50, 1.02, "Um",  "သမီးရယ်… ဒီနေ့ အရမ်း တော်ခဲ့ပါတယ်။ အခု… ခဏလောက် မောလို့ ရပြီနော်။", 68.50, 74.46),
    ("um",  "act03_01_umyat_memory.mp3",75.40, 1.04, "Um",  "အဲဒီနေ့က… သမီးကို အဖေ အရမ်းချစ်တယ်လို့ တစ်ခွန်းလေး ပြောလိုက်ရင် ရတာကို… နောက်မှ ပြောမယ်ဆိုပြီး တစ်သက်လုံး ပြောခွင့် မရှိတော့ဘူး။", 75.40, 84.25),
    ("mk",  "act04_01_mk_dawn.mp3",     85.90, 1.06, "Mk",  "ကျေးဇူးပါ ဦးလေး… အခု မေမေ့ဆီ ဖုန်းဆက်လိုက်တော့မယ်။", 85.90, 89.55),
]

def load_mp3(path):
    r = subprocess.run([".venv/bin/ffmpeg", "-y", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0

def load_cel(folder, name, flip=False):
    arr = np.array(Image.open(os.path.join(folder, f"{name}.png")).convert("RGBA"))
    if flip:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return arr

def analyze_track(pcm_mix_by_char, speaker):
    """Analyze character-isolated PCM bus into natural anime on-2s (12 FPS) visemes + energy."""
    pcm = pcm_mix_by_char
    step = 2
    win = int(SR * (step / FPS))
    rms_list, cent_list = [], []
    for fi in range(0, TOTAL_FRAMES, step):
        p0 = int(fi / FPS * SR)
        seg = pcm[p0:min(len(pcm), p0 + win)]
        if len(seg) < 128:
            rms_list.append(0.0); cent_list.append(1200.0); continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1.0 / SR)
        band = (freqs >= 120) & (freqs <= 3200)
        cent = float(np.sum(freqs[band] * spec[band]) / (np.sum(spec[band]) + 1e-9))
        rms_list.append(rms); cent_list.append(cent)
    arr = np.array(rms_list, dtype=np.float32)
    act = arr[arr > 0.015]
    p92 = float(np.percentile(act, 92)) if len(act) else 0.1
    norm = np.clip(arr / max(p92, 1e-4), 0.0, 1.35)
    sm = norm.copy()
    for i in range(1, len(sm)-1):
        sm[i] = 0.2 * norm[i-1] + 0.6 * norm[i] + 0.2 * norm[i+1]
    rt = 760.0 if speaker == "mk" else (680.0 if speaker == "um" else 640.0)
    vis, eng, prev = [], [], "closed"
    for i, r in enumerate(sm):
        r = float(r); c = cent_list[i]
        if r < (0.14 if prev == "closed" else 0.10): v = "closed"
        elif r < 0.42: v = "half"
        elif c < rt and r > 0.36: v = "round"
        elif r >= 0.62: v = "open"
        else: v = "half" if prev == "open" else ("round" if c < rt + 130 else "open")
        prev = v
        for _ in range(step):
            vis.append(v); eng.append(min(1.0, r))
    return vis[:TOTAL_FRAMES], eng[:TOTAL_FRAMES]

def blit_rgba(canvas_bgr, rgba, cx, bottom_y, scale=1.0, flip=False, eye_patch=None, eye_alpha=0.0, warm=0.0, dim=1.0):
    ch, cw = rgba.shape[:2]
    nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
    src = rgba[:, ::-1, :] if flip else rgba
    spr = cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
    x0, y0 = int(round(cx - nw / 2.0)), int(round(bottom_y - nh))
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x0 + nw), min(H, y0 + nh)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sx0, sy0 = cx0 - x0, cy0 - y0
    patch = spr[sy0:sy0+(cy1-cy0), sx0:sx0+(cx1-cx0)].astype(np.float32)
    alpha = patch[:, :, 3:4] / 255.0
    bgr = patch[:, :, :3][:, :, ::-1].copy()
    if eye_patch is not None and eye_alpha > 0.01:
        ep = eye_patch[:, ::-1, :] if flip else eye_patch
        ep = cv2.resize(ep, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
        ep_p = ep[sy0:sy0+(cy1-cy0), sx0:sx0+(cx1-cx0)].astype(np.float32)
        ea = (ep_p[:, :, 3:4] / 255.0) * eye_alpha
        bgr = ep_p[:, :, :3][:, :, ::-1] * ea + bgr * (1.0 - ea)
    # Harmonize character lightly with teashop tungsten warmth / sunrise light!
    bgr[:, :, 0] *= (dim * (1.0 - warm * 0.05))
    bgr[:, :, 1] *= (dim * (1.0 + warm * 0.02))
    bgr[:, :, 2] *= (dim * (1.0 + warm * 0.09))
    bgr = np.clip(bgr, 0, 255)
    roi = canvas_bgr[cy0:cy1, cx0:cx1].astype(np.float32)
    canvas_bgr[cy0:cy1, cx0:cx1] = np.clip(bgr * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)

def draw_glow(canvas_bgr, x, y, radius, bgr_color=(115, 205, 255), intensity=0.45):
    r = int(radius)
    x0, y0, x1, y1 = max(0, int(x)-r), max(0, int(y)-r), min(W, int(x)+r), min(H, int(y)+r)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    falloff = np.exp(-((xx-x)**2 + (yy-y)**2) / max(1.0, (radius*0.42)**2))[:, :, None] * intensity
    roi = canvas_bgr[y0:y1, x0:x1].astype(np.float32)
    canvas_bgr[y0:y1, x0:x1] = np.clip(roi + np.array(bgr_color, np.float32)[None, None, :] * falloff, 0, 255).astype(np.uint8)

def blink_w(t, times):
    for bt in times:
        d = t - bt
        if 0.0 <= d < 0.04: return d / 0.04
        if 0.04 <= d < 0.11: return 1.0
        if 0.11 <= d < 0.19: return max(0.0, 1.0 - (d - 0.11) / 0.08)
    return 0.0

def make_bgs():
    rain = cv2.resize(cv2.imread(BG_RAIN), (W, H), interpolation=cv2.INTER_AREA)
    dawn = cv2.resize(cv2.imread(BG_DAWN), (W, H), interpolation=cv2.INTER_AREA)
    # Soft DSLR shallow-DOF bokeh plates for crisp 2D dialogue close-ups!
    rain_bk = cv2.GaussianBlur(rain, (25, 25), 0)
    rain_bk = np.clip(rain_bk.astype(np.float32) * 0.80, 0, 255).astype(np.uint8)
    # Slightly zoomed & warm-shifted alternate angle for Thiri / U Myat shot-reverse-shot!
    rain_bk_r = cv2.GaussianBlur(cv2.resize(rain[30:690, 90:1240], (W, H)), (27, 27), 0)
    rain_bk_r = np.clip(rain_bk_r.astype(np.float32) * 0.78, 0, 255).astype(np.uint8)
    # Act 3 sepia-cream nostalgic teashop porch!
    gray = cv2.cvtColor(dawn, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    sep = np.dstack([gray * 165 + 24, gray * 204 + 28, gray * 238 + 30])
    sepia = np.clip(dawn.astype(np.float32) * 0.38 + sep * 0.62, 0, 255).astype(np.uint8)
    sepia_bk = cv2.GaussianBlur(sepia, (23, 23), 0)
    # Act 4 dawn bokeh
    dawn_bk = cv2.GaussianBlur(dawn, (21, 21), 0)
    dawn_bk = np.clip(dawn_bk.astype(np.float32) * 0.90, 0, 255).astype(np.uint8)
    return rain, rain_bk, rain_bk_r, sepia_bk, dawn, dawn_bk

def fmt_ass(t):
    return f"{int(t//3600)}:{int((t%3600)//60):02d}:{t%60:05.2f}"

def write_ass():
    hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Nar,Noto Sans Myanmar,28,&H00F4EFE4,&H000000FF,&HB8121418,&H80080A0D,-1,0,0,0,100,100,0,0,1,2.6,1.6,2,56,56,28,1
Style: Mk,Noto Sans Myanmar,29,&H00FFE6B8,&H000000FF,&HB8121418,&H80080A0D,-1,0,0,0,100,100,0,0,1,2.6,1.6,2,56,56,28,1
Style: Um,Noto Sans Myanmar,29,&H00FFF3DA,&H000000FF,&HB8141210,&H80080A0D,-1,0,0,0,100,100,0,0,1,2.6,1.6,2,56,56,28,1
Style: Th,Noto Sans Myanmar,28,&H00F8E8F2,&H000000FF,&HB818141E,&H80080A0D,-1,0,0,0,100,100,0,0,1,2.6,1.6,2,56,56,28,1
Style: TitleMM,Noto Sans Myanmar,76,&H00FFE8AE,&H000000FF,&HA0141822,&H00000000,-1,0,0,0,100,100,0,0,1,3.2,2.2,5,40,40,20,1
Style: TitleEN,DejaVu Sans,22,&H00EFF2F6,&H000000FF,&H80141822,&H00000000,0,1,0,0,100,100,3,0,1,1.0,1.0,5,40,40,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{fmt_ass(t0)},{fmt_ass(t1)},{st},,0,0,0,,{{\\fad(220,220)}}{tx}" for _,_,_,_,st,tx,t0,t1 in DIALOGUE]
    ev.append(f"Dialogue: 1,{fmt_ass(90.2)},{fmt_ass(95.8)},TitleMM,,0,0,0,,{{\\pos(640,326)\\fad(850,450)}}စကားတောင်းစား")
    ev.append(f"Dialogue: 1,{fmt_ass(90.7)},{fmt_ass(95.8)},TitleEN,,0,0,0,,{{\\pos(640,398)\\fad(850,450)}}THE WORD BEGGAR")
    with open(OUT_ASS, "w", encoding="utf-8") as f:
        f.write(hdr + "\n".join(ev) + "\n")

class LightRain:
    def __init__(self, n=95):
        rng = np.random.default_rng(19)
        self.x = rng.uniform(0, W, n).astype(np.float32)
        self.y = rng.uniform(0, H, n).astype(np.float32)
        self.d = rng.uniform(0.35, 1.0, n).astype(np.float32)
        self.spd = 520.0 + self.d * 680.0
        self.ln = 10.0 + self.d * 24.0
    def draw(self, img, intensity=1.0):
        layer = np.zeros_like(img)
        for i in range(int(len(self.x) * intensity)):
            x1, y1, L, d = float(self.x[i]), float(self.y[i]), float(self.ln[i]), float(self.d[i])
            c = int(145 + d * 75)
            cv2.line(layer, (int(x1), int(y1)), (int(x1 - L*0.16), int(y1 + L)), (c, int(c*0.97), int(c*0.90)), 1, cv2.LINE_AA)
            self.y[i] += self.spd[i] / FPS; self.x[i] -= self.spd[i] * 0.16 / FPS
            if self.y[i] > H + 15 or self.x[i] < -30:
                self.y[i] = -20.0; self.x[i] = (self.x[i] + W + 90.0) % (W + 90.0)
        cv2.addWeighted(img, 1.0, layer, 0.24, 0, dst=img)

def build_audio_and_buses():
    from scipy.signal import butter, sosfilt
    n = int(DUR * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(9)
    # Soft teashop rain ambience fading gently out before Act 3 memory & Act 4 dawn!
    w_noise = rng.standard_normal(n).astype(np.float32)
    sos_b = butter(2, [380, 3400], btype="bandpass", fs=SR, output="sos")
    sos_l = butter(2, 200, btype="lowpass", fs=SR, output="sos")
    rain = sosfilt(sos_b, w_noise) * 0.036 + sosfilt(sos_l, w_noise) * 0.052
    env = np.where(t < 72.5, 1.0, np.clip((75.0 - t) / 2.5, 0.0, 1.0)) * np.clip(t / 1.4, 0.0, 1.0)
    mix = rain * env

    def piano(st, freq, dur_s=8.0, amp=0.032):
        s0 = int(st * SR); L = min(n - s0, int(dur_s * SR))
        if L <= 0: return
        nt = np.arange(L, dtype=np.float32) / SR
        e = (1.0 - np.exp(-nt * 28.0)) * np.exp(-nt * (1.25 / max(1.0, dur_s * 0.35)))
        mix[s0:s0+L] += (np.sin(2*np.pi*freq*nt)*0.72 + np.sin(4*np.pi*freq*nt)*0.20*np.exp(-nt*2.2)) * e * amp

    chords = [
        (0.8,  [146.83,220.00,261.63,329.63], 0.028),
        (9.5,  [116.54,174.61,220.00,293.66], 0.026),
        (19.0, [130.81,196.00,220.00,261.63], 0.025),
        (28.0, [110.00,164.81,196.00,246.94], 0.027),
        (38.0, [116.54,174.61,220.00,293.66], 0.030),
        (48.0, [130.81,196.00,246.94,329.63], 0.028),
        (57.5, [110.00,164.81,220.00,261.63], 0.029),
        (67.0, [116.54,174.61,220.00,293.66], 0.031),
        (74.8, [174.61,220.00,261.63,329.63], 0.032),
        (84.6, [174.61,261.63,329.63,392.00], 0.034),
        (90.0, [261.63,329.63,392.00,523.25], 0.038),
    ]
    for st, frs, amp in chords:
        for i, f in enumerate(frs):
            piano(st + i * 0.14, f, 8.5, amp)
    for st, f in [(41.8, 783.99), (43.0, 1046.50), (62.5, 880.00), (64.5, 1046.50), (66.5, 1318.51), (89.5, 1046.50)]:
        piano(st, f, 4.2, 0.032)

    buses = {"mk": np.zeros(n, dtype=np.float32), "um": np.zeros(n, dtype=np.float32), "th": np.zeros(n, dtype=np.float32)}
    for key, fn, t0, g, _, _, _, _ in DIALOGUE:
        if not fn: continue
        pcm = load_mp3(os.path.join(AUDIO_DIR, fn))
        s0 = int(t0 * SR); L = min(n - s0, len(pcm))
        duck = np.ones(n, dtype=np.float32); duck[s0:s0+L] = 0.58
        mix *= duck
        mix[s0:s0+L] += pcm[:L] * g
        if key in buses:
            buses[key][s0:s0+L] += pcm[:L] * g
    pk = float(np.max(np.abs(mix)))
    if pk > 0.92: mix *= (0.90 / pk)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767, -32768, 32767).astype(np.int16).tobytes())
    return buses

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/TheWordBeggar_V2_Teashop_4Acts.mp4")
    args = ap.parse_args()

    write_ass()
    buses = build_audio_and_buses()
    mk_v, mk_e = analyze_track(buses["mk"], "mk")
    um_v, um_e = analyze_track(buses["um"], "um")
    th_v, th_e = analyze_track(buses["th"], "th")
    print("MK visemes:", dict(Counter(mk_v[int(14.8*FPS):int(23.1*FPS)])))
    print("UM visemes:", dict(Counter(um_v[int(23.7*FPS):int(32.0*FPS)])))
    print("TH visemes:", dict(Counter(th_v[int(49.6*FPS):int(68.0*FPS)])))

    mk = {k: load_cel(MK_UM_CELS, f"mk_{k}") for k in ["closed","half","open","round"]}
    um = {k: load_cel(MK_UM_CELS, f"um_{k}") for k in ["closed","half","open","round"]}
    th = {k: load_cel(TH_NW_CELS, f"th_{k}") for k in ["closed","half","open","round","cry_smile"]}
    nw_c = load_cel(TH_NW_CELS, "nw_closed")
    mk_eye = load_cel(MK_UM_CELS, "mk_eye_blink_patch")
    um_eye = load_cel(MK_UM_CELS, "um_eye_blink_patch")
    th_eye = load_cel(TH_NW_CELS, "th_eye_blink_patch")
    nw_eye = load_cel(TH_NW_CELS, "nw_eye_blink_patch")

    b_rain, b_rbk, b_rbkr, b_sepia, b_dawn, b_dbk = make_bgs()
    rain = LightRain(95)

    mk_blinks = [2.1, 6.4, 11.2, 16.5, 20.4, 22.9, 33.4, 40.6, 44.2, 87.2, 89.4]
    um_blinks = [3.6, 8.9, 13.5, 25.4, 29.1, 35.8, 37.9, 70.1, 72.8, 86.4]
    th_blinks = [47.4, 51.8, 55.6, 61.2, 64.9, 67.6, 73.9]
    nw_blinks = [76.8, 79.9, 82.6]

    cmd = [
        ".venv/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", OUT_WAV,
        "-vf", f"ass={OUT_ASS}:fontsdir=work_fonts",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27",
        "-maxrate", "340k", "-bufsize", "680k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "64k",
        "-shortest", "-movflags", "+faststart", args.out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    mkn = umn = thn = 0.0

    for fi in range(TOTAL_FRAMES):
        t = fi / FPS
        mkn = mkn*0.78 + mk_e[fi]*0.22
        umn = umn*0.78 + um_e[fi]*0.22
        thn = thn*0.78 + th_e[fi]*0.22
        mk_by = math.sin(t*1.65)*1.9 + mkn*3.0
        um_by = math.sin(t*1.45+1.0)*1.7 + umn*2.4
        th_by = math.sin(t*1.55+0.6)*1.8 + thn*2.5
        nw_by = math.sin(t*1.35)*1.5

        mb = blink_w(t, mk_blinks)
        ub = blink_w(t, um_blinks)
        tb = blink_w(t, th_blinks)
        nb = blink_w(t, nw_blinks)

        # ================== ACT 1 ==================
        if t < 14.5:
            frame = b_rain.copy()
            draw_glow(frame, 318, 165, 130, (80, 175, 255), 0.18)
            draw_glow(frame, 646, 185, 120, (80, 175, 255), 0.16)
            blit_rgba(frame, mk["closed"], 385, 704 + mk_by, 0.80, False, mk_eye, mb, warm=0.35, dim=0.92)
            blit_rgba(frame, um["closed"], 900, 704 + um_by, 0.80, True, um_eye, ub, warm=0.45, dim=0.92)
            rain.draw(frame, 0.85)
            if t < 1.0: frame = (frame.astype(np.float32)*(t/1.0)).astype(np.uint8)
        elif t < 23.4:
            frame = b_rbk.copy()
            z = 1.00 + 0.025 * ((t - 14.5) / 8.9)
            blit_rgba(frame, mk[mk_v[fi]], 640, 720 + mk_by*1.2, 1.02*z, False, mk_eye, mb, warm=0.42, dim=0.94)
            rain.draw(frame, 0.30)
        elif t < 32.3:
            frame = b_rbkr.copy()
            z = 1.00 + 0.022 * ((t - 23.4) / 8.9)
            blit_rgba(frame, um[um_v[fi]], 645, 720 + um_by*1.2, 1.02*z, True, um_eye, ub, warm=0.52, dim=0.94)
            rain.draw(frame, 0.25)
        elif t < 34.7:
            frame = b_rbk.copy()
            blit_rgba(frame, mk[mk_v[fi]], 640, 720 + mk_by*1.2, 1.04, False, mk_eye, mb, warm=0.45, dim=0.95)
            rain.draw(frame, 0.25)
        elif t < 38.9:
            frame = b_rbkr.copy()
            blit_rgba(frame, um[um_v[fi]], 645, 720 + um_by*1.2, 1.04, True, um_eye, ub, warm=0.55, dim=0.95)
            rain.draw(frame, 0.22)
        elif t < 46.2:
            frame = b_rbk.copy()
            lt = t - 38.9
            blit_rgba(frame, mk[mk_v[fi]], 640, 720 + mk_by*1.2, 1.06, False, mk_eye, mb, warm=0.55 + np.clip(lt/5.0,0,0.3), dim=0.96)
            if lt >= 2.2:
                pt = lt - 2.2
                fa = np.clip(pt / 0.65, 0, 1)
                px = 740 + pt * 36 + math.sin(pt * 2.5) * 14
                py = 445 - pt * 30
                draw_glow(frame, px, py, 82, (95, 200, 255), 0.48 * fa)
                draw_glow(frame, px, py, 24, (190, 242, 255), 0.92 * fa)
            rain.draw(frame, 0.22)

        # ================== ACT 2: THIRI ==================
        elif t < 49.3:
            frame = b_rain.copy()
            draw_glow(frame, 646, 185, 130, (80, 175, 255), 0.20)
            blit_rgba(frame, um["closed"], 375, 704 + um_by, 0.80, False, um_eye, ub, warm=0.48, dim=0.92)
            blit_rgba(frame, th["closed"], 905, 704 + th_by, 0.80, False, th_eye, tb, warm=0.40, dim=0.92)
            rain.draw(frame, 0.72)
        elif t < 68.3:
            frame = b_rbkr.copy()
            lt = t - 49.3
            z = 1.00 + 0.03 * (lt / 19.0)
            # Blend from vulnerable lip-sync into tender crying-smile near end of Act 2!
            t_spr = th["cry_smile"] if lt > 16.5 else th[th_v[fi]]
            t_ep = None if lt > 16.5 else th_eye
            blit_rgba(frame, t_spr, 640, 720 + th_by*1.2, 1.02*z, False, t_ep, tb, warm=0.48 + np.clip((lt-8)/10,0,0.35), dim=0.95)
            # 7 rising golden embers gracefully flanking Thiri's face in open teashop air!
            if lt >= 10.5:
                et = lt - 10.5
                for k in range(7):
                    dk = et - k * 0.55
                    if dk > 0:
                        fa = np.clip(dk/0.6,0,1) * np.clip((9.0-dk)/2.0,0,1)
                        side = -1 if k % 2 == 0 else 1
                        ex = 640 + side * (225 + (k//2)*38) + math.sin(dk*1.9 + k*1.4)*24
                        ey = 540 - dk * 44
                        draw_glow(frame, ex, ey, 40, (95, 200, 255), 0.46*fa)
                        draw_glow(frame, ex, ey, 13, (195, 244, 255), 0.90*fa)
            rain.draw(frame, 0.25)
        elif t < 74.6:
            lt = t - 68.3
            if lt < 4.5:
                frame = b_rbk.copy()
                blit_rgba(frame, um[um_v[fi]], 645, 720 + um_by*1.2, 1.03, True, um_eye, ub, warm=0.60, dim=0.96)
            else:
                frame = b_rbkr.copy()
                blit_rgba(frame, th["cry_smile"], 640, 720 + th_by, 1.04, False, None, 0.0, warm=0.68, dim=0.98)
            rain.draw(frame, 0.18)

        # ================== ACT 3: NWE OO MEMORY ==================
        elif t < 84.8:
            lt = t - 74.6
            frame = b_sepia.copy()
            blit_rgba(frame, nw_c, 640, 720 + nw_by, 1.01 + 0.02*(lt/10.2), False, nw_eye, nb, warm=0.72, dim=0.98)
            for k in range(9):
                fx = (k*165 + t*16) % W
                fy = 110 + (k*73 + math.sin(t*0.8+k)*38) % 500
                draw_glow(frame, fx, fy, 36, (150, 222, 250), 0.26)
            if lt < 0.8:
                frame = (frame.astype(np.float32)*(lt/0.8)).astype(np.uint8)
            elif lt > 9.3:
                fade = np.clip((10.2-lt)/0.9, 0.0, 1.0)
                cream = np.full_like(frame, (200, 229, 242))
                frame = cv2.addWeighted(frame, fade, cream, 1.0-fade, 0)

        # ================== ACT 4: GOLDEN DAWN FINALE ==================
        else:
            lt = t - 84.8
            if lt < 5.0:
                frame = b_dbk.copy()
                draw_glow(frame, 950, 180, 260, (130, 225, 255), 0.22)
                blit_rgba(frame, mk[mk_v[fi]], 640, 720 + mk_by*1.15, 1.02, False, mk_eye, mb, warm=0.58, dim=0.98)
            else:
                frame = b_dawn.copy()
                draw_glow(frame, 960, 170, 320, (130, 225, 255), 0.24)
                blit_rgba(frame, mk["closed"], 385, 704 + mk_by, 0.80, False, mk_eye, mb, warm=0.58, dim=0.98)
                blit_rgba(frame, um["closed"], 900, 704 + um_by, 0.80, True, um_eye, ub, warm=0.62, dim=0.98)
            for k in range(10):
                fx = 160 + k*102 + math.sin(t*0.7+k*1.2)*26
                fy = 640 - ((lt*(22+k*3) + k*58) % 560)
                draw_glow(frame, fx, fy, 26, (140, 228, 255), 0.34)
            if lt < 0.8:
                cream = np.full_like(frame, (200, 229, 242))
                frame = cv2.addWeighted(frame, lt/0.8, cream, 1.0-lt/0.8, 0)
            if t >= 89.8:
                fa = np.clip((t - 89.8)/1.4, 0.0, 0.68)
                dusk = np.full_like(frame, (52, 42, 30))
                frame = cv2.addWeighted(frame, 1.0-fa, dusk, fa, 0)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg error ({rc}):\n{err[-1500:]}")
    if os.path.exists(OUT_WAV):
        os.remove(OUT_WAV)

    # Extract 6-frame QA sheet directly from burned-in V2 MP4!
    ts = [
        ("Act1_4s_Teashop2Shot", 4.0),
        ("Act1_18s_MK_LipSync", 18.0),
        ("Act2_54s_Thiri_LipSync", 54.0),
        ("Act2_66s_Thiri_CrySmile", 66.8),
        ("Act3_79s_NweOo_Sepia", 79.0),
        ("Act4_92s_DawnTitle", 92.2),
    ]
    board = Image.new("RGB", (1920, 720), (16, 20, 30))
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 19)
    for i, (lbl, tt) in enumerate(ts):
        p = f"/tmp/v2qa_{i}.jpg"
        subprocess.run([".venv/bin/ffmpeg", "-y", "-ss", str(tt), "-i", args.out, "-frames:v", "1", p], stderr=subprocess.DEVNULL, check=True)
        im = Image.open(p).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
        r_i, c_i = divmod(i, 3)
        board.paste(im, (c_i*640, r_i*360))
        draw.rectangle([c_i*640+8, r_i*360+8, c_i*640+285, r_i*360+36], fill=(16, 20, 30))
        draw.text((c_i*640+14, r_i*360+11), lbl, fill=(255, 224, 150), font=font)
        os.remove(p)
    board.save(OUT_QA, "JPEG", quality=70, optimize=True)
    print(f"DONE: {args.out} ({os.path.getsize(args.out)/1024/1024:.2f} MB)")
    print(f"QA:   {OUT_QA} ({os.path.getsize(OUT_QA)//1024} KB)")

if __name__ == "__main__":
    main()
