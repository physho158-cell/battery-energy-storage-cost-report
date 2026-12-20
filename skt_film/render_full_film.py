"""
Master Full-Feature 2D Animated Film Renderer:
  စကားတောင်စား (Inwa Era Burmese Comedy) — Full 16:9 1920x1080 @ 24 FPS
  Combines:
    - 30 cohesive Studio-Ghibli-style full-frame 2D scenes (f01..f30)
    - 10 Act 6 Two-Moons continuous keyframes (kf_01..kf_10) + empty moon plate
    - TRUE rapid-frame flipbook animation cycles:
        * 6-frame SKT running sprint across f24_road_run_village (10-12 FPS)
        * 2-frame chaff-basket comedic walk flip (f14 <-> f15)
        * 6-frame baby cradle-tumble somersault & waterfall crying over f23_cradle_room_clean
        * 6-frame moonlit walk cycle across skt_seq/bg_moon_clean.jpg (8 FPS)
    - Exact 47-clip 3-voice Burmese audio mix (voice-02, voice-03, voice-04)
      + playful Burmese pentatonic saung/pattala underscore + SFX (gongs, footsteps,
        head-bonk, fire crackle, baby thuds, two-moons chimes, shock boing)
    - Atmospheric FX: golden sunrise dust, rising pancake steam, fire embers,
      ash wisps, moonlight fireflies, camera shake impacts, zoom-locked Two Moons rings
    - HarfBuzz-shaped Noto Sans Myanmar Bold color-coded captions + title/time badges
"""
import os, math, json, time, subprocess
import cv2
import numpy as np
from scipy.io import wavfile

