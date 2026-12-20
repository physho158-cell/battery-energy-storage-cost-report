import os, sys, math, subprocess
import cv2
import numpy as np
import scipy.io.wavfile as wavfile

sys.path.insert(0, "skill_extracted/cartoon-face-history-shorts/scripts")
import engine_25d

W, H, FPS = 1080, 1920, 24
FFMPEG = ".venv/bin/ffmpeg"
OUT_DIR = "output"
OUT_MP4 = os.path.join(OUT_DIR, "The_Great_Emu_War_1932_AI_Geek.mp4")
ASS_PATH = "work_qa/captions_my.ass"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs("work_qa", exist_ok=True)

# --- 1. Exact audio duration & RMS envelope (dialogue-only lip-sync) ---
sr, vo_i16 = wavfile.read("work_audio_vo_norm.wav")
vo = vo_i16.astype(np.float32) / 32768.0
DUR = len(vo) / sr
TOTAL_FRAMES = int(round(DUR * FPS))
print(f"Rendering {TOTAL_FRAMES} frames ({DUR:.3f}s) at {W}x{H} @ {FPS}fps...")

frame_rms = []
for f in range(TOTAL_FRAMES):
    i0, i1 = int((f / FPS) * sr), int(((f + 1) / FPS) * sr)
    seg = vo[i0:min(i1, len(vo))]
    frame_rms.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) > 0 else 0.0)
rms_max = max(frame_rms) + 1e-6
frame_rms = [min(1.0, r / (rms_max * 0.72)) for r in frame_rms]

# --- 2. Load 10 background plates (1240x2204 with pan/zoom headroom) ---
bgs = {}
for name in [
    "bg_01_wheatbelt_wide", "bg_02_war_office", "bg_03_parchment_map",
    "bg_04_farm_destroyed", "bg_05_campion_bush", "bg_06_dam_watering",
    "bg_07_canyon_dust", "bg_08_parliament_hall", "bg_09_sunset_ridge",
    "bg_10_trophy_fence_dusk"
]:
    im = cv2.imread(f"work_bg_1080/{name}.jpg")
    assert im is not None, f"Missing {name}"
    bgs[name] = im

# --- 3. Load keyed cutouts ---
major_smug  = cv2.imread("work_keyed/cut_major_smug.png",  cv2.IMREAD_UNCHANGED)
major_shout = cv2.imread("work_keyed/cut_major_shout.png", cv2.IMREAD_UNCHANGED)
major_panic = cv2.imread("work_keyed/cut_major_panic.png", cv2.IMREAD_UNCHANGED)

emu_stand = cv2.imread("work_keyed/emu_stand.png", cv2.IMREAD_UNCHANGED)
emu_run   = [cv2.imread(f"work_keyed/emu_run_{i}.png", cv2.IMREAD_UNCHANGED) for i in (1, 2, 3)]
lewis_side = cv2.imread("work_keyed/lewis_side.png", cv2.IMREAD_UNCHANGED)
lewis_3q   = cv2.imread("work_keyed/lewis_3q.png",   cv2.IMREAD_UNCHANGED)
lewis_pan  = cv2.imread("work_keyed/lewis_pan.png",  cv2.IMREAD_UNCHANGED)

# Nudged ±1px verified face specs
SPEC_SMUG  = ((835, 326), (912, 322), (877, 414), 21)
SPEC_SHOUT = ((758, 366), (836, 358), (804, 472), 21)
SPEC_PANIC = ((915, 458), (990, 462), (952, 550), 20)

# Color-matched foreground tints (warm sun, warm office, golden sunset, cool dusk)
ms_warm   = engine_25d.tint_cutout(major_smug,  warm=0.22)
ms_office = engine_25d.tint_cutout(major_smug,  warm=0.35, dark=0.06)
mh_parl   = engine_25d.tint_cutout(major_shout, warm=0.20, dark=0.05)
mh_warm   = engine_25d.tint_cutout(major_shout, warm=0.30)
mh_sunset = engine_25d.tint_cutout(major_shout, warm=0.58, dark=0.10)
mp_warm   = engine_25d.tint_cutout(major_panic, warm=0.25)
mp_cool   = engine_25d.tint_cutout(major_panic, cool=0.35, dark=0.14, desat=0.15)
mp_sunset = engine_25d.tint_cutout(major_panic, warm=0.50, dark=0.08)

es_warm   = engine_25d.tint_cutout(emu_stand, warm=0.22)
es_dusk   = engine_25d.tint_cutout(emu_stand, cool=0.28, dark=0.12)
es_sil    = engine_25d.tint_cutout(emu_stand, warm=0.40, dark=0.55)
er_warm   = [engine_25d.tint_cutout(e, warm=0.25) for e in emu_run]
er_sunset = [engine_25d.tint_cutout(e, warm=0.55, dark=0.48) for e in emu_run]

