"""
FULL 4-ACT 3-Layer Multiplane Cel Animation Film Renderer:
  "စကားတောင်းစား" (The Word Beggar) — Complete 4-Act Short Film (102.0 s)

Combines all 53 verified hand-drawn RGBA cel frames across:
  - Act 1: The Empty Tin Cup (U Myat + Min Khant, REF_LOC_01_Rainy_Station)
  - Act 2: Voices in the Rain (Thiri's 7 golden embers, REF_LOC_01_Rainy_Station)
  - Act 3: The Unsent Goodbye (Nwe Oo sunlit memory, sepia-graded REF_LOC_03)
  - Act 4: Golden Dawn (Min Khant's promise + U Myat's smile, REF_LOC_03_Golden_Dawn)
"""

import os
import math
import wave
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
TOTAL_DUR = 102.0
TOTAL_FRAMES = int(TOTAL_DUR * FPS)

ROOT = "word_beggar"
BG1_PATH = os.path.join(ROOT, "refs", "REF_LOC_01_Rainy_Station.jpg")
BG2_PATH = os.path.join(ROOT, "refs", "REF_LOC_02_Amber_Alley.jpg")
BG3_PATH = os.path.join(ROOT, "refs", "REF_LOC_03_Golden_Dawn.jpg")
CEL_DIR = os.path.join(ROOT, "cel_rgba")
AUDIO_DIR = os.path.join(ROOT, "audio")
OUT_MP4 = os.path.join(ROOT, "TheWordBeggar_Full_4Acts_Cel.mp4")
OUT_ASS = os.path.join(ROOT, "full_4acts_subs.ass")
OUT_WAV = os.path.join(ROOT, "full_4acts_tmp.wav")
OUT_QA = os.path.join(ROOT, "QA_full_4acts.jpg")

# (mp3, audio_t0, gain, style, subtitle_text, sub_t0, sub_t1)
EVENTS = [
    ("01_nar_open.mp3",        2.00, 1.00, "Nar", "ဒီမြို့မှာ မိုးရွာပြီဆိုရင် လူတွေဟာ ထီးအောက်မှာ ကိုယ့်မျက်နှာကို ဖွက်ထားတတ်ကြတယ်။", 2.00, 8.30),
    (None,                     0.00, 0.00, "Nar", "ဘာလို့လဲဆိုတော့ မပြောဖြစ်ခဲ့တဲ့ စကားတွေကို ဘယ်သူ့ကိုမှ မမြင်စေချင်လို့ပါ။", 8.30, 14.35),
    ("02_mk_scoff.mp3",       19.10, 1.05, "Mk",  "ဦးလေး… ဒီခေတ်ကြီးမှာ စကားအစစ်က ထမင်းဝလို့လား။ အလကား ပေးရင်တောင် ဘယ်သူမှ ယူချင်ကြတာ မဟုတ်ဘူး။", 19.10, 27.35),
    ("03_umyat_reply.mp3",    27.80, 1.05, "Um",  "ထမင်းတော့ မဝဘူးပေါ့ သားရယ်။ ဒါပေမဲ့ မပြောဖြစ်တဲ့ စကားကို ရင်ထဲသိမ်းထားရင် နှလုံးသားက ပိုဆာတတ်တယ်ကွ။", 27.80, 36.10),
    ("04_mk_ask.mp3",         36.55, 1.05, "Mk",  "…ဘာစကားမဆိုလား?", 36.55, 38.35),
    ("05_umyat_one.mp3",      38.70, 1.05, "Um",  "တစ်ခွန်းပဲ။ စိတ်ထဲက အစစ်အမှန်ဆို ရပြီ။", 38.70, 42.35),
    ("06_mk_sorry.mp3",       42.75, 1.12, "Mk",  "မေမေ့ကို ဖုန်းပြန်မဆက်မိတဲ့အတွက်… ကျွန်တော် တကယ် အားနာနေတယ်။", 42.75, 47.05),
    ("act02_01_thiri_a.mp3",  54.60, 1.06, "Th",  "ကျွန်မ မနေ့က လူတိုင်းကို အဆင်ပြေပါတယ်လို့ပဲ ပြုံးပြီး ဖြေခဲ့တယ်။ ဒါပေမဲ့… အမေ့ဆီက စာမလာတော့တာ သုံးနှစ်ရှိပြီ။", 54.60, 63.95),
    ("act02_02_thiri_b.mp3",  64.25, 1.08, "Th",  "ကျွန်မ အရမ်း ပင်ပန်းနေပြီ ဦးလေး။ တစ်ခါလောက်ပဲ… သမီး မောနေပြီလားလို့ ဘယ်သူမှ မမေးကြဘူး။", 64.25, 72.95),
    ("act02_03_umyat.mp3",    73.30, 1.06, "Um",  "သမီးရယ်… ဒီနေ့ အရမ်း တော်ခဲ့ပါတယ်။ အခု… ခဏလောက် မောလို့ ရပြီနော်။", 73.30, 79.25),
    ("act03_01_umyat_memory.mp3", 80.20, 1.08, "Um", "အဲဒီနေ့က… သမီးကို အဖေ အရမ်းချစ်တယ်လို့ တစ်ခွန်းလေး ပြောလိုက်ရင် ရတာကို… နောက်မှ ပြောမယ်ဆိုပြီး တစ်သက်လုံး ပြောခွင့် မရှိတော့ဘူး။", 80.20, 89.05),
    ("act04_01_mk_dawn.mp3",  91.60, 1.10, "Mk",  "ကျေးဇူးပါ ဦးလေး… အခု မေမေ့ဆီ ဖုန်းဆက်လိုက်တော့မယ်။", 91.60, 95.30),
]

