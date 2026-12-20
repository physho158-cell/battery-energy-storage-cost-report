"""
Build: SaGaTaungSa — 2D Animated Film + True Flipbook Walk Cycle Demo
16:9 1920x1080 @ 24 FPS
  Part 1 (0.0 – 4.4s): TRUE 6-frame cel-animation walk cycle at 8 FPS across bg_moon_clean.png
  Part 2 (4.4 – end):  10-frame integrated Studio-Ghibli-style "Two Moons" (လနှစ်လ) sequence
                       synced to exact Burmese 3-voice audio (voice-02, voice-03, voice-04).
"""
import os, json, math, subprocess, time
import cv2
import numpy as np
from scipy.io import wavfile

W, H, FPS = 1920, 1080, 24
SR = 44100
FFMPEG = ".venv/bin/ffmpeg"
FONT = "work_fonts/NotoSansMyanmar_700Bold.ttf"
OUT_MP4 = "output/SaGaTaungSa_2DFilm_Flipbook_Demo.mp4"
os.makedirs("output", exist_ok=True)
os.makedirs("skt_seq", exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Chroma-key & height/baseline-normalize the 6 walk-cycle frames
# ---------------------------------------------------------------------------
WALK_FILES = [
    "skt_seq/walk_04.png",       # contact
    "skt_seq/walk_06.png",       # reach/push
    "skt_seq/walk_01.png",       # mid passing
    "skt_seq/walk_05_clean.png", # passing upright
    "skt_seq/walk_02.png",       # high knee step
    "skt_seq/walk_03.png",       # extend
]

def key_and_normalize(path, target_h=455):
    bgr = cv2.imread(path)
    # Neon-green chroma key with clean despill
    b = bgr[:, :, 0].astype(np.float32)
    g = bgr[:, :, 1].astype(np.float32)
    r = bgr[:, :, 2].astype(np.float32)
    excess = g - np.maximum(r, b)
    # Smooth alpha matte
    alpha = np.clip(1.0 - (excess - 45.0) / 85.0, 0.0, 1.0)
    # Despill green fringe
    g_clean = np.minimum(g, np.maximum(r, b) + 12.0)
    bgr_out = np.stack([b, np.where(excess > 30, g_clean, g), r], axis=2)

    # Remove tiny enclosed neon gaps inside body
    hard_bg = (alpha < 0.15).astype(np.uint8)
    mask_u8 = (alpha > 0.25).astype(np.uint8)
    num, lbl, stats, _ = cv2.connectedComponentsWithStats(mask_u8, 8)
    keep = np.zeros_like(mask_u8)
    if num > 1:
        # Keep largest connected component (character)
        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        keep[lbl == largest] = 1
    alpha = alpha * keep
    ys, xs = np.where(alpha > 0.3)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop_bgr = bgr_out[y0:y1, x0:x1]
    crop_a = alpha[y0:y1, x0:x1]

    # Scale to exact target height so character never jumps size
    ch, cw = crop_bgr.shape[:2]
    scale = target_h / float(ch)
    nw = max(1, int(round(cw * scale)))
    res_bgr = cv2.resize(crop_bgr, (nw, target_h), interpolation=cv2.INTER_AREA)
    res_a = cv2.resize(crop_a, (nw, target_h), interpolation=cv2.INTER_AREA)

    # Soft cool moonlight tint so character sits naturally inside moonlit yard
    res_bgr[:, :, 0] = np.clip(res_bgr[:, :, 0] * 1.03 + 6, 0, 255)   # cool blue
    res_bgr[:, :, 1] = np.clip(res_bgr[:, :, 1] * 0.90, 0, 255)
    res_bgr[:, :, 2] = np.clip(res_bgr[:, :, 2] * 0.80, 0, 255)
    # Soft rim light on top-left edge (facing full moon)
    a_shift = np.zeros_like(res_a)
    a_shift[4:, 5:] = res_a[:-4, :-5]
    rim = np.clip(res_a - a_shift, 0.0, 1.0)
    res_bgr[:, :, 0] = np.clip(res_bgr[:, :, 0] + rim * 65, 0, 255)
    res_bgr[:, :, 1] = np.clip(res_bgr[:, :, 1] + rim * 55, 0, 255)
    res_bgr[:, :, 2] = np.clip(res_bgr[:, :, 2] + rim * 38, 0, 255)

    return res_bgr.astype(np.uint8), res_a.astype(np.float32)

print("[1/5] Keying & aligning 6 walk-cycle frames...")
walk_frames = [key_and_normalize(p, target_h=455) for p in WALK_FILES]
# Gentle vertical walk bob per frame (classic Disney 6-pose contact/down/up arc)
WALK_BOB = [0, -8, 6, 4, -10, -4]

# ---------------------------------------------------------------------------
# 2. Build synced Burmese audio track (4.4s walk intro + exact 8 voice lines)
# ---------------------------------------------------------------------------
VOICE_LINES = [
    ("39_nar",    "nar",    "အဲဒီနေ့ည ရောက်တော့ စာရေးကြီးက လသာနေတာကို မြင်ပြီး ဉာဏ်ထွက်သွားတယ်။ ရေအင်တုံထဲမှာ ပေါ်နေတဲ့ လရိပ်ကို လက်ညှိုးထိုးပြပြီး စကားတောင်စားကို ခေါ်ပြောလိုက်တယ်။"),
    ("40_scribe", "scribe", "ဟဲ့… မောင်စကားတောင်စား။ မိုးပေါ်မှာ လတစ်လ၊ ရေအင်တုံထဲမှာ လတစ်လ… ပေါင်းရင် လနှစ်လ ရှိပြီ။ ကဲ… မင်းအိမ် မင်းပြန်တော့!"),
    ("41_nar",    "nar",    "စကားတောင်စားက မိုးပေါ်ကြည့်လိုက်၊ ရေထဲကြည့်လိုက်နဲ့ မျက်လုံးပြူးသွားတယ်။"),
    ("42_skt",    "skt",    "ဟုတ်ပါ့… လနှစ်လ ပြည့်သွားပြီပဲ!"),
    ("43_nar",    "nar",    "ပြီးတော့ မျက်နှာငယ်လေးနဲ့ ထပ်တောင်းဆိုသေးတယ်။"),
    ("44_skt",    "skt",    "ဒါပေမဲ့… နောက်ထပ် နှစ်လလောက် ထပ်နေပါရစေဦးလား သခင်?"),
    ("45_nar",    "nar",    "ကတော်ကတော့ လက်အုပ်ချီပြီး အော်ပြောလိုက်တော့တယ်။"),
    ("46_wife",   "wife",   "အလို မောင်မင်းကြီးသားရယ်… မောင့်ခြေဖျားကို ဦးသုံးကြိမ်ချပါရဲ့။ ကြွတော်မူပါတော့ရှင်!"),
]

print("[2/5] Normalizing & assembling 3-voice Burmese audio mix...")
WALK_INTRO = 4.40
vo_segments = []
cursor = WALK_INTRO
timeline = []
for key, speaker, text in VOICE_LINES:
    mp3 = f"skt_seq/{key}.mp3"
    wav = f"skt_seq/{key}.wav"
    # loudnorm + trim silence + crisp broadcast presence
    cmd = [
        FFMPEG, "-y", "-i", mp3,
        "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-42dB,areverse,loudnorm=I=-14.5:TP=-1.5:LRA=9",
        "-ar", str(SR), "-ac", "1", wav
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    sr_r, data = wavfile.read(wav)
    arr = data.astype(np.float32) / 32768.0
    dur = len(arr) / SR
    timeline.append({"key": key, "speaker": speaker, "text": text, "start": cursor, "end": cursor + dur})
    vo_segments.append((cursor, arr))
    cursor += dur + 0.30

TOTAL_DUR = cursor + 1.40
n_samples = int(math.ceil(TOTAL_DUR * SR))
vo_track = np.zeros(n_samples, dtype=np.float32)
for st, arr in vo_segments:
    i0 = int(st * SR)
    i1 = min(n_samples, i0 + len(arr))
    vo_track[i0:i1] += arr[:i1 - i0]

# Subtle Burmese pentatonic night plucking + soft ambient crickets + comedy SFX
t_arr = np.arange(n_samples, dtype=np.float32) / SR
bg_music = np.zeros(n_samples, dtype=np.float32)
# Warm gentle D-minor/pentatonic saung notes
PENT = [293.66, 349.23, 392.00, 440.00, 523.25, 587.33]
rng = np.random.default_rng(7)
note_t = 0.25
while note_t < TOTAL_DUR - 1.0:
    freq = PENT[int(rng.integers(0, len(PENT)))]
    dur = 1.65
    i0 = int(note_t * SR)
    L = min(int(dur * SR), n_samples - i0)
    lt = np.arange(L, dtype=np.float32) / SR
    env = np.exp(-lt * 2.7) * (1.0 - np.exp(-lt * 65.0))
    tone = (np.sin(2*np.pi*freq*lt) + 0.35*np.sin(4*np.pi*freq*lt) + 0.12*np.sin(6*np.pi*freq*lt)) * env
    bg_music[i0:i0+L] += tone * 0.048
    note_t += float(rng.choice([0.55, 0.72, 0.90]))

# Footstep soft taps during the 6-frame walk cycle (8 FPS -> 3 frames/step)
step_dt = 3.0 / 8.0
for k in range(1, int(WALK_INTRO / step_dt)):
    st = k * step_dt
    i0 = int(st * SR)
    L = min(int(0.09 * SR), n_samples - i0)
    lt = np.arange(L, dtype=np.float32) / SR
    noise = rng.normal(0, 1, L).astype(np.float32)
    thud = (np.sin(2*np.pi*105*lt)*0.6 + noise*0.4) * np.exp(-lt * 38.0)
    bg_music[i0:i0+L] += thud * 0.11

# Sparkle chime on kf_03/kf_04 ("Two Moons!" reveal) + cartoon boing on kf_07 shock
def add_gong(t_sec, amp=0.22):
    i0 = int(t_sec * SR)
    L = min(int(2.4 * SR), n_samples - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    sig = (np.sin(2*np.pi*196*lt)*0.55 + np.sin(2*np.pi*294*lt)*0.25 + np.sin(2*np.pi*393*lt)*0.12) * np.exp(-lt * 1.45)
    bg_music[i0:i0+L] += sig * amp

def add_chime(t_sec, f0=880.0, amp=0.14):
    i0 = int(t_sec * SR)
    L = min(int(0.8 * SR), n_samples - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    sig = np.sin(2*np.pi*f0*lt) * np.exp(-lt * 5.0)
    bg_music[i0:i0+L] += sig * amp

def add_boing(t_sec, amp=0.22):
    i0 = int(t_sec * SR)
    L = min(int(0.65 * SR), n_samples - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    f = 220 + 260 * (1 - np.exp(-lt * 6)) + 55 * np.sin(2*np.pi*18*lt)
    ph = np.cumsum(2*np.pi*f/SR)
    bg_music[i0:i0+L] += np.sin(ph) * np.exp(-lt * 4.2) * amp

add_gong(0.05, 0.16)
add_chime(timeline[1]["start"] + 1.6, 987.77, 0.13)
add_chime(timeline[1]["start"] + 3.4, 1174.66, 0.13)
add_boing(timeline[3]["start"] + 0.05, 0.24)
add_gong(TOTAL_DUR - 1.5, 0.24)

# Auto-duck music under VO
win = int(0.06 * SR)
vo_env = np.convolve(np.abs(vo_track), np.ones(win)/win, mode="same")
duck = np.where(vo_env > 0.02, 0.42, 1.0)
mix = np.clip(vo_track * 0.96 + bg_music * duck, -0.98, 0.98)
mix_wav = "skt_seq/demo_mix.wav"
wavfile.write(mix_wav, SR, (mix * 32767.0).astype(np.int16))
print(f"    Audio ready: {TOTAL_DUR:.2f}s | peak={np.max(np.abs(mix)):.3f}")

# ---------------------------------------------------------------------------
# 3. Write HarfBuzz ASS captions & Burmese film title badges
# ---------------------------------------------------------------------------
ass_path = "skt_seq/captions_demo.ass"
SPEAKER_COLOR = {
    "nar":    "&H00FFFFFF",  # crisp white
    "skt":    "&H00B8FF9E",  # mint green
    "scribe": "&H005AE0FF",  # warm gold
    "wife":   "&H009AA6FF",  # coral pink
}
def ts_ass(s):
    h = int(s // 3600); m = int((s % 3600) // 60); sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

ass_lines = [
    "[Script Info]",
    "ScriptType: v4.00+",
    "PlayResX: 1920",
    "PlayResY: 1080",
    "WrapStyle: 0",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Cap,Noto Sans Myanmar,54,&H00FFFFFF,&H000000FF,&H00120E0A,&H96000000,1,0,0,0,100,100,0,0,1,5.0,2.2,2,80,80,46,1",
    "Style: Badge,Noto Sans Myanmar,42,&H005AE0FF,&H000000FF,&H00120E0A,&HAA000000,1,0,0,0,100,100,0,0,3,12,0,8,40,40,34,1",
    "Style: MoonTag,Noto Sans Myanmar,36,&H004CE8FF,&H000000FF,&H00100C08,&H99000000,1,0,0,0,100,100,0,0,1,4.0,1.8,5,10,10,10,1",
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    f"Dialogue: 2,{ts_ass(0.15)},{ts_ass(WALK_INTRO - 0.1)},Badge,,0,0,0,,၆-ပုံဆက် Walk Cycle · ၈ FPS Flipbook စမ်းသပ်ချက်",
    f"Dialogue: 2,{ts_ass(WALK_INTRO + 0.15)},{ts_ass(timeline[0]['end'])},Badge,,0,0,0,,စကားတောင်စား · “လနှစ်လ” 2D Animated Film",
]
# Exact Two Moons floating callouts aligned right next to detected peaks (698,157) & (495,876)
t_m1 = timeline[1]["start"] + 1.55
t_m2 = timeline[1]["start"] + 3.25
t_m_end = timeline[1]["end"] + 0.15
ass_lines.append(f"Dialogue: 3,{ts_ass(t_m1)},{ts_ass(t_m_end)},MoonTag,,0,0,0,,{{\\pos(845,152)\\fad(200,200)}}① မိုးပေါ်လ")
ass_lines.append(f"Dialogue: 3,{ts_ass(t_m2)},{ts_ass(t_m_end)},MoonTag,,0,0,0,,{{\\pos(695,882)\\fad(200,200)}}② ရေအင်တုံထဲက လ")

# Wrap long Burmese lines cleanly in half at space/။
def wrap_mm(text, max_len=56):
    if len(text) <= max_len:
        return text
    mid = len(text) // 2
    best = None
    for ch in ["။ ", "… ", "၊ ", " "]:
        idx = text.rfind(ch, 15, mid + 24)
        if idx != -1:
            best = idx + len(ch)
            break
    if best:
        return text[:best].strip() + r"\N" + text[best:].strip()
    return text

for seg in timeline:
    col = SPEAKER_COLOR[seg["speaker"]]
    txt = wrap_mm(seg["text"])
    ass_lines.append(
        f"Dialogue: 1,{ts_ass(seg['start'])},{ts_ass(seg['end']+0.12)},Cap,,0,0,0,,{{\\c{col}\\fad(120,120)}}{txt}"
    )

with open(ass_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ass_lines))

# ---------------------------------------------------------------------------
# 4. Build shot schedule for the 10 continuous 2D Animated Film keyframes
# ---------------------------------------------------------------------------
t0_mid = (timeline[0]["start"] + timeline[0]["end"]) * 0.5
t1_mid = timeline[1]["start"] + 3.05
t2_mid = (timeline[2]["start"] + timeline[2]["end"]) * 0.52
# Shot: (image, start, end, zoom_start, zoom_end, pan_x_frac, xfade_in_sec)
SHOTS = [
    ("skt_seq/kf_01.png", WALK_INTRO,             t0_mid,                 1.00, 1.045,  0.00, 0.35),
    ("skt_seq/kf_02.png", t0_mid,                 timeline[1]["start"],   1.02, 1.06,  -0.015, 0.32),
    ("skt_seq/kf_03.png", timeline[1]["start"],   t1_mid,                 1.00, 1.035,  0.00, 0.25),
    ("skt_seq/kf_04.png", t1_mid,                 timeline[2]["start"],   1.00, 1.035,  0.00, 0.16),  # snappy motion flip!
    ("skt_seq/kf_05.png", timeline[2]["start"],   t2_mid,                 1.02, 1.06,   0.00, 0.25),
    ("skt_seq/kf_06.png", t2_mid,                 timeline[3]["start"],   1.01, 1.07,   0.00, 0.18),  # whip look down!
    ("skt_seq/kf_07.png", timeline[3]["start"],   timeline[4]["start"],   1.00, 1.045,  0.00, 0.14),  # punchline jump!
    ("skt_seq/kf_08.png", timeline[4]["start"],   timeline[6]["start"],   1.00, 1.055, -0.01, 0.28),
    ("skt_seq/kf_09.png", timeline[6]["start"],   timeline[7]["start"],   1.01, 1.055,  0.02, 0.22),
    ("skt_seq/kf_10.png", timeline[7]["start"],   TOTAL_DUR + 0.05,       1.00, 1.06,   0.00, 0.30),
]

print("[3/5] Loading 10 integrated 2D film keyframes + empty moonlit plate...")
bg_clean = cv2.resize(cv2.imread("skt_seq/bg_moon_clean.png"), (W, H), interpolation=cv2.INTER_AREA)
kf_cache = {}
for path, *_ in SHOTS:
    if path not in kf_cache:
        kf_cache[path] = cv2.resize(cv2.imread(path), (W, H), interpolation=cv2.INTER_AREA)

def ken_burns_matrix(prog, z0, z1, px=0.0):
    z = z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, prog))))
    cw = W / z
    ch = H / z
    cx = W * 0.5 + px * W * (prog - 0.5)
    cy = H * 0.5
    x0 = max(0.0, min(W - cw, cx - cw * 0.5))
    y0 = max(0.0, min(H - ch, cy - ch * 0.5))
    return np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), z

