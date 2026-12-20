import os, sys, glob
import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, "skill_extracted/cartoon-face-history-shorts/scripts")
import engine_25d

os.makedirs("work_keyed", exist_ok=True)
os.makedirs("work_bg_1080", exist_ok=True)
os.makedirs("work_qa", exist_ok=True)

def key_white_bg(bgr, thresh=235, sat_max=32):
    """Border-seeded white-background removal with hole filling and soft edge feather."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    is_white = (v >= thresh) & (s <= sat_max)
    # Also remove very bright nearly neutral edge halos
    b, g, r = cv2.split(bgr.astype(np.int16))
    chroma = np.maximum(np.maximum(np.abs(r-g), np.abs(g-b)), np.abs(r-b))
    is_white = is_white | ((v >= 220) & (chroma <= 18))

    border = np.zeros_like(is_white, dtype=bool)
    border[0, :] = is_white[0, :]
    border[-1, :] = is_white[-1, :]
    border[:, 0] = is_white[:, 0]
    border[:, -1] = is_white[:, -1]

    bg = ndimage.binary_propagation(border, mask=is_white)
    fg = ndimage.binary_fill_holes(~bg)
    # Clean tiny noise specks
    labeled, n = ndimage.label(fg)
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n+1))
        keep = sizes >= max(120, fg.sum() * 0.01)
        fg_clean = np.zeros_like(fg)
        for idx, k in enumerate(keep, 1):
            if k:
                fg_clean |= (labeled == idx)
        fg = fg_clean

    alpha = (fg.astype(np.uint8) * 255)
    alpha = cv2.erode(alpha, np.ones((2, 2), np.uint8), iterations=1)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    # Slightly darken very bright semi-transparent rim to suppress white halo
    bgr_out = bgr.copy().astype(np.float32)
    rim = (alpha > 10) & (alpha < 220)
    bgr_out[rim] *= 0.85
    bgra = cv2.merge([bgr_out[:,:,0].clip(0,255).astype(np.uint8),
                      bgr_out[:,:,1].clip(0,255).astype(np.uint8),
                      bgr_out[:,:,2].clip(0,255).astype(np.uint8),
                      alpha])
    # Trim empty margins with small padding
    ys, xs = np.where(alpha > 20)
    if len(ys) > 0:
        pad = 12
        y0, y1 = max(0, ys.min()-pad), min(bgra.shape[0], ys.max()+pad)
        x0, x1 = max(0, xs.min()-pad), min(bgra.shape[1], xs.max()+pad)
        bgra = bgra[y0:y1, x0:x1]
    return bgra

# 1. Key white-bg props & emus
emu_s = cv2.imread("image-search/australian-emu-bird-standing-full-body-i-4.jpg")
cv2.imwrite("work_keyed/emu_stand.png", key_white_bg(emu_s, thresh=232, sat_max=30))

emu_sheet = cv2.imread("image-search/australian-emu-running-side-view-isolate-3.jpg")
sh, sw = emu_sheet.shape[:2]
# Split into 3 regions: [0..0.33], [0.33..0.67], [0.67..1.0]
splits = [
    (0, int(sw * 0.34), True),   # flip horizontally so it faces right
    (int(sw * 0.34), int(sw * 0.68), False),
    (int(sw * 0.68), sw, False),
]
for i, (x0, x1, flip) in enumerate(splits, 1):
    crop = emu_sheet[:, x0:x1]
    k = key_white_bg(crop, thresh=230, sat_max=34)
    if flip:
        k = cv2.flip(k, 1)
    cv2.imwrite(f"work_keyed/emu_run_{i}.png", k)

lewis_side = cv2.imread("image-search/lewis-machine-gun-side-view-white-backgr-3.jpg")
cv2.imwrite("work_keyed/lewis_side.png", key_white_bg(lewis_side, thresh=232, sat_max=28))

lewis_3q = cv2.imread("image-search/lewis-machine-gun-side-view-white-backgr-4.jpg")
cv2.imwrite("work_keyed/lewis_3q.png", key_white_bg(lewis_3q, thresh=235, sat_max=25))

lewis_pan = cv2.imread("image-search/lewis-machine-gun-pan-magazine-isolated--1.jpg")
cv2.imwrite("work_keyed/lewis_pan.png", key_white_bg(lewis_pan, thresh=235, sat_max=25))

# 2. Upscale/resize background plates to 1240x2204 (safe headroom for pans & zooms around 1080x1920)
BW, BH = 1240, 2204
for p in sorted(glob.glob("work_assets/bg_*.png")):
    im = cv2.imread(p)
    h, w = im.shape[:2]
    # Center-crop to 9:16 exact then resize
    target_ar = BW / BH
    cur_ar = w / h
    if cur_ar > target_ar:
        nw = int(h * target_ar)
        x0 = (w - nw) // 2
        im = im[:, x0:x0+nw]
    else:
        nh = int(w / target_ar)
        y0 = (h - nh) // 2
        im = im[y0:y0+nh, :]
    im = cv2.resize(im, (BW, BH), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join("work_bg_1080", os.path.basename(p).replace(".png", ".jpg")), im, [cv2.IMWRITE_JPEG_QUALITY, 94])

# 3. Verify Major face overlays!
FACE_SPECS = {
    "cut_major_smug.png":  ((835, 326), (912, 322), (875, 412), 21),
    "cut_major_shout.png": ((760, 370), (838, 362), (802, 462), 21),
    "cut_major_panic.png": ((915, 458), (990, 462), (952, 545), 20),
}
TESTS = [
    ("cut_major_smug.png",  "smug",  False, 0.0),
    ("cut_major_shout.png", "angry", True,  0.85),
    ("cut_major_panic.png", "panic", False, 0.0),
]
panels = []
for fn, mood, spk, mo_open in TESTS:
    img = cv2.imread(f"work_keyed/{fn}", cv2.IMREAD_UNCHANGED)
    spec = FACE_SPECS[fn]
    fimg = engine_25d.draw_ref_style_face(img, spec, mood=mood, speaking=spk, mouth_open=mo_open)
    le, re, mo, r = spec
    cx, cy = (le[0]+re[0])//2, (le[1]+mo[1])//2
    crop = fimg[max(0,cy-180):cy+190, max(0,cx-200):cx+200]
    alpha = crop[:,:,3:4].astype(np.float32)/255.0
    bg = np.full((crop.shape[0], crop.shape[1], 3), 50, dtype=np.float32)
    comp = (crop[:,:,:3].astype(np.float32)*alpha + bg*(1-alpha)).astype(np.uint8)
    comp = cv2.resize(comp, (420, 388))
    cv2.putText(comp, f"{fn} ({mood})", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
    panels.append(comp)

cv2.imwrite("work_qa/face_verify_sheet.png", np.hstack(panels))

# Also make a quick cutout sheet for emus + lewis guns on dark gray
prop_names = ["emu_stand.png", "emu_run_1.png", "emu_run_2.png", "emu_run_3.png", "lewis_side.png", "lewis_3q.png", "lewis_pan.png"]
tiles = []
for pn in prop_names:
    im = cv2.imread(f"work_keyed/{pn}", cv2.IMREAD_UNCHANGED)
    print(f"keyed {pn}: shape={im.shape}")
    tile = np.full((260, 260, 3), 75, dtype=np.uint8)
    h, w = im.shape[:2]
    sc = min(220/w, 210/h)
    nw, nh = max(2, int(w*sc)), max(2, int(h*sc))
    rs = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA)
    engine_25d.overlay_rgba(tile, rs, 130, 120, scale=1.0)
    cv2.putText(tile, pn, (8, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255,255,200), 1)
    tiles.append(tile)
cv2.imwrite("work_qa/props_verify_sheet.png", np.hstack(tiles))
print("DONE PREP!")
