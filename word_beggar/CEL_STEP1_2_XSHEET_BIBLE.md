# စကားတောင်းစား (THE WORD BEGGAR)
## Frame-by-Frame 2D Cel Animation Bible — Step 1 (Opening Scene X-Sheet) & Step 2 (3-Layer Architecture + Chaining Prompts)

- **Animation Style:** Hand-drawn 2D cinematic anime cel animation (Studio Ghibli / Kyoto Animation feel)
- **Canvas:** `16:9` widescreen (`1920×1080`), **3-Layer Multiplane Compositing**
- **Character Cel Rate (Layer 2):** **`8–10 FPS`** (authentic hand-drawn on-twos/on-threes feel)
- **Environment & Rain Rate (Layer 3):** **`24 FPS`** procedural rain streaks, splashes, puddle ripples, lamp bloom, golden particle drift
- **File Naming Convention:** `word_beggar/cel/<act>_<seq>_f<0001..NNNN>.png` (zero skipped numbers)

---

# STEP 1 — DETAILED OPENING SCENE EXPOSURE SHEET (X-SHEET)

**Opening Scene (`act01`, Total: `92` Hand-Drawn Character Cel Frames ≈ `10.4 s` Core Performance + Layered Rain Intro/Out)**  
Every single movement is broken into **Keyframes (`[KEY]`)** and **In-Between Frames (`[INB]`)** using **Frame-Chaining (Onion-Skin Continuity)**.

---

## `act01_seq01` — U Myat Breathing & Slow Blink (`16` frames @ `8 FPS` = `2.0 s`)
*Layer 1 Background:* `REF_LOC_01_Rainy_Station.jpg` (locked tripod, NO camera move)  
*Layer 2 Anchor:* `REF_CHAR_01_U_Myat.jpg` + previous frame `f(N-1)`

| Frame | Type | Micro-Pose Progression Description (Delta from `f(N-1)` ONLY) |
|---|---|---|
| `act01_seq01_f0001` | **[KEY]** | Seated cross-legged beneath awning facing slightly left; both hands cradling empty dented tin cup at chest height; calm eyes wide open, shoulders relaxed neutral exhale. |
| `act01_seq01_f0002` | [INB] | Chest & shoulders rise `+1%` (inhale begins); scarf folds loosen faintly. |
| `act01_seq01_f0003` | [INB] | Chest & shoulders rise `+2%`; cup lifts barely `2px` in hands. |
| `act01_seq01_f0004` | [INB] | Chest & shoulders peak inhale `+3%`; damp silver temple hair settles subtly. |
| `act01_seq01_f0005` | **[KEY]** | Full quiet inhale hold; eyelids relax slightly downward (`20%` closed). |
| `act01_seq01_f0006` | [INB] | Eyelids lower smoothly to `45%` closed; gentle exhale begins (`+2.5%`). |
| `act01_seq01_f0007` | [INB] | Eyelids lower to `75%` closed; shoulders drop `+1.5%`. |
| `act01_seq01_f0008` | **[KEY]** | **Full closed-eye blink** (peaceful curved lashes); tiny downward head dip `2px`. |
| `act01_seq01_f0009` | [INB] | Hold closed blink `1` more frame (natural calm older-man blink timing!). |
| `act01_seq01_f0010` | [INB] | Eyelids open gently to `60%` closed; shoulders drop `+0.5%`. |
| `act01_seq01_f0011` | [INB] | Eyelids open to `30%` closed; full exhale reaches resting baseline `0%`. |
| `act01_seq01_f0012` | **[KEY]** | Eyes calmly open neutral again; faint weight shift settles left elbow patch. |
| `act01_seq01_f0013` | [INB] | Slight upward eyebrow tension eases; fingers flex `1mm` around tin rim. |
| `act01_seq01_f0014` | [INB] | Subtle inhale starts again `+0.8%`; tin cup glints slightly warmer. |
| `act01_seq01_f0015` | [INB] | Chest lifts `+1.5%`; head prepares to tilt down toward cardboard mat. |
| `act01_seq01_f0016` | **[KEY]** | Gaze lowers gently `5°` downward toward the dry mat — leads seamlessly into `seq02`! |

---

