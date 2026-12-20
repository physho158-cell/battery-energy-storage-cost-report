"""
3-Layer Multiplane Opening Scene Cel Animation Renderer for:
  "စကားတောင်းစား" (The Word Beggar) — Act 1 Opening (seq01–seq05)

Layer 1: Locked static painted background (REF_LOC_01_Rainy_Station.jpg, 0% jitter)
Layer 2: 37 hand-drawn chroma-keyed RGBA cel frames running at 8–10 FPS
Layer 3: Procedural 24 FPS rain streaks, awning drip splashes, lamp bloom,
         glowing golden word particle (#FFD278 -> #FFF4C8) + crisp Burmese subtitles.
"""

import os
import re
import math
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
FPS = 24
TOTAL_DUR = 54.0
TOTAL_FRAMES = int(TOTAL_DUR * FPS)

ROOT = "word_beggar"
BG_PATH = os.path.join(ROOT, "refs", "REF_LOC_01_Rainy_Station.jpg")
CEL_DIR = os.path.join(ROOT, "cel_rgba")
AUDIO_DIR = os.path.join(ROOT, "audio")
FONT_MM = "work_fonts/NotoSansMyanmar_700Bold.ttf"
OUT_MP4 = os.path.join(ROOT, "TheWordBeggar_Act1_Opening_Cel.mp4")
OUT_ASS = os.path.join(ROOT, "opening_subs.ass")
OUT_WAV = os.path.join(ROOT, "opening_mix_tmp.wav")
OUT_QA = os.path.join(ROOT, "QA_act1_opening.jpg")

# ---------------------------------------------------------------------
# Timeline (seconds) — locked to actual generated MP3 clip durations
# ---------------------------------------------------------------------
AUDIO_EVENTS = [
    ("01_nar_open.mp3",    2.20, 1.00, "နောက်ခံ",  "ဒီမြို့မှာ မိုးရွာပြီဆိုရင် လူတွေဟာ ထီးအောက်မှာ ကိုယ့်မျက်နှာကို ဖွက်ထားတတ်ကြတယ်။", 2.20, 8.60),
    (None,                 0.00, 0.00, "နောက်ခံ",  "ဘာလို့လဲဆိုတော့ မပြောဖြစ်ခဲ့တဲ့ စကားတွေကို ဘယ်သူ့ကိုမှ မမြင်စေချင်လို့ပါ။", 8.60, 14.65),
    ("02_mk_scoff.mp3",   19.10, 1.05, "မင်းခန့်", "ဦးလေး… ဒီခေတ်ကြီးမှာ စကားအစစ်က ထမင်းဝလို့လား။ အလကား ပေးရင်တောင် ဘယ်သူမှ ယူချင်ကြတာ မဟုတ်ဘူး။", 19.10, 27.40),
    ("03_umyat_reply.mp3",27.90, 1.05, "ဦးမြတ်",  "ထမင်းတော့ မဝဘူးပေါ့ သားရယ်။ ဒါပေမဲ့ မပြောဖြစ်တဲ့ စကားကို ရင်ထဲသိမ်းထားရင် နှလုံးသားက ပိုဆာတတ်တယ်ကွ။", 27.90, 36.25),
    ("04_mk_ask.mp3",     36.60, 1.05, "မင်းခန့်", "…ဘာစကားမဆိုလား?", 36.60, 38.45),
    ("05_umyat_one.mp3",  38.75, 1.05, "ဦးမြတ်",  "တစ်ခွန်းပဲ။ စိတ်ထဲက အစစ်အမှန်ဆို ရပြီ။", 38.75, 42.45),
    ("06_mk_sorry.mp3",   42.80, 1.12, "မင်းခန့်", "မေမေ့ကို ဖုန်းပြန်မဆက်မိတဲ့အတွက်… ကျွန်တော် တကယ် အားနာနေတယ်။", 42.80, 47.20),
]

# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def load_cel(name, flip=False):
    p = os.path.join(CEL_DIR, name)
    im = Image.open(p).convert("RGBA")
    arr = np.array(im)
    if flip:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return arr

def alpha_blit(canvas_bgr, rgba, cx, bottom_y, scale=1.0, opacity=1.0, warm_tint=0.0):
    """Composite RGBA cel onto BGR uint8 canvas anchored at (center_x, bottom_y)."""
    ch, cw = rgba.shape[:2]
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    if (nw, nh) != (cw, ch):
        interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
        spr = cv2.resize(rgba, (nw, nh), interpolation=interp)
    else:
        spr = rgba
    x0 = int(round(cx - nw / 2.0))
    y0 = int(round(bottom_y - nh))
    # Clip to canvas
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(W, x0 + nw), min(H, y0 + nh)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sx0, sy0 = cx0 - x0, cy0 - y0
    sx1, sy1 = sx0 + (cx1 - cx0), sy0 + (cy1 - cy0)
    patch = spr[sy0:sy1, sx0:sx1].astype(np.float32)
    alpha = (patch[:, :, 3:4] / 255.0) * opacity
    # Convert RGB -> BGR and apply subtle environmental slate/amber integration
    rgb = patch[:, :, :3]
    bgr = rgb[:, :, ::-1].copy()
    # Slight cool rainy night harmonization (preserves skin warmth & ink crispness)
    bgr[:, :, 0] = np.clip(bgr[:, :, 0] * 1.03 + 2.0, 0, 255)
    bgr[:, :, 2] = np.clip(bgr[:, :, 2] * (0.98 + warm_tint * 0.14), 0, 255)
    bgr[:, :, 1] = np.clip(bgr[:, :, 1] * (0.99 + warm_tint * 0.06), 0, 255)
    roi = canvas_bgr[cy0:cy1, cx0:cx1].astype(np.float32)
    canvas_bgr[cy0:cy1, cx0:cx1] = np.clip(bgr * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)

def draw_contact_shadow(canvas_bgr, cx, cy, rx, ry, alpha=0.45):
    overlay = canvas_bgr.copy()
    cv2.ellipse(overlay, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, (14, 18, 24), -1)
    cv2.GaussianBlur(overlay, (21, 13), 0, dst=overlay)
    cv2.addWeighted(overlay, alpha, canvas_bgr, 1.0 - alpha, 0, dst=canvas_bgr)

def draw_glow(canvas_bgr, x, y, radius, bgr_color=(120, 210, 255), intensity=0.55):
    """Add soft additive warm glow halo without full-frame blur cost."""
    r = int(radius)
    x0, y0 = max(0, int(x) - r), max(0, int(y) - r)
    x1, y1 = min(W, int(x) + r), min(H, int(y) + r)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    dist2 = (xx - x) ** 2 + (yy - y) ** 2
    falloff = np.exp(-dist2 / max(1.0, (radius * 0.42) ** 2))[:, :, None] * intensity
    roi = canvas_bgr[y0:y1, x0:x1].astype(np.float32)
    col = np.array(bgr_color, dtype=np.float32)[None, None, :]
    canvas_bgr[y0:y1, x0:x1] = np.clip(roi + col * falloff, 0, 255).astype(np.uint8)