def ken_burns(img, prog, z0, z1, px=0.0):
    M, _ = ken_burns_matrix(prog, z0, z1, px)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

# Precompute subtle twinkling night dust / firefly motes
rng_p = np.random.default_rng(2026)
N_MOTES = 34
mote_x = rng_p.uniform(40, W - 40, N_MOTES)
mote_y = rng_p.uniform(60, H - 140, N_MOTES)
mote_ph = rng_p.uniform(0, 2*np.pi, N_MOTES)
mote_sp = rng_p.uniform(0.7, 1.9, N_MOTES)
mote_r = rng_p.integers(2, 5, N_MOTES)

def add_night_motes(frame, t):
    overlay = frame.copy()
    for i in range(N_MOTES):
        tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * mote_sp[i] * 2.2 + mote_ph[i]))
        if tw < 0.45: continue
        mx = int(mote_x[i] + 18 * math.sin(t * 0.6 + mote_ph[i])) % W
        my = int(mote_y[i] - (t * 8.0 * mote_sp[i]) % 220) % H
        col = (int(190*tw), int(235*tw), int(255*tw))
        cv2.circle(overlay, (mx, my), int(mote_r[i]), col, -1, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.38, frame, 0.62, 0, frame)

def draw_moon_rings(frame, t, M=None, z=1.0):
    # Track exact Ken Burns zoom transform so rings lock dead-center onto both moons!
    def xf(pt):
        if M is None:
            return pt
        return (int(round(M[0, 0] * pt[0] + M[0, 2])), int(round(M[1, 1] * pt[1] + M[1, 2])))
    if t >= t_m1 and t <= t_m_end:
        pulse = (1.0 + 0.08 * math.sin((t - t_m1) * 7.0)) * z
        cv2.circle(frame, xf((698, 157)), int(64 * pulse), (90, 224, 255), 5, cv2.LINE_AA)
    if t >= t_m2 and t <= t_m_end:
        pulse = (1.0 + 0.08 * math.sin((t - t_m2) * 7.0)) * z
        cv2.ellipse(frame, xf((495, 876)), (int(78 * pulse), int(36 * pulse)), 0, 0, 360, (90, 224, 255), 5, cv2.LINE_AA)