## `act01_seq02` — U Myat Slowly Lowers His Empty Tin Cup (`16` frames @ `8 FPS` = `2.0 s`)
*Layer 2 Anchor:* `REF_CHAR_01_U_Myat.jpg` + `act01_seq01_f0016` → `f(N-1)`

| Frame | Type | Micro-Pose Progression Description (Delta from `f(N-1)` ONLY) |
|---|---|---|
| `act01_seq02_f0001` | **[KEY]** | Gaze angled down at mat; elbows tucked near ribs holding cup chest-low. |
| `act01_seq02_f0002` | [INB] | Elbows begin opening outward slightly; forearms lower `8%`. |
| `act01_seq02_f0003` | [INB] | Shoulders incline softly forward `3°`; cup descends `18%`. |
| `act01_seq02_f0004` | [INB] | Torso leans forward `6°`; cream scarf end swings `2mm` forward (pendulum lag!). |
| `act01_seq02_f0005` | **[KEY]** | Mid-descent (`40%`); wrists tilt slightly down angling cup level toward cardboard. |
| `act01_seq02_f0006` | [INB] | Cup descends `55%`; coat lapels drape naturally forward off knees. |
| `act01_seq02_f0007` | [INB] | Cup descends `70%`; fingers slide halfway down brushed-tin sides. |
| `act01_seq02_f0008` | [INB] | Cup descends `84%`; scarf reaches furthest forward swing. |
| `act01_seq02_f0009` | [INB] | Cup descends `94%`, hovering `1cm` above brown cardboard mat. |
| `act01_seq02_f0010` | **[KEY]** | **Cup base touches cardboard softly** (no bounce — frail careful placement!). |
| `act01_seq02_f0011` | [INB] | Fingers relax slightly releasing pressure against tin metal rim. |
| `act01_seq02_f0012` | [INB] | Both palms open cleanly `1cm` away from cup sides; scarf begins swinging back. |
| `act01_seq02_f0013` | [INB] | Forearms withdraw smoothly upward `30%` back toward knees. |
| `act01_seq02_f0014` | [INB] | Torso unbends to `3°` forward; hands settle halfway to lap. |
| `act01_seq02_f0015` | [INB] | Torso returns upright `0°`; hands rest gently on patched knees. |
| `act01_seq02_f0016` | **[KEY]** | Final settled stillness — hands resting peacefully, empty tin cup centered in amber light. |

---

## `act01_seq03` — Min Khant Walks In From Left & Stops (`24` frames @ `10 FPS` = `2.4 s`)
*Layer 2 Anchor:* `REF_CHAR_02_Min_Khant.jpg` + `f(N-1)` — **2 full strides transitioning into realistic braking stop!**

