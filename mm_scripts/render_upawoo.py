import os, sys, json, math, subprocess
import cv2
import numpy as np
import scipy.io.wavfile as wavfile

sys.path.insert(0, "skill_extracted/cartoon-face-history-shorts/scripts")
import engine_25d

W, H, FPS = 1080, 1920, 24
FFMPEG = ".venv/bin/ffmpeg"
OUT_DIR = "output"
OUT_MP4 = os.path.join(OUT_DIR, "U_Paw_Oo_Amarapura_Comedy_AI_Geek.mp4")
ASS_PATH = "mm_qa/captions_upawoo.ass"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs("mm_qa", exist_ok=True)

with open("mm_audio/timeline.json", "r", encoding="utf-8") as f:
    meta = json.load(f)
DUR = meta["duration"]
LINES = meta["lines"]
TOTAL_FRAMES = int(round(DUR * FPS))
print(f"Rendering U Paw Oo Short: {TOTAL_FRAMES} frames ({DUR:.3f}s) at {W}x{H} @ {FPS}fps...")

# Exact RMS envelope from master VO (strictly dialogue-only lip-sync!)
sr, vo_i16 = wavfile.read("mm_audio/vo_master.wav")
vo = vo_i16.astype(np.float32) / 32768.0
frame_rms = []
for f in range(TOTAL_FRAMES):
    i0, i1 = int((f / FPS) * sr), int(((f + 1) / FPS) * sr)
    seg = vo[i0:min(i1, len(vo))]
    frame_rms.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) > 0 else 0.0)
rmax = max(frame_rms) + 1e-6
frame_rms = [min(1.0, r / (rmax * 0.65)) for r in frame_rms]

# Load 8 era-pure 1790s Konbaung Amarapura plates
bgs = {}
for nm in [
    "bg_01_amarapura_palace", "bg_02_throne_hall", "bg_03_parchment_map",
    "bg_04_palace_courtyard", "bg_05_irrawaddy_river", "bg_06_village_market",
    "bg_07_treasure_room", "bg_08_sunset_veranda"
]:
    im = cv2.imread(f"mm_bg_1080/{nm}.jpg")
    assert im is not None, f"Missing {nm}"
    bgs[nm] = im

# Load 12 keyed cutouts
king_bored     = cv2.imread("mm_keyed/cut_king_bored.png",     cv2.IMREAD_UNCHANGED)
king_shout     = cv2.imread("mm_keyed/cut_king_shout.png",     cv2.IMREAD_UNCHANGED)
king_panic     = cv2.imread("mm_keyed/cut_king_panic.png",     cv2.IMREAD_UNCHANGED)
upawoo_calm    = cv2.imread("mm_keyed/cut_upawoo_calm.png",    cv2.IMREAD_UNCHANGED)
upawoo_scroll  = cv2.imread("mm_keyed/cut_upawoo_scroll.png",  cv2.IMREAD_UNCHANGED)
upawoo_win     = cv2.imread("mm_keyed/cut_upawoo_win.png",     cv2.IMREAD_UNCHANGED)
minister_boast = cv2.imread("mm_keyed/cut_minister_boast.png", cv2.IMREAD_UNCHANGED)
minister_laugh = cv2.imread("mm_keyed/cut_minister_laugh.png", cv2.IMREAD_UNCHANGED)
prop_fish      = cv2.imread("mm_keyed/cut_prop_dragon_fish.png", cv2.IMREAD_UNCHANGED)
prop_hand      = cv2.imread("mm_keyed/cut_prop_hand_point.png",  cv2.IMREAD_UNCHANGED)
prop_scroll    = cv2.imread("mm_keyed/cut_prop_palm_scroll.png", cv2.IMREAD_UNCHANGED)
prop_sack      = cv2.imread("mm_keyed/cut_prop_silver_sack.png", cv2.IMREAD_UNCHANGED)

