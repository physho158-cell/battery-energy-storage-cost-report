import os, sys, json, math, subprocess
import cv2
import numpy as np
import scipy.io.wavfile as wavfile

W, H, FPS = 1920, 1080, 24
FFMPEG = ".venv/bin/ffmpeg"
OUT_DIR = "output"
OUT_MP4 = os.path.join(OUT_DIR, "SaGaTaungSa_Inwa_Comedy_16x9_AI_Geek.mp4")
ASS_PATH = "skt_qa/captions_skt.ass"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs("skt_qa", exist_ok=True)

with open("skt_audio/timeline.json", "r", encoding="utf-8") as f:
    meta = json.load(f)
DUR = meta["duration"]
LINES = meta["lines"]
TOTAL_FRAMES = int(round(DUR * FPS))
print(f"Rendering Sa-ga-taung-sa 16:9 Long-Form: {TOTAL_FRAMES} frames ({DUR:.2f}s / {DUR/60:.2f} min) @ {W}x{H} {FPS}fps...")

# Exact RMS envelope from master VO (strictly dialogue-only talking motion!)
sr, vo_i16 = wavfile.read("skt_audio/vo_master.wav")
vo = vo_i16.astype(np.float32) / 32768.0
frame_rms = []
for f in range(TOTAL_FRAMES):
    i0, i1 = int((f / FPS) * sr), int(((f + 1) / FPS) * sr)
    seg = vo[i0:min(i1, len(vo))]
    frame_rms.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) > 0 else 0.0)
rmax = max(frame_rms) + 1e-6
frame_rms = [min(1.0, r / (rmax * 0.55)) for r in frame_rms]

# Load 9 photorealistic ("reality") location-chained backgrounds (2208x1242)
bgs = {}
for nm in [
    "rbg_01_inwa_kingdom", "rbg_02_house_ext", "rbg_03_hluttaw_ext",
    "rbg_04_hluttaw_inside", "rbg_05_house_kitchen", "rbg_06_house_fire",
    "rbg_07_house_cradle_room", "rbg_08_house_night_moon", "rbg_09_inwa_road_home"
]:
    im = cv2.imread(f"skt_bg/{nm}.jpg")
    assert im is not None, f"Missing {nm}"
    bgs[nm] = im

# Load all 26 spotless chroma-keyed 2D character poses (original faces — ZERO pasted overlays!)
def load_ch(name):
    im = cv2.imread(f"skt_keyed/{name}.png", cv2.IMREAD_UNCHANGED)
    assert im is not None, f"Missing {name}"
    return im

skt_base      = load_ch("anchor_char_skt_base")
skt_run       = load_ch("char_skt_run")
skt_shout     = load_ch("char_skt_shout")
skt_nod       = load_ch("char_skt_nod_closed")
skt_chaff     = load_ch("char_skt_carry_chaff")
skt_wink      = load_ch("char_skt_wink_clean")
skt_folded    = load_ch("char_skt_arms_folded")
skt_whisper   = load_ch("char_skt_whisper")
skt_shock     = load_ch("char_skt_shock_moons")
skt_beg       = load_ch("char_skt_beg_more")
skt_explain   = load_ch("char_skt_explain_open")
skt_home      = load_ch("char_skt_walk_home")

scr_base      = load_ch("anchor_char_scribe_base")
scr_angry     = load_ch("char_scribe_angry_shout")
scr_bonk      = load_ch("char_scribe_bonk")
scr_point     = load_ch("char_scribe_point_moon")
scr_shock     = load_ch("char_scribe_shock")

wife_base     = load_ch("anchor_char_wife_base")
wife_call     = load_ch("char_wife_call")
wife_panic    = load_ch("char_wife_panic")
wife_bow      = load_ch("char_wife_bow_plead")
wife_basket   = load_ch("char_wife_market_basket")
wife_point    = load_ch("char_wife_angry_point")

baby_cry      = load_ch("char_baby_crying")
baby_crawl    = load_ch("char_baby_crawl")
officials     = load_ch("char_court_officials_laugh")

# Precompute subtle lighting tint helper (cached per image+mode so 8,145 frames fly!)
_tint_cache = {}
def get_tinted(key, rgba, mode="day"):
    ck = (key, mode)
    if ck in _tint_cache:
        return _tint_cache[ck]
    out = rgba.copy().astype(np.float32)
    b, g, r = out[:, :, 0], out[:, :, 1], out[:, :, 2]
    if mode == "warm":
        r *= 1.08; g *= 1.01; b *= 0.89
    elif mode == "fire":
        r *= 1.15; g *= 0.96; b *= 0.78
    elif mode == "sunset":
        r *= 1.14; g *= 0.94; b *= 0.76
    elif mode == "night":
        # Subtle silvery-indigo moonlight blend (keeps characters vivid & readable!)
        r *= 0.78; g *= 0.86; b *= 1.08
    else:  # "day" crisp gentle warmth matching DSLR daylight
        r *= 1.03; g *= 1.01; b *= 0.96
    out[:, :, 0] = np.clip(b, 0, 255)
    out[:, :, 1] = np.clip(g, 0, 255)
    out[:, :, 2] = np.clip(r, 0, 255)
    res = out.astype(np.uint8)
    _tint_cache[ck] = res
    return res