| Frame | Type | Micro-Pose Progression Description |
|---|---|---|
| `act01_seq03_f0001` | **[KEY]** | Off-left edge entry: right foot forward heel strike (`CONTACT 1`), dark hoodie shoulders hunched, hands in pockets, damp bangs tilted down. |
| `act01_seq03_f0002` | [INB] | `DOWN 1`: weight transfers onto flat right foot; head/torso dip lowest `4px`. |
| `act01_seq03_f0003` | [INB] | `PASSING 1`: left knee bends lifting sneaker smoothly past right ankle. |
| `act01_seq03_f0004` | [INB] | `HIGH 1`: rising up onto right ball-of-foot, left shin swings forward, headphones bounce `2px`. |
| `act01_seq03_f0005` | **[KEY]** | `CONTACT 2`: left foot forward heel strike; jacket hem sways slightly behind. |
| `act01_seq03_f0006` | [INB] | `DOWN 2`: weight compresses onto left foot; body dips `4px`. |
| `act01_seq03_f0007` | [INB] | `PASSING 2`: right leg sweeps forward past left ankle. |
| `act01_seq03_f0008` | [INB] | `HIGH 2`: torso rises gently; damp bangs shift slightly with forward pace. |
| `act01_seq03_f0009` | **[KEY]** | `CONTACT 3` (mid-frame): right foot contacts sidewalk entering amber awning light! |
| `act01_seq03_f0010` | [INB] | `DOWN 3`: body compresses onto right foot; warm amber rim light begins kissing hoodie hood! |
| `act01_seq03_f0011` | [INB] | `PASSING 3`: left foot lifts forward; stride length shortens `15%` (spotting awning dry line!). |
| `act01_seq03_f0012` | [INB] | `HIGH 3`: forward speed slows; torso leans subtly upright `2°`. |
| `act01_seq03_f0013` | **[KEY]** | `CONTACT 4` (decelerating): left sneaker plants firmly just inside dry line. |
| `act01_seq03_f0014` | [INB] | Weight settles into left leg; right heel lifts drawing trailing foot closer. |
| `act01_seq03_f0015` | [INB] | Right foot slides forward `40%` closing stance width. |
| `act01_seq03_f0016` | [INB] | Right foot swings gently beside left sneaker (`10cm` apart). |
| `act01_seq03_f0017` | **[KEY]** | Right sole touches flat beside left — **full stop achieved!** |
| `act01_seq03_f0018` | [INB] | Subtle overshoot: shoulders sway slightly forward `2°` then settle back. |
| `act01_seq03_f0019` | [INB] | Headphone cord & damp hoodie hem damp out pendulum lag. |
| `act01_seq03_f0020` | [INB] | Small cold-rain shiver/exhale — chest expands gently once. |
| `act01_seq03_f0021` | [INB] | Chin lifts `4°` glancing down toward U Myat's empty tin cup off-right. |
| `act01_seq03_f0022` | [INB] | Eyebrows furrow slightly (curious / guarded hesitation). |
| `act01_seq03_f0023` | [INB] | Shoulders exhale downward slightly softening tension. |
| `act01_seq03_f0024` | **[KEY]** | Held stillness: standing quietly beneath awning edge looking down right toward U Myat! |

---

## `act01_seq04` — U Myat Turns His Head Up to Look at Min Khant (`16` frames @ `8 FPS` = `2.0 s`)
*Layer 2 Anchor:* `REF_CHAR_01_U_Myat.jpg` + `f(N-1)`

| Frame | Type | Micro-Pose Progression Description |
|---|---|---|
| `act01_seq04_f0001` | **[KEY]** | Head angled downward (`-12°`) looking at tin cup; eyes softly focused down. |
| `act01_seq04_f0002` | [INB] | **Eye-lead principle:** pupils flick gently upward/left `+5°` *before* head moves! |
| `act01_seq04_f0003` | [INB] | Chin lifts `+2°`; head starts rotating toward Min Khant (`+4°`). |
| `act01_seq04_f0004` | [INB] | Head turns `+8°`; neck crease shifts softly; cream scarf stays settled. |
| `act01_seq04_f0005` | **[KEY]** | Mid-turn (`50%`): half-eyelid blink cushions the turn (`40%` closed). |
| `act01_seq04_f0006` | [INB] | Head turns `+15°`; eyelids reopen smoothly (`15%` closed); silver hair tips trail slightly. |
| `act01_seq04_f0007` | [INB] | Head turns `+22°`; chin reaches level (`0°`); gentle crow's feet soften. |
| `act01_seq04_f0008` | [INB] | Head turns `+27°`; chin lifts `+4°` locking warm calm eye contact! |
| `act01_seq04_f0009` | **[KEY]** | Tiny overshoot (`+29°`) — holds half-beat natural human settle. |
| `act01_seq04_f0010` | [INB] | Head settles gently back `1.5°` to exact relaxed rest angle (`+27.5°`). |
| `act01_seq04_f0011` | [INB] | Damp silver bangs finish tiny follow-through sway. |
| `act01_seq04_f0012` | [INB] | Soft inhale lifts shoulders `1px`. |
| `act01_seq04_f0013` | [INB] | Corners of mouth soften `1mm` — quiet unspoken welcome (no big grin!). |
| `act01_seq04_f0014` | [INB] | Subtle amber lamp catchlight glints steady in both aged eyes. |
| `act01_seq04_f0015` | [INB] | Tiny gentle exhale. |
| `act01_seq04_f0016` | **[KEY]** | Locked warm empathetic listening gaze — ready for dialogue! |

---