# Exact ±1px verified face landmarks (nudged from mm_qa/face_verify_all_8.png)
SPEC_KING_BORED     = ((836, 520), (916, 520), (876, 608), 22)
SPEC_KING_SHOUT     = ((828, 466), (914, 466), (874, 574), 23)
SPEC_KING_PANIC     = ((706, 535), (788, 502), (798, 628), 23)
SPEC_UPAWOO_CALM    = ((978, 256), (1062, 256), (1020, 344), 21)
SPEC_UPAWOO_SCROLL  = ((826, 336), (910, 336), (868, 426), 21)
SPEC_UPAWOO_WIN     = ((818, 346), (904, 346), (862, 434), 21)
SPEC_MINISTER_BOAST = ((822, 346), (914, 346), (868, 450), 23)
SPEC_MINISTER_LAUGH = ((822, 334), (914, 334), (868, 448), 24)

# Warm golden/amber/sunset color tints matching each plate's lighting
kb_hall   = engine_25d.tint_cutout(king_bored,     warm=0.32, dark=0.06)
ks_hall   = engine_25d.tint_cutout(king_shout,     warm=0.34, dark=0.05)
kp_hall   = engine_25d.tint_cutout(king_panic,     warm=0.30, dark=0.04)
uc_court  = engine_25d.tint_cutout(upawoo_calm,    warm=0.22)
uc_hall   = engine_25d.tint_cutout(upawoo_calm,    warm=0.30, dark=0.06)
us_hall   = engine_25d.tint_cutout(upawoo_scroll,  warm=0.28, dark=0.05)
uw_sunset = engine_25d.tint_cutout(upawoo_win,     warm=0.42, dark=0.06)
uw_vault  = engine_25d.tint_cutout(upawoo_win,     warm=0.35, dark=0.08)
mb_river  = engine_25d.tint_cutout(minister_boast, warm=0.22)
ml_hall   = engine_25d.tint_cutout(minister_laugh, warm=0.30, dark=0.05)

vignette = engine_25d.build_vignette_mask(W, H)

rng = np.random.default_rng(1790)
DUST = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(10, 32), rng.uniform(1.0, 2.8)) for _ in range(26)]
COINS = [(rng.uniform(140, W-140), rng.uniform(-900, 0), rng.uniform(340, 620), rng.uniform(11, 20), rng.uniform(0, 6.28)) for _ in range(36)]