ls_warm = engine_25d.tint_cutout(lewis_side, warm=0.18)
lq_warm = engine_25d.tint_cutout(lewis_3q, warm=0.22)
lq_sun  = engine_25d.tint_cutout(lewis_3q, warm=0.48)

vignette = engine_25d.build_vignette_mask(W, H)

# Pre-create soft foreground dust bokeh overlay for parallax occlusion
rng = np.random.default_rng(1932)
DUST_PTS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(14, 48), rng.uniform(0.6, 2.2), rng.uniform(0.08, 0.24)) for _ in range(28)]

def draw_dust(canvas, t, warm=True, strength=1.0):
    col = (145, 200, 240) if warm else (195, 205, 220)
    overlay = canvas.copy()
    for (x0, y0, vx, r, a) in DUST_PTS:
        px = int((x0 + t * vx * 1.8) % W)
        py = int((y0 - t * r * 5.0) % H)
        rad = max(2, int(r * 2.2))
        cv2.circle(overlay, (px, py), rad, col, -1, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.22 * strength, canvas, 1.0 - 0.22 * strength, 0, canvas)

def crop_bg(img, scale=1.0, dx=0.0, dy=0.0):
    """Extract 1080x1920 viewport cleanly from 1240x2204 plate with smooth zoom & pan."""
    bh, bw = img.shape[:2]
    vw = W / scale
    vh = H / scale
    cx = bw / 2.0 + dx
    cy = bh / 2.0 + dy
    cx = max(vw / 2.0, min(bw - vw / 2.0, cx))
    cy = max(vh / 2.0, min(bh - vh / 2.0, cy))
    M = np.float32([[scale, 0, W / 2.0 - cx * scale], [0, scale, H / 2.0 - cy * scale]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def draw_muzzle_flash(canvas, mx, my, t_local, rate=9.5, flip=False):
    mx, my = int(round(mx)), int(round(my))
    phase = (t_local * rate) % 1.0
    if phase < 0.42:
        k = 1.0 - phase / 0.42
        size = int(115 * k + 32)
        d = -1 if flip else 1
        # Soft translucent smoke plume behind flash
        ov = canvas.copy()
        sx = mx + d * int(size * 0.95)
        cv2.circle(ov, (sx, my - 20), int(38 + (1 - k) * 55), (190, 185, 178), -1, cv2.LINE_AA)
        cv2.circle(ov, (sx + d * 28, my - 42), int(28 + (1 - k) * 42), (175, 170, 162), -1, cv2.LINE_AA)
        ov = cv2.GaussianBlur(ov, (21, 21), 0)
        cv2.addWeighted(ov, 0.36 * k, canvas, 1.0 - 0.36 * k, 0, canvas)
        # Fiery orange-gold starburst spikes
        pts = []
        n_spikes = 10
        for i in range(n_spikes * 2):
            ang = i * math.pi / n_spikes
            rx = (size * 1.15 if i % 2 == 0 else size * 0.34)
            ry = (size * 0.56 if i % 2 == 0 else size * 0.22)
            # Bias forward along firing direction
            px = mx + d * (int(size * 0.35) + int(math.cos(ang) * rx))
            py = my + int(math.sin(ang) * ry)
            pts.append((px, py))
        cv2.fillPoly(canvas, [np.array(pts, dtype=np.int32)], (45, 175, 255), cv2.LINE_AA)
        # Hot white-yellow inner core
        cv2.ellipse(canvas, (mx + d * int(size * 0.28), my), (int(size * 0.42), int(size * 0.22)), 0, 0, 360, (210, 248, 255), -1, cv2.LINE_AA)

def draw_dashed_arrow(canvas, p0, p1, progress, color=(30, 35, 195), thickness=10):
    if progress <= 0.01:
        return
    p0 = np.array(p0, dtype=np.float32)
    p1 = np.array(p1, dtype=np.float32)
    vec = p1 - p0
    L = float(np.linalg.norm(vec))
    if L < 2:
        return
    cur_end = p0 + vec * min(1.0, progress)
    # Dashed line segments
    n_seg = max(1, int(L * min(1.0, progress) / 38))
    u = vec / L
    for i in range(n_seg):
        a0 = p0 + u * (i * 38)
        a1 = p0 + u * min(L * min(1.0, progress), i * 38 + 22)
        cv2.line(canvas, (int(a0[0]), int(a0[1])), (int(a1[0]), int(a1[1])), color, thickness, cv2.LINE_AA)
    # Arrowhead
    perp = np.array([-u[1], u[0]])
    tip = cur_end + u * 10
    left = cur_end - u * 26 + perp * 20
    right = cur_end - u * 26 - perp * 20
    tri = np.array([tip, left, right], dtype=np.int32)
    cv2.fillConvexPoly(canvas, tri, color, cv2.LINE_AA)

def draw_smoke_puff(canvas, cx, cy, t_local):
    for k in range(4):
        p = ((t_local * 0.8 + k * 0.27) % 1.0)
        px = int(cx + math.sin(k * 2.1 + t_local * 3.0) * 18 + p * 35)
        py = int(cy - p * 165)
        rad = int(18 + p * 46)
        ov = canvas.copy()
        cv2.circle(ov, (px, py), rad, (215, 212, 205), -1, cv2.LINE_AA)
        a = 0.45 * (1.0 - p)
        cv2.addWeighted(ov, a, canvas, 1.0 - a, 0, canvas)

def add_soft_shadow(canvas, cx, cy, rx, ry, alpha=0.35):
    ov = canvas.copy()
    cv2.ellipse(ov, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, (25, 18, 12), -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, canvas, 1.0 - alpha, 0, canvas)

def draw_major(canvas, base_img, spec, cx, cy, scale, mood, speaking, mouth_open, t, blink_seed=0.0, flip_x=False, angle=0.0, look_dx=0.0, look_dy=0.0):
    blink = ((t + blink_seed) % 2.9) > 2.76
    ldx = look_dx + 0.14 * math.sin(t * 1.4 + blink_seed)
    fimg = engine_25d.draw_ref_style_face(base_img, spec, mood=mood, speaking=speaking, mouth_open=mouth_open, blink=blink, look_dx=ldx, look_dy=look_dy)
    engine_25d.overlay_rgba(canvas, fimg, cx, cy, scale=scale, angle_deg=angle, flip_x=flip_x)

# --- 4. Exact 24-beat storyboard synced to the 24 detected MP3 speech bursts ---
# (start_s, end_s, caption_my, transition_type)
BEATS = [
    (0.00,  1.82, "၁၉၃၂",            "none"),
    (1.82,  2.88, "အီမူးစစ်ပွဲ!",       "zoom"),
    (2.88,  7.01, "၂၀,၀၀၀ ကောင်",     "whip"),
    (7.01, 10.72, "ကာကွယ်ရေးဝန်ကြီး",   "whip"),
    (10.72, 14.01, "“စစ်ကြေညာ!”",     "zoom"),
    (14.01, 16.53, "ကမ်ပီယွန်",        "whip"),
    (16.53, 21.32, "နည်းဗျူဟာ!",      "none"),
    (21.32, 23.18, "လူးဝစ်စက်သေနတ်",   "whip"),
    (23.18, 24.75, "ကျည် ၁၀,၀၀၀",     "zoom"),
    (24.75, 26.98, "ဗိုလ်မှူး မာရီဒစ်",  "whip"),
    (26.98, 28.46, "နိုဝင်ဘာ ၄",       "whip"),
    (28.46, 32.02, "အီမူး ၁,၀၀၀",      "none"),
    (32.02, 33.55, "“ပစ်!”",          "zoom"),
    (33.55, 35.47, "ဒတ်-ဒတ်-ဒတ်!",    "zoom"),
    (35.47, 38.17, "ခွဲပြေးပြီ!",        "whip"),
    (38.17, 40.31, "သေနတ်ဂျမ်း!",      "zoom"),
    (40.31, 42.88, "အံ့ဩဖွယ်!",       "whip"),
    (42.88, 44.53, "လွှတ်တော်ရယ်မော",  "whip"),
    (44.53, 48.50, "ဒုတိယအချီ!",      "zoom"),
    (48.50, 50.64, "ကျည် ၉,၈၆၀",      "whip"),
    (50.64, 53.28, "၉,၈၆၀ : ၉၈၆",     "zoom"),
    (53.28, 55.02, "ပြန်ဆုတ်!",        "whip"),
    (55.02, 58.52, "စစ်ရှုံးပြီ!",        "whip"),
    (58.52, DUR,  "အီမူးနိုင်!",        "none"),
]

# --- 5. Write HarfBuzz-shaped ASS Burmese pop-in subtitles ---
def fmt_ass_t(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass_lines = [
    "[Script Info]",
    "Title: Great Emu War 1932",
    "ScriptType: v4.00+",
    "PlayResX: 1080",
    "PlayResY: 1920",
    "WrapStyle: 2",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Pop,Noto Sans Myanmar,108,&H00FFFFFF,&H000000FF,&H00000000,&H99000000,0,0,0,0,100,100,0,0,1,7,4,5,40,40,40,1",
    "Style: Punch,Noto Sans Myanmar,128,&H0038E4FF,&H000000FF,&H00000000,&H99000000,0,0,0,0,100,100,0,0,1,8,5,5,40,40,40,1",
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]
for idx, (s, e, txt, _) in enumerate(BEATS):
    if idx == len(BEATS) - 1:
        # Hold dramatic silence until 61.10s, then punch in on final sting!
        ass_lines.append(f"Dialogue: 0,{fmt_ass_t(61.08)},{fmt_ass_t(DUR)},Punch,,0,0,0,,{{\\pos(540,1360)\\fscx128\\fscy128\\t(0,130,\\fscx100\\fscy100)}}{txt}")
    elif idx in (4, 12, 15, 22):
        # High-energy yellow-gold punchline beat
        ass_lines.append(f"Dialogue: 0,{fmt_ass_t(s)},{fmt_ass_t(e)},Punch,,0,0,0,,{{\\pos(540,1360)\\fscx124\\fscy124\\t(0,130,\\fscx100\\fscy100)}}{txt}")
    else:
        ass_lines.append(f"Dialogue: 0,{fmt_ass_t(s)},{fmt_ass_t(e)},Pop,,0,0,0,,{{\\pos(540,1360)\\fscx118\\fscy118\\t(0,120,\\fscx100\\fscy100)}}{txt}")

with open(ASS_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(ass_lines))

# --- 6. Start ffmpeg streaming pipe (raw BGR -> H.264 + libass Burmese + AAC 192k) ---
cmd = [
    FFMPEG, "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-",
    "-i", "work_audio_final.wav",
    "-vf", f"ass={ASS_PATH}:fontsdir=work_fonts",
    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    "-movflags", "+faststart",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

def find_beat(t):
    for i, (s, e, _, tr) in enumerate(BEATS):
        if s <= t < e:
            return i, s, e, (t - s) / max(0.01, e - s), t - s, tr
    return len(BEATS) - 1, BEATS[-1][0], BEATS[-1][1], 1.0, t - BEATS[-1][0], "none"

qa_frames = {}
QA_TARGETS = {int(1.0*FPS), int(8.5*FPS), int(15.2*FPS), int(34.2*FPS), int(41.2*FPS), int(61.4*FPS)}

for fidx in range(TOTAL_FRAMES):
    t = fidx / FPS
    bi, bs, be, u, tl, tr = find_beat(t)
    rms = frame_rms[fidx]
    shake_x, shake_y = 0.0, 0.0
    sepia = 0.0

    # --- Per-beat 2.5D compositing ---
    if bi == 0:
        # Establishing golden wheatbelt push-in + distant emu trio
        canvas = crop_bg(bgs["bg_01_wheatbelt_wide"], scale=1.02 + 0.09 * u, dx=-20 + 35 * u, dy=-10)
        for ex_b, ey_b, sc_b, fl in [(320 + 60*u, 1180, 0.55, False), (580 + 40*u, 1150, 0.44, False), (790 - 30*u, 1210, 0.62, True)]:
            bob = math.sin(t * 7.0 + ex_b * 0.02) * 8
            add_soft_shadow(canvas, ex_b, ey_b + int(175*sc_b), int(95*sc_b), int(22*sc_b), 0.30)
            engine_25d.overlay_rgba(canvas, es_warm, ex_b, ey_b + bob, scale=sc_b, flip_x=fl)
        draw_dust(canvas, t, warm=True, strength=0.8)

    elif bi == 1:
        # Deadpan hero emu pops in foreground!
        canvas = crop_bg(bgs["bg_01_wheatbelt_wide"], scale=1.18 + 0.06 * u, dx=20, dy=40)
        pop = 1.0 + 0.16 * math.exp(-tl * 11.0)
        ey = 1090 + 180 * math.exp(-tl * 12.0)
        add_soft_shadow(canvas, 540, 1520, 240, 46, 0.32)
        engine_25d.overlay_rgba(canvas, es_warm, 540, ey, scale=2.15 * pop, flip_x=True)
        draw_dust(canvas, t, warm=True, strength=0.9)

    elif bi == 2:
        # Destroyed farm + 4 scurrying emus
        canvas = crop_bg(bgs["bg_04_farm_destroyed"], scale=1.04 + 0.06 * u, dx=-45 + 90 * u, dy=-25 + 20 * u)
        for idx_e, (x0, speed, y0, sc, fl) in enumerate([(180, 190, 1250, 1.05, False), (480, 230, 1140, 0.78, False), (920, -210, 1290, 1.15, True), (690, -165, 1100, 0.68, True)]):
            ex = ((x0 + tl * speed + 240) % 1480) - 200
            er = er_warm[(fidx // 3 + idx_e) % 3]
            bob = abs(math.sin(t * 11 + idx_e)) * -18
            add_soft_shadow(canvas, ex, y0 + int(115*sc), int(95*sc), int(20*sc), 0.28)
            engine_25d.overlay_rgba(canvas, er, ex, y0 + bob, scale=sc, flip_x=fl)
        draw_dust(canvas, t, warm=True, strength=1.2)

    elif bi == 3:
        # Canberra War Office: waist-up hero shot of smug Major Meredith (no floating boots on desk!)
        canvas = crop_bg(bgs["bg_02_war_office"], scale=1.08 + 0.07 * u, dx=25 - 40 * u, dy=-10)
        entry_y = 1430 + 180 * math.exp(-tl * 8.0)
        draw_major(canvas, ms_office, SPEC_SMUG, 540, entry_y, scale=0.84, mood="smug", speaking=False, mouth_open=0.0, t=t, blink_seed=0.4)
        draw_dust(canvas, t, warm=True, strength=0.6)

    elif bi == 4:
        # Parliament hall: waist-up heroic Major declares the war! (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_08_parliament_hall"], scale=1.08 + 0.08 * u, dx=-55 + 110 * u, dy=20)
        shake_x = math.sin(fidx * 2.1) * 3.5 * math.exp(-tl * 4.5)
        shake_y = math.cos(fidx * 2.7) * 2.5 * math.exp(-tl * 4.5)
        draw_major(canvas, mh_parl, SPEC_SHOUT, 560 + shake_x, 1420 + shake_y, scale=0.84, mood="angry", speaking=True, mouth_open=rms, t=t, blink_seed=1.1, look_dx=-0.12)

    elif bi == 5:
        # Top-down parchment map + 3D red pin drop on Campion!
        canvas = crop_bg(bgs["bg_03_parchment_map"], scale=1.04 + 0.08 * u, dx=0, dy=-20 + 20 * u)
        drop_t = max(0.0, 1.0 - max(0.0, tl - 0.25) * 4.8)
        # Expanding ink ring after impact
        if tl > 0.45:
            rp = ((tl - 0.45) * 1.4) % 1.0
            cv2.circle(canvas, (560, 860), int(25 + rp * 110), (35, 35, 165), max(2, int(6*(1-rp))), cv2.LINE_AA)
        engine_25d.draw_map_pin(canvas, 560, 860, drop_t=drop_t)

    elif bi == 6:
        # Tactical map animated flanking arrows!
        canvas = crop_bg(bgs["bg_03_parchment_map"], scale=1.15 + 0.06 * u, dx=-25 + 55 * u, dy=-15)
        engine_25d.draw_map_pin(canvas, 560, 860, drop_t=0.0)
        # Army blue solid advance arrow
        draw_dashed_arrow(canvas, (260, 1150), (505, 910), min(1.0, u * 2.2), color=(175, 85, 25), thickness=12)
        # Emu flock splits in 3 directions!
        p2 = max(0.0, (u - 0.25) * 2.0)
        draw_dashed_arrow(canvas, (595, 825), (845, 565), p2, color=(30, 35, 210), thickness=11)
        draw_dashed_arrow(canvas, (605, 875), (885, 920), p2, color=(30, 35, 210), thickness=11)
        draw_dashed_arrow(canvas, (545, 815), (305, 540), p2, color=(30, 35, 210), thickness=11)
        # Tiny emu icons scurrying along flank arrows
        for p_end, dx_o, dy_o in [((845, 565), 1, -1), ((885, 920), 1, 0), ((305, 540), -1, -1)]:
            if p2 > 0.15:
                mp = min(1.0, p2)
                ix = 580 + (p_end[0] - 580) * mp
                iy = 850 + (p_end[1] - 850) * mp
                engine_25d.overlay_rgba(canvas, emu_run[fidx // 3 % 3], ix, iy, scale=0.38, flip_x=(dx_o < 0))

    elif bi == 7:
        # Hero Lewis Machine Gun reveal in Campion bush!
        canvas = crop_bg(bgs["bg_05_campion_bush"], scale=1.05 + 0.08 * u, dx=-35 + 70 * u, dy=-10)
        sc = 1.95 + 0.28 * u
        gun_x = 540 + 60 * math.exp(-tl * 8.0)
        add_soft_shadow(canvas, 540, 1210, 360, 42, 0.30)
        engine_25d.overlay_rgba(canvas, ls_warm, gun_x, 960, scale=sc, angle_deg=-4 + 4 * u)
        draw_dust(canvas, t, warm=True, strength=0.9)

    elif bi == 8:
        # Tight insert: Lewis 47-round pan magazine rotating!
        canvas = crop_bg(bgs["bg_05_campion_bush"], scale=1.22, dx=40, dy=40)
        canvas = cv2.GaussianBlur(canvas, (11, 11), 0)
        ang = tl * 42.0
        sc = 0.72 + 0.12 * math.sin(u * math.pi)
        add_soft_shadow(canvas, 540, 1260, 290, 50, 0.35)
        engine_25d.overlay_rgba(canvas, lewis_pan, 540, 900, scale=sc, angle_deg=ang)

    elif bi == 9:
        # Major Meredith enters confidently along dusty ridge with Lewis gun!
        canvas = crop_bg(bgs["bg_07_canyon_dust"], scale=1.03 + 0.07 * u, dx=-30 + 50 * u, dy=10)
        engine_25d.overlay_rgba(canvas, lq_warm, 260, 1260, scale=1.85, angle_deg=4)
        add_soft_shadow(canvas, 610, 1740, 220, 40, 0.34)
        draw_major(canvas, ms_warm, SPEC_SMUG, 610, 1165, scale=0.66, mood="smug", speaking=False, mouth_open=0.0, t=t, blink_seed=0.7)
        draw_dust(canvas, t, warm=True, strength=1.1)

    elif bi == 10:
        # Farm dam watering hole: 2 emus arrive
        canvas = crop_bg(bgs["bg_06_dam_watering"], scale=1.03 + 0.07 * u, dx=20 - 35 * u, dy=-10)
        ex1 = 270 + 115 * u
        ex2 = 820 - 90 * u
        engine_25d.overlay_rgba(canvas, es_warm, ex1, 1080 + math.sin(t*6)*6, scale=0.92, flip_x=False)
        engine_25d.overlay_rgba(canvas, es_warm, ex2, 1130 + math.sin(t*5+1)*6, scale=1.08, flip_x=True)
        draw_dust(canvas, t, warm=True, strength=0.6)

    elif bi == 11:
        # Flock of 5 emus crowds dam + blurred foreground occlusion pass
        canvas = crop_bg(bgs["bg_06_dam_watering"], scale=1.10 + 0.06 * u, dx=-25 + 45 * u, dy=10)
        positions = [(180, 1150, 0.92, False), (420, 1060, 0.72, False), (620, 1180, 1.12, True), (830, 1090, 0.85, True), (940, 1210, 1.05, True)]
        for idx_p, (px, py, sc, fl) in enumerate(positions):
            dx_p = math.sin(t * 2.5 + idx_p) * 18
            bob = math.sin(t * 6.0 + idx_p * 1.3) * 5
            engine_25d.overlay_rgba(canvas, es_warm, px + dx_p, py + bob, scale=sc, flip_x=fl)
        # Foreground blurred emu silhouette sliding past lens for 2.5D depth!
        occ_x = -260 + u * 1650
        engine_25d.overlay_blurred_occlusion(canvas, emu_stand, occ_x, 1290, scale=2.7, blur_k=25)

    elif bi == 12:
        # Major Meredith shouts "FIRE!" (DIALOGUE-ONLY lip-sync!)
        canvas = crop_bg(bgs["bg_07_canyon_dust"], scale=1.14 + 0.06 * u, dx=20, dy=-15)
        shake_x = math.sin(fidx * 2.9) * 4.5 * math.exp(-tl * 3.0)
        shake_y = math.cos(fidx * 3.1) * 3.0 * math.exp(-tl * 3.0)
        draw_major(canvas, mh_warm, SPEC_SHOUT, 540 + shake_x, 1190 + shake_y, scale=0.80, mood="angry", speaking=True, mouth_open=rms, t=t, blink_seed=0.2)
        draw_dust(canvas, t, warm=True, strength=1.2)

    elif bi == 13:
        # Rapid Lewis Machine Gun firing! Grounded on real red-earth foreground + fiery starburst + 5px recoil shake!
        phase = (tl * 9.5) % 1.0
        recoil = -12 if phase < 0.25 else 0
        shake_x = rng.uniform(-5.0, 5.0) if phase < 0.32 else rng.uniform(-1.5, 1.5)
        shake_y = rng.uniform(-4.0, 4.0) if phase < 0.32 else rng.uniform(-1.0, 1.0)
        canvas = crop_bg(bgs["bg_05_campion_bush"], scale=1.10 + 0.04 * u, dx=shake_x * 2, dy=shake_y * 2)
        add_soft_shadow(canvas, 500, 1465, 340, 42, 0.45)
        engine_25d.overlay_rgba(canvas, ls_warm, 415 + recoil, 1300 + shake_y, scale=2.12, angle_deg=-2)
        draw_muzzle_flash(canvas, 868 + recoil, 1218 + shake_y, tl, rate=9.5, flip=False)
        draw_dust(canvas, t, warm=True, strength=1.5)

    elif bi == 14:
        # Emus scatter wildly in 3-frame sprint cycle!
        canvas = crop_bg(bgs["bg_04_farm_destroyed"], scale=1.06 + 0.06 * u, dx=40 - 80 * u, dy=15)
        runners = [
            (540, 480, 1080, 1.05, False),
            (460, -520, 1140, 1.25, True),
            (380, 620, 1260, 1.48, False),
            (620, -440, 980, 0.78, True),
            (520, 390, 940, 0.68, False),
        ]
        for idx_r, (x0, spd, ry, sc, fl) in enumerate(runners):
            rx = x0 + tl * spd
            er = er_warm[(fidx // 2 + idx_r) % 3]
            bob = abs(math.sin(t * 14.0 + idx_r)) * -22
            engine_25d.overlay_rgba(canvas, er, rx, ry + bob, scale=sc, flip_x=fl)
        draw_dust(canvas, t, warm=True, strength=1.7)

    elif bi == 15:
        # GUN JAMS! Close-up freeze + rising gray smoke puff + slight tilt!
        canvas = crop_bg(bgs["bg_05_campion_bush"], scale=1.20, dx=0, dy=20)
        jx = math.sin(tl * 40.0) * 6.0 * math.exp(-tl * 8.0)
        engine_25d.overlay_rgba(canvas, ls_warm, 540 + jx, 970, scale=2.15, angle_deg=6)
        draw_smoke_puff(canvas, 550, 880, tl)
        # Sharp comic spark starburst on initial jam!
        if tl < 0.35:
            cv2.circle(canvas, (550, 900), int(48 * (1 - tl/0.35)), (90, 230, 255), -1, cv2.LINE_AA)

    elif bi == 16:
        # Major Meredith panicked while emus sprint right behind him!
        canvas = crop_bg(bgs["bg_07_canyon_dust"], scale=1.08 + 0.05 * u, dx=-20 + 30 * u, dy=10)
        for idx_r in range(3):
            rx = -180 + ((tl * 640 + idx_r * 460) % 1500)
            engine_25d.overlay_rgba(canvas, er_warm[(fidx // 2 + idx_r) % 3], rx, 1020 + idx_r * 55, scale=0.85, flip_x=False)
        shake_x = math.sin(fidx * 2.5) * 3.0 * math.exp(-tl * 3.5)
        draw_major(canvas, mp_warm, SPEC_PANIC, 520 + shake_x, 1210, scale=0.72, mood="panic", speaking=False, mouth_open=0.0, t=t, blink_seed=0.9)
        draw_dust(canvas, t, warm=True, strength=1.2)

    elif bi == 17:
        # Parliament laughs — cool vintage sepia archival flashback!
        canvas = crop_bg(bgs["bg_08_parliament_hall"], scale=1.18 + 0.06 * u, dx=30 - 60 * u, dy=-30)
        sepia = 0.42
        draw_dust(canvas, t, warm=False, strength=0.7)

    elif bi == 18:
        # Second wave on golden sunset ridge! Major rallies & Lewis gun fires!
        canvas = crop_bg(bgs["bg_09_sunset_ridge"], scale=1.04 + 0.08 * u, dx=-35 + 65 * u, dy=0)
        engine_25d.overlay_rgba(canvas, lq_sun, 250, 1240, scale=1.95, angle_deg=3)
        if (0.05 < tl < 1.1) or (2.2 < tl < 3.1):
            draw_muzzle_flash(canvas, 130, 1110, tl, rate=8.5, flip=True)
        draw_major(canvas, mh_sunset, SPEC_SHOUT, 650, 1170, scale=0.68, mood="angry", speaking=True, mouth_open=rms, t=t, blink_seed=1.6, look_dx=-0.18)
        draw_dust(canvas, t, warm=True, strength=1.3)

    elif bi == 19:
        # Silhouetted emu flock effortlessly outruns dust at sunset!
        canvas = crop_bg(bgs["bg_09_sunset_ridge"], scale=1.08 + 0.05 * u, dx=60 - 120 * u, dy=20)
        for i in range(6):
            rx = ((1320 - tl * (360 + i * 35) - i * 180) % 1560) - 220
            ry = 1040 + (i % 3) * 88
            sc = 0.85 + (i % 3) * 0.28
            bob = abs(math.sin(t * 13.0 + i * 0.9)) * -18
            engine_25d.overlay_rgba(canvas, er_sunset[(fidx // 2 + i) % 3], rx, ry + bob, scale=sc, flip_x=True)
        draw_dust(canvas, t, warm=True, strength=1.5)

    elif bi == 20:
        # Map pullback: TWO red pins drop cleanly!
        canvas = crop_bg(bgs["bg_03_parchment_map"], scale=1.18 - 0.14 * u, dx=0, dy=0)
        drop1 = max(0.0, 1.0 - max(0.0, tl - 0.20) * 5.0)
        drop2 = max(0.0, 1.0 - max(0.0, tl - 0.48) * 5.0)
        engine_25d.draw_map_pin(canvas, 440, 810, drop_t=drop1)
        engine_25d.draw_map_pin(canvas, 680, 960, drop_t=drop2)
        draw_dashed_arrow(canvas, (440, 810), (680, 960), min(1.0, u * 1.6), color=(30, 35, 200), thickness=10)

    elif bi == 21:
        # War office cool dusk: defeated deadpan Major (waist-up match!)
        canvas = crop_bg(bgs["bg_02_war_office"], scale=1.08 + 0.05 * u, dx=0, dy=-10)
        # Cool moody grade
        canvas = np.clip(canvas.astype(np.float32) * np.array([1.05, 0.92, 0.80]), 0, 255).astype(np.uint8)
        draw_major(canvas, mp_cool, SPEC_PANIC, 540, 1420, scale=0.82, mood="deadpan", speaking=False, mouth_open=0.0, t=t, blink_seed=0.3, look_dy=0.22)

    elif bi == 22:
        # Retreat! Major scurrying off right while 4 emus proudly strut left!
        canvas = crop_bg(bgs["bg_01_wheatbelt_wide"], scale=1.05 + 0.06 * u, dx=25 - 55 * u, dy=-15)
        for i in range(4):
            ex = 980 - tl * (95 + i * 18) - i * 160
            ey = 1140 + (i % 2) * 85
            bob = math.sin(t * 7.5 + i) * 7
            engine_25d.overlay_rgba(canvas, es_warm, ex, ey + bob, scale=0.78 + (i % 2) * 0.18, flip_x=True)
        mx = 420 + u * 440
        bob_m = abs(math.sin(t * 10.0)) * -18
        draw_major(canvas, mp_warm, SPEC_PANIC, mx, 1185 + bob_m, scale=0.60, mood="panic", speaking=False, mouth_open=0.0, t=t, blink_seed=0.5, flip_x=True)
        draw_dust(canvas, t, warm=True, strength=1.1)

    else:
        # DISTINCT CLOSING SCENE: Quiet twilight wooden gate & windmill!
        # Gentle push-in during pause (58.52–61.08s), then lone smug emu pops up on 61.10s sting!
        canvas = crop_bg(bgs["bg_10_trophy_fence_dusk"], scale=1.02 + 0.06 * u, dx=0, dy=0)
        if t >= 61.02:
            pt = t - 61.02
            ey = 1090 + 360 * math.exp(-pt * 14.0)
            pop = 1.0 + 0.16 * math.exp(-pt * 12.0)
            engine_25d.overlay_rgba(canvas, es_dusk, 540, ey, scale=2.05 * pop, flip_x=False)
        else:
            # Tiny distant silhouette peeking behind fence during buildup!
            engine_25d.overlay_rgba(canvas, es_sil, 540, 1290 - u * 45, scale=0.55, flip_x=False)
        draw_dust(canvas, t, warm=False, strength=0.45)

    # --- Transition blurs on major cuts (first 0.14s of beat) ---
    if tl < 0.14 and tr != "none":
        k_t = 1.0 - tl / 0.14
        if tr == "zoom":
            canvas = engine_25d.radial_zoom_blur(canvas, strength=0.14 * k_t)
        elif tr == "whip":
            ks = max(3, int(35 * k_t) | 1)
            canvas = engine_25d.horiz_whip_blur(canvas, ksize=ks)

    # --- Cinematic vignette / optional sepia grade (captions drawn AFTER by libass!) ---
    canvas = engine_25d.apply_grade_and_vignette(canvas, vignette, sepia=sepia)

    if fidx in QA_TARGETS:
        qa_frames[fidx] = canvas.copy()

    proc.stdin.write(canvas.tobytes())

proc.stdin.close()
stderr_out = proc.stderr.read().decode("utf-8", errors="replace")
ret = proc.wait()
if ret != 0:
    print("FFMPEG ERROR:\n", stderr_out)
    sys.exit(ret)

print(f"RENDER COMPLETE -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/(1024*1024):.2f} MB)")

# Save 6-frame sampled QA contact sheet (with Burmese captions burned in via extraction!)
qa_imgs = []
for t_qa in [1.0, 8.5, 15.2, 34.2, 41.2, 61.4]:
    out_p = f"work_qa/qa_{t_qa:.1f}.jpg"
    subprocess.run([FFMPEG, "-y", "-ss", str(t_qa), "-i", OUT_MP4, "-frames:v", "1", out_p], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = cv2.imread(out_p)
    im = cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA)
    cv2.putText(im, f"{t_qa:.1f}s", (14, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
    qa_imgs.append(im)

row1 = np.hstack(qa_imgs[:3])
row2 = np.hstack(qa_imgs[3:])
sheet = np.vstack([row1, row2])
cv2.imwrite("work_qa/QA_6frame_contact_sheet.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("QA contact sheet saved -> work_qa/QA_6frame_contact_sheet.jpg")
