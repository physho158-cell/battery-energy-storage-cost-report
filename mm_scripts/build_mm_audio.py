import os, json, subprocess
import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, lfilter

SR = 44100
FFMPEG = ".venv/bin/ffmpeg"

# (filename, speaker, gap_before_sec, caption_chunks_for_line)
LINES = [
    ("01_nar.mp3",    "nar",    0.15, ["၁၇၉၀ ပြည့်လွန်နှစ်များ", "အမရပူရ ရွှေနန်းတော်ကြီးမှာပါ!"]),
    ("02_nar.mp3",    "nar",    0.20, ["ဘုရင်ကြီး ပျင်းလွန်းလို့", "ရွှေပလ္လင်ပေါ်မှာ သမ်းနေခဲ့တယ်!"]),
    ("03_nar.mp3",    "nar",    0.20, ["ထူးထူးဆန်းဆန်း အမိန့်ကြီးတစ်ခု", "အော်ထုတ်လိုက်တယ်!"]),
    ("04_king.mp3",   "king",   0.26, ["“နားထောင်ကြစမ်း!”", "“အကောင်းဆုံး လိမ်ပြောတဲ့သူ”", "“ငွေထုပ်ကြီး ပေးမယ်!”"]),
    ("05_nar.mp3",    "nar",    0.24, ["အမရပူရ တစ်မြို့လုံးက", "နန်းတော်ကို ပြေးဝင်လာကြတယ်!"]),
    ("06_nar.mp3",    "nar",    0.20, ["“ဧရာဝတီမြစ်ထဲမှာ”", "“နဂါးငါးကြီး ဖမ်းမိတယ်!”"]),
    ("07_nar.mp3",    "nar",    0.22, ["ဘုရင်ကြီးကတော့ ခေါင်းခါပြီး", "တစ်ယောက်မှ မယုံဘူး!"]),
    ("08_king.mp3",   "king",   0.20, ["“မဟုတ်သေးဘူး!”", "“ဒီလောက်နဲ့ မရဘူး!”"]),
    ("09_nar.mp3",    "nar",    0.28, ["အဲဒီအချိန်မှာ ပညာရှိ ဦးပေါ်ဦး", "ငြိမ်ငြိမ်လေး ဝင်လာတယ်!"]),
    ("10_nar.mp3",    "nar",    0.18, ["ပေရွက်စာချုပ်ဟောင်းကြီး", "တစ်စောင် ကိုင်ထားတယ်!"]),
    ("11_upawoo.mp3", "upawoo", 0.30, ["“အရှင်မင်းကြီး!”", "“ခမည်းတော် ချေးထားတဲ့”", "“ငွေသုံးထောင် ပြန်ပေးပါ!”"]),
    ("12_nar.mp3",    "nar",    0.22, ["ဘုရင်ကြီး မျက်လုံးပြူးပြီး", "အကြီးအကျယ် အံ့ဩသွားတယ်!"]),
    ("13_king.mp3",   "king",   0.22, ["“ဟေ့! ငါ့ခမည်းတော်”", "“ဘယ်တုန်းကမှ မချေးဖူးဘူး!”"]),
    ("14_nar.mp3",    "nar",    0.24, ["ဦးပေါ်ဦး ပြုံးပြီး", "အကြပ်ရိုက်အောင် ပြောလိုက်တယ်!"]),
    ("15_nar.mp3",    "nar",    0.20, ["အမှန်ဆို ငွေသုံးထောင် ပေးရမယ်!", "အလိမ်ဆိုလည်း ဆုငွေ ပေးရမယ်!"]),
    ("16_nar.mp3",    "nar",    0.22, ["မှူးမတ်တွေ အားလုံး ရယ်ကြတာ", "နန်းတော်ကြီးတောင် တုန်သွားတယ်!"]),
    ("17_nar.mp3",    "nar",    0.22, ["နောက်ဆုံးတော့ ဘုရင်ကြီးလည်း", "ငွေထုပ်ကြီး ထုတ်ပေးလိုက်ရတယ်!"]),
    ("18_upawoo.mp3", "upawoo", 0.52, ["“အမှန်ပြောရင် ခက်တယ်…”", "“ဦးပေါ်ဦးလို လိမ်မှ ရတာ!”"]),
]