def make_bg_variants():
    src = cv2.imread(BG_PATH, cv2.IMREAD_COLOR)
    bg_wide = cv2.resize(src, (W, H), interpolation=cv2.INTER_AREA)
    # Subtle evening slate color grade for unified cel harmony
    bg_wide_f = bg_wide.astype(np.float32)
    bg_wide_f[:, :, 0] *= 1.04
    bg_wide_f[:, :, 2] *= 0.97
    bg_wide = np.clip(bg_wide_f, 0, 255).astype(np.uint8)

    # Medium locked framing (subtle push-in around station arch warm pool)
    cw, ch = int(W / 1.18), int(H / 1.18)
    mx0, my0 = int(W * 0.08), int(H * 0.14)
    bg_med = cv2.resize(bg_wide[my0:my0+ch, mx0:mx0+cw], (W, H), interpolation=cv2.INTER_CUBIC)

    # Soft bokeh background for intimate close-up seq05 (Makoto Shinkai depth-of-field!)
    cx0, cy0 = int(W * 0.24), int(H * 0.10)
    cw2, ch2 = int(W * 0.62), int(H * 0.62)
    bg_cu = cv2.resize(bg_wide[cy0:cy0+ch2, cx0:cx0+cw2], (W, H), interpolation=cv2.INTER_CUBIC)
    bg_cu = cv2.GaussianBlur(bg_cu, (31, 31), 0)
    bg_cu = np.clip(bg_cu.astype(np.float32) * 0.72 + np.array([22, 18, 12]), 0, 255).astype(np.uint8)
    return bg_wide, bg_med, bg_cu

# ---------------------------------------------------------------------
# Build Burmese ASS subtitles (exact font & crisp shadow readability)
# ---------------------------------------------------------------------
def fmt_ass_time(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass():
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Nar,Noto Sans Myanmar,30,&H00F4EFE4,&H000000FF,&HB0101622,&H80080B12,-1,0,0,0,100,100,0,0,1,2.6,1.8,2,54,54,32,1
Style: Mk,Noto Sans Myanmar,31,&H00FFE6B8,&H000000FF,&HB0101622,&H80080B12,-1,0,0,0,100,100,0,0,1,2.6,1.8,2,54,54,32,1
Style: Um,Noto Sans Myanmar,31,&H00FFF2D6,&H000000FF,&HB0141210,&H80080B12,-1,0,0,0,100,100,0,0,1,2.6,1.8,2,54,54,32,1
Style: TitleMM,Noto Sans Myanmar,72,&H00FFE6A8,&H000000FF,&HA0101420,&H00000000,-1,0,0,0,100,100,0,0,1,2.8,2.2,5,40,40,20,1
Style: TitleEN,DejaVu Sans,22,&H00D8E2EE,&H000000FF,&H80101420,&H00000000,0,1,0,0,100,100,3,0,1,1.0,1.0,5,40,40,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for _, _, _, spk, text, t0, t1 in AUDIO_EVENTS:
        style = "Nar" if spk == "နောက်ခံ" else ("Mk" if spk == "မင်းခန့်" else "Um")
        clean = text.replace("\n", "\\N")
        lines.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},{style},,0,0,0,,{{\\fad(260,260)}}{clean}")
    # Title card at 50.4 – 53.9s
    lines.append(f"Dialogue: 1,{fmt_ass_time(50.3)},{fmt_ass_time(53.9)},TitleMM,,0,0,0,,{{\\pos(640,335)\\fad(900,450)}}စကားတောင်းစား")
    lines.append(f"Dialogue: 1,{fmt_ass_time(50.7)},{fmt_ass_time(53.9)},TitleEN,,0,0,0,,{{\\pos(640,402)\\fad(900,450)}}THE WORD BEGGAR")
    with open(OUT_ASS, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + "\n")