def load_cel(name, flip=False):
    im = Image.open(os.path.join(CEL_DIR, name)).convert("RGBA")
    arr = np.array(im)
    if flip:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return arr

def alpha_blit(canvas_bgr, rgba, cx, bottom_y, scale=1.0, opacity=1.0, warm_tint=0.0, cool_shift=0.0):
    ch, cw = rgba.shape[:2]
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    spr = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC) if (nw, nh) != (cw, ch) else rgba
    x0 = int(round(cx - nw / 2.0))
    y0 = int(round(bottom_y - nh))
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(W, x0 + nw), min(H, y0 + nh)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sx0, sy0 = cx0 - x0, cy0 - y0
    patch = spr[sy0:sy0+(cy1-cy0), sx0:sx0+(cx1-cx0)].astype(np.float32)
    alpha = (patch[:, :, 3:4] / 255.0) * opacity
    bgr = patch[:, :, :3][:, :, ::-1].copy()
    bgr[:, :, 0] = np.clip(bgr[:, :, 0] * (1.0 + cool_shift * 0.04) + cool_shift * 2.0, 0, 255)
    bgr[:, :, 1] = np.clip(bgr[:, :, 1] * (0.99 + warm_tint * 0.07), 0, 255)
    bgr[:, :, 2] = np.clip(bgr[:, :, 2] * (0.98 + warm_tint * 0.16), 0, 255)
    roi = canvas_bgr[cy0:cy1, cx0:cx1].astype(np.float32)
    canvas_bgr[cy0:cy1, cx0:cx1] = np.clip(bgr * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)

def draw_contact_shadow(canvas_bgr, cx, cy, rx, ry, alpha=0.45):
    overlay = canvas_bgr.copy()
    cv2.ellipse(overlay, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, (14, 18, 24), -1)
    cv2.GaussianBlur(overlay, (21, 13), 0, dst=overlay)
    cv2.addWeighted(overlay, alpha, canvas_bgr, 1.0 - alpha, 0, dst=canvas_bgr)

def draw_glow(canvas_bgr, x, y, radius, bgr_color=(120, 210, 255), intensity=0.55):
    r = int(radius)
    x0, y0 = max(0, int(x) - r), max(0, int(y) - r)
    x1, y1 = min(W, int(x) + r), min(H, int(y) + r)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    falloff = np.exp(-((xx - x)**2 + (yy - y)**2) / max(1.0, (radius * 0.42)**2))[:, :, None] * intensity
    roi = canvas_bgr[y0:y1, x0:x1].astype(np.float32)
    col = np.array(bgr_color, dtype=np.float32)[None, None, :]
    canvas_bgr[y0:y1, x0:x1] = np.clip(roi + col * falloff, 0, 255).astype(np.uint8)

