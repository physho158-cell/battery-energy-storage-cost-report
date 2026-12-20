"""
TRUE Audio-Driven 2D Anime Lip-Sync Test (20.00 s, 1280x720, 24 FPS / mouth on-2s = 12 FPS)
  - Pure clean neutral studio 2D animation paper BG (zero clutter)
  - Supports `--bg /path/to/background.jpg` to swap ANY natural background behind the exact same 2D animation!
  - Audio-driven RMS + FFT spectral centroid viseme classification (`closed`, `half`, `open`, `round`)
  - Independent overlaid blinking (`*_eye_blink_patch.png`) so characters blink naturally mid-sentence
  - Organic breathing + subtle stressed-syllable head nods + eye-line matched 2-shot & close-up cuts
"""
import os
import sys
import math
import wave
import argparse
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
DUR = 20.0
TOTAL_FRAMES = int(DUR * FPS)
SR = 44100

CELS = "word_beggar/lipsync20/cels"
AUDIO_MK = "word_beggar/audio/02_mk_scoff.mp3"
AUDIO_UM = "word_beggar/audio/03_umyat_reply.mp3"
OUT_MP4 = "word_beggar/TheWordBeggar_2D_LipSync_20s.mp4"
OUT_ASS = "word_beggar/lipsync20/lipsync20.ass"
OUT_WAV = "word_beggar/lipsync20/tmp_audio.wav"
OUT_QA = "word_beggar/lipsync20/QA_lipsync20.jpg"

MK_T0 = 0.60   # 8.20s -> ends 8.80s
UM_T0 = 9.40   # 8.24s -> ends 17.64s