## `act01_seq05` — Min Khant’s Whisper & First Golden Word Particle (`20` frames @ `10 FPS` = `2.0 s`)
*Burmese Line:* **“…တကယ် အားနာနေတယ်။”** (*"I'm really sorry."*)  
*Layer 2 Anchor:* `REF_CHAR_02_Min_Khant.jpg` + `f(N-1)`

| Frame | Type | Micro-Pose & Lip-Sync Progression (Burmese Syllables) |
|---|---|---|
| `act01_seq05_f0001` | **[KEY]** | Closed lips, tight jaw, damp eyelashes lowered looking down at concrete. |
| `act01_seq05_f0002` | [INB] | Shallow breath in; lips part barely `1mm`. |
| `act01_seq05_f0003` | [INB] | Jaw softens downward; small hesitation pause. |
| `act01_seq05_f0004` | **[KEY]** | **`တ-` (`ta`)**: crisp small open mouth shape, eyes lift slightly. |
| `act01_seq05_f0005` | [INB] | **`-ကယ်` (`ge`)**: medium horizontal open mouth; eyebrows soften upward inside. |
| `act01_seq05_f0006` | [INB] | Vowel sustain: gentle wide breath shape; tiny gold mist begins condensing (`10%` opacity) `2cm` off lips! |
| `act01_seq05_f0007` | **[KEY]** | **`အား-` (`ah`)**: wide soft oval mouth; **faint golden spark (`#FFD278`, `35%`) materializes in air!** |
| `act01_seq05_f0008` | [INB] | Sustain `ah`: tiny golden core blooms softly (`#FFF4C8`, `60%`); damp cheek catches gold! |
| `act01_seq05_f0009` | [INB] | Transition `ah → na`: lips close partially upward; spark detaches drifting forward `4px`! |
| `act01_seq05_f0010` | **[KEY]** | **`နာ-` (`na`)**: narrow pressed tongue/open shape; golden spark rises `8px` bobbing weightlessly! |
| `act01_seq05_f0011` | [INB] | Sustain `na`: warm shimmer flickers (`100%` glow); Min Khant blinks softly holding tears! |
| `act01_seq05_f0012` | [INB] | **`-နေ` (`nay`)**: soft narrow smileless horizontal mouth; golden mote arcs slowly downward toward cup! |
| `act01_seq05_f0013` | [INB] | Sustain `nay`: mote drops `14px` leaving faint translucent dust trail. |
| `act01_seq05_f0014` | **[KEY]** | **`-တယ်။` (`deh`)**: gentle rounded closing mouth; shoulders drop `2%` in quiet relief. |
| `act01_seq05_f0015` | [INB] | Lips close almost shut (`2mm`); mote glides halfway down frame. |
| `act01_seq05_f0016` | [INB] | Lips softly closed; faint exhale mist blends seamlessly with gold glow. |
| `act01_seq05_f0017` | [INB] | Head tilts down `2°` hiding vulnerable wet eyelashes slightly. |
| `act01_seq05_f0018` | [INB] | Golden mote hovers just above the dented empty tin cup rim! |
| `act01_seq05_f0019` | [INB] | Mote slips inside rim, gently illuminating brushed-tin interior walls! |
| `act01_seq05_f0020` | **[KEY]** | Soft glowing cup hold — quiet emotional stillness! |

---

# STEP 2 — 3-LAYER CEL ARCHITECTURE, HEX PALETTE & CHAINING PROMPTS

## A. 3-Layer Multiplane Compositing Stack
1. **Layer 1 — Locked Static Painted Background (`1920×1080`, `0%` jitter)**  
   Reuses our **already-generated & visually verified** master plates in `word_beggar/refs/`:
   - `REF_LOC_01_Rainy_Station.jpg` (Act 1 & Act 2 primary stage)
   - `REF_LOC_02_Amber_Alley.jpg` (Act 2/3 walk & observation stage)
   - `REF_LOC_03_Golden_Dawn.jpg` (Act 4 dawn resolution stage)
2. **Layer 2 — Hand-Drawn Sequential Character Cel Frames (`8–10 FPS` chroma-keyed RGBA)**  
   Generated cleanly on **flat solid chroma green (`#00FF00`)** via **Frame-Chaining**, keyed & foot-aligned in Python so **backgrounds NEVER boil or flicker**!
