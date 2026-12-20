import os, cv2, numpy as np
from scipy.ndimage import binary_fill_holes, label

os.makedirs("skt_bg", exist_ok=True)
os.makedirs("skt_keyed", exist_ok=True)
os.makedirs("skt_qa", exist_ok=True)

# 1. Resize 9 photorealistic 16:9 backgrounds to 2208x1242 (pan/zoom headroom for 1920x1080)
for fn in sorted(os.listdir("skt_rbg")):
    if not fn.endswith(".png"):
        continue
    im = cv2.imread(os.path.join("skt_rbg", fn))
    im = cv2.resize(im, (2208, 1242), interpolation=cv2.INTER_LANCZOS4)
    out = os.path.join("skt_bg", fn.replace(".png", ".jpg"))
    cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 93])
    print("BG OK:", out, im.shape)

# 2. Clean pure #00FF00 chroma-keyer that PROTECTS the wife's deep emerald-green htamein skirt!
# Pure chroma green is around HSV H~60, S~255, V~255 (bright neon!).
# Emerald skirt is much darker/muted (V < 165, S < 185, lower G-R/G-B excess).
def key_neon_green(bgr):
    b, g, r = cv2.split(bgr.astype(np.float32))
    # Neon chroma excess: pure #00FF00 has G - max(R,B) near 255!
    excess = g - np.maximum(r, b)
    # Tight neon mask: ONLY unmistakably electric neon background green (never muted emerald skirt!)
    bg_core = (excess > 95) & (g > 155)
    # Also soft fringe edge around border-connected background
    bg_soft = (excess > 48) & (g > 120)
    # Keep only components connected to image border OR large enclosed neon arm gaps
    lbl, n_lbl = label(bg_core)
    border_ids = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    border_ids.discard(0)
    clean_bg = np.isin(lbl, list(border_ids))
    # Also remove genuine trapped neon arm/shawl/hand gaps (> 80 px and super neon average excess > 155)
    for cid in range(1, n_lbl + 1):
        if cid in border_ids:
            continue
        m = (lbl == cid)
        if m.sum() > 80 and float(excess[m].mean()) > 155.0:
            clean_bg |= m
    # Slightly expand border mask into soft fringe ONLY if adjacent to clean_bg
    k3 = np.ones((3, 3), np.uint8)
    dil = cv2.dilate(clean_bg.astype(np.uint8), k3, iterations=2) > 0
    edge_fringe = dil & bg_soft & (~clean_bg)

    alpha = np.full(bgr.shape[:2], 255, dtype=np.uint8)
    alpha[clean_bg] = 0
    # Smooth anti-aliased fringe alpha based on neon excess
    if edge_fringe.any():
        t = np.clip((excess[edge_fringe] - 42.0) / 70.0, 0.0, 1.0)
        alpha[edge_fringe] = (255.0 * (1.0 - t)).astype(np.uint8)

    # Despill neon green tint ONLY on edge band pixels (leaving emerald skirt untouched!)
    out_bgr = bgr.copy().astype(np.float32)
    despill_band = cv2.dilate((alpha < 250).astype(np.uint8), k3, iterations=2) > 0
    m = despill_band & (alpha > 0)
    if m.any():
        lim = np.maximum(out_bgr[:, :, 2], out_bgr[:, :, 0]) * 1.04
        out_bgr[:, :, 1][m] = np.minimum(out_bgr[:, :, 1][m], lim[m])

    # Soft feather 1px on alpha edge
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.7)
    rgba = np.dstack([np.clip(out_bgr, 0, 255).astype(np.uint8), alpha])

    # Tight auto-crop to non-transparent bbox with 12px margin (faster compositing & uniform sizing!)
    ys, xs = np.where(alpha > 15)
    if len(ys) > 0:
        y0, y1 = max(0, ys.min() - 12), min(rgba.shape[0], ys.max() + 13)
        x0, x1 = max(0, xs.min() - 12), min(rgba.shape[1], xs.max() + 13)
        rgba = rgba[y0:y1, x0:x1]
    return rgba

KEEP_CHARS = [
    "anchor_char_skt_base.png",
    "anchor_char_scribe_base.png",
    "anchor_char_wife_base.png",
    "char_skt_run.png",
    "char_skt_shout.png",
    "char_skt_nod_closed.png",
    "char_skt_carry_chaff.png",
    "char_skt_wink_clean.png",
    "char_skt_arms_folded.png",
    "char_skt_whisper.png",
    "char_skt_shock_moons.png",
    "char_skt_beg_more.png",
    "char_skt_explain_open.png",
    "char_skt_walk_home.png",
    "char_scribe_angry_shout.png",
    "char_scribe_bonk.png",
    "char_scribe_point_moon.png",
    "char_scribe_shock.png",
    "char_wife_call.png",
    "char_wife_panic.png",
    "char_wife_bow_plead.png",
    "char_wife_market_basket.png",
    "char_wife_angry_point.png",
    "char_baby_crying.png",
    "char_baby_crawl.png",
    "char_court_officials_laugh.png",
]

tiles = []
for fn in KEEP_CHARS:
    src = os.path.join("skt2d", fn)
    bgr = cv2.imread(src)
    assert bgr is not None, f"Missing {src}"
    rgba = key_neon_green(bgr)
    # Cap height at 1050px for crisp fast rendering & low memory/disk footprint!
    if rgba.shape[0] > 1050:
        sc = 1050.0 / rgba.shape[0]
        rgba = cv2.resize(rgba, (int(rgba.shape[1] * sc), 1050), interpolation=cv2.INTER_AREA)
    out = os.path.join("skt_keyed", fn)
    cv2.imwrite(out, rgba)
    # Build dark-gray checkerboard verify tile
    h, w = rgba.shape[:2]
    s = min(220 / w, 220 / h)
    rs = cv2.resize(rgba, (int(w * s), int(h * s)))
    tile = np.full((245, 220, 3), 48, np.uint8)
    # Magenta tint behind alpha=0 so ANY green residue or eaten emerald pops out instantly!
    bg_col = np.full((rs.shape[0], rs.shape[1], 3), (95, 55, 85), np.float32)
    a = (rs[:, :, 3:4].astype(np.float32) / 255.0)
    comp = rs[:, :, :3].astype(np.float32) * a + bg_col * (1.0 - a)
    ox, oy = (220 - rs.shape[1]) // 2, (220 - rs.shape[0]) // 2
    tile[oy:oy+rs.shape[0], ox:ox+rs.shape[1]] = comp.astype(np.uint8)
    cv2.putText(tile, fn.replace("anchor_char_","").replace("char_","").replace(".png",""), (5, 238), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (0,255,255), 1)
    tiles.append(tile)
    print(f"KEYED OK: {out} -> {rgba.shape[1]}x{rgba.shape[0]}")

while len(tiles) < 28:
    tiles.append(np.zeros((245, 220, 3), np.uint8))
rows = [np.hstack(tiles[i*7:(i+1)*7]) for i in range(4)]
cv2.imwrite("skt_qa/keyed_verify.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("Saved skt_qa/keyed_verify.jpg")