# ---------------------------------------------------------------------
# Synthesize Rain Ambience + Minimalist Felt Piano + Voiceover Mix
# ---------------------------------------------------------------------
def load_mp3_pcm(path, sr=44100):
    r = subprocess.run(
        [".venv/bin/ffmpeg", "-y", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True
    )
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0

def synth_audio():
    import wave
    sr = 44100
    n = int(TOTAL_DUR * sr)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(42)

    # 1. Soft atmospheric rain (band-filtered noise + gentle zinc roof drips)
    white = rng.standard_normal(n).astype(np.float32)
    # Simple warm 1-pole low-pass / rain hiss blend
    rain = np.zeros(n, dtype=np.float32)
    lp = 0.0
    # Vectorized-ish fast filter via scipy if available
    try:
        from scipy.signal import butter, sosfilt
        sos_bed = butter(2, [350, 3600], btype="bandpass", fs=sr, output="sos")
        sos_rum = butter(2, 220, btype="lowpass", fs=sr, output="sos")
        rain = sosfilt(sos_bed, white) * 0.055 + sosfilt(sos_rum, white) * 0.085
    except Exception:
        rain = white * 0.04

    # Awning drip plinks
    for dt in np.arange(0.6, TOTAL_DUR - 0.5, 1.35):
        jitter = rng.uniform(-0.35, 0.35)
        s0 = int(max(0, dt + jitter) * sr)
        L = int(0.08 * sr)
        if s0 + L >= n:
            continue
        dt_arr = np.arange(L, dtype=np.float32) / sr
        f0 = rng.uniform(1150, 1750)
        plink = np.sin(2 * np.pi * f0 * dt_arr) * np.exp(-dt_arr * 55.0) * 0.018
        rain[s0:s0+L] += plink

    # Fade rain in/out softly
    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((TOTAL_DUR - t) / 2.2, 0.0, 1.0)
    mix = rain * fade_in * fade_out

    # 2. Minimalist solo upright felt-piano score (sparse warm chords!)
    def add_note(start_s, freq, dur_s=5.5, amp=0.055):
        s0 = int(start_s * sr)
        L = min(n - s0, int(dur_s * sr))
        if L <= 0:
            return
        nt = np.arange(L, dtype=np.float32) / sr
        env = (1.0 - np.exp(-nt * 32.0)) * np.exp(-nt * (1.25 / max(1.0, dur_s * 0.35)))
        tone = (
            np.sin(2 * np.pi * freq * nt) * 0.72 +
            np.sin(2 * np.pi * freq * 2.0 * nt) * 0.20 * np.exp(-nt * 2.2) +
            np.sin(2 * np.pi * freq * 3.0 * nt) * 0.06 * np.exp(-nt * 4.5)
        )
        mix[s0:s0+L] += tone * env * amp

    # Dm9 -> Bbmaj7 -> C6 -> Am7 sparse nocturnal progression
    chords = [
        (1.0,  [146.83, 220.00, 261.63, 329.63], 0.036),  # Dm9
        (9.5,  [116.54, 174.61, 220.00, 293.66], 0.034),  # Bbmaj7
        (18.5, [130.81, 196.00, 220.00, 261.63], 0.032),  # C6
        (27.5, [110.00, 164.81, 196.00, 246.94], 0.036),  # Am9
        (36.0, [146.83, 220.00, 261.63, 329.63], 0.034),  # Dm9
        (43.2, [116.54, 174.61, 220.00, 293.66], 0.038),  # Bbmaj7
    ]
    for st, freqs, amp in chords:
        for i, fr in enumerate(freqs):
            add_note(st + i * 0.14, fr, dur_s=8.0, amp=amp)

    # Crystalline magical golden-spark high notes as word descends into cup!
    add_note(45.2, 698.46, dur_s=4.5, amp=0.048)  # F5
    add_note(46.8, 880.00, dur_s=5.0, amp=0.046)  # A5
    add_note(48.3, 1046.50, dur_s=5.5, amp=0.042) # C6
    add_note(50.2, 1396.91, dur_s=3.8, amp=0.036) # F6 final shimmer

    # 3. Mix Burmese voice clips cleanly
    for fname, t0, gain, _, _, _, _ in AUDIO_EVENTS:
        if not fname:
            continue
        vp = os.path.join(AUDIO_DIR, fname)
        pcm = load_mp3_pcm(vp, sr)
        s0 = int(t0 * sr)
        L = min(n - s0, len(pcm))
        # Subtle duck of rain/piano under speech
        duck = np.ones(n, dtype=np.float32)
        duck[s0:s0+L] = 0.62
        mix *= duck
        mix[s0:s0+L] += pcm[:L] * gain

    peak = np.max(np.abs(mix))
    if peak > 0.92:
        mix = mix * (0.90 / peak)
    out_i16 = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_i16.tobytes())
    print(f"AUDIO READY: {OUT_WAV} ({os.path.getsize(OUT_WAV)//1024} KB, peak={peak:.2f})")

