"""
Build clean, zero-jitter RGBA 2D lip-sync layers (mk + um) from locked-head edits.
Saves full-resolution RGBA PNGs for crisp 20s 2D lip-sync animation + future BG swap.
"""
import os
import cv2
import numpy as np
from PIL import Image
from collections import deque

SRC = "word_beggar/cel_refs_tmp"
OUT = "word_beggar/lipsync20/cels"
os.makedirs(OUT, exist_ok=True)

def flood_bg_alpha(rgb, tol=24, edge_feather=1.2):
    """Flood-fill outer background starting from borders only (protects white teeth / cream shirt / silver hair)."""
    h, w = rgb.shape[:2]
    # Estimate corner bg color
    corners = np.vstack([rgb[0:6,0:6].reshape(-1,3), rgb[0:6,-6:].reshape(-1,3),
                         rgb[-6:,0:6].reshape(-1,3), rgb[-6:,-6:].reshape(-1,3)])
    bg = np.median(corners, axis=0).astype(np.float32)
    diff = np.sqrt(np.sum((rgb.astype(np.float32) - bg[None, None, :])**2, axis=2))
    cand = (diff < tol)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if cand[0, x]: visited[0, x] = True; q.append((0, x))
        if cand[h-1, x]: visited[h-1, x] = True; q.append((h-1, x))
    for y in range(h):
        if cand[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if cand[y, w-1]: visited[y, w-1] = True; q.append((y, w-1))

    while q:
        y, x = q.popleft()
        for ny, nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = (~visited).astype(np.float32) * 255.0
    # Soft 1px anti-alias ONLY along outer boundary
    if edge_feather > 0:
        dil = cv2.dilate(visited.astype(np.uint8), np.ones((3,3), np.uint8))
        ero = cv2.erode(visited.astype(np.uint8), np.ones((3,3), np.uint8))
        ring = (dil - ero) > 0
        blur = cv2.GaussianBlur(alpha, (3, 3), 0.8)
        alpha[ring] = blur[ring]
    return np.clip(alpha, 0, 255).astype(np.uint8)

def make_locked_variant(base_rgb, var_rgb, roi_box, sigma=5):
    """Copy ONLY changed mouth/eye region from variant onto stationary base RGB for 0.0px jitter."""
    out = base_rgb.copy()
    x0, y0, x1, y1 = roi_box
    mask = np.zeros(base_rgb.shape[:2], dtype=np.float32)
    cv2.ellipse(mask, ((x0+x1)//2, (y0+y1)//2), ((x1-x0)//2, (y1-y0)//2), 0, 0, 360, 1.0, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), sigma)
    m3 = mask[:, :, None]
    out = np.clip(var_rgb.astype(np.float32) * m3 + base_rgb.astype(np.float32) * (1.0 - m3), 0, 255).astype(np.uint8)
    return out

def process_char(prefix, tol, target_h, mouth_box, eye_box):
    base = np.array(Image.open(f"{SRC}/{prefix}_base.png").convert("RGB"))
    h, w = base.shape[:2]
    alpha = flood_bg_alpha(base, tol=tol)
    # Trim tightly around opaque pixels with small pad
    ys, xs = np.where(alpha > 12)
    pad = 12
    x0, x1 = max(0, xs.min()-pad), min(w, xs.max()+pad)
    y0, y1 = max(0, ys.min()-pad), min(h, ys.max()+pad)
    scale = target_h / (y1 - y0)
    nw, nh = int(round((x1 - x0) * scale)), target_h

    def save_rgba(rgb, name):
        rgba = np.dstack([rgb, alpha])[y0:y1, x0:x1]
        im = Image.fromarray(rgba, "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)
        # Quantize neatly to 256-color FASTOCTREE RGBA (crisp ink, tiny file size!)
        im_q = im.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        p = f"{OUT}/{name}.png"
        im_q.save(p, optimize=True)
        print(f"  saved {p}: {im.size}, {os.path.getsize(p)//1024} KB")

    # Save stationary base
    save_rgba(base, f"{prefix}_closed")
    # Save pixel-locked mouth visemes
    for v in ["half", "open", "round"]:
        vr = np.array(Image.open(f"{SRC}/{prefix}_{v}.png").convert("RGB"))
        locked = make_locked_variant(base, vr, mouth_box, sigma=6)
        save_rgba(locked, f"{prefix}_{v}")
    # Save blink eye patch (and closed+blink base!)
    br = np.array(Image.open(f"{SRC}/{prefix}_blink.png").convert("RGB"))
    ey = make_locked_variant(base, br, eye_box, sigma=5)
    save_rgba(ey, f"{prefix}_blink")
    # Save a soft alpha mask of just the eyes for blinking WHILE talking!
    em = np.zeros((h, w), dtype=np.float32)
    ex0, ey0, ex1, ey1 = eye_box
    cv2.ellipse(em, ((ex0+ex1)//2, (ey0+ey1)//2), ((ex1-ex0)//2, (ey1-ey0)//2), 0, 0, 360, 1.0, -1)
    em = cv2.GaussianBlur(em, (0, 0), 5)
    eye_rgba = np.dstack([br, (em * 255).astype(np.uint8)])[y0:y1, x0:x1]
    eye_im = Image.fromarray(eye_rgba, "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)
    eye_im.save(f"{OUT}/{prefix}_eye_blink_patch.png", optimize=True)
    print(f"  saved {OUT}/{prefix}_eye_blink_patch.png: {eye_im.size}, {os.path.getsize(f'{OUT}/{prefix}_eye_blink_patch.png')//1024} KB")

if __name__ == "__main__":
    print("Building Min Khant locked-head 2D cels...")
    # mk_base is 1064x1008; exact measured diff ROIs
    process_char("mk", tol=24, target_h=640, mouth_box=(425, 512, 688, 698), eye_box=(475, 398, 705, 480))
    print("Building U Myat locked-head 2D cels...")
    # um_base is 1081x992; exact measured diff ROIs
    process_char("um", tol=20, target_h=640, mouth_box=(425, 550, 688, 740), eye_box=(410, 395, 725, 515))