def make_bgs():
    b1 = cv2.resize(cv2.imread(BG1_PATH), (W, H), interpolation=cv2.INTER_AREA)
    b1 = np.clip(b1.astype(np.float32) * np.array([1.04, 1.0, 0.97]), 0, 255).astype(np.uint8)
    cw, ch = int(W / 1.18), int(H / 1.18)
    b1_med = cv2.resize(b1[int(H*0.14):int(H*0.14)+ch, int(W*0.08):int(W*0.08)+cw], (W, H), interpolation=cv2.INTER_CUBIC)
    cw2, ch2 = int(W * 0.62), int(H * 0.62)
    b1_cu = cv2.resize(b1[int(H*0.10):int(H*0.10)+ch2, int(W*0.24):int(W*0.24)+cw2], (W, H), interpolation=cv2.INTER_CUBIC)
    b1_cu = np.clip(cv2.GaussianBlur(b1_cu, (31, 31), 0).astype(np.float32) * 0.72 + np.array([22, 18, 12]), 0, 255).astype(np.uint8)

    b3_raw = cv2.resize(cv2.imread(BG3_PATH), (W, H), interpolation=cv2.INTER_AREA)
    # Act 3 sepia-cream nostalgic memory palette (#F2E5C9 / #C99D6B / #9C5D4A)
    gray = cv2.cvtColor(b3_raw, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    sepia = np.dstack([gray * 165 + 24, gray * 205 + 28, gray * 238 + 30])
    b3_sepia = np.clip(b3_raw.astype(np.float32) * 0.42 + sepia * 0.58, 0, 255).astype(np.uint8)
    b3_sepia_cu = np.clip(cv2.GaussianBlur(b3_sepia, (27, 27), 0).astype(np.float32) * 0.85 + np.array([14, 24, 34]), 0, 255).astype(np.uint8)

    # Act 4 radiant golden dawn (#F6B07A / #FFE29B / #7CA7C9)
    b3_dawn = np.clip(b3_raw.astype(np.float32) * np.array([1.02, 1.03, 1.06]), 0, 255).astype(np.uint8)
    return b1, b1_med, b1_cu, b3_sepia, b3_sepia_cu, b3_dawn

def fmt_ass_time(t):
    h, m, s = int(t // 3600), int((t % 3600) // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass():
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Nar,Noto Sans Myanmar,28,&H00F4EFE4,&H000000FF,&HB8101622,&H80080B12,-1,0,0,0,100,100,0,0,1,2.5,1.6,2,56,56,30,1
Style: Mk,Noto Sans Myanmar,29,&H00FFE6B8,&H000000FF,&HB8101622,&H80080B12,-1,0,0,0,100,100,0,0,1,2.5,1.6,2,56,56,30,1
Style: Um,Noto Sans Myanmar,29,&H00FFF2D6,&H000000FF,&HB8141210,&H80080B12,-1,0,0,0,100,100,0,0,1,2.5,1.6,2,56,56,30,1
Style: Th,Noto Sans Myanmar,28,&H00F8E6F0,&H000000FF,&HB8181420,&H80080B12,-1,0,0,0,100,100,0,0,1,2.5,1.6,2,56,56,30,1
Style: TitleMM,Noto Sans Myanmar,74,&H00FFE6A8,&H000000FF,&HA0141A26,&H00000000,-1,0,0,0,100,100,0,0,1,3.0,2.2,5,40,40,20,1
Style: TitleEN,DejaVu Sans,22,&H00E8EEF5,&H000000FF,&H80141A26,&H00000000,0,1,0,0,100,100,3,0,1,1.0,1.0,5,40,40,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for _, _, _, style, text, t0, t1 in EVENTS:
        lines.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},{style},,0,0,0,,{{\\fad(260,260)}}{text}")
    lines.append(f"Dialogue: 1,{fmt_ass_time(96.0)},{fmt_ass_time(101.8)},TitleMM,,0,0,0,,{{\\pos(640,330)\\fad(900,500)}}စကားတောင်းစား")
    lines.append(f"Dialogue: 1,{fmt_ass_time(96.5)},{fmt_ass_time(101.8)},TitleEN,,0,0,0,,{{\\pos(640,400)\\fad(900,500)}}THE WORD BEGGAR")
    with open(OUT_ASS, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + "\n")

def load_mp3_pcm(path, sr=44100):
    r = subprocess.run([".venv/bin/ffmpeg", "-y", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0

def synth_audio():
    from scipy.signal import butter, sosfilt
    sr = 44100
    n = int(TOTAL_DUR * sr)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(42)

    white = rng.standard_normal(n).astype(np.float32)
    sos_bed = butter(2, [350, 3600], btype="bandpass", fs=sr, output="sos")
    sos_rum = butter(2, 220, btype="lowpass", fs=sr, output="sos")
    rain = sosfilt(sos_bed, white) * 0.052 + sosfilt(sos_rum, white) * 0.075
    # Rain gently stops for Act 3 sunlit memory & Act 4 Golden Dawn!
    rain_env = np.where(t < 77.5, 1.0, np.clip((80.5 - t) / 3.0, 0.0, 1.0))
    rain_env *= np.clip(t / 1.5, 0.0, 1.0)
    mix = rain * rain_env

    # Drip plinks during rain acts (0–78s)
    for dt in np.arange(0.6, 77.0, 1.45):
        s0 = int(max(0, dt + rng.uniform(-0.3, 0.3)) * sr)
        L = int(0.08 * sr)
        if s0 + L < n:
            da = np.arange(L, dtype=np.float32) / sr
            mix[s0:s0+L] += np.sin(2 * np.pi * rng.uniform(1180, 1750) * da) * np.exp(-da * 55.0) * 0.016

    def add_note(start_s, freq, dur_s=6.0, amp=0.05):
        s0 = int(start_s * sr)
        L = min(n - s0, int(dur_s * sr))
        if L <= 0:
            return
        nt = np.arange(L, dtype=np.float32) / sr
        env = (1.0 - np.exp(-nt * 30.0)) * np.exp(-nt * (1.2 / max(1.0, dur_s * 0.35)))
        tone = (np.sin(2*np.pi*freq*nt)*0.72 + np.sin(2*np.pi*freq*2*nt)*0.20*np.exp(-nt*2.2) + np.sin(2*np.pi*freq*3*nt)*0.06*np.exp(-nt*4.5))
        mix[s0:s0+L] += tone * env * amp

    # Sparse felt piano across all 4 acts — shifts from melancholic minor to hopeful major dawn!
    chords = [
        (1.0,  [146.83, 220.00, 261.63, 329.63], 0.035), # Dm9
        (9.5,  [116.54, 174.61, 220.00, 293.66], 0.033), # Bbmaj7
        (18.5, [130.81, 196.00, 220.00, 261.63], 0.031), # C6
        (27.5, [110.00, 164.81, 196.00, 246.94], 0.035), # Am9
        (36.0, [146.83, 220.00, 261.63, 329.63], 0.033), # Dm9
        (43.2, [116.54, 174.61, 220.00, 293.66], 0.036), # Bbmaj7
        (53.0, [130.81, 196.00, 246.94, 329.63], 0.034), # Cmaj7 (Thiri)
        (62.0, [110.00, 164.81, 220.00, 261.63], 0.034), # Am
        (71.0, [116.54, 174.61, 220.00, 293.66], 0.036), # Bbmaj7 (healing)
        (79.5, [174.61, 220.00, 261.63, 329.63], 0.035), # Fmaj7 (Nwe Oo warmth)
        (86.0, [130.81, 196.00, 246.94, 329.63], 0.034), # Cmaj7
        (90.5, [174.61, 261.63, 329.63, 392.00], 0.040), # Fmaj9 (Golden Dawn!)
        (95.5, [261.63, 329.63, 392.00, 523.25], 0.042), # C major peace resolution!
    ]
    for st, freqs, amp in chords:
        for i, fr in enumerate(freqs):
            add_note(st + i * 0.14, fr, dur_s=8.5, amp=amp)

    # Golden spark chimes (Act 1 & Act 2!)
    for st, fr in [(45.2, 698.46), (46.8, 880.00), (48.2, 1046.50), (68.0, 880.00), (70.0, 1046.50), (72.0, 1318.51), (95.0, 1046.50)]:
        add_note(st, fr, dur_s=4.5, amp=0.038)

    for fname, t0, gain, _, _, _, _ in EVENTS:
        if not fname:
            continue
        pcm = load_mp3_pcm(os.path.join(AUDIO_DIR, fname), sr)
        s0 = int(t0 * sr)
        L = min(n - s0, len(pcm))
        duck = np.ones(n, dtype=np.float32)
        duck[s0:s0+L] = 0.62
        mix *= duck
        mix[s0:s0+L] += pcm[:L] * gain

    peak = np.max(np.abs(mix))
    if peak > 0.92:
        mix = mix * (0.90 / peak)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.clip(mix * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"AUDIO READY: {OUT_WAV} (peak={peak:.2f})")

class RainOverlay:
    def __init__(self, count=145):
        rng = np.random.default_rng(7)
        self.x = rng.uniform(0, W, count).astype(np.float32)
        self.y = rng.uniform(0, H, count).astype(np.float32)
        self.depth = rng.uniform(0.35, 1.0, count).astype(np.float32)
        self.speed = 620.0 + self.depth * 820.0
        self.length = 12.0 + self.depth * 30.0
        self.slant = -0.18

    def draw(self, canvas_bgr, dt=1.0/FPS, intensity=1.0):
        layer = np.zeros_like(canvas_bgr)
        n = int(len(self.x) * intensity)
        for i in range(n):
            d = float(self.depth[i])
            x1, y1, L = float(self.x[i]), float(self.y[i]), float(self.length[i])
            c = int(145 + d * 80)
            cv2.line(layer, (int(x1), int(y1)), (int(x1 + L * self.slant), int(y1 + L)),
                     (c, int(c*0.97), int(c*0.90)), 1 if d < 0.78 else 2, cv2.LINE_AA)
            self.y[i] += self.speed[i] * dt
            self.x[i] += self.speed[i] * self.slant * dt
            if self.y[i] > H + 20 or self.x[i] < -40:
                self.y[i] = -30.0
                self.x[i] = (self.x[i] + W + 120.0) % (W + 120.0)
        cv2.addWeighted(canvas_bgr, 1.0, layer, 0.34, 0, dst=canvas_bgr)

def main():
    write_ass()
    synth_audio()
    b1, b1_med, b1_cu, b3_sepia, b3_sepia_cu, b3_dawn = make_bgs()

    # Load all 3 character families
    seq01 = {k: load_cel(f"act01_seq01_f{k:04d}.png") for k in [6, 7, 8, 10, 11, 16]}
    seq02 = {k: load_cel(f"act01_seq02_f{k:04d}.png") for k in [3, 5, 10, 12, 14, 16]}
    seq03_walk = [load_cel(f"act01_seq03_f{k:04d}.png", flip=True) for k in [1, 2, 3, 4, 5, 6, 7]]
    seq03_stop = {k: load_cel(f"act01_seq03_f{k:04d}.png", flip=True) for k in [15, 17]}
    seq04 = {k: load_cel(f"act01_seq04_f{k:04d}.png") for k in [1, 2, 5, 8, 13]}
    seq05 = {k: load_cel(f"act01_seq05_f{k:04d}.png") for k in [1, 4, 5, 7, 10, 14, 16]}
    th_walk = [load_cel(f"act02_seq01_f{k:04d}.png") for k in [1, 3, 5, 3]]
    th_stop = load_cel("act02_seq01_f0009.png")
    th_cu = {k: load_cel(f"act02_seq02_f{k:04d}.png") for k in [1, 4, 7, 10, 13, 16]}
    nw = {k: load_cel(f"act03_nweoo_f{k:04d}.png") for k in [1, 4, 7, 10, 13, 16]}

    cmd = [
        ".venv/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", OUT_WAV,
        "-vf", f"ass={OUT_ASS}:fontsdir=work_fonts",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27",
        "-maxrate", "380k", "-bufsize", "760k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "64k",
        "-shortest", "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    rain = RainOverlay(count=145)
    blink_cycle = [11, 11, 11, 11, 11, 11, 10, 7, 8, 8, 7, 10, 11, 11, 11, 11]

    for fi in range(TOTAL_FRAMES):
        t = fi / FPS

        # ===================== ACT 1 =====================
        if t < 19.0:
            frame = b1.copy()
            um_x, um_y, um_s = 535, 622, 0.56
            draw_contact_shadow(frame, um_x, um_y - 10, 102, 22, 0.48)
            draw_glow(frame, 775, 195, 145, (62, 154, 240), 0.18)
            if t < 10.6:
                u_cel = seq01[blink_cycle[int(t * 8.0) % len(blink_cycle)]]
            elif t < 11.4:
                u_cel = seq01[16]
            elif t < 14.2:
                m = [3, 5, 10, 12, 14, 16]
                u_cel = seq02[m[min(len(m)-1, int(((t - 11.4)/2.8)*len(m)))]]
            else:
                u_cel = seq02[16]
            alpha_blit(frame, u_cel, um_x, um_y, um_s, warm_tint=0.25, cool_shift=1.0)
            if t >= 14.8:
                wt = t - 14.8
                if wt < 3.25:
                    mk_x = 1320.0 + (825.0 - 1320.0) * (wt / 3.25)
                    mk_cel = seq03_walk[int(wt * 9.0) % len(seq03_walk)]
                elif wt < 3.60:
                    mk_x = 825.0 - (wt - 3.25) * 55.0
                    mk_cel = seq03_stop[15]
                else:
                    mk_x, mk_cel = 805.0, seq03_stop[17]
                draw_contact_shadow(frame, mk_x, 624, 48, 14, 0.45)
                alpha_blit(frame, mk_cel, mk_x, 630, 0.68, warm_tint=0.18, cool_shift=1.0)
            rain.draw(frame, intensity=1.0)
            if t < 1.1:
                frame = (frame.astype(np.float32) * (t / 1.1)).astype(np.uint8)

        elif t < 36.4:
            frame = b1_med.copy()
            draw_contact_shadow(frame, 468, 624, 128, 26, 0.48)
            draw_contact_shadow(frame, 822, 640, 62, 17, 0.44)
            draw_glow(frame, 665, 130, 165, (62, 154, 240), 0.20)
            u_cel = seq04[1] if t < 27.5 else (seq04[2] if t < 27.9 else (seq04[5] if t < 28.4 else (seq04[8] if t < 29.8 else seq04[13])))
            alpha_blit(frame, u_cel, 468, 636, 0.72, warm_tint=0.35, cool_shift=1.0)
            alpha_blit(frame, seq03_stop[17], 822, 646 + math.sin(t * 2.1) * 1.6, 0.86, warm_tint=0.20, cool_shift=1.0)
            rain.draw(frame, intensity=0.86)

        elif t < 38.6:
            frame = b1_cu.copy()
            draw_glow(frame, 930, 170, 260, (62, 154, 240), 0.28)
            lt = t - 36.4
            mk_cu = seq05[1] if lt < 0.35 else (seq05[4 if int(lt*7)%2==0 else 5] if lt < 1.3 else seq05[1])
            alpha_blit(frame, mk_cu, 650, 745, 1.28, warm_tint=0.22, cool_shift=1.0)
            rain.draw(frame, intensity=0.52)

        elif t < 42.5:
            frame = b1_med.copy()
            draw_contact_shadow(frame, 468, 624, 128, 26, 0.48)
            draw_contact_shadow(frame, 822, 640, 62, 17, 0.44)
            alpha_blit(frame, seq04[13], 468, 636, 0.72, warm_tint=0.40, cool_shift=1.0)
            alpha_blit(frame, seq03_stop[17], 822, 646, 0.86, warm_tint=0.20, cool_shift=1.0)
            rain.draw(frame, intensity=0.78)

        elif t < 47.2:
            frame = b1_cu.copy()
            lt = t - 42.5
            seq_k = [(0.35, 1), (0.85, 4), (1.45, 5), (2.25, 7), (2.95, 10), (3.65, 14), (99, 16)]
            mk_cu = seq05[next(k for lim, k in seq_k if lt < lim)]
            warm = np.clip((lt - 1.2) / 1.8, 0.0, 1.0)
            draw_glow(frame, 930, 170, 260, (62, 154, 240), 0.25)
            alpha_blit(frame, mk_cu, 650, 745, 1.28, warm_tint=0.20 + warm * 0.55, cool_shift=0.8)
            if lt >= 1.4:
                pt = lt - 1.4
                fp = np.clip(pt / 0.65, 0.0, 1.0)
                px = 812.0 + pt * 36.0 + math.sin(pt * 2.7) * 8.0
                py = 492.0 - pt * 26.0 + math.cos(pt * 3.1) * 7.0
                draw_glow(frame, px, py, 86, (95, 200, 255), 0.52 * fp)
                draw_glow(frame, px, py, 28, (185, 240, 255), 0.92 * fp)
            rain.draw(frame, intensity=0.45)

        elif t < 50.0:
            frame = b1_med.copy()
            draw_contact_shadow(frame, 468, 624, 128, 26, 0.48)
            draw_contact_shadow(frame, 822, 640, 62, 17, 0.44)
            pt = t - 47.2
            cup_x, cup_y = 405, 587
            if pt >= 1.5:
                draw_glow(frame, cup_x, cup_y, 120, (100, 195, 255), 0.45 * np.clip((pt-1.5)/0.6, 0, 1))
            alpha_blit(frame, seq04[13 if pt < 1.3 else 1], 468, 636, 0.72, warm_tint=0.45, cool_shift=0.8)
            alpha_blit(frame, seq03_stop[17], 822, 646, 0.86, warm_tint=0.22, cool_shift=0.8)
            if pt < 1.7:
                u = pt / 1.7
                e = u * u * (3 - 2 * u)
                px = 780 + (cup_x - 780) * e + math.sin(u * math.pi * 2) * 24 * (1 - u)
                py = 250 + (cup_y - 250) * e
                draw_glow(frame, px, py, 68, (120, 210, 255), 0.62)
                draw_glow(frame, px, py, 22, (200, 244, 255), 0.95)
            else:
                draw_glow(frame, cup_x, cup_y, 76, (120, 210, 255), 0.58)
                draw_glow(frame, cup_x, cup_y, 26, (200, 244, 255), 0.74)
            rain.draw(frame, intensity=0.58)

        # ===================== ACT 2: THIRI =====================
        elif t < 54.5:
            frame = b1_med.copy()
            lt = t - 50.0
            draw_contact_shadow(frame, 468, 624, 128, 26, 0.48)
            draw_glow(frame, 405, 587, 115, (100, 195, 255), 0.48)
            alpha_blit(frame, seq04[13], 468, 636, 0.72, warm_tint=0.45, cool_shift=0.8)
            if lt < 3.4:
                tx = 1310.0 + (820.0 - 1310.0) * (lt / 3.4)
                t_cel = th_walk[int(lt * 8.0) % len(th_walk)]
            else:
                tx, t_cel = 815.0, th_stop
            draw_contact_shadow(frame, tx, 640, 56, 16, 0.45)
            alpha_blit(frame, t_cel, tx, 646, 0.86, warm_tint=0.22, cool_shift=0.8)
            rain.draw(frame, intensity=0.68)

        elif t < 73.1:
            # Emotional close-up: Thiri's confession + 7 swirling golden embers!
            frame = b1_cu.copy()
            lt = t - 54.5
            draw_glow(frame, 360, 180, 260, (62, 154, 240), 0.24)
            if lt < 2.2:
                tc = th_cu[1]
            elif lt < 5.0:
                tc = th_cu[4]
            elif lt < 10.5:
                tc = th_cu[7 if int(lt*2.4)%2==0 else 10]
            elif lt < 15.0:
                tc = th_cu[10 if int(lt*2.0)%2==0 else 7]
            else:
                tc = th_cu[13]
            alpha_blit(frame, tc, 640, 742, 1.24, warm_tint=0.25 + np.clip((lt - 6.0)/8.0, 0, 0.45), cool_shift=0.5)
            # 7 rising luminous golden embers!
            if lt >= 9.0:
                et = lt - 9.0
                for k in range(7):
                    dk = et - k * 0.55
                    if dk > 0:
                        fa = np.clip(dk / 0.6, 0, 1) * np.clip((9.5 - dk) / 2.0, 0, 1)
                        ex = 560 + (k - 3) * 32 + math.sin(dk * 1.9 + k * 1.4) * 36
                        ey = 500 - dk * 42
                        draw_glow(frame, ex, ey, 42, (95, 200, 255), 0.45 * fa)
                        draw_glow(frame, ex, ey, 14, (195, 244, 255), 0.88 * fa)
            rain.draw(frame, intensity=0.38)

        elif t < 79.4:
            # U Myat comforts Thiri ("အခု ခဏလောက် မောလို့ ရပြီနော်။") + relieved smile!
            lt = t - 73.1
            if lt < 3.6:
                frame = b1_med.copy()
                draw_contact_shadow(frame, 468, 624, 128, 26, 0.48)
                draw_contact_shadow(frame, 815, 640, 56, 16, 0.44)
                draw_glow(frame, 405, 587, 145, (100, 195, 255), 0.56)
                alpha_blit(frame, seq04[13], 468, 636, 0.72, warm_tint=0.50)
                alpha_blit(frame, th_stop, 815, 646, 0.86, warm_tint=0.28)
                rain.draw(frame, intensity=0.42)
            else:
                frame = b1_cu.copy()
                alpha_blit(frame, th_cu[16], 640, 742, 1.24, warm_tint=0.55)
                for k in range(3):
                    draw_glow(frame, 480 + k*160, 260 + math.sin(t+k)*20, 48, (110, 210, 255), 0.35)
                rain.draw(frame, intensity=0.28)

        # ===================== ACT 3: NWE OO FLASHBACK =====================
        elif t < 89.6:
            lt = t - 79.4
            if lt < 3.2:
                frame = b3_sepia.copy()
                alpha_blit(frame, nw[1] if lt < 1.6 else nw[4], 640 - (0 if lt < 1.6 else (lt-1.6)*35), 650, 0.84, warm_tint=0.65)
            else:
                frame = b3_sepia_cu.copy()
                if lt < 5.2:
                    nc = nw[7]
                elif lt < 7.2:
                    nc = nw[10]
                elif lt < 8.7:
                    nc = nw[13]
                else:
                    nc = nw[16]
                alpha_blit(frame, nc, 640, 738, 1.22, warm_tint=0.58)
            # Soft sunlit nostalgia dust motes
            for k in range(8):
                fx = (k * 175 + t * 18) % W
                fy = 120 + (k * 73 + math.sin(t * 0.8 + k) * 40) % 480
                draw_glow(frame, fx, fy, 34, (150, 220, 250), 0.24)
            # Cross-fade in from rain & out toward Golden Dawn
            if lt < 0.8:
                frame = (frame.astype(np.float32) * (lt / 0.8)).astype(np.uint8)
            elif lt > 9.3:
                fade = np.clip((10.2 - lt) / 0.9, 0.0, 1.0)
                cream = np.full_like(frame, (200, 229, 242))
                frame = cv2.addWeighted(frame, fade, cream, 1.0 - fade, 0)

        # ===================== ACT 4: GOLDEN DAWN FINALE =====================
        else:
            lt = t - 89.6
            frame = b3_dawn.copy()
            # Gentle sunrise rays glow
            draw_glow(frame, 290, 220, 320, (125, 220, 255), 0.25)
            draw_contact_shadow(frame, 445, 628, 118, 24, 0.36)
            draw_contact_shadow(frame, 835, 640, 52, 15, 0.34)
            draw_glow(frame, 388, 582, 105, (140, 225, 255), 0.42)
            alpha_blit(frame, seq04[13], 445, 638, 0.68, warm_tint=0.55)
            alpha_blit(frame, seq03_stop[17], 835, 646, 0.82, warm_tint=0.45)
            # Ascending golden dawn dust motes toward the clearing sky
            for k in range(10):
                fx = 180 + k * 98 + math.sin(t * 0.7 + k * 1.2) * 28
                fy = 620 - ((lt * (24 + k * 3) + k * 55) % 540)
                draw_glow(frame, fx, fy, 26, (140, 228, 255), 0.34)
            if lt < 0.9:
                cream = np.full_like(frame, (200, 229, 242))
                frame = cv2.addWeighted(frame, lt / 0.9, cream, 1.0 - lt / 0.9, 0)
            if t >= 95.4:
                fa = np.clip((t - 95.4) / 1.4, 0.0, 0.72)
                dusk = np.full_like(frame, (62, 46, 30))
                frame = cv2.addWeighted(frame, 1.0 - fa, dusk, fa, 0)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed ({rc}):\n{err[-1500:]}")
    if os.path.exists(OUT_WAV):
        os.remove(OUT_WAV)

    # Extract 6-frame QA contact sheet directly from burned-in MP4!
    ts = [
        ("Act1_17s_Walk", 17.2),
        ("Act1_45s_GoldWord", 45.0),
        ("Act2_65s_ThiriCry", 65.5),
        ("Act2_77s_ThiriSmile", 77.6),
        ("Act3_85s_NweOo", 85.2),
        ("Act4_97s_DawnTitle", 97.6),
    ]
    board = Image.new("RGB", (1920, 720), (16, 20, 30))
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 19)
    for i, (lbl, tt) in enumerate(ts):
        p = f"/tmp/qa4_{i}.jpg"
        subprocess.run([".venv/bin/ffmpeg", "-y", "-ss", str(tt), "-i", OUT_MP4, "-frames:v", "1", p], stderr=subprocess.DEVNULL, check=True)
        im = Image.open(p).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
        r_i, c_i = divmod(i, 3)
        board.paste(im, (c_i * 640, r_i * 360))
        draw.rectangle([c_i*640+8, r_i*360+8, c_i*640+245, r_i*360+36], fill=(16, 20, 30))
        draw.text((c_i*640+14, r_i*360+11), lbl, fill=(255, 224, 150), font=font)
        os.remove(p)
    board.save(OUT_QA, "JPEG", quality=82)
    print(f"DONE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
    print(f"QA:   {OUT_QA} ({os.path.getsize(OUT_QA)//1024} KB)")

if __name__ == "__main__":
    main()