# Precompute subtle vignette
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dist = np.sqrt(((xx - W*0.5)/(W*0.62))**2 + ((yy - H*0.5)/(H*0.68))**2)
vig_u8 = (np.clip(1.0 - 0.30 * (dist ** 2.2), 0.65, 1.0) * 255.0).astype(np.uint8)
vig_u8_3 = cv2.merge([vig_u8, vig_u8, vig_u8])

def composite_walk_frame(bg, frame_bgr, frame_a, cx, foot_y):
    h, w = frame_bgr.shape[:2]
    x0 = int(round(cx - w * 0.5))
    y0 = int(round(foot_y - h))
    # Soft grounded shadow ellipse
    sh_roi_y0 = max(0, int(foot_y - 22))
    sh_roi_y1 = min(H, int(foot_y + 22))
    sh_roi_x0 = max(0, int(cx - 125))
    sh_roi_x1 = min(W, int(cx + 125))
    if sh_roi_y1 > sh_roi_y0 and sh_roi_x1 > sh_roi_x0:
        roi = bg[sh_roi_y0:sh_roi_y1, sh_roi_x0:sh_roi_x1].copy()
        sh_mask = np.zeros((sh_roi_y1-sh_roi_y0, sh_roi_x1-sh_roi_x0), dtype=np.float32)
        cv2.ellipse(sh_mask, (int(cx - sh_roi_x0), int(foot_y - sh_roi_y0)), (105, 16), 0, 0, 360, 0.48, -1)
        sh_mask = cv2.GaussianBlur(sh_mask, (31, 15), 0)
        bg[sh_roi_y0:sh_roi_y1, sh_roi_x0:sh_roi_x1] = (roi * (1.0 - sh_mask[:, :, None])).astype(np.uint8)

    # Paste clipped character ROI
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sx0, sy0 = dx0 - x0, dy0 - y0
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    dst = bg[dy0:dy1, dx0:dx1].astype(np.float32)
    src = frame_bgr[sy0:sy1, sx0:sx1].astype(np.float32)
    al = frame_a[sy0:sy1, sx0:sx1, None]
    bg[dy0:dy1, dx0:dx1] = np.clip(src * al + dst * (1.0 - al), 0, 255).astype(np.uint8)