W, H, FPS = 1920, 1080, 24
SR = 44100
FFMPEG = ".venv/bin/ffmpeg"
OUT_MP4 = "output/SaGaTaungSa_Full_2DFilm_AI_Geek.mp4"
os.makedirs("output", exist_ok=True)
os.makedirs("skt_film/tmp", exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Exact 47-line full script (100% verbatim user's Burmese script)
# ---------------------------------------------------------------------------
LINES = [
    ("01_nar",    "nar",    "ရှေးရှေးတုန်းက… အင်းဝခေတ်ကြီးမှာပေါ့ဗျာ။ လူတွေကို စကားနဲ့တင် မကဘဲ၊ အလုပ်နဲ့ပါ အူတက်အောင် ရယ်မောစေခဲ့တဲ့ လူထူးလူဆန်းတစ်ယောက် ပေါ်ပေါက်ခဲ့ဖူးတယ်။"),
    ("02_nar",    "nar",    "သူ့နာမည်ကတော့… စကားတောင်စား တဲ့ဗျာ! သူပြောလိုက်၊ လုပ်လိုက်သမျှဟာ စာအုပ်ကြီးအတိုင်း အတိအကျ… ကွက်တိ… တစ်သဝေမတိမ်း လိုက်လုပ်လို့ အားလုံးက အသည်းယားပြီး ရယ်ကြရတာပေါ့။"),
    ("03_nar",    "nar",    "တစ်နေ့တော့ အဲဒီ စကားတောင်စားဟာ မြို့ထဲက နန်းတွင်းစာရေးကြီးတစ်ယောက်ရဲ့ အိမ်မှာ အခိုင်းအစေအဖြစ် အလုပ်သွားဝင်သတဲ့။ ဒီနေရာမှာတင် ရယ်စရာ ဇာတ်လမ်းတွေ စတော့တာပါပဲ!"),
    ("04_nar",    "nar",    "တစ်မနက်မှာ စာရေးကြီးက လွှတ်တော်ရုံးကို သွားပြီး အလုပ်ရှုပ်နေတုန်း… အိမ်မှာ စာရေးကြီးကတော်က မုန့်အိုးကင်းကပ် ကြော်ထားတယ်။ မုန့်နံ့က မွှေးနေတော့ စကားတောင်စားကို ခေါ်ပြီး ခိုင်းလိုက်တယ်။"),
    ("05_wife",   "wife",   "ဟဲ့… မောင်စကားတောင်စား။ လွှတ်တော်ကို မြန်မြန်သွားပြီး စာရေးကြီးကို မုန့်အိုးကင်းကပ် လာစားဖို့ သွားခေါ်ချေစမ်း။"),
    ("06_nar",    "nar",    "စကားတောင်စားလည်း လွှတ်တော်ကို ဒုန်းစိုင်းပြေးသွားတာပေါ့။ လွှတ်တော်ထဲမှာ ဝန်ကြီးတွေ၊ မင်းပရိသတ်တွေ အကုန်လုံး စုဝေးပြီး တိုင်းရေးပြည်ရာ အစည်းအဝေး လုပ်နေကြတာ။ အဲဒီအချိန်ကြီးမှာပဲ စကားတောင်စားက လွှတ်တော်တံခါးဝကနေ အသံကုန် အော်လိုက်ပါတော့တယ်။"),
    ("07_skt",    "skt",    "စာရေးတော်ကြီးမင်းရေ… မုန့်အိုးကင်းကပ် စားဖို့ ကတော်က ခေါ်နေပါတယ်ဗျို့!"),
    ("08_nar",    "nar",    "တစ်လွှတ်တော်လုံး ငြိမ်ကျသွားပြီးတော့မှ ဝါးခနဲ ပွဲကျအောင် ရယ်လိုက်ကြတာ! စာရေးကြီးမှာ ရှက်လွန်းလို့ မျက်နှာကြီး နီရဲသွားတယ်။ အပြင်ရောက်တာနဲ့ စကားတောင်စားခေါင်းကို ဒေါက်ခနဲ ခေါက်ပြီး ပြောလိုက်တယ်။"),
    ("09_scribe", "scribe", "ဟဲ့ကောင်… နောက်တစ်ခါ လူပုံအလယ်မှာ အဲဒီလို အကျယ်ကြီး မအော်ရဘူး! အနားကို ကပ်ပြီး မျက်စိမှိတ်ပြ… ဒါမှမဟုတ် တိုးတိုးလေး ပြောရတယ်ကွ!"),
    ("10_skt",    "skt",    "ဟုတ်ကဲ့ပါ သခင်… နောက်တစ်ခါ အနားကပ်ပြီး မျက်စိပဲ မှိတ်ပြပါ့မယ်!"),
    ("11_nar",    "nar",    "နောက်တစ်ရက် မွန်းလွဲပိုင်းရောက်တော့ စာရေးကြီးအိမ်မှာ မတော်တဆ မီးလောင်ပါလေရောဗျာ! မီးခိုးတွေ ထောင်းထောင်းထပြီး အိမ်မကြီးကနေ မီးလျှံတွေ တဟုန်းဟုန်း ထွက်နေပြီ။ စာရေးကြီးကတော်ခမျာ ပြာယာခတ်ပြီး စကားတောင်စားကို လှမ်းအော်ခိုင်းလိုက်တယ်။"),
    ("12_wife",   "wife",   "ဟဲ့… စကားတောင်စား။ မီးလောင်နေပြီ! အိမ်ထဲက ပေါ့တာလေးတွေ အရင်သယ်ထုတ်ဟဲ့… မြန်မြန်လုပ်!"),
    ("13_nar",    "nar",    "ကတော်က ပေါ့တာဆိုတာ ငွေထုပ်၊ ရွှေထုပ်၊ အဖိုးတန်အထည်လိပ်တွေကို ပြောတာပေါ့။ ဒါပေမဲ့ စကားတောင်စားကတော့ အိမ်ပေါ်တက်သွားပြီး ဟိုးထောင့်က ဖွဲတောင်းကြီးနှစ်တောင်းကို ကောက်မလာတယ်။ ပြီးတော့ ဖြည်းဖြည်းချင်း အေးအေးဆေးဆေး သယ်ထွက်လာပါလေရော။ ကတော်မြင်တော့ ရင်ဘတ်စည်တီးပြီး အော်တာပေါ့။"),
    ("14_wife",   "wife",   "အမလေးဟဲ့… ငွေတွေ ရွှေတွေ မသယ်ဘဲ ဘာလို့ ဖွဲတောင်းကြီးတွေ သယ်နေရတာတုံး!"),
    ("15_skt",    "skt",    "ဟုတ်ကဲ့ ကတော်… ကတော်ပဲ ပေါ့တာအရင်သယ်ဆို။ ဖွဲက ရွှေထက် အများကြီး ပေါ့တာကိုး ကတော်ရဲ့!"),
    ("16_nar",    "nar",    "ကတော်မှာ ဒေါသထွက်လွန်းလို့ စကားတောင် မထွက်နိုင်တော့ဘူး။"),
    ("17_wife",   "wife",   "သွားတော့… လွှတ်တော်ကို အမြန်ပြေးပြီး စာရေးကြီးကို အိမ်မီးလောင်နေပြီလို့ သွားခေါ်ချေ!"),
    ("18_nar",    "nar",    "စကားတောင်စားလည်း ဒုန်းစိုင်းပြေးသွားတယ်။ လွှတ်တော်ထဲရောက်တော့ အရင်တစ်ခေါက်က အကျယ်ကြီးအော်လို့ အခေါက်ခံရတာကို သတိရသွားတယ်။ ဒါကြောင့် အသံတစ်ချက်မှ မထွက်ဘဲ စာရေးကြီးအနားကို အသာလေးကပ်သွားပြီး မျက်စိမှိတ်ပြ… မျက်စိမှိတ်ပြနဲ့ လုပ်နေတော့တာပေါ့!"),
    ("19_nar",    "nar",    "တစ်နာရီကြာလည်း… မျက်စိမှိတ်ပြတုန်း။ နှစ်နာရီကြာလည်း… မျက်စိမှိတ်ပြတုန်း။ နေဝင်ခါနီး လွှတ်တော်ဆင်းမှ စာရေးကြီးက မေးလိုက်တယ်။"),
    ("20_scribe", "scribe", "ဟဲ့… မင်းတစ်နေကုန် ငါ့ကို ဘာလို့ မျက်စိမှိတ်ပြနေတာတုံး?"),
    ("21_skt",    "skt",    "အိမ်မီးလောင်နေလို့ပါ သခင်!"),
    ("22_nar",    "nar",    "စာရေးကြီးလည်း ငယ်သံပါအောင် အော်ပြီး မေးလိုက်တယ်။"),
    ("23_scribe", "scribe", "ဘယ်အချိန်ကတည်းက လောင်နေတာလဲ!"),
    ("24_skt",    "skt",    "မနက်ကတည်းကပါ သခင်!"),
    ("25_scribe", "scribe", "ဘာလို့ အစောကြီးက မပြောတာလဲကွ!"),
    ("26_skt",    "skt",    "သခင်ပဲ လူပုံအလယ်မှာ မအော်နဲ့၊ မျက်စိမှိတ်ပြဆို! အဲဒါကြောင့် တစ်နေကုန် မျက်စိမှိတ်ပြနေတာပေါ့ သခင်ရဲ့!"),
    ("27_nar",    "nar",    "အိမ်ပြန်ရောက်တော့ အိမ်တစ်ခုလုံး ပြာကျလုနီးပါး ဖြစ်နေပြီ။ စာရေးကြီးကတော်မှာ ငိုလည်းငို၊ ရယ်လည်းမရ၊ စိတ်ညစ်ပြီး သူ့ယောက်ျားကို ပြောလိုက်တယ်။"),
    ("28_wife",   "wife",   "ရှင်… ဒီလူကို အိမ်မှာ ဆက်မထားပါနဲ့တော့။ မဟုတ်ရင် ကျွန်မတို့အိမ် ဘာမှကျန်မှာ မဟုတ်တော့ဘူး!"),
    ("29_nar",    "nar",    "စာရေးကြီးလည်း နှင်ထုတ်ဖို့ ကြံပေမဲ့ စကားတောင်စားက တောင်းပန်တယ်။"),
    ("30_skt",    "skt",    "သခင်ရယ်… ကျွန်တော် နောက်နှစ်လလောက် ထပ်နေပါရစေဦး!"),
    ("31_nar",    "nar",    "ဒီလိုနဲ့ စာရေးကြီးလင်မယားလည်း “တော်တော် ကြာရင် ဘာများထပ်ဖြစ်ဦးမလဲ” လို့ တွေးပြီး ဈေးသွားခါနီး ကလေးကို ထိန်းခိုင်းထားခဲ့တယ်။ ကတော်က အထပ်ထပ် မှာခဲ့တာပေါ့။"),
    ("32_wife",   "wife",   "ဟဲ့… စကားတောင်စား။ ငါတို့ ဈေးသွားမယ်။ ကလေးကို သေချာ ကြည့်ထားနော်!"),
    ("33_nar",    "nar",    "ကတော်တို့ ထွက်သွားပြီး မကြာဘူး… ကလေးက ပုခက်ထဲကနေ လှိမ့်ပြီး ကြမ်းပြင်ပေါ် ဗုန်းခနဲ ပြုတ်ကျသွားတယ်။ စကားတောင်စားက လက်ပိုက်ပြီး ရပ်ကြည့်နေတယ်။ ကလေးက အော်ငိုပြီး အိမ်တံခါးဘက်ကို လေးဖက်ထောက် သွားတယ်။"),
    ("34_nar",    "nar",    "လှေကားထိပ်ရောက်တော့ ကလေးက လှေကားကနေ တလိမ့်လိမ့်နဲ့ ဘုန်း… ခွက်… ဒုန်း… ဆိုပြီး အောက်ထိ ပြုတ်ကျသွားပြန်ရော! ဒါပေမဲ့ စကားတောင်စားကတော့ တစ်ချက်မှ မကယ်ဘဲ လှေကားထိပ်ကနေ ငုံ့ပြီး မျက်စိမမှိတ်တမ်း ကြည့်နေတုန်းပဲ!"),
    ("35_nar",    "nar",    "ဈေးက ပြန်လာတဲ့ ကတော် မြင်တော့ မျက်လုံးပြူးပြီး အော်ငိုလိုက်တယ်။"),
    ("36_wife",   "wife",   "အလိုတော်… ကလေး ပြုတ်ကျတာကို ဘာလို့ မဆွဲဘဲ ကြည့်နေရတာတုံးဟဲ့!"),
    ("37_nar",    "nar",    "စကားတောင်စားက အေးအေးဆေးဆေး ပြန်ဖြေလိုက်တယ်။"),
    ("38_skt",    "skt",    "ဟုတ်ကဲ့ ကတော်… ကတော်ပဲ ဈေးသွားခါနီး ကလေးကို သေချာ ကြည့်ထားဆို။ အဲဒါကြောင့် ပုခက်ထဲက ကျတာရော၊ လှေကားပေါ်က တလိမ့်လိမ့်ကျတာရော… တစ်စက္ကန့်မှ မလွတ်အောင် သေချာ ကြည့်နေတာပေါ့။ ကတော်က ကောက်ခိုင်းမှ မကောက်ခိုင်းတာ!"),
    ("39_nar",    "nar",    "အဲဒီနေ့ည ရောက်တော့ စာရေးကြီးက လသာနေတာကို မြင်ပြီး ဉာဏ်ထွက်သွားတယ်။ ရေအင်တုံထဲမှာ ပေါ်နေတဲ့ လရိပ်ကို လက်ညှိုးထိုးပြပြီး စကားတောင်စားကို ခေါ်ပြောလိုက်တယ်။"),
    ("40_scribe", "scribe", "ဟဲ့… မောင်စကားတောင်စား။ မိုးပေါ်မှာ လတစ်လ၊ ရေအင်တုံထဲမှာ လတစ်လ… ပေါင်းရင် လနှစ်လ ရှိပြီ။ ကဲ… မင်းအိမ် မင်းပြန်တော့!"),
    ("41_nar",    "nar",    "စကားတောင်စားက မိုးပေါ်ကြည့်လိုက်၊ ရေထဲကြည့်လိုက်နဲ့ မျက်လုံးပြူးသွားတယ်။"),
    ("42_skt",    "skt",    "ဟုတ်ပါ့… လနှစ်လ ပြည့်သွားပြီပဲ!"),
    ("43_nar",    "nar",    "ပြီးတော့ မျက်နှာငယ်လေးနဲ့ ထပ်တောင်းဆိုသေးတယ်။"),
    ("44_skt",    "skt",    "ဒါပေမဲ့… နောက်ထပ် နှစ်လလောက် ထပ်နေပါရစေဦးလား သခင်?"),
    ("45_nar",    "nar",    "ကတော်ကတော့ လက်အုပ်ချီပြီး အော်ပြောလိုက်တော့တယ်။"),
    ("46_wife",   "wife",   "အလို မောင်မင်းကြီးသားရယ်… မောင့်ခြေဖျားကို ဦးသုံးကြိမ်ချပါရဲ့။ ကြွတော်မူပါတော့ရှင်!"),
    ("47_nar",    "nar",    "ဒီလိုနဲ့ပဲ စကားတောင်စားရဲ့ ရယ်စရာ အဖြစ်အပျက်တွေဟာ အင်းဝခေတ်ကနေ ဒီနေ့အထိ မြန်မာ့ဟာသ ပုံပြင်တွေထဲမှာ နာမည်ကြီးနေတော့တာပေါ့ဗျာ!"),
]

# Act breaks (extra breath pause)
ACT_BREAKS = {3, 10, 17, 30, 38, 46}

# ---------------------------------------------------------------------------
# 2. Build loud, energetic 47-clip audio mix + underscore + SFX
# ---------------------------------------------------------------------------
print("[1/5] Normalizing & stitching 47 Burmese voiceover clips...")
cursor = 0.35
T = []
vo_segs = []
for idx, (key, spk, txt) in enumerate(LINES):
    mp3 = f"skt_film/{key}.mp3"
    wav = f"skt_film/tmp/{key}.wav"
    cmd = [
        FFMPEG, "-y", "-i", mp3,
        "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-42dB,areverse,loudnorm=I=-14.5:TP=-1.5:LRA=9",
        "-ar", str(SR), "-ac", "1", wav
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    _, data = wavfile.read(wav)
    arr = data.astype(np.float32) / 32768.0
    dur = len(arr) / SR
    T.append({"i": idx, "key": key, "speaker": spk, "text": txt, "s": cursor, "e": cursor + dur})
    vo_segs.append((cursor, arr))
    gap = 0.55 if idx in ACT_BREAKS else 0.28
    cursor += dur + gap

TOTAL_DUR = cursor + 2.10
ns = int(math.ceil(TOTAL_DUR * SR))
vo = np.zeros(ns, dtype=np.float32)
for st, arr in vo_segs:
    i0 = int(st * SR)
    i1 = min(ns, i0 + len(arr))
    vo[i0:i1] += arr[:i1 - i0]

# Playful Burmese pentatonic saung/pattala underscore + atmospheric/comedy SFX
print("[2/5] Synthesizing Burmese pentatonic underscore & diegetic SFX...")
rng = np.random.default_rng(42)
bg = np.zeros(ns, dtype=np.float32)
PENT = [293.66, 329.63, 392.00, 440.00, 523.25, 587.33]
nt = 0.25
while nt < TOTAL_DUR - 1.5:
    freq = PENT[int(rng.integers(0, len(PENT)))]
    # slightly calmer at moonlit Act 6, bouncier elsewhere
    act6 = nt >= T[38]["s"]
    dur = 1.65 if act6 else 0.85
    i0 = int(nt * SR)
    L = min(int(dur * SR), ns - i0)
    lt = np.arange(L, dtype=np.float32) / SR
    env = np.exp(-lt * (2.6 if act6 else 4.2)) * (1.0 - np.exp(-lt * 70.0))
    tone = (np.sin(2*np.pi*freq*lt) + 0.30*np.sin(4*np.pi*freq*lt) + 0.10*np.sin(6*np.pi*freq*lt)) * env
    bg[i0:i0+L] += tone * 0.042
    nt += float(rng.choice([0.55, 0.75, 0.95] if act6 else [0.35, 0.48, 0.62]))

def add_gong(ts, amp=0.22):
    i0 = int(ts * SR); L = min(int(2.6*SR), ns - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    s = (np.sin(2*np.pi*196*lt)*0.55 + np.sin(2*np.pi*294*lt)*0.25 + np.sin(2*np.pi*392*lt)*0.12) * np.exp(-lt*1.35)
    bg[i0:i0+L] += s * amp

def add_thud(ts, f=110.0, amp=0.28):
    i0 = int(ts * SR); L = min(int(0.24*SR), ns - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    n = rng.normal(0, 1, L).astype(np.float32)
    s = (np.sin(2*np.pi*(f*np.exp(-lt*7))*lt)*0.75 + n*0.25) * np.exp(-lt*20.0)
    bg[i0:i0+L] += s * amp

def add_boing(ts, amp=0.24):
    i0 = int(ts * SR); L = min(int(0.65*SR), ns - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    f = 220 + 260*(1 - np.exp(-lt*6)) + 55*np.sin(2*np.pi*18*lt)
    bg[i0:i0+L] += np.sin(np.cumsum(2*np.pi*f/SR)) * np.exp(-lt*4.2) * amp

def add_chime(ts, f=987.77, amp=0.14):
    i0 = int(ts * SR); L = min(int(0.85*SR), ns - i0)
    if L <= 0: return
    lt = np.arange(L, dtype=np.float32) / SR
    bg[i0:i0+L] += np.sin(2*np.pi*f*lt) * np.exp(-lt*4.8) * amp

def add_fire_bed(ts, te, amp=0.055):
    i0 = int(ts * SR); i1 = min(ns, int(te * SR))
    if i1 <= i0: return
    L = i1 - i0
    noise = rng.normal(0, 1, L).astype(np.float32)
    # Soft low-pass crackle
    smooth = np.convolve(noise, np.ones(18)/18, mode="same")
    pops = (rng.random(L) > 0.9992).astype(np.float32) * rng.uniform(0.6, 1.4, L).astype(np.float32)
    env = np.minimum(1.0, np.arange(L)/(SR*1.2)) * np.minimum(1.0, np.arange(L)[::-1]/(SR*1.2))
    bg[i0:i1] += (smooth * 0.55 + pops * 0.9) * env * amp

add_gong(0.05, 0.24)
add_thud(T[7]["s"] + 4.3, 180.0, 0.30)               # head bonk!
add_fire_bed(T[10]["s"] + 1.0, T[17]["s"] + 0.5)     # fire crackle!
add_thud(T[32]["s"] + 3.0, 120.0, 0.30)              # cradle thud!
add_thud(T[33]["s"] + 2.2, 130.0, 0.28)              # stair bump 1
add_thud(T[33]["s"] + 2.6, 105.0, 0.30)              # stair bump 2
add_thud(T[33]["s"] + 3.0, 90.0, 0.32)               # stair bump 3
add_chime(T[39]["s"] + 1.6, 987.77, 0.14)            # moon 1
add_chime(T[39]["s"] + 3.3, 1174.66, 0.14)           # moon 2
add_boing(T[41]["s"] + 0.05, 0.25)                   # shock!
add_gong(TOTAL_DUR - 2.1, 0.26)                      # finale gong!

win = int(0.06 * SR)
vo_env = np.convolve(np.abs(vo), np.ones(win)/win, mode="same")
duck = np.where(vo_env > 0.02, 0.42, 1.0)
mix = np.clip(vo * 0.96 + bg * duck, -0.98, 0.98)
mix_wav = "skt_film/tmp/full_mix.wav"
wavfile.write(mix_wav, SR, (mix * 32767.0).astype(np.int16))
print(f"    Full audio ready: {TOTAL_DUR:.2f}s ({TOTAL_DUR/60:.2f} min) | peak={np.max(np.abs(mix)):.3f}")

# ---------------------------------------------------------------------------
# 3. HarfBuzz ASS captions, title card, time-lapse & Two Moons callouts
# ---------------------------------------------------------------------------
ass_path = "skt_film/tmp/captions_full.ass"
SPK_COL = {
    "nar":    "&H00FFFFFF",
    "skt":    "&H00B8FF9E",
    "scribe": "&H005AE0FF",
    "wife":   "&H009AA6FF",
}
def ts_ass(s):
    h = int(s // 3600); m = int((s % 3600) // 60); sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

def wrap_mm(text, max_len=56):
    if len(text) <= max_len:
        return text
    # Split cleanly near midpoint on Burmese punctuation/space
    n_lines = 2 if len(text) <= 118 else 3
    if n_lines == 2:
        mid = len(text) // 2
        for ch in ["။ ", "… ", "၊ ", " "]:
            idx = text.rfind(ch, 15, mid + 28)
            if idx != -1:
                return text[:idx+len(ch)].strip() + r"\N" + text[idx+len(ch):].strip()
        return text
    else:
        p1 = len(text) // 3
        p2 = (2 * len(text)) // 3
        i1 = text.find(" ", p1 - 10, p1 + 25)
        if i1 == -1: i1 = p1
        i2 = text.find(" ", max(i1 + 10, p2 - 10), min(len(text) - 5, p2 + 25))
        if i2 == -1: i2 = p2
        return text[:i1].strip() + r"\N" + text[i1:i2].strip() + r"\N" + text[i2:].strip()

t_m1 = T[39]["s"] + 1.55
t_m2 = T[39]["s"] + 3.25
t_m_end = T[39]["e"] + 0.15

ass = [
    "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 0", "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Cap,Noto Sans Myanmar,48,&H00FFFFFF,&H000000FF,&H00120E0A,&H96000000,1,0,0,0,100,100,0,0,1,4.8,2.2,2,80,80,44,1",
    "Style: Title,Noto Sans Myanmar,66,&H005AE0FF,&H000000FF,&H00120E0A,&H99000000,1,0,0,0,100,100,0,0,1,6.5,3.5,5,40,40,40,1",
    "Style: SubT,Noto Sans Myanmar,38,&H00FFFFFF,&H000000FF,&H00120E0A,&H99000000,1,0,0,0,100,100,0,0,1,4.5,2.5,5,40,40,40,1",
    "Style: Badge,Noto Sans Myanmar,42,&H005AE0FF,&H000000FF,&H00120E0A,&HAA000000,1,0,0,0,100,100,0,0,3,12,0,9,44,44,36,1",
    "Style: MoonTag,Noto Sans Myanmar,36,&H004CE8FF,&H000000FF,&H00100C08,&H99000000,1,0,0,0,100,100,0,0,1,4.2,1.8,5,10,10,10,1",
    "", "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    # Opening title card
    f"Dialogue: 3,{ts_ass(0.35)},{ts_ass(5.6)},Title,,0,0,0,,{{\\pos(960,410)\\fad(450,550)}}စကားတောင်စား",
    f"Dialogue: 3,{ts_ass(0.75)},{ts_ass(5.6)},SubT,,0,0,0,,{{\\pos(960,505)\\fad(450,550)}}အင်းဝခေတ် မြန်မာ့ဟာသ ပုံပြင် · Full 2D Animation",
    # Time-lapse winking badges in Act 4
    f"Dialogue: 3,{ts_ass(T[18]['s']+0.3)},{ts_ass(T[18]['s']+3.5)},Badge,,0,0,0,,{{\\fad(200,200)}}တစ်နာရီ ကြာ…",
    f"Dialogue: 3,{ts_ass(T[18]['s']+3.7)},{ts_ass(T[18]['s']+7.2)},Badge,,0,0,0,,{{\\fad(200,200)}}နှစ်နာရီ ကြာ…",
    f"Dialogue: 3,{ts_ass(T[18]['s']+7.4)},{ts_ass(T[18]['e'])},Badge,,0,0,0,,{{\\fad(200,200)}}နေဝင်ခါနီး!",
    # Two Moons labels in Act 6
    f"Dialogue: 3,{ts_ass(t_m1)},{ts_ass(t_m_end)},MoonTag,,0,0,0,,{{\\pos(845,152)\\fad(200,200)}}① မိုးပေါ်လ",
    f"Dialogue: 3,{ts_ass(t_m2)},{ts_ass(t_m_end)},MoonTag,,0,0,0,,{{\\pos(695,882)\\fad(200,200)}}② ရေအင်တုံထဲက လ",
    # Closing end credit
    f"Dialogue: 3,{ts_ass(TOTAL_DUR-2.9)},{ts_ass(TOTAL_DUR-0.1)},Title,,0,0,0,,{{\\pos(960,420)\\fad(450,350)}}THANKS TO AI GEEK",
    f"Dialogue: 3,{ts_ass(TOTAL_DUR-2.5)},{ts_ass(TOTAL_DUR-0.1)},SubT,,0,0,0,,{{\\pos(960,515)\\fad(450,350)}}စကားတောင်စား · ကြည့်ရှုအားပေးမှု ကျေးဇူးတင်ပါတယ်",
]
for seg in T:
    ass.append(f"Dialogue: 1,{ts_ass(seg['s'])},{ts_ass(seg['e']+0.10)},Cap,,0,0,0,,{{\\c{SPK_COL[seg['speaker']]}\\fad(100,100)}}{wrap_mm(seg['text'])}")

with open(ass_path, "w", encoding="utf-8") as f:
    f.write("\n".join(ass))

# ---------------------------------------------------------------------------
# 4. Load all 2D images + verified flipbook sprite cycles
# ---------------------------------------------------------------------------
print("[3/5] Loading 40 full 2D film scenes & flipbook sprite cycles...")
def load_rgba_sprite(path, target_h, tint=None):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3:
        # chroma key JPG walk frames
        b, g, r = im[:,:,0].astype(np.float32), im[:,:,1].astype(np.float32), im[:,:,2].astype(np.float32)
        ex = g - np.maximum(r, b)
        a = np.clip(1.0 - (ex - 45.0)/85.0, 0.0, 1.0)
        gc = np.minimum(g, np.maximum(r, b) + 12.0)
        bgr = np.stack([b, np.where(ex > 30, gc, g), r], axis=2)
        n, lbl, st, _ = cv2.connectedComponentsWithStats((a > 0.25).astype(np.uint8), 8)
        keep = np.zeros(a.shape, np.uint8)
        if n > 1:
            lg = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            keep[lbl == lg] = 1
        a *= keep
        ys, xs = np.where(a > 0.3)
        bgr = bgr[ys.min():ys.max()+1, xs.min():xs.max()+1]
        a = a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    else:
        bgr = im[:, :, :3].astype(np.float32)
        a = im[:, :, 3].astype(np.float32) / 255.0
    h, w = bgr.shape[:2]
    sc = target_h / float(h)
    nw = max(1, int(round(w * sc)))
    bgr = cv2.resize(bgr, (nw, target_h), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (nw, target_h), interpolation=cv2.INTER_AREA)
    if tint == "moon":
        bgr[:,:,0] = np.clip(bgr[:,:,0]*1.04 + 6, 0, 255)
        bgr[:,:,1] = np.clip(bgr[:,:,1]*0.90, 0, 255)
        bgr[:,:,2] = np.clip(bgr[:,:,2]*0.80, 0, 255)
    elif tint == "warm":
        bgr[:,:,0] = np.clip(bgr[:,:,0]*0.90, 0, 255)
        bgr[:,:,1] = np.clip(bgr[:,:,1]*0.98 + 4, 0, 255)
        bgr[:,:,2] = np.clip(bgr[:,:,2]*1.06 + 8, 0, 255)
    return bgr.astype(np.uint8), a.astype(np.float32)

# Verified sprite sequences!
RUN_SP = [load_rgba_sprite(f"skt_film/sprites/run_{i}.png", 390, "warm") for i in range(6)]
BABY_SP = [load_rgba_sprite(f"skt_film/sprites/baby_{i}.png", 265, "warm") for i in range(6)]
WALK_MOON_SP = [load_rgba_sprite(f"skt_seq/{n}", 455, "moon") for n in
                ["walk_04.jpg", "walk_06.jpg", "walk_01.jpg", "walk_05_clean.jpg", "walk_02.jpg", "walk_03.jpg"]]
WALK_BOB = [0, -8, 6, 4, -10, -4]

# Cache scenes lazily via helper
CACHE = {}
def get_scene(path):
    if path not in CACHE:
        im = cv2.imread(path)
        assert im is not None, f"Missing image: {path}"
        CACHE[path] = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return CACHE[path]

# Build master shot timeline spanning 0.0 -> TOTAL_DUR
# Format: (mode, asset_or_spec, start, end, z0, z1, px, fx, xfade)
#   mode="scene": static 2D scene with Ken Burns + optional atmospheric FX
#   mode="flip2": alternate 2 full 2D frames rapidly (e.g. f14 <-> f15 chaff walk!)
#   mode="run":   6-frame RUN cycle across f24_road_run_village.jpg
#   mode="baby":  6-frame baby tumble across f23_cradle_room_clean.jpg
#   mode="walk_moon": 6-frame walk cycle across skt_seq/bg_moon_clean.jpg
def mid(i, frac=0.5): return T[i]["s"] + (T[i]["e"] - T[i]["s"]) * frac

SHOTS = [
    # ACT 1
    ("scene", "skt_film/f01_inwa_wide.jpg",           0.0,            T[1]["s"],      1.00, 1.07,  0.00, "gold",  0.35),
    ("scene", "skt_film/f02_inwa_village.jpg",        T[1]["s"],      T[2]["s"],      1.00, 1.055, 0.02, "gold",  0.32),
    ("scene", "skt_film/f03_house_day_ext.jpg",       T[2]["s"],      T[3]["s"],      1.00, 1.06, -0.01, "none",  0.35),
    # ACT 2
    ("scene", "skt_film/f04_kitchen_steam.jpg",       T[3]["s"],      T[4]["s"],      1.00, 1.06,  0.01, "steam", 0.30),
    ("scene", "skt_film/f05_wife_call_skt.jpg",       T[4]["s"],      T[5]["s"],      1.00, 1.05,  0.00, "none",  0.22),
    ("run",   "skt_film/f24_road_run_village.jpg",    T[5]["s"],      mid(5, 0.34),   1.00, 1.03,  0.02, "dust",  0.20),
    ("scene", "skt_film/f06_hluttaw_ext.jpg",         mid(5, 0.34),   mid(5, 0.62),   1.00, 1.05,  0.00, "none",  0.24),
    ("scene", "skt_film/f07_hluttaw_inside_quiet.jpg",mid(5, 0.62),   T[6]["s"],      1.00, 1.06,  0.00, "gold",  0.24),
    ("scene", "skt_film/f08_skt_shout_court.jpg",     T[6]["s"],      T[7]["s"],      1.00, 1.06,  0.00, "shake", 0.14),
    ("scene", "skt_film/f09_court_laugh_scribe_red.jpg",T[7]["s"],    mid(7, 0.56),   1.00, 1.06,  0.00, "none",  0.22),
    ("scene", "skt_film/f10_scribe_bonk_skt.jpg",     mid(7, 0.56),   T[10]["s"],     1.00, 1.06, -0.01, "bonk",  0.18),
    # ACT 3 (Fire & Chaff Baskets!)
    ("scene", "skt_film/f11_fire_starts.jpg",         T[10]["s"],     T[11]["s"],     1.00, 1.065, 0.00, "fire",  0.30),
    ("scene", "skt_film/f12_wife_panic_fire.jpg",     T[11]["s"],     T[12]["s"],     1.00, 1.06,  0.00, "fire",  0.20),
    ("scene", "skt_film/f13_skt_nod_calm_fire.jpg",   T[12]["s"],     mid(12, 0.38),  1.00, 1.05,  0.00, "fire",  0.24),
    ("flip2", ("skt_film/f14_carry_chaff_a.jpg","skt_film/f15_carry_chaff_b.jpg"),
                                                      mid(12, 0.38),  T[13]["s"],     1.00, 1.03,  0.00, "fire",  0.20),
    ("scene", "skt_film/f16_wife_stunned_chaff.jpg",  T[13]["s"],     T[14]["s"],     1.00, 1.06,  0.00, "fire",  0.18),
    ("scene", "skt_film/f17_skt_explain_chaff.jpg",   T[14]["s"],     T[15]["s"],     1.00, 1.055, 0.00, "fire",  0.22),
    ("scene", "skt_film/f18_wife_send_hluttaw.jpg",   T[15]["s"],     T[17]["s"],     1.00, 1.06,  0.01, "fire",  0.22),
    # ACT 4 (Run -> Silent Winking -> Fire Reveal -> Charred House!)
    ("run",   "skt_film/f24_road_run_village.jpg",    T[17]["s"],     mid(17, 0.30),  1.00, 1.03,  0.02, "dust",  0.18),
    ("scene", "skt_film/f19_wink_morning.jpg",        mid(17, 0.30),  T[18]["s"],     1.00, 1.06,  0.00, "gold",  0.26),
    ("scene", "skt_film/f19_wink_morning.jpg",        T[18]["s"],     mid(18, 0.42),  1.02, 1.07,  0.00, "gold",  0.22),
    ("scene", "skt_film/f20_wink_sunset.jpg",         mid(18, 0.42),  T[20]["s"],     1.00, 1.06,  0.00, "gold",  0.65),
    ("scene", "skt_film/f21_fire_reveal_shock.jpg",   T[20]["s"],     T[26]["s"],     1.00, 1.07,  0.00, "shake2",0.16),
    ("scene", "skt_film/f22_house_charred_kickout.jpg",T[26]["s"],    T[30]["s"],     1.00, 1.06, -0.01, "ash",   0.32),
    # ACT 5 (Baby Cradle Tumble & Stairs!)
    ("scene", "skt_film/f25_cradle_watch_a.jpg",      T[30]["s"],     T[32]["s"],     1.00, 1.055, 0.00, "none",  0.30),
    ("baby",  "skt_film/f23_cradle_room_clean.jpg",   T[32]["s"],     mid(32, 0.62),  1.00, 1.03,  0.00, "none",  0.22),
    ("scene", "skt_film/f26_cradle_watch_deadpan.jpg",mid(32, 0.62),  T[33]["s"],     1.00, 1.05,  0.00, "none",  0.20),
    ("scene", "skt_film/f27_stairs_empty_watch.jpg",  T[33]["s"],     T[34]["s"],     1.00, 1.065, 0.00, "none",  0.22),
    ("scene", "skt_film/f28_wife_return_angry.jpg",   T[34]["s"],     T[36]["s"],     1.00, 1.06,  0.00, "none",  0.22),
    ("scene", "skt_film/f29_skt_proud_explanation.jpg",T[36]["s"],    T[38]["s"],     1.00, 1.06,  0.00, "none",  0.24),
    # ACT 6 (Moonlit Two Moons Finale + Walk Cycle + Golden Road Goodbye!)
    ("walk_moon", "skt_seq/bg_moon_clean.jpg",        T[38]["s"],     mid(38, 0.36),  1.00, 1.03,  0.00, "moon",  0.35),
    ("scene", "skt_seq/kf_01.jpg",                    mid(38, 0.36),  mid(38, 0.68),  1.00, 1.045, 0.00, "moon",  0.30),
    ("scene", "skt_seq/kf_02.jpg",                    mid(38, 0.68),  T[39]["s"],     1.01, 1.055,-0.01, "moon",  0.26),
    ("scene", "skt_seq/kf_03.jpg",                    T[39]["s"],     T[39]["s"]+3.1, 1.00, 1.035, 0.00, "moon",  0.24),
    ("scene", "skt_seq/kf_04.jpg",                    T[39]["s"]+3.1, T[40]["s"],     1.00, 1.035, 0.00, "moon",  0.16),
    ("scene", "skt_seq/kf_05.jpg",                    T[40]["s"],     mid(40, 0.52),  1.01, 1.06,  0.00, "moon",  0.22),
    ("scene", "skt_seq/kf_06.jpg",                    mid(40, 0.52),  T[41]["s"],     1.01, 1.07,  0.00, "moon",  0.18),
    ("scene", "skt_seq/kf_07.jpg",                    T[41]["s"],     T[42]["s"],     1.00, 1.05,  0.00, "moon",  0.15),
    ("scene", "skt_seq/kf_08.jpg",                    T[42]["s"],     T[44]["s"],     1.00, 1.055,-0.01, "moon",  0.28),
    ("scene", "skt_seq/kf_09.jpg",                    T[44]["s"],     T[45]["s"],     1.01, 1.055, 0.02, "moon",  0.22),
    ("scene", "skt_seq/kf_10.jpg",                    T[45]["s"],     T[46]["s"],     1.00, 1.06,  0.00, "moon",  0.28),
    ("scene", "skt_film/f30_village_road_sunset_finale.jpg", T[46]["s"], TOTAL_DUR+0.05, 1.05, 1.00, 0.00, "gold", 0.45),
]

# Helper transforms & atmospheric FX (fast ROI uint8 operations!)
def kb_matrix(prog, z0, z1, px=0.0, sx=0.0, sy=0.0):
    z = z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, prog))))
    cw, ch = W / z, H / z
    cx = W * 0.5 + px * W * (prog - 0.5)
    cy = H * 0.5
    x0 = max(0.0, min(W - cw, cx - cw * 0.5))
    y0 = max(0.0, min(H - ch, cy - ch * 0.5))
    return np.float32([[z, 0, -x0 * z + sx], [0, z, -y0 * z + sy]]), z

def paste_sprite(bg, sp_bgr, sp_a, cx, foot_y, flip=False):
    if flip:
        sp_bgr = cv2.flip(sp_bgr, 1); sp_a = cv2.flip(sp_a, 1)
    h, w = sp_bgr.shape[:2]
    x0, y0 = int(round(cx - w*0.5)), int(round(foot_y - h))
    # Soft grounded shadow ROI
    sy0, sy1 = max(0, int(foot_y-22)), min(H, int(foot_y+22))
    sx0, sx1 = max(0, int(cx-115)), min(W, int(cx+115))
    if sy1 > sy0 and sx1 > sx0:
        roi = bg[sy0:sy1, sx0:sx1]
        m = np.zeros((sy1-sy0, sx1-sx0), np.float32)
        cv2.ellipse(m, (int(cx-sx0), int(foot_y-sy0)), (90, 14), 0, 0, 360, 0.44, -1)
        m = cv2.GaussianBlur(m, (25, 13), 0)
        bg[sy0:sy1, sx0:sx1] = (roi.astype(np.float32) * (1.0 - m[:,:,None])).astype(np.uint8)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0+w), min(H, y0+h)
    if dx1 <= dx0 or dy1 <= dy0: return
    rx0, ry0 = dx0 - x0, dy0 - y0
    rx1, ry1 = rx0 + (dx1-dx0), ry0 + (dy1-dy0)
    dst = bg[dy0:dy1, dx0:dx1].astype(np.float32)
    src = sp_bgr[ry0:ry1, rx0:rx1].astype(np.float32)
    al = sp_a[ry0:ry1, rx0:rx1, None]
    bg[dy0:dy1, dx0:dx1] = np.clip(src*al + dst*(1.0-al), 0, 255).astype(np.uint8)

# Precomputed particles
rp = np.random.default_rng(108)
N_P = 30
PX = rp.uniform(40, W-40, N_P); PY = rp.uniform(40, H-80, N_P)
PPH = rp.uniform(0, 6.28, N_P); PSP = rp.uniform(0.7, 1.8, N_P); PR = rp.integers(2, 5, N_P)

def draw_fx(frame, fx, t):
    if fx == "fire":
        for i in range(N_P):
            mx = int((PX[i] + 35*math.sin(t*1.6 + PPH[i])) % W)
            my = int((PY[i] - (t*88*PSP[i])) % H)
            cv2.circle(frame, (mx, my), int(PR[i]), (55, 165, 255), -1, cv2.LINE_AA)
    elif fx == "gold" or fx == "moon":
        col = (195, 240, 255) if fx == "moon" else (110, 225, 255)
        for i in range(18):
            if math.sin(t*PSP[i]*2.0 + PPH[i]) < 0.0: continue
            mx = int((PX[i] + 18*math.sin(t*0.6+PPH[i])) % W)
            my = int((PY[i] - (t*12*PSP[i])) % H)
            cv2.circle(frame, (mx, my), int(PR[i]), col, -1, cv2.LINE_AA)
    elif fx == "steam":
        for i in range(10):
            prog = (t*0.45 + i*0.1) % 1.0
            sx = int(1260 + 28*math.sin(prog*6 + i))
            sy = int(680 - prog*260)
            cv2.circle(frame, (sx, sy), int(18 + prog*28), (225, 232, 238), -1, cv2.LINE_AA)
    elif fx == "ash":
        for i in range(22):
            mx = int((PX[i] + 25*math.sin(t+PPH[i])) % W)
            my = int((PY[i] + t*22*PSP[i]) % H)
            cv2.circle(frame, (mx, my), 3, (175, 175, 180), -1, cv2.LINE_AA)

def draw_moon_rings(frame, t, M, z):
    def xf(pt): return (int(round(M[0,0]*pt[0] + M[0,2])), int(round(M[1,1]*pt[1] + M[1,2])))
    if t_m1 <= t <= t_m_end:
        p = (1.0 + 0.08*math.sin((t-t_m1)*7.0)) * z
        cv2.circle(frame, xf((698, 157)), int(64*p), (90, 224, 255), 5, cv2.LINE_AA)
    if t_m2 <= t <= t_m_end:
        p = (1.0 + 0.08*math.sin((t-t_m2)*7.0)) * z
        cv2.ellipse(frame, xf((495, 876)), (int(78*p), int(36*p)), 0, 0, 360, (90, 224, 255), 5, cv2.LINE_AA)

# Precompute uint8 vignette
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dist = np.sqrt(((xx-W*0.5)/(W*0.64))**2 + ((yy-H*0.5)/(H*0.70))**2)
vig = (np.clip(1.0 - 0.24*(dist**2.2), 0.72, 1.0)*255.0).astype(np.uint8)
vig3 = cv2.merge([vig, vig, vig])

# Render frame helper
def render_shot(sh, t, fi):
    mode, asset, s0, s1, z0, z1, px, fx, _ = sh
    prog = max(0.0, min(1.0, (t - s0) / max(0.01, s1 - s0)))
    sx = sy = 0.0
    if fx == "shake" and (t - s0) < 0.7:
        amp = 14.0 * (1.0 - (t - s0)/0.7)
        sx = amp * math.sin(t * 58); sy = amp * math.cos(t * 47)
    elif fx == "shake2" and (t - s0) < 0.55:
        amp = 16.0 * (1.0 - (t - s0)/0.55)
        sx = amp * math.sin(t * 62); sy = amp * math.cos(t * 52)
    M, z = kb_matrix(prog, z0, z1, px, sx, sy)

    if mode == "scene":
        frame = cv2.warpAffine(get_scene(asset), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    elif mode == "flip2":
        # Snappy 4 FPS alternating chaff-walk flipbook pair!
        p_cur = asset[(fi // 6) % 2]
        frame = cv2.warpAffine(get_scene(p_cur), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    elif mode == "run":
        frame = cv2.warpAffine(get_scene(asset), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sp_idx = (fi // 2) % 6   # 12 FPS lively sprint!!
        fb, fa = RUN_SP[sp_idx]
        cx = -160.0 + prog * (W + 320.0)
        fy = 918.0 + (-14 if sp_idx in (1, 4) else 0)
        paste_sprite(frame, fb, fa, cx, fy)
        # Animated dust puff behind bare heels
        for k in range(3):
            dx = int(cx - 85 - k*42)
            dy = int(905 - ((fi*3 + k*11) % 35))
            if 0 < dx < W:
                cv2.circle(frame, (dx, dy), 22 - k*4, (220, 210, 190), -1, cv2.LINE_AA)
    elif mode == "baby":
        frame = cv2.warpAffine(get_scene(asset), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # 6-phase animated baby cradle-tumble somersault & waterfall crying!
        idx = min(5, int(prog * 6.0))
        fb, fa = BABY_SP[idx]
        # Arc path from cradle (540, 610) -> mid-air spin -> wooden floor (930, 880)!
        if idx <= 1:
            cx, fy = 520 + prog*180, 740
        elif idx == 2:
            cx, fy = 660 + (prog-0.33)*650, 730 + (prog-0.33)*360
        elif idx == 3:
            cx, fy = 840 + (prog-0.5)*420, 810 + (prog-0.5)*220
        else:
            cx, fy = 970, 915
        paste_sprite(frame, fb, fa, cx, fy)
    elif mode == "walk_moon":
        frame = cv2.warpAffine(get_scene(asset), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        idx = (fi // 3) % 6   # 8 FPS silky walk!
        fb, fa = WALK_MOON_SP[idx]
        cx = 560.0 + prog * 920.0
        fy = 928.0 + WALK_BOB[idx]
        paste_sprite(frame, fb, fa, cx, fy)

    draw_fx(frame, fx, t)
    if mode == "scene" and asset in ("skt_seq/kf_03.jpg", "skt_seq/kf_04.jpg"):
        draw_moon_rings(frame, t, M, z)
    return frame

# ---------------------------------------------------------------------------
# 5. Stream all frames straight into FFmpeg (fast preset + CRF 23 -> crisp & compact!)
# ---------------------------------------------------------------------------
total_frames = int(round(TOTAL_DUR * FPS))
print(f"[4/5] Rendering {total_frames} frames ({TOTAL_DUR:.2f}s / {TOTAL_DUR/60:.2f} min) -> {OUT_MP4}")

ff_cmd = [
    FFMPEG, "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}", "-pix_fmt", "bgr24", "-r", str(FPS),
    "-i", "-",
    "-i", mix_wav,
    "-vf", f"ass={ass_path}:fontsdir=work_fonts",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "1800k", "-bufsize", "3600k",
    "-pix_fmt", "yuv420p", "-threads", "0",
    "-c:a", "aac", "-b:a", "128k",
    "-movflags", "+faststart",
    "-shortest",
    OUT_MP4,
]
proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
t0 = time.time()

for fi in range(total_frames):
    t = fi / float(FPS)
    cur_i = len(SHOTS) - 1
    for si, sh in enumerate(SHOTS):
        if sh[2] <= t < sh[3]:
            cur_i = si; break
    sh = SHOTS[cur_i]
    frame = render_shot(sh, t, fi)
    xf = sh[8]
    if cur_i > 0 and (t - sh[2]) < xf:
        a = max(0.0, min(1.0, (t - sh[2]) / xf))
        prev = render_shot(SHOTS[cur_i - 1], sh[2] - 0.01, max(0, fi - 1))
        frame = cv2.addWeighted(frame, a, prev, 1.0 - a, 0)

    # Subtle cinema vignette + fade-in/fade-out
    frame = cv2.multiply(frame, vig3, scale=1.0/255.0)
    if t < 0.6:
        frame = (frame.astype(np.float32) * (t/0.6)).astype(np.uint8)
    elif t > TOTAL_DUR - 0.9:
        frame = (frame.astype(np.float32) * max(0.0, (TOTAL_DUR - t)/0.9)).astype(np.uint8)

    proc.stdin.write(frame.tobytes())
    if fi % 600 == 0 and fi > 0:
        print(f"    {fi}/{total_frames} ({100*fi/total_frames:.1f}%) in {time.time()-t0:.1f}s", flush=True)

proc.stdin.close()
ret = proc.wait()
assert ret == 0, f"FFmpeg failed with {ret}"
print(f"[5/5] DONE in {time.time()-t0:.1f}s! -> {OUT_MP4}")

# Build 9-frame captioned QA contact sheet directly from the final rendered MP4!
qa_ts = [3.0, T[5]["s"]+1.5, T[6]["s"]+1.0, mid(12, 0.55), T[18]["s"]+8.0, T[20]["s"]+0.6, T[32]["s"]+4.5, T[39]["s"]+4.5, TOTAL_DUR-10.0]
tiles = []
for qt in qa_ts:
    outj = f"skt_film/tmp/qa_{int(qt*10)}.jpg"
    subprocess.run([FFMPEG, "-y", "-ss", f"{qt:.2f}", "-i", OUT_MP4, "-frames:v", "1", "-q:v", "2", outj],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    im = cv2.resize(cv2.imread(outj), (640, 360))
    cv2.putText(im, f"{qt:.1f}s", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,225,100), 2, cv2.LINE_AA)
    tiles.append(im)
sheet = np.vstack([np.hstack(tiles[i*3:(i+1)*3]) for i in range(3)])
cv2.imwrite("skt_film/QA_9frame_full_2dfilm.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("Saved skt_film/QA_9frame_full_2dfilm.jpg")