# ---------------------------------------------------------------------
# Procedural 24 FPS Rain Streaks + Awning Drip Splashes
# ---------------------------------------------------------------------
class RainOverlay:
    def __init__(self, count=140):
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
            x1 = float(self.x[i])
            y1 = float(self.y[i])
            L = float(self.length[i])
            x2 = x1 + L * self.slant
            y2 = y1 + L
            c = int(145 + d * 80)
            thick = 1 if d < 0.78 else 2
            cv2.line(layer, (int(x1), int(y1)), (int(x2), int(y2)), (c, int(c*0.97), int(c*0.90)), thick, cv2.LINE_AA)
            # Advance
            self.y[i] += self.speed[i] * dt
            self.x[i] += self.speed[i] * self.slant * dt
            if self.y[i] > H + 20 or self.x[i] < -40:
                self.y[i] = -30.0
                self.x[i] = (self.x[i] + W + 120.0) % (W + 120.0)
        cv2.addWeighted(canvas_bgr, 1.0, layer, 0.36, 0, dst=canvas_bgr)

# ---------------------------------------------------------------------
# Main Render
# ---------------------------------------------------------------------
def main():
    write_ass()
    synth_audio()
    bg_wide, bg_med, bg_cu = make_bg_variants()

    # Load cels cleanly into memory
    seq01 = {k: load_cel(f"act01_seq01_f{k:04d}.png") for k in [6, 7, 8, 10, 11, 16]}
    seq02 = {k: load_cel(f"act01_seq02_f{k:04d}.png") for k in [3, 5, 10, 12, 14, 16]}
    seq03_walk = [load_cel(f"act01_seq03_f{k:04d}.png", flip=True) for k in [1, 2, 3, 4, 5, 6, 7]]
    seq03_stop = {k: load_cel(f"act01_seq03_f{k:04d}.png", flip=True) for k in [15, 17]}
    seq04 = {k: load_cel(f"act01_seq04_f{k:04d}.png") for k in [1, 2, 5, 8, 13]}
    seq05 = {k: load_cel(f"act01_seq05_f{k:04d}.png") for k in [1, 4, 5, 7, 10, 14, 16]}

    # Start FFmpeg raw BGR pipe -> H.264 MP4 + burned-in Burmese ASS subtitles + AAC audio
    cmd = [
        ".venv/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", OUT_WAV,
        "-vf", f"ass={OUT_ASS}:fontsdir=work_fonts",
        "-c:v", "libx264", "-preset", "medium", "-crf", "27",
        "-maxrate", "460k", "-bufsize", "920k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "80k",
        "-shortest", "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    rain = RainOverlay(count=155)
    qa_frames = {}
    qa_targets = {
        int(1.2 * FPS): "01_Opening_Rain",
        int(12.2 * FPS): "02_Seq02_LowerCup",
        int(17.2 * FPS): "03_Seq03_MK_Walk",
        int(31.5 * FPS): "04_Seq04_UMyat_Look",
        int(44.9 * FPS): "05_Seq05_Gold_Word",
        int(48.8 * FPS): "06_Cup_Ember_Glow",
    }

    # Blink schedule for U Myat (matched coat family!)
    blink_cycle = [11, 11, 11, 11, 11, 11, 10, 7, 8, 8, 7, 10, 11, 11, 11, 11]

    for fi in range(TOTAL_FRAMES):
        t = fi / FPS
        # -----------------------------------------------------------------
        # SCENE CHOREOGRAPHY (3-Layer Multiplane)
        # -----------------------------------------------------------------
        if t < 19.0:
            # WIDE ESTABLISHING SHOT — locked REF_LOC_01
            frame = bg_wide.copy()
            um_x, um_y, um_s = 535, 622, 0.56
            draw_contact_shadow(frame, um_x, um_y - 10, 102, 22, alpha=0.48)
            draw_glow(frame, 775, 195, 145, bgr_color=(62, 154, 240), intensity=0.18)

            # U Myat cel (8 FPS hand-drawn feel!)
            cel_idx = int(t * 8.0)
            if t < 10.6:
                u_cel = seq01[blink_cycle[cel_idx % len(blink_cycle)]]
            elif t < 11.4:
                u_cel = seq01[16]
            elif t < 14.2:
                seq_map = [3, 5, 10, 12, 14, 16]
                p = (t - 11.4) / 2.8
                u_cel = seq02[seq_map[min(len(seq_map)-1, int(p * len(seq_map)))]]
            else:
                u_cel = seq02[16]
            alpha_blit(frame, u_cel, um_x, um_y, scale=um_s, warm_tint=0.25)

            # Min Khant enters from RIGHT edge walking LEFT (9 FPS!) and stops facing U Myat!
            if t >= 14.8:
                wt = t - 14.8
                walk_dur = 3.25
                if wt < walk_dur:
                    p = wt / walk_dur
                    mk_x = 1320.0 + (825.0 - 1320.0) * p
                    mk_cel = seq03_walk[int(wt * 9.0) % len(seq03_walk)]
                elif wt < walk_dur + 0.35:
                    mk_x = 825.0 - (wt - walk_dur) * 55.0
                    mk_cel = seq03_stop[15]
                else:
                    mk_x = 805.0
                    mk_cel = seq03_stop[17]
                mk_y = 630
                draw_contact_shadow(frame, mk_x, mk_y - 6, 48, 14, alpha=0.45)
                alpha_blit(frame, mk_cel, mk_x, mk_y, scale=0.68, warm_tint=0.18)

            rain.draw(frame, intensity=1.0)
            # Soft fade in from black at opening
            if t < 1.1:
                frame = (frame.astype(np.float32) * (t / 1.1)).astype(np.uint8)

        elif t < 36.5:
            # MEDIUM CONVERSATION TWO-SHOT (locked 1.18× plate)
            frame = bg_med.copy()
            um_x, um_y, um_s = 468, 636, 0.72
            mk_x, mk_y, mk_s = 822, 646, 0.86
            draw_contact_shadow(frame, um_x, um_y - 12, 128, 26, alpha=0.48)
            draw_contact_shadow(frame, mk_x, mk_y - 6, 62, 17, alpha=0.44)
            draw_glow(frame, 665, 130, 165, bgr_color=(62, 154, 240), intensity=0.20)

            # U Myat head-turn eye-lead when replying (seq04!)
            if t < 27.6:
                u_cel = seq04[1]
            elif t < 28.0:
                u_cel = seq04[2]
            elif t < 28.5:
                u_cel = seq04[5]
            elif t < 29.8:
                u_cel = seq04[8]
            else:
                u_cel = seq04[13]
            alpha_blit(frame, u_cel, um_x, um_y, scale=um_s, warm_tint=0.35)

            # Subtle breathing micro-shift for Min Khant during conversation
            breath_y = math.sin(t * 2.1) * 1.8
            alpha_blit(frame, seq03_stop[17], mk_x, mk_y + breath_y, scale=mk_s, warm_tint=0.20)
            rain.draw(frame, intensity=0.88)

        elif t < 38.65:
            # CLOSE-UP: Min Khant asks "...ဘာစကားမဆိုလား?" (seq05!)
            frame = bg_cu.copy()
            draw_glow(frame, 930, 170, 260, bgr_color=(62, 154, 240), intensity=0.28)
            lt = t - 36.5
            if lt < 0.35:
                mk_cu = seq05[1]
            elif lt < 1.25:
                mk_cu = seq05[4] if int(lt * 7) % 2 == 0 else seq05[5]
            else:
                mk_cu = seq05[1]
            alpha_blit(frame, mk_cu, 650, 745, scale=1.28, warm_tint=0.22)
            rain.draw(frame, intensity=0.55)

        elif t < 42.6:
            # MEDIUM U MYAT RESPONSE ("တစ်ခွန်းပဲ။")
            frame = bg_med.copy()
            um_x, um_y, um_s = 468, 636, 0.72
            mk_x, mk_y, mk_s = 822, 646, 0.86
            draw_contact_shadow(frame, um_x, um_y - 12, 128, 26, alpha=0.48)
            draw_contact_shadow(frame, mk_x, mk_y - 6, 62, 17, alpha=0.44)
            draw_glow(frame, 665, 130, 165, bgr_color=(62, 154, 240), intensity=0.22)
            alpha_blit(frame, seq04[13], um_x, um_y, scale=um_s, warm_tint=0.40)
            alpha_blit(frame, seq03_stop[17], mk_x, mk_y, scale=mk_s, warm_tint=0.20)
            rain.draw(frame, intensity=0.80)

        elif t < 47.4:
            # HERO MAGICAL-REALISM CLOSE-UP: "...တကယ် အားနာနေတယ်။" + GOLDEN SPARK!
            frame = bg_cu.copy()
            lt = t - 42.6
            # Burmese syllable lip-sync mapped to exact 06_mk_sorry.mp3 timing
            if lt < 0.35:
                mk_cu = seq05[1]
            elif lt < 0.85:
                mk_cu = seq05[4]
            elif lt < 1.45:
                mk_cu = seq05[5]
            elif lt < 2.25:
                mk_cu = seq05[7]
            elif lt < 2.95:
                mk_cu = seq05[10]
            elif lt < 3.65:
                mk_cu = seq05[14]
            else:
                mk_cu = seq05[16]

            warm = np.clip((lt - 1.2) / 1.8, 0.0, 1.0)
            draw_glow(frame, 930, 170, 260, bgr_color=(62, 154, 240), intensity=0.26)
            alpha_blit(frame, mk_cu, 650, 745, scale=1.28, warm_tint=0.20 + warm * 0.55)

            # Layer 3: Glowing Golden Word Particle (#FFD278 -> #FFF4C8) condensing from breath!
            if lt >= 1.4:
                pt = lt - 1.4
                fade_p = np.clip(pt / 0.65, 0.0, 1.0)
                px = 812.0 + pt * 36.0 + math.sin(pt * 2.7) * 8.0
                py = 492.0 - pt * 26.0 + math.cos(pt * 3.1) * 7.0
                pulse = 1.0 + 0.14 * math.sin(pt * 6.5)
                draw_glow(frame, px, py, 86 * pulse, bgr_color=(95, 200, 255), intensity=0.52 * fade_p)
                draw_glow(frame, px, py, 28 * pulse, bgr_color=(185, 240, 255), intensity=0.92 * fade_p)
                # Tiny companion dust motes
                for k in range(4):
                    mx = px - (k + 1) * 18.0 + math.sin(pt * 4.0 + k * 1.9) * 10.0
                    my = py + (k + 1) * 12.0 + math.cos(pt * 3.2 + k) * 8.0
                    draw_glow(frame, mx, my, 16, bgr_color=(120, 210, 255), intensity=0.32 * fade_p)

            rain.draw(frame, intensity=0.45)

        else:
            # GOLDEN WORD DESCENDS INTO EMPTY TIN CUP + TITLE CARD FADE!
            frame = bg_med.copy()
            um_x, um_y, um_s = 468, 636, 0.72
            mk_x, mk_y, mk_s = 822, 646, 0.86
            cup_x, cup_y = 405, 587
            pt = t - 47.4

            draw_contact_shadow(frame, um_x, um_y - 12, 128, 26, alpha=0.48)
            draw_contact_shadow(frame, mk_x, mk_y - 6, 62, 17, alpha=0.44)

            if pt < 1.3:
                u_cel = seq04[13]
            elif pt < 1.8:
                u_cel = seq04[2]
            else:
                u_cel = seq04[1]

            # Tin cup illuminates softly once ember arrives (pt >= 1.5s)!
            if pt >= 1.5:
                cup_glow = np.clip((pt - 1.5) / 0.8, 0.0, 1.0)
                draw_glow(frame, cup_x, cup_y, 120, bgr_color=(100, 195, 255), intensity=0.42 * cup_glow)

            alpha_blit(frame, u_cel, um_x, um_y, scale=um_s, warm_tint=0.48)
            alpha_blit(frame, seq03_stop[17], mk_x, mk_y, scale=mk_s, warm_tint=0.22)

            if pt < 1.85:
                u = np.clip(pt / 1.7, 0.0, 1.0)
                ease = u * u * (3 - 2 * u)
                px = 780.0 + (cup_x - 780.0) * ease + math.sin(u * math.pi * 2.0) * 28.0 * (1.0 - u)
                py = 250.0 + (cup_y - 250.0) * ease
                draw_glow(frame, px, py, 68, bgr_color=(120, 210, 255), intensity=0.60)
                draw_glow(frame, px, py, 22, bgr_color=(200, 244, 255), intensity=0.95)
            else:
                pulse = 0.85 + 0.15 * math.sin(pt * 4.5)
                draw_glow(frame, cup_x, cup_y, 78 * pulse, bgr_color=(120, 210, 255), intensity=0.58)
                draw_glow(frame, cup_x, cup_y, 26 * pulse, bgr_color=(200, 244, 255), intensity=0.72)

            rain.draw(frame, intensity=0.62)

            # Soft poetic slate-night fade behind Title Card (50.0 – 54.0s)
            if t >= 49.8:
                fa = np.clip((t - 49.8) / 1.4, 0.0, 0.84)
                slate = np.full_like(frame, (48, 32, 22))  # #162030 BGR
                frame = cv2.addWeighted(frame, 1.0 - fa, slate, fa, 0)
                # Floating golden firefly dust in title card
                for k in range(6):
                    fx = 360 + k * 115 + math.sin(t * 0.9 + k) * 22
                    fy = 420 - ((t - 49.8) * (14 + k * 3) + k * 25) % 180
                    draw_glow(frame, fx, fy, 20, bgr_color=(120, 210, 255), intensity=0.35 * fa)

        if fi in qa_targets:
            qa_frames[qa_targets[fi]] = frame.copy()

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed (rc={rc}):\n{err[-1500:]}")

    # Clean up temporary WAV right away to preserve disk headroom!
    if os.path.exists(OUT_WAV):
        os.remove(OUT_WAV)

    # Build 2x3 QA verification board
    cols, rows = 3, 2
    tw, th = 640, 360
    board = Image.new("RGB", (cols * tw, rows * th), (20, 22, 28))
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 20)
    for idx, (label, img_bgr) in enumerate(qa_frames.items()):
        r, c = divmod(idx, cols)
        rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        im = Image.fromarray(rgb).resize((tw, th), Image.Resampling.LANCZOS)
        board.paste(im, (c * tw, r * th))
        draw.rectangle([c*tw + 8, r*th + 8, c*tw + 260, r*th + 38], fill=(16, 20, 30))
        draw.text((c*tw + 16, r*th + 12), label, fill=(255, 220, 140), font=font)
    board.save(OUT_QA, "JPEG", quality=85)

    print(f"RENDER DONE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
    print(f"QA BOARD:    {OUT_QA} ({os.path.getsize(OUT_QA)//1024} KB)")

if __name__ == "__main__":
    main()