def load_trim_norm_mp3(path):
    tmp = path.replace(".mp3", "_tmp.wav")
    subprocess.run([
        FFMPEG, "-y", "-i", path,
        "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_silence=0.08:start_threshold=-42dB,areverse,loudnorm=I=-14.5:TP=-1.0:LRA=9",
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sr_r, data = wavfile.read(tmp)
    os.remove(tmp)
    return data.astype(np.float32) / 32768.0

vo_parts = []
timeline = []
cur_t = 0.0

for fname, speaker, gap_b, caps in LINES:
    if gap_b > 0:
        vo_parts.append(np.zeros(int(gap_b * SR), dtype=np.float32))
        cur_t += gap_b
    wav = load_trim_norm_mp3(os.path.join("mm_audio", fname))
    dur = len(wav) / SR
    timeline.append({
        "id": fname.replace(".mp3", ""),
        "speaker": speaker,
        "start": round(cur_t, 3),
        "end": round(cur_t + dur, 3),
        "dur": round(dur, 3),
        "captions": caps,
    })
    vo_parts.append(wav)
    cur_t += dur
    print(f"{fname:14s} [{speaker:6s}] {timeline[-1]['start']:6.2f}s -> {timeline[-1]['end']:6.2f}s  ({dur:.2f}s)")

# Add 0.85s tail hold after final punchline for closing gong decay!
vo_parts.append(np.zeros(int(0.85 * SR), dtype=np.float32))
vo = np.concatenate(vo_parts)
N = len(vo)
DUR = N / SR
print(f"TOTAL DURATION: {DUR:.3f}s ({N} samples)")

wavfile.write("mm_audio/vo_master.wav", SR, (np.clip(vo, -1.0, 1.0) * 32767).astype(np.int16))
with open("mm_audio/timeline.json", "w", encoding="utf-8") as f:
    json.dump({"duration": DUR, "lines": timeline}, f, ensure_ascii=False, indent=2)

# --- Synthesize playful energetic Burmese pentatonic underscore (pattala xylophone + soft hand drum) ---
def bp(sig, lo, hi, order=3):
    b, a = butter(order, [lo/(SR/2), min(0.98, hi/(SR/2))], btype="band")
    return lfilter(b, a, sig)

def lp(sig, cutoff, order=3):
    b, a = butter(order, min(0.98, cutoff/(SR/2)), btype="low")
    return lfilter(b, a, sig)

def add_sfx(buf, t_sec, clip, gain=1.0):
    i0 = int(t_sec * SR)
    if i0 >= len(buf) or i0 < 0:
        return
    i1 = min(len(buf), i0 + len(clip))
    buf[i0:i1] += clip[:i1-i0] * gain

rng = np.random.default_rng(1790)
music = np.zeros(N, dtype=np.float32)

# Bright C-major/D-pentatonic Burmese pattala motif
scale_hz = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]
pattern = [0, 2, 3, 4, 3, 2, 1, 3, 0, 2, 4, 5, 4, 3, 2, 1]
step_s = 60.0 / 128.0 / 2.0  # bouncy 128 BPM eighth notes
t = 0.0
k = 0
stop_music_t = timeline[-1]["start"] - 0.35

while t < stop_music_t:
    f = scale_hz[pattern[k % len(pattern)]]
    # Wooden pattala bar strike
    ln = int(0.18 * SR)
    tt = np.arange(ln) / SR
    bar = (np.sin(2*np.pi*f*tt) + 0.42*np.sin(2*np.pi*f*2.98*tt)*np.exp(-tt*28)) * np.exp(-tt * 18.0)
    add_sfx(music, t, bar, gain=0.14 if k % 2 == 0 else 0.08)
    # Soft Burmese pat-waing/byat hand-drum tap every 2 steps
    if k % 2 == 0:
        dl = int(0.12 * SR)
        dt = np.arange(dl) / SR
        df = 120.0 if (k % 4 == 0) else 195.0
        dr = np.sin(2*np.pi*(df * np.exp(-dt*14))*dt) * np.exp(-dt * 22.0)
        add_sfx(music, t, dr, gain=0.16)
    if k % 8 == 6:
        # Tiny brass si cymbal ping
        cl = int(0.16 * SR)
        ct = np.arange(cl) / SR
        cy = (np.sin(2*np.pi*2800*ct) + 0.5*np.sin(2*np.pi*4180*ct)) * np.exp(-ct * 26.0)
        add_sfx(music, t, cy, gain=0.045)
    t += step_s
    k += 1

# Smooth fade before closing punchline
f0 = int(max(0, stop_music_t - 0.5) * SR)
f1 = int(stop_music_t * SR)
if f1 > f0:
    music[f0:f1] *= np.linspace(1.0, 0.0, f1 - f0)
music[f1:] = 0.0

# --- Selective Diegetic SFX ---
sfx = np.zeros(N, dtype=np.float32)

def make_gong(freq=135.0, dur=1.45):
    ln = int(dur * SR)
    tt = np.arange(ln) / SR
    g = (np.sin(2*np.pi*freq*tt) + 0.55*np.sin(2*np.pi*freq*1.49*tt) +
         0.32*np.sin(2*np.pi*freq*2.11*tt) + 0.18*np.sin(2*np.pi*freq*3.04*tt))
    env = np.minimum(1.0, tt/0.015) * np.exp(-tt * 2.1)
    return lp(g * env, 1800).astype(np.float32)

def make_whoosh(dur=0.25):
    ln = int(dur * SR)
    tt = np.arange(ln) / SR
    return (bp(rng.standard_normal(ln), 350, 2400) * (np.sin(np.pi * tt/dur) ** 1.4)).astype(np.float32)

def make_pin_drop():
    ln = int(0.20 * SR)
    tt = np.arange(ln) / SR
    return (np.sin(2*np.pi*(260*np.exp(-tt*28))*tt)*np.exp(-tt*30) + 0.45*np.sin(2*np.pi*1650*tt)*np.exp(-tt*70)).astype(np.float32)

def make_splash():
    ln = int(0.55 * SR)
    tt = np.arange(ln) / SR
    return (bp(rng.standard_normal(ln), 400, 4200) * np.exp(-tt * 6.5)).astype(np.float32)

def make_scroll_rustle():
    ln = int(0.32 * SR)
    tt = np.arange(ln) / SR
    return (bp(rng.standard_normal(ln), 1400, 5200) * (np.sin(np.pi*tt/0.32)**1.2)).astype(np.float32)

def make_boing():
    ln = int(0.42 * SR)
    tt = np.arange(ln) / SR
    freqs = 220 + 180 * np.sin(2*np.pi*8.0*tt) * np.exp(-tt*4.0)
    phase = 2*np.pi*np.cumsum(freqs)/SR
    return (np.sin(phase) * np.exp(-tt * 4.5)).astype(np.float32)

def make_coins():
    tot = int(0.85 * SR)
    out = np.zeros(tot, dtype=np.float32)
    for _ in range(14):
        dt = rng.uniform(0, 0.55)
        f = rng.uniform(3200, 5800)
        ln = int(0.18 * SR)
        tt = np.arange(ln) / SR
        c = (np.sin(2*np.pi*f*tt) + 0.5*np.sin(2*np.pi*f*1.41*tt)) * np.exp(-tt * 28.0)
        add_sfx(out, dt, c, gain=rng.uniform(0.18, 0.36))
    return out

def make_woodblock(f=620):
    ln = int(0.11 * SR)
    tt = np.arange(ln) / SR
    return ((np.sin(2*np.pi*f*tt) + 0.4*np.sin(2*np.pi*f*1.9*tt)) * np.exp(-tt * 42.0)).astype(np.float32)

by_id = {x["id"]: x for x in timeline}
add_sfx(sfx, 0.02, make_gong(130.0, 1.4), gain=0.48)                        # Royal palace opening gong!
add_sfx(sfx, by_id["03_nar"]["start"] + 0.05, make_woodblock(540), 0.35)
add_sfx(sfx, by_id["04_king"]["start"] - 0.08, make_gong(175.0, 0.9), 0.52) # King decree gong!
add_sfx(sfx, by_id["05_nar"]["start"] + 0.15, make_pin_drop(), 0.55)        # Map pin drop!
add_sfx(sfx, by_id["05_nar"]["start"] + 0.55, make_whoosh(0.24), 0.28)
add_sfx(sfx, by_id["06_nar"]["start"] + 0.30, make_splash(), 0.45)          # Giant dragon fish splash!
add_sfx(sfx, by_id["08_king"]["start"] - 0.04, make_woodblock(340), 0.48)   # King rejects!
add_sfx(sfx, by_id["09_nar"]["start"] + 0.05, make_whoosh(0.28), 0.28)      # U Paw Oo enters!
add_sfx(sfx, by_id["10_nar"]["start"] + 0.20, make_scroll_rustle(), 0.48)   # Palm-leaf scroll unroll!
add_sfx(sfx, by_id["11_upawoo"]["start"] - 0.05, make_woodblock(760), 0.36) # U Paw Oo punch!
add_sfx(sfx, by_id["12_nar"]["start"] + 0.08, make_boing(), 0.45)           # King shocked!
add_sfx(sfx, by_id["15_nar"]["start"] + 0.10, make_woodblock(600), 0.38)    # Checkmate choice A
add_sfx(sfx, by_id["15_nar"]["start"] + 2.15, make_woodblock(780), 0.38)    # Checkmate choice B
add_sfx(sfx, by_id["16_nar"]["start"] + 0.15, make_gong(195.0, 0.7), 0.32)  # Court laughs!
add_sfx(sfx, by_id["17_nar"]["start"] + 0.45, make_coins(), 0.58)           # Silver coins overflow!
add_sfx(sfx, by_id["18_upawoo"]["end"] + 0.02, make_gong(146.8, 0.85), 0.55)# Closing royal sting!

# Mix loudly & energetically: VO dominates cleanly + bouncy pattala + crisp SFX
mix = vo * 0.94 + music * 0.19 + sfx * 0.50
peak = np.max(np.abs(mix))
if peak > 0.95:
    mix = np.tanh(mix / peak * 1.12) * 0.94

wavfile.write("mm_audio/final_mix.wav", SR, (np.clip(mix, -1.0, 1.0) * 32767).astype(np.int16))
print(f"FINAL MIX OK: peak={np.max(np.abs(mix)):.3f}, rms={np.sqrt(np.mean(mix**2)):.3f}, dur={DUR:.2f}s")