def load_mp3(path):
    r = subprocess.run([".venv/bin/ffmpeg", "-y", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0

def load_cel(name, flip=False):
    arr = np.array(Image.open(f"{CELS}/{name}.png").convert("RGBA"))
    if flip:
        arr = np.ascontiguousarray(arr[:, ::-1, :])
    return arr

def analyze_visemes(pcm, start_s, total_frames=TOTAL_FRAMES, speaker="mk"):
    """
    Compute natural anime 'on-2s' (12 FPS) viseme track + stress energy directly from real PCM audio.
    Returns (viseme_list[frame], energy_list[frame]).
    """
    step = 2  # hold every mouth shape for at least 2 frames (anime on-2s = 12 FPS)
    win = int(SR * (step / FPS))  # 83.3 ms window
    # Global RMS normalization inside active speech only
    frame_rms = []
    frame_cent = []
    s_off = int(start_s * SR)
    for fi in range(0, total_frames, step):
        p0 = int(fi / FPS * SR) - s_off
        p1 = p0 + win
        if p1 <= 0 or p0 >= len(pcm):
            frame_rms.append(0.0)
            frame_cent.append(1200.0)
            continue
        seg = pcm[max(0, p0):min(len(pcm), p1)]
        if len(seg) < 128:
            frame_rms.append(0.0)
            frame_cent.append(1200.0)
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1.0 / SR)
        # Focus formant band (120 - 3200 Hz)
        band = (freqs >= 120) & (freqs <= 3200)
        denom = float(np.sum(spec[band])) + 1e-9
        cent = float(np.sum(freqs[band] * spec[band]) / denom)
        frame_rms.append(rms)
        frame_cent.append(cent)

    arr_r = np.array(frame_rms, dtype=np.float32)
    active = arr_r[arr_r > 0.015]
    p92 = float(np.percentile(active, 92)) if len(active) else 0.1
    norm_r = np.clip(arr_r / max(p92, 1e-4), 0.0, 1.35)

    # Smooth gently to avoid jitter, keeping crisp consonant closures!
    sm_r = np.copy(norm_r)
    for i in range(1, len(sm_r) - 1):
        sm_r[i] = 0.2 * norm_r[i-1] + 0.6 * norm_r[i] + 0.2 * norm_r[i+1]

    vis = []
    eng = []
    prev = "closed"
    round_thresh = 760.0 if speaker == "mk" else 680.0
    for i in range(len(sm_r)):
        r = float(sm_r[i])
        c = frame_cent[i]
        # Speech hysteresis: natural resting mouth during breath pauses
        if r < (0.14 if prev == "closed" else 0.10):
            v = "closed"
        elif r < 0.42:
            v = "half"
        elif c < round_thresh and r > 0.36:
            v = "round"
        elif r >= 0.62:
            v = "open"
        else:
            # Vary naturally between half & open/round on sustained syllables
            v = "half" if prev == "open" else ("round" if c < round_thresh + 140 else "open")
        prev = v
        for _ in range(step):
            vis.append(v)
            eng.append(min(1.0, r))
    return vis[:total_frames], eng[:total_frames]

def make_studio_bg(bg_path=None):
    if bg_path and os.path.exists(bg_path):
        im = cv2.imread(bg_path)
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
        return im
    # Ultra-clean neutral warm animation paper studio stage (zero distraction!)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.62)
    dy = (yy - H * 0.42) / (H * 0.68)
    rad = np.clip(dx * dx + dy * dy, 0.0, 1.4)
    # Warm cream-stone BGR (#EAE5DC center -> #D4CEC3 soft corners)
    b = 222.0 - rad * 26.0
    g = 231.0 - rad * 25.0
    r = 236.0 - rad * 22.0
    canvas = np.dstack([np.clip(b,0,255), np.clip(g,0,255), np.clip(r,0,255)]).astype(np.uint8)
    # Subtle soft floor band below y=655 so busts look grounded on the studio sheet
    cv2.line(canvas, (70, 646), (W - 70, 646), (206, 206, 206), 1, cv2.LINE_AA)
    return canvas

def blit_rgba(canvas_bgr, rgba, cx, bottom_y, scale=1.0, flip=False, eye_patch=None, eye_alpha=0.0):
    ch, cw = rgba.shape[:2]
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    src = rgba[:, ::-1, :] if flip else rgba
    spr = cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
    x0 = int(round(cx - nw / 2.0))
    y0 = int(round(bottom_y - nh))
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(W, x0 + nw), min(H, y0 + nh)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sx0, sy0 = cx0 - x0, cy0 - y0
    patch = spr[sy0:sy0+(cy1-cy0), sx0:sx0+(cx1-cx0)].astype(np.float32)
    alpha = patch[:, :, 3:4] / 255.0
    bgr = patch[:, :, :3][:, :, ::-1]
    roi = canvas_bgr[cy0:cy1, cx0:cx1].astype(np.float32)
    out = bgr * alpha + roi * (1.0 - alpha)
    if eye_patch is not None and eye_alpha > 0.01:
        ep = eye_patch[:, ::-1, :] if flip else eye_patch
        ep = cv2.resize(ep, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
        ep_p = ep[sy0:sy0+(cy1-cy0), sx0:sx0+(cx1-cx0)].astype(np.float32)
        ea = (ep_p[:, :, 3:4] / 255.0) * eye_alpha * alpha
        ebgr = ep_p[:, :, :3][:, :, ::-1]
        out = ebgr * ea + out * (1.0 - ea)
    canvas_bgr[cy0:cy1, cx0:cx1] = np.clip(out, 0, 255).astype(np.uint8)

def make_ass():
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Mk,Noto Sans Myanmar,30,&H001C2430,&H000000FF,&H00F2EFE9,&H00000000,-1,0,0,0,100,100,0,0,1,4.2,0.0,2,64,64,22,1
Style: Um,Noto Sans Myanmar,30,&H0020261E,&H000000FF,&H00F2EFE9,&H00000000,-1,0,0,0,100,100,0,0,1,4.2,0.0,2,64,64,22,1
Style: Tag,DejaVu Sans,16,&H80404448,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,0.0,0.0,7,28,28,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.60,0:00:04.55,Mk,,0,0,0,,{\\fad(150,120)}ဦးလေး… ဒီခေတ်ကြီးမှာ စကားအစစ်က ထမင်းဝလို့လား။
Dialogue: 0,0:00:04.55,0:00:08.85,Mk,,0,0,0,,{\\fad(120,180)}အလကား ပေးရင်တောင် ဘယ်သူမှ ယူချင်ကြတာ မဟုတ်ဘူး။
Dialogue: 0,0:00:09.40,0:00:12.40,Um,,0,0,0,,{\\fad(150,120)}ထမင်းတော့ မဝဘူးပေါ့ သားရယ်။
Dialogue: 0,0:00:12.40,0:00:17.75,Um,,0,0,0,,{\\fad(120,220)}ဒါပေမဲ့ မပြောဖြစ်တဲ့ စကားကို ရင်ထဲသိမ်းထားရင် နှလုံးသားက ပိုဆာတတ်တယ်ကွ။
Dialogue: 1,0:00:00.00,0:00:20.00,Tag,,0,0,0,,2D LIP-SYNC TEST  •  STUDIO NEUTRAL BG  •  READY FOR BG SWAP
"""
    with open(OUT_ASS, "w", encoding="utf-8") as f:
        f.write(header)

def blink_weight(t, times):
    """Smooth realistic 125ms blink curve (fast close, brief hold, soft open)."""
    for bt in times:
        d = t - bt
        if 0.0 <= d < 0.04:
            return d / 0.04
        if 0.04 <= d < 0.11:
            return 1.0
        if 0.11 <= d < 0.19:
            return max(0.0, 1.0 - (d - 0.11) / 0.08)
    return 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", default=None, help="Optional background image path to swap behind 2D characters")
    ap.add_argument("--out", default=OUT_MP4, help="Output MP4 path")
    args = ap.parse_args()

    make_ass()
    pcm_mk = load_mp3(AUDIO_MK)
    pcm_um = load_mp3(AUDIO_UM)

    # Clean studio audio track (exact 20.00s, zero clutter so lip-sync is crystal clear!)
    mix = np.zeros(int(DUR * SR), dtype=np.float32)
    s_mk = int(MK_T0 * SR)
    s_um = int(UM_T0 * SR)
    mix[s_mk:s_mk+len(pcm_mk)] += pcm_mk * 0.92
    mix[s_um:s_um+len(pcm_um)] += pcm_um * 0.94
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix *= (0.90 / peak)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767, -32768, 32767).astype(np.int16).tobytes())

    mk_vis, mk_eng = analyze_visemes(pcm_mk, MK_T0, speaker="mk")
    um_vis, um_eng = analyze_visemes(pcm_um, UM_T0, speaker="um")

    # Quick stats print
    from collections import Counter
    print("MK viseme dist:", dict(Counter(mk_vis[:int(9*FPS)])))
    print("UM viseme dist:", dict(Counter(um_vis[int(9*FPS):int(18*FPS)])))

    mk_cels = {k: load_cel(f"mk_{k}") for k in ["closed", "half", "open", "round"]}
    um_cels = {k: load_cel(f"um_{k}") for k in ["closed", "half", "open", "round"]}
    mk_eye = load_cel("mk_eye_blink_patch")
    um_eye = load_cel("um_eye_blink_patch")
    bg_base = make_studio_bg(args.bg)

    # Natural asymmetric human blink schedules
    mk_blinks = [0.35, 3.10, 5.95, 8.92, 12.10, 15.80, 18.45]
    um_blinks = [0.95, 4.40, 9.05, 11.75, 14.95, 17.85, 19.25]

    cmd = [
        ".venv/bin/ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", OUT_WAV,
        "-vf", f"ass={OUT_ASS}:fontsdir=work_fonts",
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-maxrate", "450k", "-bufsize", "900k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k",
        "-shortest", "-movflags", "+faststart",
        args.out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    # Smoothed nod tracker
    mk_nod = 0.0
    um_nod = 0.0

    for fi in range(TOTAL_FRAMES):
        t = fi / FPS
        frame = bg_base.copy()

        mk_v = mk_vis[fi]
        um_v = um_vis[fi]
        mk_nod = mk_nod * 0.78 + mk_eng[fi] * 0.22
        um_nod = um_nod * 0.78 + um_eng[fi] * 0.22

        # Living breathing (gentle vertical heave + syllable emphasis)
        mk_by = math.sin(t * 1.65) * 1.9 + mk_nod * 3.0
        um_by = math.sin(t * 1.45 + 1.1) * 1.7 + um_nod * 2.4

        mk_b = blink_weight(t, mk_blinks)
        um_b = blink_weight(t, um_blinks)

        if t < 1.25 or t >= 18.05:
            # Clean eye-line matched 2-shot on neutral studio paper!
            blit_rgba(frame, mk_cels[mk_v], 375, 628 + mk_by, scale=0.80, flip=False, eye_patch=mk_eye, eye_alpha=mk_b)
            blit_rgba(frame, um_cels[um_v], 905, 628 + um_by, scale=0.80, flip=True, eye_patch=um_eye, eye_alpha=um_b)
        elif t < 8.95:
            # Clean Medium Close-Up: Min Khant speaking!
            zoom = 1.00 + 0.015 * ((t - 1.25) / 7.70)
            blit_rgba(frame, mk_cels[mk_v], 625, 646 + mk_by * 1.25, scale=0.96 * zoom, flip=False, eye_patch=mk_eye, eye_alpha=mk_b)
        else:
            # Clean Medium Close-Up: U Myat warmly answering!
            zoom = 1.00 + 0.015 * ((t - 8.95) / 9.10)
            blit_rgba(frame, um_cels[um_v], 655, 646 + um_by * 1.25, scale=0.96 * zoom, flip=True, eye_patch=um_eye, eye_alpha=um_b)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg error ({rc}):\n{err[-1500:]}")
    if os.path.exists(OUT_WAV):
        os.remove(OUT_WAV)

    # Extract 8-frame QA board directly from the burned-in MP4!
    samples = [
        ("0.5s_2Shot", 0.50),
        ("2.0s_MK_Open", 2.00),
        ("3.1s_MK_Blink", 3.16),
        ("5.8s_MK_Round", 5.80),
        ("10.2s_UM_Half", 10.20),
        ("13.2s_UM_Open", 13.20),
        ("15.0s_UM_Blink", 15.02),
        ("18.8s_End_2Shot", 18.80),
    ]
    board = Image.new("RGB", (1920, 540), (24, 26, 32))
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 17)
    for i, (lbl, tt) in enumerate(samples):
        p = f"/tmp/ls_qa_{i}.jpg"
        subprocess.run([".venv/bin/ffmpeg", "-y", "-ss", str(tt), "-i", args.out, "-frames:v", "1", p], stderr=subprocess.DEVNULL, check=True)
        im = Image.open(p).convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)
        r_i, c_i = divmod(i, 4)
        board.paste(im, (c_i * 480, r_i * 270))
        draw.rectangle([c_i*480+6, r_i*270+6, c_i*480+186, r_i*270+30], fill=(20, 22, 28))
        draw.text((c_i*480+12, r_i*270+9), lbl, fill=(255, 224, 140), font=font)
        os.remove(p)
    board.save(OUT_QA, "JPEG", quality=84)
    print(f"DONE: {args.out} ({os.path.getsize(args.out)/1024:.0f} KB)")
    print(f"QA:   {OUT_QA} ({os.path.getsize(OUT_QA)//1024} KB)")

if __name__ == "__main__":
    main()
