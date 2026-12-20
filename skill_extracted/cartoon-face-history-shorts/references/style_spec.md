# Visual & Production Style Specification — AI Geek Edition

## Video Specs
- **Resolution:** 1080x1920 (9:16 vertical)
- **Frame Rate:** 24 FPS
- **Supported Durations:** 45 seconds up to 5 minutes (matched strictly to uploaded MP3)
- **Codec:** H.264 (`libx264`, `yuv420p`, CRF 19) + AAC 192 kbps (`-movflags +faststart`)
- **Shot Rhythm:** 1.5–3.2 seconds per beat; unique location or camera angle per beat (zero consecutive static recycling).

## Historical Era Purity
- Every background plate, building, bridge, vehicle, weapon, prop, and costume must strictly belong to the story's exact historical year.
- Always include `NO modern buildings, NO power lines, NO people, NO text, empty background plate` in background prompts.

## Transparent-PNG Hand-Drawn Cartoon Faces (Reference Standard)
- **Zero Skin Patches:** Never draw flat skin-colored rectangles above eyes or flat oval skin sticker patches around mouths.
- **Eyes:** Big organic white oval/slanted eyes with crisp `3px` black outlines and small solid black dot pupils.
  - `panic` / `worried`: Tall slightly outer-slanted worried white eyes with tiny dot pupils.
  - `laugh` / `smug`: Bright slightly asymmetric oval eyes with tiny dot pupils.
  - `angry`: Top-slanted white eyes with crisp angled brow edges.
  - `deadpan`: Flat-top half-open white eyes (no skin box above).
- **Mouths & Dialogue-Only Lip-Sync:**
  - `laugh` / `smug`: Wide joyful curved D-smile with black interior and coral-pink tongue.
  - `panic` / `worried`: Iconic inverted-arch mouth (flat bottom, curved top) with two cute white square front teeth at top center and coral-pink tongue at bottom.
  - `speaking=True`: Dynamic RMS-driven talking mouth with two white top teeth and coral-pink tongue — **STRICTLY ONLY during that character's actual spoken dialogue lines**, NEVER during narration.
  - Animals/creatures never talk or wear talking mouths.

## Cutout Keying, Lighting & Camera Motion
- Key `#00FF00` cutouts with border-seeded propagation + `binary_fill_holes` so white fur/clothes never tear.
- Match foreground color temperature (`tint_cutout`) to warm golden sunlight, warm firelight, or cool moonlight.
- Keep camera shake **very subtle** (`3–7px` max micro-shake ONLY on peak impacts/explosions/shouts).

## Audio & Compositing Order
- Subtle background underscore + clearly hearable selective diegetic SFX (`volume=0.55–0.58`, `amix=...:normalize=0`) only where suitable.
- Compositing order: Background -> Midground Cutouts + Layered VFX -> Foreground Blur Occlusion -> Transition Blurs -> Vignette/Sepia Grade -> Single-Word Pop-In Captions (always last).