# ---------------------------------------------------------------------------
# 5. Stream frames directly into FFmpeg with libass HarfBuzz captions
# ---------------------------------------------------------------------------
total_frames = int(round(TOTAL_DUR * FPS))
print(f"[4/5] Rendering {total_frames} frames ({TOTAL_DUR:.2f}s) -> {OUT_MP4}")

ff_cmd = [
    FFMPEG, "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}", "-pix_fmt", "bgr24", "-r", str(FPS),
    "-i", "-",
    "-i", mix_wav,
    "-vf", f"ass={ass_path}:fontsdir=work_fonts",
    "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k",
    "-movflags", "+faststart",
    "-shortest",
    OUT_MP4,
]
proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
t_start = time.time()

# Save 6 QA preview timestamps
qa_times = [1.4, 3.0, t0_mid - 1.2, t1_mid + 0.8, (t2_mid + timeline[3]["start"])*0.5, timeline[7]["start"] + 1.5]
qa_idxs = {int(round(qt * FPS)): f"skt_seq/qa_demo_{i}.jpg" for i, qt in enumerate(qa_times)}
qa_paths = []

for fi in range(total_frames):
    t = fi / float(FPS)
    if t < WALK_INTRO:
        # PART 1: TRUE 6-FRAME FLIPBOOK WALK CYCLE AT 8 FPS (3 video frames per drawn pose!)
        prog = t / WALK_INTRO
        pose_idx = (fi // 3) % len(walk_frames)
        fb, fa = walk_frames[pose_idx]
        frame = ken_burns(bg_clean, prog, 1.00, 1.03, 0.0)
        cx = 560.0 + prog * 940.0
        foot_y = 928.0 + WALK_BOB[pose_idx]
        composite_walk_frame(frame, fb, fa, cx, foot_y)
        add_night_motes(frame, t)
    else:
        # PART 2: 10-FRAME CONTINUOUS 2D FEATURE FILM
        cur_i = len(SHOTS) - 1
        for si, sh in enumerate(SHOTS):
            if sh[1] <= t < sh[2]:
                cur_i = si
                break
        path, s0, s1, z0, z1, px, xfade = SHOTS[cur_i]
        prog = (t - s0) / max(0.01, s1 - s0)
        M_cur, z_cur = ken_burns_matrix(prog, z0, z1, px)
        frame = cv2.warpAffine(kf_cache[path], M_cur, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # Smooth dissolve / snappy action flip from previous frame
        if t - s0 < xfade:
            alpha_in = max(0.0, min(1.0, (t - s0) / xfade))
            if cur_i == 0:
                prev = ken_burns(bg_clean, 1.0, 1.00, 1.03, 0.0)
                fb, fa = walk_frames[0]
                composite_walk_frame(prev, fb, fa, 1500.0, 928.0)
            else:
                pp, ps0, ps1, pz0, pz1, ppx, _ = SHOTS[cur_i - 1]
                prev = ken_burns(kf_cache[pp], 1.0, pz0, pz1, ppx)
            frame = cv2.addWeighted(frame, alpha_in, prev, 1.0 - alpha_in, 0)
        add_night_motes(frame, t)
        draw_moon_rings(frame, t, M_cur, z_cur)

    # Subtle cinema vignette
    frame = cv2.multiply(frame, vig_u8_3, scale=1.0/255.0)
    # Soft fade-in / fade-out
    if t < 0.45:
        frame = (frame * (t / 0.45)).astype(np.uint8)
    elif t > TOTAL_DUR - 0.85:
        frame = (frame * max(0.0, (TOTAL_DUR - t) / 0.85)).astype(np.uint8)

    if fi in qa_idxs:
        cv2.imwrite(qa_idxs[fi], frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        qa_paths.append(qa_idxs[fi])

    proc.stdin.write(frame.tobytes())
    if fi % 240 == 0 and fi > 0:
        print(f"    {fi}/{total_frames} ({100*fi/total_frames:.1f}%) in {time.time()-t_start:.1f}s", flush=True)

proc.stdin.close()
ret = proc.wait()
assert ret == 0, f"FFmpeg failed with {ret}"
print(f"[5/5] DONE in {time.time()-t_start:.1f}s! -> {OUT_MP4}")

# Extract 6-frame final QA contact sheet directly FROM the encoded MP4 (so captions appear!)
print("Building captioned 6-frame QA contact sheet from rendered MP4...")
tiles = []
for qt in qa_times:
    out_j = f"skt_seq/cap_qa_{int(qt*10)}.jpg"
    subprocess.run([FFMPEG, "-y", "-ss", f"{qt:.2f}", "-i", OUT_MP4, "-frames:v", "1", "-q:v", "2", out_j],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    im = cv2.resize(cv2.imread(out_j), (640, 360))
    cv2.putText(im, f"{qt:.1f}s", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,225,100), 2, cv2.LINE_AA)
    tiles.append(im)
sheet = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])
cv2.imwrite("skt_seq/QA_demo_sheet.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("Saved skt_seq/QA_demo_sheet.jpg")