3. **Layer 3 — Procedural Atmospheric Rain & Glow Overlay (`24 FPS` Python/OpenCV)**  
   - Multi-depth slanted silver rain streaks (far thin slow, mid crisp, foreground blurred fast)
   - Dynamic puddle ripple rings & corrugated awning drip splash crowns
   - Soft sodium-amber streetlamp bloom halo (`#F09A3E`, screen blend `12%`)
   - Translucent golden word particle glow trail (`#FFD278` → `#FFF4C8`)

---

## B. Exact Hex Color Palette (Matched Across All 3 Layers)
- **Sky / Storm Shadows:** `#162030` (Storm Slate), `#263447` (Wet Concrete Indigo), `#4A6578` (Mist Horizon)
- **Warm / Accent Light:** `#F09A3E` (Sodium Amber Lamp), `#3AA6A6` (Teal Tea-Shop Neon)
- **Golden Word Particles:** `#FFD278` (Particle Gold), `#FFF4C8` (Inner Glow Core)
- **Flashback (Act 3):** `#F2E5C9` (Cream Sun), `#C99D6B` (Sepia Ochre), `#9C5D4A` (Terracotta), `#3C3530` (Soft Charcoal)
- **Golden Dawn (Act 4):** `#F6B07A` (Apricot Horizon), `#FFE29B` (Morning Gold), `#7CA7C9` (Clearing Cerulean), `#2C4359` (Peaceful Blue)

---

## C. Master Character Reference Status (Already Generated & Verified!)
| ID | File Path | Status | Key Locked Details |
|---|---|---|---|
| `REF_CHAR_01` | `word_beggar/refs/REF_CHAR_01_U_Myat.jpg` | **LOCKED & VERIFIED** | 68yo, silver damp hair, olive-charcoal coat `#39423E` w/ left elbow patch, cream scarf, dented tin cup |
| `REF_CHAR_02` | `word_beggar/refs/REF_CHAR_02_Min_Khant.jpg` | **LOCKED & VERIFIED** | 23yo, messy damp bangs, charcoal-navy hoodie `#242E3D`, dark jeans, headphones round neck |
| `REF_CHAR_03` | `word_beggar/refs/REF_CHAR_03_Thiri.jpg` | **LOCKED & VERIFIED** | 31yo, low ponytail, navy blazer `#233042`, ivory blouse, tan tote bag, clear umbrella |
| `REF_CHAR_04` | `word_beggar/refs/REF_CHAR_04_Nwe_Oo.jpg` | **LOCKED & VERIFIED** | 15yo (flashback), jasmine side braid, cream blouse, terracotta *htamein* `#B86B56`, school satchel |

---

## D. Onion-Skin Frame-Chaining Prompt Template (`f(N)` ← `[Master Sheet + f(N-1)]`)

```text
images = ["word_beggar/refs/REF_CHAR_XX.jpg", "word_beggar/cel/act01_seqXX_f(N-1).png"]

Prompt:
2D hand-drawn cinematic anime cel-animation IN-BETWEEN frame f(NNNN), matching the
EXACT SAME character design, face, clothing folds, line weight, proportions, camera
angle, scale, and flat solid pure bright chroma green background (#00FF00, NO shadows,
NO scenery, NO floor line) from the immediately preceding frame f(N-1) and Master
Character Sheet. ONION-SKIN RULE: keep 97% of the character pixels IDENTICAL to f(N-1);
ONLY shift the following moving part slightly to the next micro-pose:
  >> [EXACT MICRO-POSE DELTA FROM X-SHEET ROW]
Clean dark ink outlines, delicate Studio Ghibli / Kyoto Animation cel shading, NO text.
```

---

## E. Batch Execution & Disk Note
- **Image Generation Speed:** `10` chained sequential frames per turn (e.g., `act01_seq01`: `16` frames = 2 short turns; **or** use clean `2×2` / `3×2` strips if you prefer faster bulk throughput — let me know which you prefer!).
- **Disk Space Check:** Workspace is currently **`126 MB / 128 MB`** because earlier *စကားတောင်စား* MP4s (`67 MB` + `18 MB`) still sit in `output/`. Confirming cleanup frees **`~85 MB`** cleanly for sequential PNG frames + Burmese audio + final rendered MP4!