def crop_bg(img, scale=1.0, dx=0.0, dy=0.0):
    bh, bw = img.shape[:2]
    vw, vh = W / scale, H / scale
    cx = max(vw/2.0, min(bw - vw/2.0, bw/2.0 + dx))
    cy = max(vh/2.0, min(bh - vh/2.0, bh/2.0 + dy))
    M = np.float32([[scale, 0, W/2.0 - cx*scale], [0, scale, H/2.0 - cy*scale]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def draw_dust(canvas, t, warm=True, strength=1.0):
    col = (145, 212, 250) if warm else (210, 215, 230)
    ov = canvas.copy()
    for x0, y0, vx, r in DUST:
        px = int((x0 + t * vx) % W)
        py = int((y0 - t * r * 7.0) % H)
        cv2.circle(ov, (px, py), max(2, int(r * 2.1)), col, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, 0.20 * strength, canvas, 1.0 - 0.20 * strength, 0, canvas)

def draw_coins_rain(canvas, tl):
    for x0, y0, spd, r, ph in COINS:
        cy = y0 + tl * spd
        if -40 < cy < H + 40:
            cx = int(x0 + math.sin(tl * 4.0 + ph) * 28)
            rx = max(4, int(r * abs(math.cos(tl * 7.0 + ph))))
            ry = int(r)
            cv2.ellipse(canvas, (cx, int(cy)), (rx, ry), 0, 0, 360, (195, 200, 210), -1, cv2.LINE_AA)
            cv2.ellipse(canvas, (cx, int(cy)), (rx, ry), 0, 0, 360, (120, 125, 138), 2, cv2.LINE_AA)
            if rx > 6:
                cv2.circle(canvas, (cx - 2, int(cy) - 3), max(2, rx // 3), (245, 248, 255), -1, cv2.LINE_AA)

def draw_dashed_arrow(canvas, p0, p1, progress, color=(35, 35, 205), thickness=10):
    if progress <= 0.01:
        return
    p0 = np.array(p0, dtype=np.float32)
    p1 = np.array(p1, dtype=np.float32)
    vec = p1 - p0
    L = float(np.linalg.norm(vec))
    if L < 2:
        return
    u = vec / L
    cur = p0 + vec * min(1.0, progress)
    dist = L * min(1.0, progress)
    for i in range(max(1, int(dist / 36))):
        a0 = p0 + u * (i * 36)
        a1 = p0 + u * min(dist, i * 36 + 21)
        cv2.line(canvas, (int(a0[0]), int(a0[1])), (int(a1[0]), int(a1[1])), color, thickness, cv2.LINE_AA)
    perp = np.array([-u[1], u[0]])
    tri = np.array([cur + u * 12, cur - u * 24 + perp * 18, cur - u * 24 - perp * 18], dtype=np.int32)
    cv2.fillConvexPoly(canvas, tri, color, cv2.LINE_AA)

def draw_char(canvas, img, spec, cx, cy, scale, mood, speaking, mouth_open, t, seed=0.0, flip_x=False, angle=0.0, look_dx=0.0, look_dy=0.0):
    blink = ((t + seed) % 2.8) > 2.66
    ldx = look_dx + 0.14 * math.sin(t * 1.45 + seed)
    fimg = engine_25d.draw_ref_style_face(img, spec, mood=mood, speaking=speaking, mouth_open=mouth_open, blink=blink, look_dx=ldx, look_dy=look_dy)
    engine_25d.overlay_rgba(canvas, fimg, cx, cy, scale=scale, angle_deg=angle, flip_x=flip_x)

def add_soft_shadow(canvas, cx, cy, rx, ry, alpha=0.36):
    ov = canvas.copy()
    cv2.ellipse(ov, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, (18, 12, 8), -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, canvas, 1.0 - alpha, 0, canvas)

# --- Build EXACT word-for-word HarfBuzz-shaped Burmese ASS subtitles synced to every line ---
def fmt_ass_t(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass_lines = [
    "[Script Info]",
    "Title: U Paw Oo Amarapura Comedy",
    "ScriptType: v4.00+",
    "PlayResX: 1080",
    "PlayResY: 1920",
    "WrapStyle: 2",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Pop,Noto Sans Myanmar,86,&H00FFFFFF,&H000000FF,&H00000000,&H99000000,0,0,0,0,100,100,0,0,1,7,4,5,45,45,40,1",
    "Style: King,Noto Sans Myanmar,92,&H0038E4FF,&H000000FF,&H00000000,&H99000000,0,0,0,0,100,100,0,0,1,8,5,5,45,45,40,1",
    "Style: Upawoo,Noto Sans Myanmar,92,&H0080FFAA,&H000000FF,&H00000000,&H99000000,0,0,0,0,100,100,0,0,1,8,5,5,45,45,40,1",
    "Style: BadgeL,Noto Sans Myanmar,58,&H00FFFFFF,&H000000FF,&H001238B0,&H80000000,0,0,0,0,100,100,0,0,3,14,0,5,20,20,20,1",
    "Style: BadgeR,Noto Sans Myanmar,58,&H00FFFFFF,&H000000FF,&H00187020,&H80000000,0,0,0,0,100,100,0,0,3,14,0,5,20,20,20,1",
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]

for ln in LINES:
    caps = ln["captions"]
    n_c = len(caps)
    dt = ln["dur"] / n_c
    style = "King" if ln["speaker"] == "king" else ("Upawoo" if ln["speaker"] == "upawoo" else "Pop")
    for ci, txt in enumerate(caps):
        cs = ln["start"] + ci * dt
        ce = ln["start"] + (ci + 1) * dt
        if ci == n_c - 1 and ln["id"] == "18_upawoo":
            ce = DUR
        ass_lines.append(
            f"Dialogue: 1,{fmt_ass_t(cs)},{fmt_ass_t(ce)},{style},,0,0,0,,{{\\pos(540,1410)\\fscx116\\fscy116\\t(0,115,\\fscx100\\fscy100)}}{txt}"
        )

# Add visual checkmate logic badges during Line 15!
l15 = LINES[14]
ass_lines.append(f"Dialogue: 2,{fmt_ass_t(l15['start']+0.10)},{fmt_ass_t(l15['end'])},BadgeL,,0,0,0,,{{\\pos(280,520)\\fscx125\\fscy125\\t(0,150,\\fscx100\\fscy100)}}အမှန် = ၃,၀၀၀")
ass_lines.append(f"Dialogue: 2,{fmt_ass_t(l15['start']+2.20)},{fmt_ass_t(l15['end'])},BadgeR,,0,0,0,,{{\\pos(800,520)\\fscx125\\fscy125\\t(0,150,\\fscx100\\fscy100)}}အလိမ် = ဆုငွေ")

with open(ASS_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(ass_lines))

# --- Map time -> active line index ---
def find_line(t):
    for i, ln in enumerate(LINES):
        s_prev = 0.0 if i == 0 else LINES[i-1]["end"]
        e_next = DUR if i == len(LINES)-1 else LINES[i+1]["start"]
        # Own span + half gaps on each side so zero dead visual frames
        s_vis = (s_prev + ln["start"]) / 2.0 if i > 0 else 0.0
        e_vis = (ln["end"] + e_next) / 2.0 if i < len(LINES)-1 else DUR
        if s_vis <= t < e_vis:
            in_speech = (ln["start"] <= t <= ln["end"])
            dur_v = max(0.01, e_vis - s_vis)
            return i, (t - s_vis) / dur_v, t - s_vis, in_speech, ln["speaker"]
    return len(LINES)-1, 1.0, 0.0, False, LINES[-1]["speaker"]

# Start ffmpeg streaming pipe (raw BGR -> H.264 + libass Burmese + AAC 192k)
cmd = [
    FFMPEG, "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-",
    "-i", "mm_audio/final_mix.wav",
    "-vf", f"ass={ASS_PATH}:fontsdir=work_fonts",
    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    "-movflags", "+faststart",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

# Transition type per line start
TRANS = [
    "none", "zoom", "whip", "zoom", "whip", "whip", "whip", "zoom",
    "whip", "zoom", "zoom", "zoom", "zoom", "whip", "none", "zoom",
    "whip", "whip"
]

for fidx in range(TOTAL_FRAMES):
    t = fidx / FPS
    li, u, tl, in_speech, spk = find_line(t)
    rms = frame_rms[fidx]
    tr = TRANS[li]
    sepia = 0.0

    if li == 0:
        # Establishing golden sunrise Amarapura Palace + brick moat!
        canvas = crop_bg(bgs["bg_01_amarapura_palace"], scale=1.02 + 0.10 * u, dx=-25 + 45 * u, dy=-20)
        draw_dust(canvas, t, warm=True, strength=0.9)

    elif li == 1:
        # Golden Sihasana Throne Hall: King Bodawpaya bored & deadpan!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.04 + 0.06 * u, dx=15 - 30 * u, dy=-10)
        add_soft_shadow(canvas, 540, 1740, 220, 38, 0.35)
        draw_char(canvas, kb_hall, SPEC_KING_BORED, 540, 1170 + math.sin(t*1.6)*6, 0.68, "deadpan", False, 0.0, t, seed=0.3, look_dy=0.18)
        draw_dust(canvas, t, warm=True, strength=0.7)

    elif li == 2:
        # Royal decree buildup: zoom into King shouting pose + subtle anticipation!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.12 + 0.08 * u, dx=0, dy=-20)
        pop = 1.0 + 0.08 * math.exp(-tl * 8.0)
        draw_char(canvas, ks_hall, SPEC_KING_SHOUT, 540, 1290, 0.78 * pop, "angry", False, 0.0, t, seed=0.6)
        draw_dust(canvas, t, warm=True, strength=0.8)

    elif li == 3:
        # KING SPEAKS! "နားထောင်ကြစမ်း! အကောင်းဆုံး လိမ်ပြောတဲ့သူ ငွေထုပ်ကြီး ပေးမယ်!" (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.16 + 0.04 * u, dx=-10, dy=-25)
        sx = math.sin(fidx * 2.5) * 4.5 * math.exp(-tl * 3.5)
        sy = math.cos(fidx * 2.9) * 3.0 * math.exp(-tl * 3.5)
        # Hero overflowing silver coin sack pops beside King!
        if u > 0.45:
            sp = (u - 0.45) / 0.55
            sc_s = 0.25 + 0.06 * math.exp(-sp * 10.0)
            engine_25d.overlay_rgba(canvas, prop_sack, 835, 1120 + 60 * math.exp(-sp * 10.0), scale=sc_s, angle_deg=6 * math.sin(t * 4.0))
        draw_char(canvas, ks_hall, SPEC_KING_SHOUT, 495 + sx, 1310 + sy, 0.80, "angry", (in_speech and spk == "king"), rms, t, seed=0.1)

    elif li == 4:
        # Top-down antique Burmese parchment map! 3D red pin drop + ivory-cuff pointing hand + converging arrows!
        canvas = crop_bg(bgs["bg_03_parchment_map"], scale=1.05 + 0.07 * u, dx=0, dy=-10 + 15 * u)
        drop = max(0.0, 1.0 - max(0.0, tl - 0.12) * 4.8)
        draw_dashed_arrow(canvas, (220, 480), (540, 880), min(1.0, u * 1.9), color=(35, 35, 210), thickness=11)
        draw_dashed_arrow(canvas, (860, 560), (585, 895), max(0.0, (u - 0.12) * 1.9), color=(35, 35, 210), thickness=11)
        draw_dashed_arrow(canvas, (260, 1290), (535, 955), max(0.0, (u - 0.20) * 1.9), color=(35, 35, 210), thickness=11)
        if tl > 0.34:
            rp = ((tl - 0.34) * 1.6) % 1.0
            cv2.circle(canvas, (560, 910), int(25 + rp * 115), (30, 35, 185), max(2, int(6*(1-rp))), cv2.LINE_AA)
        engine_25d.draw_map_pin(canvas, 560, 910, drop_t=drop)
        # Physical pointing ivory-cuff hand slides in from upper-left!
        hx = 290 - 110 * math.exp(-tl * 6.5) + math.sin(t * 2.5) * 10
        hy = 640 - 70 * math.exp(-tl * 6.5) + math.cos(t * 2.5) * 6
        engine_25d.overlay_rgba(canvas, prop_hand, hx, hy, scale=0.40, angle_deg=-4)

    elif li == 5:
        # Irrawaddy river + bragging minister + GIANT DRAGON FISH leaping!
        canvas = crop_bg(bgs["bg_05_irrawaddy_river"], scale=1.04 + 0.06 * u, dx=-35 + 70 * u, dy=0)
        # Giant silvery dragon fish arcs right behind minister!
        fx = 220 + u * 640
        fy = 760 - 140 * math.sin(u * math.pi)
        ang = -18 + 36 * u
        engine_25d.overlay_rgba(canvas, prop_fish, fx, fy, scale=0.38, angle_deg=ang)
        draw_char(canvas, mb_river, SPEC_MINISTER_BOAST, 540, 1270, 0.72, "laugh", False, 0.0, t, seed=0.8)
        draw_dust(canvas, t, warm=True, strength=0.7)

    elif li == 6:
        # Palace courtyard / throne hall: King waves off ministers deadpan!
        canvas = crop_bg(bgs["bg_04_palace_courtyard"], scale=1.05 + 0.05 * u, dx=20 - 40 * u, dy=0)
        draw_char(canvas, kb_hall, SPEC_KING_BORED, 540, 1265, 0.74, "deadpan", False, 0.0, t, seed=0.2, look_dx=0.35 * math.sin(t * 4.0))

    elif li == 7:
        # KING SPEAKS! "မဟုတ်သေးဘူး! ဒီလောက်နဲ့ မရဘူး!" (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.20 + 0.04 * u, dx=25, dy=-25)
        sx = math.sin(fidx * 2.8) * 4.0 * math.exp(-tl * 3.5)
        draw_char(canvas, ks_hall, SPEC_KING_SHOUT, 540 + sx, 1340, 0.85, "angry", (in_speech and spk == "king"), rms, t, seed=0.4)

    elif li == 8:
        # Amarapura wooden village street -> palace: U Paw Oo enters smoothly & smugly!
        canvas = crop_bg(bgs["bg_06_village_market"], scale=1.04 + 0.06 * u, dx=-30 + 60 * u, dy=0)
        ux = 340 + u * 210
        bob = abs(math.sin(t * 6.5)) * -10
        add_soft_shadow(canvas, ux, 1690, 180, 34, 0.34)
        draw_char(canvas, uc_court, SPEC_UPAWOO_CALM, ux, 1130 + bob, 0.80, "smug", False, 0.0, t, seed=0.5)
        draw_dust(canvas, t, warm=True, strength=0.7)

    elif li == 9:
        # Close-up hero prop insert: antique palm-leaf manuscript debt contract (pe-za)!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.24, dx=0, dy=20)
        canvas = cv2.GaussianBlur(canvas, (15, 15), 0)
        sc = 0.46 + 0.08 * math.sin(u * math.pi * 0.5)
        add_soft_shadow(canvas, 540, 1080, 360, 48, 0.40)
        engine_25d.overlay_rgba(canvas, prop_scroll, 540, 910 + math.sin(t * 3.0) * 10, scale=sc, angle_deg=-5 + 6 * u)
        draw_dust(canvas, t, warm=True, strength=0.9)

    elif li == 10:
        # U PAW OO SPEAKS! "အရှင်မင်းကြီး! ခမည်းတော် ချေးထားတဲ့ ငွေသုံးထောင် ပြန်ပေးပါဘုရား!" (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.08 + 0.06 * u, dx=-25 + 40 * u, dy=10)
        pop = 1.0 + 0.08 * math.exp(-tl * 9.0)
        draw_char(canvas, us_hall, SPEC_UPAWOO_SCROLL, 535, 1290, 0.78 * pop, "smug", (in_speech and spk == "upawoo"), rms, t, seed=0.9)
        draw_dust(canvas, t, warm=True, strength=0.7)

    elif li == 11:
        # King SHOCKED checkmate gasp! Tilted crown, wide eyes, slight micro-shake!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.18 + 0.06 * u, dx=10, dy=-20)
        sx = math.sin(fidx * 3.2) * 5.0 * math.exp(-tl * 3.8)
        sy = math.cos(fidx * 2.9) * 3.5 * math.exp(-tl * 3.8)
        draw_char(canvas, kp_hall, SPEC_KING_PANIC, 545 + sx, 1300 + sy, 0.84, "panic", False, 0.0, t, seed=0.7)

    elif li == 12:
        # KING SPEAKS! "ဟေ့! ငါ့ခမည်းတော် ဘယ်တုန်းကမှ ငွေမချေးဖူးဘူး!" (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.22 + 0.03 * u, dx=-20, dy=-25)
        sx = math.sin(fidx * 3.1) * 4.2 * math.exp(-tl * 3.5)
        draw_char(canvas, kp_hall, SPEC_KING_PANIC, 545 + sx, 1335, 0.86, "panic", (in_speech and spk == "king"), rms, t, seed=0.3)

    elif li == 13:
        # U Paw Oo smiles knowingly in palace courtyard!
        canvas = crop_bg(bgs["bg_04_palace_courtyard"], scale=1.10 + 0.06 * u, dx=-20 + 35 * u, dy=-10)
        draw_char(canvas, uc_court, SPEC_UPAWOO_CALM, 540, 1290, 0.90, "laugh", False, 0.0, t, seed=0.6)
        draw_dust(canvas, t, warm=True, strength=0.7)

    elif li == 14:
        # CHECKMATE SPLIT! King trapped between "အမှန် = ၃,၀၀၀" and "အလိမ် = ဆုငွေ"!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.08 + 0.05 * u, dx=0, dy=-10)
        # Small subtle glow shift depending on which badge just popped in
        sway = math.sin(t * 5.0) * 10
        draw_char(canvas, kp_hall, SPEC_KING_PANIC, 540 + sway, 1275, 0.78, "panic", False, 0.0, t, seed=0.2, look_dx=(-0.45 if u < 0.45 else 0.45))

    elif li == 15:
        # Court ministers erupt in belly-laughter! Sepia comedic punch + gentle shake!
        canvas = crop_bg(bgs["bg_02_throne_hall"], scale=1.06 + 0.05 * u, dx=0, dy=0)
        sepia = 0.16
        sy = abs(math.sin(t * 14.0)) * -18
        sx = math.sin(fidx * 2.4) * 3.0 * math.exp(-tl * 2.5)
        # Twin laughing court ministers framing the hall!
        draw_char(canvas, ml_hall, SPEC_MINISTER_LAUGH, 285 + sx, 1280 + sy, 0.62, "laugh", False, 0.0, t, seed=0.1)
        draw_char(canvas, ml_hall, SPEC_MINISTER_LAUGH, 795 - sx, 1280 + abs(math.cos(t*14))*-18, 0.62, "laugh", False, 0.0, t, seed=1.3, flip_x=True)

    elif li == 16:
        # Royal Treasury Vault! Overflowing silver coins rain down as U Paw Oo gets his sack!
        canvas = crop_bg(bgs["bg_07_treasure_room"], scale=1.05 + 0.07 * u, dx=-15 + 30 * u, dy=-10)
        draw_char(canvas, uw_vault, SPEC_UPAWOO_WIN, 540, 1285, 0.76, "laugh", False, 0.0, t, seed=0.8)
        draw_coins_rain(canvas, tl)
        draw_dust(canvas, t, warm=True, strength=0.8)

    else:
        # DISTINCT CLOSING SCENE: Sunset Amarapura Palace Veranda overlooking Irrawaddy & stupas!
        # U PAW OO SPEAKS final punchline! (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_08_sunset_veranda"], scale=1.03 + 0.06 * u, dx=0, dy=-10)
        pop = 1.0 + 0.08 * math.exp(-tl * 9.0)
        draw_char(canvas, uw_sunset, SPEC_UPAWOO_WIN, 540, 1265, 0.76 * pop, "laugh", (in_speech and spk == "upawoo"), rms, t, seed=0.4)
        draw_dust(canvas, t, warm=True, strength=0.6)

    # Transition blurs on major cuts (first 0.14s)
    if tl < 0.14 and tr != "none":
        kt = 1.0 - tl / 0.14
        if tr == "zoom":
            canvas = engine_25d.radial_zoom_blur(canvas, strength=0.14 * kt)
        elif tr == "whip":
            ks = max(3, int(33 * kt) | 1)
            canvas = engine_25d.horiz_whip_blur(canvas, ksize=ks)

    # Cinematic vignette BEFORE captions (captions rendered razor-sharp LAST by libass!)
    canvas = engine_25d.apply_grade_and_vignette(canvas, vignette, sepia=sepia)
    proc.stdin.write(canvas.tobytes())

proc.stdin.close()
err = proc.stderr.read().decode("utf-8", errors="replace")
ret = proc.wait()
if ret != 0:
    print("FFMPEG ERROR:\n", err)
    sys.exit(ret)

print(f"RENDER COMPLETE -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/(1024*1024):.2f} MB)")

# Build 6-frame QA contact sheet (exact key story beats!)
qa_ts = [2.5, 15.8, 20.8, 25.5, 61.5, 75.0]
tiles = []
for t_qa in qa_ts:
    p_out = f"mm_qa/qa_{t_qa:.1f}.jpg"
    subprocess.run([FFMPEG, "-y", "-ss", str(t_qa), "-i", OUT_MP4, "-frames:v", "1", p_out], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = cv2.imread(p_out)
    im = cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"{t_qa:.1f}s", (14, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
    tiles.append(im)

sheet = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])
cv2.imwrite("mm_qa/QA_6frame_upawoo.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("QA contact sheet saved -> mm_qa/QA_6frame_upawoo.jpg")