# Precompute subtle cinematic radial vignette (1920x1080)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dist = np.sqrt(((xx - W/2) / (W*0.56))**2 + ((yy - H/2) / (H*0.58))**2)
vig_mask = np.clip(1.0 - 0.30 * np.power(np.clip(dist - 0.48, 0, 1.5), 1.8), 0.65, 1.0)[:, :, None]
vig_u8 = np.repeat((vig_mask * 255.0).astype(np.uint8), 3, axis=2)

rng = np.random.default_rng(1790)
EMBERS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(90, 210), rng.uniform(2, 6), rng.uniform(0, 6.28)) for _ in range(34)]
STARS = [(rng.uniform(40, W-40), rng.uniform(30, 340), rng.uniform(1.2, 2.8), rng.uniform(0, 6.28)) for _ in range(32)]
DUST = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 26), rng.uniform(1.2, 3.0)) for _ in range(22)]

def crop_bg(img, scale=1.0, dx=0.0, dy=0.0):
    bh, bw = img.shape[:2]
    vw, vh = W / scale, H / scale
    cx = max(vw/2.0, min(bw - vw/2.0, bw/2.0 + dx))
    cy = max(vh/2.0, min(bh - vh/2.0, bh/2.0 + dy))
    M = np.float32([[scale, 0, W/2.0 - cx*scale], [0, scale, H/2.0 - cy*scale]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def draw_shadow(canvas, cx, fy, rx, ry=20, alpha=0.36):
    # Fast ROI-only ellipse blend (15x faster than copying entire 1920x1080 frame!)
    rx, ry = max(2, int(rx)), max(2, int(ry))
    cx, fy = int(cx), int(fy)
    x0, y0 = max(0, cx - rx - 2), max(0, fy - ry - 2)
    x1, y1 = min(W, cx + rx + 3), min(H, fy + ry + 3)
    if x1 <= x0 or y1 <= y0:
        return
    roi = canvas[y0:y1, x0:x1]
    ov = roi.copy()
    cv2.ellipse(ov, (cx - x0, fy - y0), (rx, ry), 0, 0, 360, (14, 10, 8), -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, roi, 1.0 - alpha, 0, roi)

def overlay_char(canvas, rgba, foot_x, foot_y, height_px, speaking=False, rms=0.0, t=0.0, flip_x=False, angle_deg=0.0, seed=0.0, shadow=True, sh_alpha=0.34):
    h0, w0 = rgba.shape[:2]
    sc = height_px / float(h0)
    # Natural talking syllable squash-and-stretch + breathing bob (NO distortion!)
    if speaking:
        sy = 1.0 + 0.022 * rms
        sx = 1.0 - 0.012 * rms
        bob_y = -6.0 * rms
        sway_x = 3.0 * math.sin(t * 9.5 + seed) * rms
    else:
        breath = math.sin(t * 2.1 + seed)
        sy = 1.0 + 0.008 * breath
        sx = 1.0 - 0.004 * breath
        bob_y = 0.0
        sway_x = 0.0

    nw = max(4, int(round(w0 * sc * sx)))
    nh = max(4, int(round(h0 * sc * sy)))
    rs = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_LINEAR)
    if flip_x:
        rs = cv2.flip(rs, 1)
    if abs(angle_deg) > 0.3:
        M = cv2.getRotationMatrix2D((nw / 2.0, nh / 2.0), angle_deg, 1.0)
        rs = cv2.warpAffine(rs, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    if shadow:
        draw_shadow(canvas, foot_x + sway_x, foot_y - 4, nw * 0.34, max(12, nw * 0.065), alpha=sh_alpha)

    x0 = int(round(foot_x + sway_x - nw / 2.0))
    y0 = int(round(foot_y + bob_y - nh))
    x1, y1 = x0 + nw, y0 + nh
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(W, x1), min(H, y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sub = rs[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    a = (sub[:, :, 3:4].astype(np.float32) / 255.0)
    roi = canvas[cy0:cy1, cx0:cx1].astype(np.float32)
    canvas[cy0:cy1, cx0:cx1] = (sub[:, :, :3].astype(np.float32) * a + roi * (1.0 - a)).astype(np.uint8)

def draw_embers(canvas, t):
    ov = canvas.copy()
    for x0, y0, spd, r, ph in EMBERS:
        py = int((y0 - t * spd) % H)
        px = int((x0 + math.sin(t * 2.5 + ph) * 35) % W)
        col = (30, 140, 255) if r < 4 else (70, 210, 255)
        cv2.circle(ov, (px, py), int(r), col, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, 0.72, canvas, 0.28, 0, canvas)

def draw_dust(canvas, t, alpha=0.16):
    ov = canvas.copy()
    for x0, y0, vx, r in DUST:
        px = int((x0 + t * vx) % W)
        py = int((y0 - t * r * 6.0) % H)
        cv2.circle(ov, (px, py), max(2, int(r * 1.9)), (150, 220, 255), -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, canvas, 1.0 - alpha, 0, canvas)

def draw_stars(canvas, t):
    for sx, sy, r, ph in STARS:
        tw = 0.45 + 0.55 * abs(math.sin(t * 1.9 + ph))
        rad = max(1, int(round(r * tw)))
        cv2.circle(canvas, (int(sx), int(sy)), rad, (220, 240, 255), -1, cv2.LINE_AA)

# --- Build EXACT word-for-word HarfBuzz-shaped Burmese 16:9 ASS subtitles + title cards ---
def fmt_ass(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass_lines = [
    "[Script Info]",
    "Title: Sa-ga-taung-sa Inwa Comedy 16x9",
    "ScriptType: v4.00+",
    "PlayResX: 1920",
    "PlayResY: 1080",
    "WrapStyle: 2",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Nar,Noto Sans Myanmar,58,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,5,3,2,90,90,48,1",
    "Style: Skt,Noto Sans Myanmar,62,&H0088FFBB,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,6,3,2,90,90,48,1",
    "Style: Scribe,Noto Sans Myanmar,62,&H0048DCFF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,6,3,2,90,90,48,1",
    "Style: Wife,Noto Sans Myanmar,62,&H00949CFF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,6,3,2,90,90,48,1",
    "Style: Title,Noto Sans Myanmar,112,&H0038E4FF,&H000000FF,&H00081828,&HA0000000,0,0,0,0,100,100,0,0,1,9,5,5,80,80,60,1",
    "Style: SubT,Noto Sans Myanmar,56,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,5,3,5,80,80,60,1",
    "Style: Badge,Noto Sans Myanmar,44,&H00FFFFFF,&H000000FF,&H00163E88,&H90000000,0,0,0,0,100,100,0,0,3,12,0,5,20,20,20,1",
    "Style: Brand,Noto Sans Myanmar,40,&H0038E4FF,&H000000FF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,4,2,8,40,40,32,1",
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]

# Subtle opening title card (Line 1!)
ass_lines.append(f"Dialogue: 2,{fmt_ass(0.45)},{fmt_ass(6.80)},Title,,0,0,0,,{{\\pos(960,260)\\fad(350,450)}}စကားတောင်စား")
ass_lines.append(f"Dialogue: 2,{fmt_ass(0.75)},{fmt_ass(6.80)},SubT,,0,0,0,,{{\\pos(960,375)\\fad(350,450)}}အင်းဝခေတ် မြန်မာ့ဟာသ ပုံပြင်")

# Winking time-lapse badges (Line 19!)
l19 = LINES[18]
dt19 = l19["dur"] / 3.0
ass_lines.append(f"Dialogue: 2,{fmt_ass(l19['start'])},{fmt_ass(l19['start']+dt19)},Badge,,0,0,0,,{{\\pos(1560,165)\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)}}တစ်နာရီ ကြာ…")
ass_lines.append(f"Dialogue: 2,{fmt_ass(l19['start']+dt19)},{fmt_ass(l19['start']+2*dt19)},Badge,,0,0,0,,{{\\pos(1560,165)\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)}}နှစ်နာရီ ကြာ…")
ass_lines.append(f"Dialogue: 2,{fmt_ass(l19['start']+2*dt19)},{fmt_ass(l19['end'])},Badge,,0,0,0,,{{\\pos(1560,165)\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)}}နေဝင်ခါနီး!")

# Two Moons callout badges (Line 40!) — pinned to exact real moon coordinates!
l40 = LINES[39]
ass_lines.append(f"Dialogue: 2,{fmt_ass(l40['start']+2.2)},{fmt_ass(l40['end']+1.8)},Badge,,0,0,0,,{{\\pos(686,88)\\fscx120\\fscy120\\t(0,140,\\fscx100\\fscy100)}}① မိုးပေါ်လ")
ass_lines.append(f"Dialogue: 2,{fmt_ass(l40['start']+4.0)},{fmt_ass(l40['end']+1.8)},Badge,,0,0,0,,{{\\pos(499,785)\\fscx120\\fscy120\\t(0,140,\\fscx100\\fscy100)}}② ရေအင်တုံထဲက လ")

# Closing elegant brand badge
l47 = LINES[46]
ass_lines.append(f"Dialogue: 2,{fmt_ass(l47['end']-4.0)},{fmt_ass(DUR)},Brand,,0,0,0,,{{\\pos(960,115)\\fad(400,200)}}THANKS TO AI GEEK")

# Exact verbatim dialogue/narration captions for ALL 47 clips
STYLE_MAP = {"nar": "Nar", "skt": "Skt", "scribe": "Scribe", "wife": "Wife"}
for ln in LINES:
    caps = ln["captions"]
    n_c = len(caps)
    dt = ln["dur"] / n_c
    st_name = STYLE_MAP[ln["speaker"]]
    for ci, txt in enumerate(caps):
        cs = ln["start"] + ci * dt
        ce = ln["start"] + (ci + 1) * dt
        if ci == n_c - 1 and ln["id"] == "47_nar":
            ce = DUR
        ass_lines.append(
            f"Dialogue: 1,{fmt_ass(cs)},{fmt_ass(ce)},{st_name},,0,0,0,,{{\\fscx106\\fscy106\\t(0,95,\\fscx100\\fscy100)}}{txt}"
        )

with open(ASS_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(ass_lines))

def find_line(t):
    for i, ln in enumerate(LINES):
        s_prev = 0.0 if i == 0 else LINES[i-1]["end"]
        e_next = DUR if i == len(LINES)-1 else LINES[i+1]["start"]
        s_vis = (s_prev + ln["start"]) / 2.0 if i > 0 else 0.0
        e_vis = (ln["end"] + e_next) / 2.0 if i < len(LINES)-1 else DUR
        if s_vis <= t < e_vis:
            in_sp = (ln["start"] <= t <= ln["end"])
            return i, (t - s_vis) / max(0.01, e_vis - s_vis), t - s_vis, in_sp, ln["speaker"]
    return len(LINES)-1, 1.0, 0.0, False, LINES[-1]["speaker"]

# Start ffmpeg streaming pipe (1920x1080 @ 24fps, crisp CRF 22 capped for clean ~85 MB file!)
cmd = [
    FFMPEG, "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-",
    "-i", "skt_audio/final_mix.wav",
    "-vf", f"ass={ASS_PATH}:fontsdir=work_fonts",
    "-c:v", "libx264", "-preset", "superfast", "-crf", "22", "-threads", "0",
    "-maxrate", "3000k", "-bufsize", "6000k",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k", "-shortest",
    "-movflags", "+faststart",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

# Ground Y anchors matched to each photorealistic location plate
GY_HOUSE = 935
GY_INWA  = 930
GY_KITCH = 975
GY_HLUT_EXT = 930
GY_HLUT_IN  = 940
GY_CRADLE   = 965
GY_ROAD     = 945

for fidx in range(TOTAL_FRAMES):
    t = fidx / FPS
    li, u, tl, in_sp, spk = find_line(t)
    rms = frame_rms[fidx]
    talk_open = in_sp and (rms > 0.28)
    # Subtle cut-in flash alpha? No flashy strobes — just smooth cinematic framing!

    # ================= ACT 1: INTRO (0..2) =================
    if li == 0:
        # Sweeping sunrise Inwa river establishing + Sa-ga-taung-sa introduction!
        canvas = crop_bg(bgs["rbg_01_inwa_kingdom"], scale=1.02 + 0.08 * u, dx=-40 + 80 * u, dy=-10)
        if u > 0.45:
            p = min(1.0, (u - 0.45) / 0.25)
            ox = 1520 - 160 * (1 - (1 - p)**2)
            overlay_char(canvas, get_tinted("skt_base", skt_base, "warm"), ox, GY_INWA, 670, False, 0.0, t, flip_x=True, seed=0.2)
        draw_dust(canvas, t, 0.14)

    elif li == 1:
        # Grand gilded Hluttaw court — destined to become a royal minister!
        canvas = crop_bg(bgs["rbg_04_hluttaw_inside"], scale=1.03 + 0.06 * u, dx=25 - 50 * u, dy=0)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "warm"), 960, GY_HLUT_IN, 690, False, 0.0, t, seed=0.4)
        draw_dust(canvas, t, 0.16)

    elif li == 2:
        # Before becoming a minister: Scribe's exact wooden house with all 3 main characters!
        canvas = crop_bg(bgs["rbg_02_house_ext"], scale=1.02 + 0.06 * u, dx=-25 + 50 * u, dy=0)
        overlay_char(canvas, get_tinted("scr_base", scr_base, "day"), 540, GY_HOUSE, 620, False, 0.0, t, seed=0.1)
        overlay_char(canvas, get_tinted("wife_base", wife_base, "day"), 860, GY_HOUSE, 595, False, 0.0, t, seed=0.9)
        overlay_char(canvas, get_tinted("skt_base", skt_base, "day"), 1360, GY_HOUSE + 5, 585, False, 0.0, t, flip_x=True, seed=1.6)
        draw_dust(canvas, t, 0.12)

    # ================= ACT 2: MONT OH-KIN-KAT AT HLUTTAW (3..9) =================
    elif li == 3:
        # Cozy steaming kitchen inside the Scribe's exact house!
        canvas = crop_bg(bgs["rbg_05_house_kitchen"], scale=1.03 + 0.06 * u, dx=-20 + 40 * u, dy=0)
        overlay_char(canvas, get_tinted("wife_call", wife_call, "warm"), 660, GY_KITCH, 680, False, 0.0, t, seed=0.3)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "warm"), 1260, GY_KITCH, 650, False, 0.0, t, flip_x=True, seed=1.1)
        draw_dust(canvas, t, 0.14)

    elif li == 4:
        # WIFE SPEAKS! Holding warm golden mont oh-kin-kat plate!
        canvas = crop_bg(bgs["rbg_05_house_kitchen"], scale=1.09 + 0.04 * u, dx=-35, dy=0)
        w_pose = get_tinted("wife_call", wife_call, "warm") if talk_open else get_tinted("wife_base", wife_base, "warm")
        overlay_char(canvas, w_pose, 650, GY_KITCH + 10, 725, (in_sp and spk == "wife"), rms, t, seed=0.2)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "warm"), 1290, GY_KITCH, 640, False, 0.0, t, flip_x=True, seed=0.8)

    elif li == 5:
        # Runs eagerly straight to the grand Inwa Hluttaw stairs!
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.02 + 0.07 * u, dx=-30 + 60 * u, dy=0)
        rx = 260 + u * 860
        bounce = abs(math.sin(t * 11.5)) * -32
        overlay_char(canvas, get_tinted("skt_run", skt_run, "day"), rx, GY_HLUT_EXT + bounce, 610, False, 0.0, t, seed=0.5)

    elif li == 6:
        # SKT SHOUTS AT TOP OF HIS LUNGS IN THE HLUTTAW!
        canvas = crop_bg(bgs["rbg_04_hluttaw_inside"], scale=1.08 + 0.06 * u, dx=10, dy=-10)
        sx = math.sin(fidx * 2.5) * 4.0 * (rms if in_sp else 0.0)
        overlay_char(canvas, get_tinted("scr_shock", scr_shock, "warm"), 1380, GY_HLUT_IN, 640, False, 0.0, t, flip_x=True, seed=0.7)
        overlay_char(canvas, get_tinted("skt_shout", skt_shout, "warm"), 680 + sx, GY_HLUT_IN, 680, (in_sp and spk == "skt"), rms, t, seed=0.1)

    elif li == 7:
        # Whole court bursts laughing + Scribe pulls him aside & BONKS his head!
        if u < 0.50:
            canvas = crop_bg(bgs["rbg_04_hluttaw_inside"], scale=1.04 + 0.04 * u, dx=0, dy=0)
            ly = abs(math.sin(t * 13.0)) * -18
            overlay_char(canvas, get_tinted("officials", officials, "warm"), 960, GY_HLUT_IN + ly, 690, False, 0.0, t, seed=0.2)
        else:
            canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.06 + 0.05 * (u - 0.5), dx=-20, dy=0)
            # Comedic micro-shake on exact bonk SFX (4.4s into clip 08_nar)
            shake = math.sin(fidx * 3.8) * 10.0 * math.exp(-max(0.0, tl - 4.4) * 6.0) if tl > 4.4 else 0.0
            overlay_char(canvas, get_tinted("scr_bonk", scr_bonk, "day"), 760 + shake, GY_HLUT_EXT, 650, False, 0.0, t, seed=0.5)
            overlay_char(canvas, get_tinted("skt_nod", skt_nod, "day"), 1180 + shake, GY_HLUT_EXT, 620, False, 0.0, t, flip_x=True, angle_deg=(5 if 4.4 < tl < 4.9 else 0), seed=0.9)

    elif li == 8:
        # SCRIBE SCOLDS: "Next time, only wink/nod quietly!"
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.10 + 0.04 * u, dx=-25, dy=-10)
        sc_p = get_tinted("scr_angry", scr_angry, "day") if talk_open else get_tinted("scr_base", scr_base, "day")
        overlay_char(canvas, sc_p, 730, GY_HLUT_EXT + 10, 695, (in_sp and spk == "scribe"), rms, t, seed=0.3)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "day"), 1220, GY_HLUT_EXT, 620, False, 0.0, t, flip_x=True, seed=0.6)

    elif li == 9:
        # SKT promises politely: "Yes master, I'll only wink!"
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.12, dx=25, dy=-10)
        overlay_char(canvas, get_tinted("scr_base", scr_base, "day"), 700, GY_HLUT_EXT, 645, False, 0.0, t, seed=0.2)
        sk_p = get_tinted("skt_explain", skt_explain, "day") if talk_open else get_tinted("skt_nod", skt_nod, "day")
        overlay_char(canvas, sk_p, 1180, GY_HLUT_EXT + 8, 690, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.4)

    # ================= ACT 3: FIRE & CHAFF BASKETS (10..16) =================
    elif li == 10:
        # Midday fire blazing behind the EXACT SAME house!
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.02 + 0.08 * u, dx=-15 + 30 * u, dy=0)
        overlay_char(canvas, get_tinted("wife_panic", wife_panic, "fire"), 820, GY_HOUSE, 625, False, 0.0, t, seed=0.1)
        draw_embers(canvas, t)

    elif li == 11:
        # WIFE PANICS: "Carry out the LIGHT things!"
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.08 + 0.04 * u, dx=-15, dy=0)
        overlay_char(canvas, get_tinted("wife_panic", wife_panic, "fire"), 740, GY_HOUSE + 5, 675, (in_sp and spk == "wife"), rms, t, seed=0.4)
        overlay_char(canvas, get_tinted("skt_base", skt_base, "fire"), 1290, GY_HOUSE, 620, False, 0.0, t, flip_x=True, seed=0.8)
        draw_embers(canvas, t)

    elif li == 12:
        # Hilarious punchline visual: SKT casually carries TWO GIANT lightweight chaff baskets!
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.04 + 0.05 * u, dx=20 - 40 * u, dy=0)
        cx = 1280 - u * 440
        bob = abs(math.sin(t * 7.2)) * -12
        overlay_char(canvas, get_tinted("skt_chaff", skt_chaff, "fire"), cx, GY_HOUSE + bob, 665, False, 0.0, t, flip_x=True, seed=0.2)
        overlay_char(canvas, get_tinted("wife_panic", wife_panic, "fire"), 450, GY_HOUSE, 610, False, 0.0, t, seed=1.1)
        draw_embers(canvas, t)

    elif li == 13:
        # Wife yells: "Why are you carrying chaff baskets?!"
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.10, dx=-25, dy=0)
        w_p = get_tinted("wife_point", wife_point, "fire") if talk_open else get_tinted("wife_panic", wife_panic, "fire")
        overlay_char(canvas, w_p, 640, GY_HOUSE + 5, 685, (in_sp and spk == "wife"), rms, t, seed=0.3)
        overlay_char(canvas, get_tinted("skt_chaff", skt_chaff, "fire"), 1240, GY_HOUSE, 640, False, 0.0, t, flip_x=True, seed=0.7)
        draw_embers(canvas, t)

    elif li == 14:
        # SKT deadpan logic: "Gold & silver are heavy! These chaff baskets are the lightest!"
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.11, dx=25, dy=0)
        overlay_char(canvas, get_tinted("wife_point", wife_point, "fire"), 560, GY_HOUSE, 635, False, 0.0, t, seed=0.5)
        overlay_char(canvas, get_tinted("skt_chaff", skt_chaff, "fire"), 1210, GY_HOUSE + 8, 695, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.9)
        draw_embers(canvas, t)

    elif li in (15, 16):
        # Wife trembling furious: "Stop carrying! Go call the Scribe NOW!"
        canvas = crop_bg(bgs["rbg_06_house_fire"], scale=1.10 + 0.04 * u, dx=-15, dy=0)
        w_p = get_tinted("wife_point", wife_point, "fire") if (li == 16 and talk_open) else get_tinted("wife_panic", wife_panic, "fire")
        overlay_char(canvas, w_p, 680, GY_HOUSE + 10, 700, (in_sp and spk == "wife"), rms, t, seed=0.2)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "fire"), 1280, GY_HOUSE, 620, False, 0.0, t, flip_x=True, seed=0.4)
        draw_embers(canvas, t)

    # ================= ACT 4: THE ALL-DAY WINK AT HLUTTAW (17..29) =================
    elif li == 17:
        # SKT sits/stands silently winking ONE EYE wildly at the Hluttaw!
        canvas = crop_bg(bgs["rbg_04_hluttaw_inside"], scale=1.05 + 0.05 * u, dx=0, dy=0)
        overlay_char(canvas, get_tinted("scr_base", scr_base, "warm"), 1360, GY_HLUT_IN, 610, False, 0.0, t, flip_x=True, seed=0.2)
        wy = math.sin(t * 6.5) * -5
        overlay_char(canvas, get_tinted("skt_wink", skt_wink, "warm"), 680, GY_HLUT_IN + wy, 685, False, 0.0, t, seed=0.5)

    elif li == 18:
        # TIME-LAPSE: Afternoon -> late orange sunset while SKT keeps winking!
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.08 + 0.04 * u, dx=-15 + 30 * u, dy=0)
        # Gradual sunset tint shift across line 19!
        warm_t = np.zeros_like(canvas)
        warm_t[:, :] = (40, 115, 225)
        canvas = cv2.addWeighted(canvas, 1.0 - 0.32 * u, warm_t, 0.32 * u, 0)
        sk_mode = "sunset" if u > 0.55 else "day"
        wy = math.sin(t * 7.5) * -5
        overlay_char(canvas, get_tinted("skt_wink", skt_wink, sk_mode), 690, GY_HLUT_EXT + wy, 705, False, 0.0, t, seed=0.3)
        if u > 0.62:
            overlay_char(canvas, get_tinted("scr_base", scr_base, "sunset"), 1320, GY_HLUT_EXT, 635, False, 0.0, t, flip_x=True, seed=0.8)

    elif li in (19, 21, 22, 24):
        # Scribe questioning SKT outside the sunset Hluttaw!
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.10, dx=10, dy=-10)
        warm_t = np.full_like(canvas, (45, 110, 210))
        canvas = cv2.addWeighted(canvas, 0.72, warm_t, 0.28, 0)
        if li == 21:
            sc_p = get_tinted("scr_shock", scr_shock, "sunset")
        elif talk_open and spk == "scribe":
            sc_p = get_tinted("scr_angry", scr_angry, "sunset")
        else:
            sc_p = get_tinted("scr_base", scr_base, "sunset")
        overlay_char(canvas, sc_p, 1210, GY_HLUT_EXT + 5, 685, (in_sp and spk == "scribe"), rms, t, flip_x=True, seed=0.3)
        overlay_char(canvas, get_tinted("skt_wink", skt_wink, "sunset"), 710, GY_HLUT_EXT, 645, False, 0.0, t, seed=0.6)

    elif li in (20, 23, 25):
        # SKT whispers calmly: "There was a fire since noon! You told me to wink!"
        canvas = crop_bg(bgs["rbg_03_hluttaw_ext"], scale=1.13, dx=-20, dy=-10)
        warm_t = np.full_like(canvas, (45, 110, 210))
        canvas = cv2.addWeighted(canvas, 0.72, warm_t, 0.28, 0)
        sk_p = get_tinted("skt_whisper", skt_whisper, "sunset") if li == 20 else (
            get_tinted("skt_explain", skt_explain, "sunset") if talk_open else get_tinted("skt_nod", skt_nod, "sunset")
        )
        sc_p = get_tinted("scr_shock", scr_shock, "sunset") if li == 25 else get_tinted("scr_base", scr_base, "sunset")
        overlay_char(canvas, sc_p, 1240, GY_HLUT_EXT, 645, False, 0.0, t, flip_x=True, seed=0.4)
        overlay_char(canvas, sk_p, 740, GY_HLUT_EXT + 8, 705, (in_sp and spk == "skt"), rms, t, seed=0.9)

    elif li in (26, 27):
        # Back at the EXACT SAME house — fire is over! Wife erupts & kicks him out!
        canvas = crop_bg(bgs["rbg_02_house_ext"], scale=1.06 + 0.04 * u, dx=-10, dy=0)
        w_p = get_tinted("wife_point", wife_point, "day") if (li == 27 and talk_open) else get_tinted("wife_point", wife_point, "day")
        overlay_char(canvas, w_p, 690, GY_HOUSE + 5, 675, (in_sp and spk == "wife"), rms, t, seed=0.3)
        overlay_char(canvas, get_tinted("scr_shock", scr_shock, "day"), 420, GY_HOUSE - 10, 620, False, 0.0, t, seed=0.8)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "day"), 1290, GY_HOUSE, 620, False, 0.0, t, flip_x=True, seed=0.1)

    elif li in (28, 29):
        # Stubborn deadpan promise: "I'll only leave when I see TWO MOONS!"
        canvas = crop_bg(bgs["rbg_02_house_ext"], scale=1.12, dx=30, dy=0)
        overlay_char(canvas, get_tinted("wife_point", wife_point, "day"), 610, GY_HOUSE, 635, False, 0.0, t, seed=0.2)
        sk_p = get_tinted("skt_explain", skt_explain, "day") if (li == 29 and talk_open) else get_tinted("skt_folded", skt_folded, "day")
        overlay_char(canvas, sk_p, 1210, GY_HOUSE + 8, 695, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.7)

    # ================= ACT 5: WATCHING THE BABY (30..37) =================
    elif li in (30, 31):
        # Next morning at the house: Wife leaves for the market with bamboo basket!
        canvas = crop_bg(bgs["rbg_02_house_ext"], scale=1.05 + 0.05 * u, dx=-10 + 20 * u, dy=0)
        w_p = get_tinted("wife_basket", wife_basket, "day")
        overlay_char(canvas, w_p, 730, GY_HOUSE + 5, 665, (in_sp and spk == "wife"), rms, t, seed=0.3)
        overlay_char(canvas, get_tinted("skt_nod", skt_nod, "day"), 1280, GY_HOUSE, 630, False, 0.0, t, flip_x=True, seed=0.9)

    elif li == 32:
        # Baby rolls out of the hanging bamboo cradle while SKT watches arms-folded!
        canvas = crop_bg(bgs["rbg_07_house_cradle_room"], scale=1.04 + 0.05 * u, dx=-25 + 30 * u, dy=0)
        # Animated tumble drop after 2.6s into clip 33_nar!
        if tl < 2.6:
            by = 650 + math.sin(t * 2.5) * 14
            overlay_char(canvas, get_tinted("baby_cry", baby_cry, "warm"), 480, by, 260, False, 0.0, t, shadow=False)
        else:
            dt_f = min(1.0, (tl - 2.6) / 0.45)
            by = 650 + (GY_CRADLE - 650) * (dt_f ** 2)
            overlay_char(canvas, get_tinted("baby_cry", baby_cry, "warm"), 480 + 80 * dt_f, by, 275, False, 0.0, t, angle_deg=-25 * (1 - dt_f))
        overlay_char(canvas, get_tinted("skt_folded", skt_folded, "warm"), 1280, GY_CRADLE, 650, False, 0.0, t, flip_x=True, seed=0.5)

    elif li == 33:
        # Baby crawls cheerfully straight out toward the wooden stairs doorway!
        canvas = crop_bg(bgs["rbg_07_house_cradle_room"], scale=1.06 + 0.05 * u, dx=25, dy=0)
        if tl < 2.3:
            bx = 520 + (tl / 2.3) * 620
            overlay_char(canvas, get_tinted("baby_crawl", baby_crawl, "warm"), bx, GY_CRADLE, 250, False, 0.0, t, seed=0.4)
        else:
            # Tumbles downward right past the staircase doorway!
            dt_s = min(1.0, (tl - 2.3) / 0.9)
            bx = 1140 + 180 * dt_s
            by = GY_CRADLE + 190 * (dt_s ** 1.5)
            overlay_char(canvas, get_tinted("baby_cry", baby_cry, "warm"), bx, by, 260, False, 0.0, t, angle_deg=dt_s * 180)
        overlay_char(canvas, get_tinted("skt_folded", skt_folded, "warm"), 830, GY_CRADLE, 635, False, 0.0, t, seed=0.2)

    elif li in (34, 35):
        # Wife storms back from market seeing crying bumped baby!
        canvas = crop_bg(bgs["rbg_07_house_cradle_room"], scale=1.08, dx=-10, dy=0)
        w_p = get_tinted("wife_point", wife_point, "warm") if (li == 35 and talk_open) else get_tinted("wife_panic", wife_panic, "warm")
        overlay_char(canvas, w_p, 600, GY_CRADLE + 5, 680, (in_sp and spk == "wife"), rms, t, seed=0.1)
        overlay_char(canvas, get_tinted("baby_cry", baby_cry, "warm"), 890, GY_CRADLE + 10, 290, False, 0.0, t, seed=0.6)
        overlay_char(canvas, get_tinted("skt_folded", skt_folded, "warm"), 1320, GY_CRADLE, 640, False, 0.0, t, flip_x=True, seed=0.9)

    elif li in (36, 37):
        # SKT calmly explains under oath: "I watched every single tumble carefully!"
        canvas = crop_bg(bgs["rbg_07_house_cradle_room"], scale=1.11, dx=20, dy=0)
        overlay_char(canvas, get_tinted("wife_point", wife_point, "warm"), 560, GY_CRADLE, 635, False, 0.0, t, seed=0.3)
        overlay_char(canvas, get_tinted("baby_cry", baby_cry, "warm"), 860, GY_CRADLE + 10, 265, False, 0.0, t, seed=0.5)
        sk_p = get_tinted("skt_explain", skt_explain, "warm") if (li == 37 and talk_open) else get_tinted("skt_folded", skt_folded, "warm")
        overlay_char(canvas, sk_p, 1260, GY_CRADLE + 8, 695, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.8)

    # ================= ACT 6: THE TWO MOONS FINALE (38..46) =================
    elif li == 38:
        # Serene magical full-moon night over the EXACT SAME wooden house!
        canvas = crop_bg(bgs["rbg_08_house_night_moon"], scale=1.02 + 0.06 * u, dx=-10, dy=0)
        draw_stars(canvas, t)
        overlay_char(canvas, get_tinted("scr_point", scr_point, "night"), 730, GY_HOUSE, 620, False, 0.0, t, seed=0.2, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("skt_base", skt_base, "night"), 1240, GY_HOUSE, 610, False, 0.0, t, flip_x=True, seed=0.7, sh_alpha=0.28)

    elif li == 39:
        # SCRIBE POINTS AT BOTH MOONS! Glowing golden callout rings pulse on exact Sky Moon & Basin Moon!
        canvas = cv2.resize(bgs["rbg_08_house_night_moon"], (W, H), interpolation=cv2.INTER_AREA)
        draw_stars(canvas, t)
        pr = 4 + 6 * abs(math.sin(t * 5.0))
        if tl > 1.8:
            cv2.circle(canvas, (686, 162), int(58 + pr), (75, 225, 255), 5, cv2.LINE_AA)
        if tl > 3.6:
            cv2.ellipse(canvas, (499, 866), (int(82 + pr), int(34 + pr * 0.4)), 0, 0, 360, (75, 225, 255), 5, cv2.LINE_AA)
        sc_p = get_tinted("scr_point", scr_point, "night") if talk_open else get_tinted("scr_base", scr_base, "night")
        overlay_char(canvas, sc_p, 960, GY_HOUSE + 5, 650, (in_sp and spk == "scribe"), rms, t, seed=0.3, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("skt_shock", skt_shock, "night"), 1380, GY_HOUSE, 630, False, 0.0, t, flip_x=True, seed=0.8, sh_alpha=0.28)

    elif li in (40, 41):
        # SKT jaw-drop amazed: "WHOA! There really ARE two moons!"
        canvas = crop_bg(bgs["rbg_08_house_night_moon"], scale=1.09, dx=20, dy=-10)
        draw_stars(canvas, t)
        overlay_char(canvas, get_tinted("scr_point", scr_point, "night"), 760, GY_HOUSE, 625, False, 0.0, t, seed=0.1, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("skt_shock", skt_shock, "night"), 1240, GY_HOUSE + 10, 695, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.5, sh_alpha=0.28)

    elif li in (42, 43):
        # Cheeky puppy-eyes request: "Wait… can I stay two more months?"
        canvas = crop_bg(bgs["rbg_08_house_night_moon"], scale=1.10, dx=25, dy=-10)
        draw_stars(canvas, t)
        overlay_char(canvas, get_tinted("scr_shock", scr_shock, "night"), 690, GY_HOUSE, 635, False, 0.0, t, seed=0.2, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("skt_beg", skt_beg, "night"), 1210, GY_HOUSE + 10, 690, (in_sp and spk == "skt"), rms, t, flip_x=True, seed=0.6, sh_alpha=0.28)

    elif li in (44, 45):
        # Wife bows clasping hands begging him desperately: "Please just go home!"
        canvas = crop_bg(bgs["rbg_08_house_night_moon"], scale=1.07, dx=-10, dy=0)
        draw_stars(canvas, t)
        overlay_char(canvas, get_tinted("wife_bow", wife_bow, "night"), 740, GY_HOUSE + 25, 595, (in_sp and spk == "wife"), rms, t, seed=0.3, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("scr_shock", scr_shock, "night"), 430, GY_HOUSE - 10, 610, False, 0.0, t, seed=0.8, sh_alpha=0.28)
        overlay_char(canvas, get_tinted("skt_beg", skt_beg, "night"), 1290, GY_HOUSE, 635, False, 0.0, t, flip_x=True, seed=0.1, sh_alpha=0.28)

    else:
        # DISTINCT SUNSET CLOSING SCENE! SKT strolls happily along golden Inwa village road waving goodbye!
        canvas = crop_bg(bgs["rbg_09_inwa_road_home"], scale=1.02 + 0.07 * u, dx=-20 + 40 * u, dy=-5)
        hx = 740 + u * 340
        bob = abs(math.sin(t * 6.0)) * -10
        overlay_char(canvas, get_tinted("skt_home", skt_home, "sunset"), hx, GY_ROAD + bob, 665, False, 0.0, t, seed=0.4)
        draw_dust(canvas, t, 0.16)

    # Fast uint8 vignette LUT multiply (8x faster than float32 full-frame conversion!)
    canvas = cv2.multiply(canvas, vig_u8, scale=1.0/255.0)
    proc.stdin.write(canvas.tobytes())

    if fidx % 1200 == 0:
        print(f"  progress: {fidx}/{TOTAL_FRAMES} ({100.0*fidx/TOTAL_FRAMES:.1f}%)", flush=True)

proc.stdin.close()
err = proc.stderr.read().decode("utf-8", errors="replace")
ret = proc.wait()
if ret != 0:
    print("FFMPEG ERROR:\n", err)
    sys.exit(ret)

sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"RENDER COMPLETE -> {OUT_MP4} ({sz_mb:.2f} MB)")

# Build 6-frame QA contact sheet hitting EVERY act!
qa_ts = [5.0, 62.0, 127.0, 165.0, 236.0, 298.0]
tiles = []
for t_qa in qa_ts:
    p_out = f"skt_qa/qa_{int(t_qa)}.jpg"
    subprocess.run([FFMPEG, "-y", "-ss", str(t_qa), "-i", OUT_MP4, "-frames:v", "1", p_out], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = cv2.imread(p_out)
    im = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"{t_qa:.0f}s", (16, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 3)
    tiles.append(im)

sheet = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])
cv2.imwrite("skt_qa/QA_6frame_skt_16x9.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("QA contact sheet saved -> skt_qa/QA_6frame_skt_16x9.jpg")
