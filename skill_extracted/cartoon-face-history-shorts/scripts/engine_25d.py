"""Reusable 2.5D layered cutout, transparent-PNG cartoon-face, VFX, and audio engine for 9:16 historical shorts (AI Geek Edition)."""

import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pydub import AudioSegment
from scipy import ndimage
import scipy.io.wavfile as wavfile

W, H = 1080, 1920
FPS = 24


def key_cutout(bgr, mode="pure"):
    """Border-seeded #00FF00 chroma-key with interior hole protection and green-spill suppression."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    b, g, r = cv2.split(bgr.astype(np.float32))
    g_dom = g - np.maximum(r, b)

    if mode == "studio":
        g_raw = (cv2.inRange(hsv, np.array([38, 60, 55]), np.array([86, 255, 255])) > 0) & (g_dom > 24)
    else:
        g_raw = (cv2.inRange(hsv, np.array([44, 130, 100]), np.array([80, 255, 255])) > 0) & (g_dom > 55)

    if mode == "slats":
        fg_bool = ~g_raw
    else:
        border_seed = np.zeros_like(g_raw, dtype=bool)
        border_seed[0, :] = g_raw[0, :]
        border_seed[-1, :] = g_raw[-1, :]
        border_seed[:, 0] = g_raw[:, 0]
        border_seed[:, -1] = g_raw[:, -1]
        bg_mask = ndimage.binary_propagation(border_seed, mask=g_raw)
        fg_bool = ndimage.binary_fill_holes(~bg_mask)

    fg_mask = (fg_bool.astype(np.uint8) * 255)
    fg_mask = cv2.erode(fg_mask, np.ones((3, 3), np.uint8), iterations=1)
    fg_mask = cv2.GaussianBlur(fg_mask, (3, 3), 0)

    spill = np.clip(g - np.maximum(r, b), 0, 255)
    g_clean = g - 0.92 * spill
    bgr_clean = cv2.merge([b, g_clean, r]).clip(0, 255).astype(np.uint8)
    return cv2.merge([bgr_clean[:, :, 0], bgr_clean[:, :, 1], bgr_clean[:, :, 2], fg_mask])


def tint_cutout(fg_bgra, warm=0.0, cool=0.0, dark=0.0, desat=0.0):
    """Match foreground cutout color temperature & brightness to the scene background."""
    out = fg_bgra.copy()
    rgb = out[:, :, :3].astype(np.float32)
    if desat > 0:
        gray = cv2.cvtColor(out[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :, None]
        rgb = rgb * (1.0 - desat) + gray * desat
    if warm > 0:
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] * (1.0 + 0.22 * warm), 0, 255)
        rgb[:, :, 1] = np.clip(rgb[:, :, 1] * (1.0 + 0.06 * warm), 0, 255)
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] * (1.0 - 0.18 * warm), 0, 255)
    if cool > 0:
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] * (1.0 + 0.20 * cool), 0, 255)
        rgb[:, :, 1] = np.clip(rgb[:, :, 1] * (1.0 + 0.04 * cool), 0, 255)
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] * (1.0 - 0.16 * cool), 0, 255)
    if dark > 0:
        rgb *= (1.0 - dark)
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def extract_rms_envelope(mp3_path, fps=FPS):
    """Return (duration_sec, sample_rate, per_frame_rms_list) for dialogue-only mouth animation."""
    audio = AudioSegment.from_mp3(mp3_path)
    duration = len(audio) / 1000.0
    total_frames = int(math.ceil(duration * fps))
    samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
    if audio.channels > 1:
        samples = samples.reshape((-1, audio.channels)).mean(axis=1)
    samples /= (np.max(np.abs(samples)) + 1e-6)
    sr = audio.frame_rate

    frame_rms = []
    for f in range(total_frames):
        i0, i1 = int((f / fps) * sr), int(((f + 1) / fps) * sr)
        seg = samples[i0:min(i1, len(samples))]
        frame_rms.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) > 0 else 0.0)
    return duration, sr, frame_rms


def draw_ref_style_face(img_bgra, face_spec, mood="neutral", speaking=False, mouth_open=0.0, blink=False, look_dx=0.0, look_dy=0.0):
    """Transparent-PNG hand-drawn cartoon eyes & mouths (ZERO flat skin boxes or oval patches).
    Set speaking=True ONLY during that character's actual spoken dialogue lines.
    mood: 'smug' | 'laugh' | 'panic' | 'worried' | 'angry' | 'deadpan' | 'neutral'
    """
    le, re, mo, r = face_spec
    rgba_pil = Image.fromarray(cv2.cvtColor(img_bgra, cv2.COLOR_BGRA2RGBA))
    overlay = Image.new("RGBA", rgba_pil.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    ew, eh = int(r * 1.18), int(r * 1.28)
    for idx_e, (ex, ey) in enumerate([le, re]):
        is_left = (idx_e == 0)
        if blink:
            draw.arc([ex - ew, ey - eh // 2, ex + ew, ey + eh // 2], start=10, end=170, fill=(18, 16, 16, 255), width=4)
            continue

        if mood in ("panic", "worried"):
            pts = []
            for a_deg in range(0, 360, 12):
                a = math.radians(a_deg)
                px = math.cos(a) * ew * 1.08
                py = math.sin(a) * eh * 1.15
                if py < 0:
                    tilt = (-0.22 if is_left else 0.22) * (px / max(1, ew))
                    py = py * (1.0 - tilt)
                pts.append((ex + px, ey + py))
            draw.polygon(pts, fill=(252, 252, 250, 255))
            draw.line(pts + [pts[0]], fill=(16, 14, 14, 255), width=3, joint="curve")
        elif mood == "angry":
            pts = []
            for a_deg in range(0, 360, 12):
                a = math.radians(a_deg)
                px = math.cos(a) * ew * 1.05
                py = math.sin(a) * eh * 1.02
                slope_y = (-eh * 0.28) + ((0.42 if is_left else -0.42) * px)
                if py < slope_y:
                    py = slope_y
                pts.append((ex + px, ey + py))
            draw.polygon(pts, fill=(252, 252, 250, 255))
            draw.line(pts + [pts[0]], fill=(16, 14, 14, 255), width=3, joint="curve")
        elif mood == "deadpan":
            pts = []
            for a_deg in range(0, 360, 12):
                a = math.radians(a_deg)
                px = math.cos(a) * ew * 1.05
                py = math.sin(a) * eh * 0.95
                if py < -eh * 0.12:
                    py = -eh * 0.12
                pts.append((ex + px, ey + py))
            draw.polygon(pts, fill=(252, 252, 250, 255))
            draw.line(pts + [pts[0]], fill=(16, 14, 14, 255), width=3, joint="curve")
        elif mood == "smug":
            scale_e = 1.06 if not is_left else 0.96
            draw.ellipse([ex - int(ew * scale_e), ey - int(eh * 0.95 * scale_e), ex + int(ew * scale_e), ey + int(eh * 0.95 * scale_e)], fill=(252, 252, 250, 255), outline=(16, 14, 14, 255), width=3)
        else:
            draw.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(252, 252, 250, 255), outline=(16, 14, 14, 255), width=3)

        pr = max(3, int(r * (0.24 if mood in ("panic", "worried") else 0.29)))
        px = int(ex + look_dx * ew * 0.36)
        py = int(ey + look_dy * eh * 0.36 + (3 if mood == "deadpan" else 0))
        draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(14, 12, 12, 255))

    mx, my = mo
    mw = int(r * 1.55)
    tongue_col = (232, 110, 108, 255)

    if speaking:
        mh = max(8, int(r * (0.58 + 0.95 * mouth_open)))
        draw.rounded_rectangle([mx - mw, my - int(mh * 0.75), mx + mw, my + int(mh * 0.85)], radius=int(mh * 0.65), fill=(22, 18, 20, 255), outline=(14, 12, 12, 255), width=3)
        tw, th = int(mw * 0.56), max(4, int(mh * 0.42))
        draw.rectangle([mx - tw, my - int(mh * 0.72), mx + tw, my - int(mh * 0.72) + th], fill=(252, 252, 250, 255), outline=(16, 14, 14, 255), width=2)
        draw.line([(mx, my - int(mh * 0.72)), (mx, my - int(mh * 0.72) + th)], fill=(16, 14, 14, 255), width=2)
        draw.chord([mx - int(mw * 0.58), my + int(mh * 0.12), mx + int(mw * 0.58), my + int(mh * 0.86)], start=180, end=360, fill=tongue_col, outline=(16, 14, 14, 255), width=2)
    elif mood in ("laugh", "smug"):
        mh = int(r * (1.25 if mood == "laugh" else 0.95))
        pts = [
            (mx - mw, my - int(mh * 0.25)), (mx, my - int(mh * 0.05)), (mx + mw, my - int(mh * 0.35)),
            (mx + int(mw * 0.85), my + int(mh * 0.55)), (mx + int(mw * 0.35), my + int(mh * 0.92)),
            (mx - int(mw * 0.35), my + int(mh * 0.92)), (mx - int(mw * 0.85), my + int(mh * 0.55)),
        ]
        draw.polygon(pts, fill=(22, 18, 20, 255))
        draw.line(pts + [pts[0]], fill=(14, 12, 12, 255), width=3, joint="curve")
        draw.chord([mx - int(mw * 0.48), my + int(mh * 0.32), mx + int(mw * 0.52), my + int(mh * 0.96)], start=180, end=360, fill=tongue_col, outline=(14, 12, 12, 255), width=2)
    elif mood in ("panic", "worried"):
        mh = int(r * (1.18 if mood == "panic" else 0.95))
        pts = [
            (mx - mw, my + int(mh * 0.65)), (mx - int(mw * 0.92), my - int(mh * 0.30)),
            (mx - int(mw * 0.45), my - int(mh * 0.72)), (mx + int(mw * 0.45), my - int(mh * 0.72)),
            (mx + int(mw * 0.92), my - int(mh * 0.30)), (mx + mw, my + int(mh * 0.65)),
        ]
        draw.polygon(pts, fill=(22, 18, 20, 255))
        draw.line(pts + [pts[0]], fill=(14, 12, 12, 255), width=3, joint="curve")
        tw, th = int(mw * 0.46), max(5, int(mh * 0.46))
        draw.rectangle([mx - tw, my - int(mh * 0.68), mx + tw, my - int(mh * 0.68) + th], fill=(252, 252, 250, 255), outline=(14, 12, 12, 255), width=2)
        draw.line([(mx, my - int(mh * 0.68)), (mx, my - int(mh * 0.68) + th)], fill=(14, 12, 12, 255), width=2)
        draw.chord([mx - int(mw * 0.48), my + int(mh * 0.25), mx + int(mw * 0.48), my + int(mh * 0.72)], start=180, end=360, fill=tongue_col, outline=(14, 12, 12, 255), width=2)
    elif mood == "angry":
        mh = int(r * 0.85)
        draw.rounded_rectangle([mx - mw, my - int(mh * 0.5), mx + mw, my + int(mh * 0.55)], radius=8, fill=(252, 252, 250, 255), outline=(14, 12, 12, 255), width=3)
        draw.line([(mx - mw, my), (mx + mw, my)], fill=(14, 12, 12, 255), width=2)
        for gx in (-mw // 2, 0, mw // 2):
            draw.line([(mx + gx, my - int(mh * 0.5)), (mx + gx, my + int(mh * 0.55))], fill=(14, 12, 12, 255), width=2)
    else:
        draw.line([(mx - int(mw * 0.65), my), (mx + int(mw * 0.65), my)], fill=(16, 14, 14, 255), width=4)

    return cv2.cvtColor(np.array(Image.alpha_composite(rgba_pil, overlay)), cv2.COLOR_RGBA2BGRA)


def transform_bg(img, scale=1.0, dx=0.0, dy=0.0, out_w=W, out_h=H):
    h, w = img.shape[:2]
    M = np.float32([[scale, 0, w * (1 - scale) / 2 + dx], [0, scale, h * (1 - scale) / 2 + dy]])
    return cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def overlay_rgba(canvas, fg_rgba, cx, cy, scale=1.0, angle_deg=0.0, flip_x=False):
    fg = cv2.flip(fg_rgba, 1) if flip_x else fg_rgba
    fh, fw = fg.shape[:2]
    nw, nh = max(2, int(fw * scale)), max(2, int(fh * scale))
    fg_r = cv2.resize(fg, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    if abs(angle_deg) > 0.05:
        M = cv2.getRotationMatrix2D((nw / 2, nh / 2), angle_deg, 1.0)
        fg_r = cv2.warpAffine(fg_r, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    ch, cw = canvas.shape[:2]
    x0, y0 = int(cx - nw / 2), int(cy - nh / 2)
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(cw, x0 + nw), min(ch, y0 + nh)
    if cx0 >= cx1 or cy0 >= cy1:
        return canvas
    fx0, fy0 = cx0 - x0, cy0 - y0
    fx1, fy1 = fx0 + (cx1 - cx0), fy0 + (cy1 - cy0)
    alpha = fg_r[fy0:fy1, fx0:fx1, 3:4].astype(np.float32) / 255.0
    roi = canvas[cy0:cy1, cx0:cx1].astype(np.float32)
    fg_rgb = fg_r[fy0:fy1, fx0:fx1, :3].astype(np.float32)
    canvas[cy0:cy1, cx0:cx1] = (fg_rgb * alpha + roi * (1.0 - alpha)).astype(np.uint8)
    return canvas


def overlay_blurred_occlusion(canvas, fg_bgra, cx, cy, scale=1.0, blur_k=19):
    fh, fw = fg_bgra.shape[:2]
    nw, nh = max(4, int(fw * scale)), max(4, int(fh * scale))
    rs = cv2.resize(fg_bgra, (nw, nh), interpolation=cv2.INTER_LINEAR)
    rs = cv2.GaussianBlur(rs, (blur_k, blur_k), 0)
    rs[:, :, :3] = (rs[:, :, :3].astype(np.float32) * 0.48).astype(np.uint8)
    return overlay_rgba(canvas, rs, cx, cy, scale=1.0)


def draw_map_pin(canvas, px, py, drop_t=0.0):
    py_cur = int(py - max(0.0, drop_t) * 140)
    cv2.ellipse(canvas, (px + 10, py + 10), (16, 8), 0, 0, 360, (25, 20, 15), -1, cv2.LINE_AA)
    cv2.line(canvas, (px, py_cur), (px, py_cur - 26), (185, 185, 195), 5, cv2.LINE_AA)
    cv2.circle(canvas, (px, py_cur - 34), 22, (30, 30, 215), -1, cv2.LINE_AA)
    cv2.circle(canvas, (px, py_cur - 34), 22, (15, 15, 110), 3, cv2.LINE_AA)
    cv2.circle(canvas, (px - 7, py_cur - 41), 6, (180, 180, 255), -1, cv2.LINE_AA)


def radial_zoom_blur(img, strength=0.14):
    h, w = img.shape[:2]
    acc = np.zeros_like(img, dtype=np.float32)
    for i in range(7):
        s = 1.0 + strength * (i / 6.0)
        M = np.float32([[s, 0, w * (1 - s) / 2], [0, s, h * (1 - s) / 2]])
        acc += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return (acc / 7.0).astype(np.uint8)


def horiz_whip_blur(img, ksize=41):
    k = np.zeros((ksize, ksize), dtype=np.float32)
    k[ksize // 2, :] = 1.0 / ksize
    return cv2.filter2D(img, -1, k)


def build_vignette_mask(w=W, h=H):
    yg, xg = np.ogrid[:h, :w]
    dist = np.sqrt(((xg - w / 2) / (w * 0.62)) ** 2 + ((yg - h / 2) / (h * 0.58)) ** 2)
    return np.clip(1.0 - 0.55 * (dist ** 2.2), 0.35, 1.0).astype(np.float32)[:, :, None]


def apply_grade_and_vignette(frame, vignette_mask, sepia=0.0):
    f = frame.astype(np.float32)
    if sepia > 0:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        sep = np.stack([gray * 0.82, gray * 0.94, gray * 1.05], axis=-1)
        f = f * (1 - sepia) + sep * sepia
    return np.clip(f * vignette_mask, 0, 255).astype(np.uint8)


def draw_caption(frame, word, progress, font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if not word:
        return frame
    h, w = frame.shape[:2]
    pop = 1.0 + 0.14 * math.exp(-progress * 10.0)
    font = ImageFont.truetype(font_path, int(84 * pop))
    pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    bbox = draw.textbbox((0, 0), word, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (w - tw) // 2, int(h * 0.68) - th // 2
    draw.text((tx + 4, ty + 6), word, font=font, fill=(0, 0, 0), stroke_width=10, stroke_fill=(0, 0, 0))
    draw.text((tx, ty), word, font=font, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
