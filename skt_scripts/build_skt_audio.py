import os, json, math, subprocess
import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, filtfilt

FFMPEG = ".venv/bin/ffmpeg"
SR = 44100
os.makedirs("skt_audio", exist_ok=True)

# 100% VERBATIM user script split into our 47 exact synthesized clips!
# (id, speaker, gap_after_sec, captions_list)
SCRIPT_META = [
    ("01_nar",    "nar",    0.35, ["အင်းဝခေတ်… မြန်မာ့သမိုင်းထဲမှာ", "စကားကို ကပ်ကပ်သတ်သတ် အတိအကျဆုံး ပြောတတ်တဲ့သူ", "သူ့နာမည်က — စကားတောင်စား!"]),
    ("02_nar",    "nar",    0.30, ["ပခန်းသား ငလက်တိုနဲ့ ချည်ပါသား ငညိုတို့ထက်တောင်", "စကားအရာမှာ ကျော်ကြားလွန်းလို့", "ဘုရင့်ထံပါး အမတ်ကြီးအဖြစ် ခန့်အပ်ခံခဲ့ရသူပါ။"]),
    ("03_nar",    "nar",    0.55, ["ဒါပေမဲ့ ပညာရှိအမတ် မဖြစ်ခင်က", "စာရေးကြီးတစ်ယောက်အိမ်မှာ ခိုင်းစေဖို့ ခေါ်ထားတုန်းက…", "တစ်အိမ်လုံး ခေါင်းကိုက် မူးလဲလုနီးပါး ဖြစ်ခဲ့ရပါတယ်။"]),
    ("04_nar",    "nar",    0.25, ["တစ်နေ့တော့ စာရေးကြီးကတော်က", "မုန့်အိုးကင်းကပ် လုပ်စားနေတယ်။", "ယောက်ျား စာရေးကြီးကို နန်းတော်ကနေ မြန်မြန်သွားခေါ်ဖို့ ခိုင်းလိုက်တယ်။"]),
    ("05_wife",   "wife",   0.30, ["“မောင်စကားတောင်စားရေ… နန်းတော်ထဲက စာရေးကြီးကို", "အိမ်ပြန်ခေါ်ပေးစမ်းပါ။ မုန့်အိုးကင်းကပ် စားရအောင်လို့ ပြောလိုက်။”"]),
    ("06_nar",    "nar",    0.25, ["စကားတောင်စားက ခေါင်းတဆတ်ဆတ်ညိတ်ပြီး", "နန်းတော်ဆီကို ဒုန်းစိုင်းပြေးသွားတယ်။", "လွှတ်တော်ပေါ်တက်ပြီး နန်းတွင်းပရိသတ်အလယ် အသံကုန် ဟစ်အော်လိုက်တော့တယ်။"]),
    ("07_skt",    "skt",    0.38, ["“စာရေးတော်ကြီးမင်းရေ… စာရေးကြီးကတော်က", "မုန့်အိုးကင်းကပ် စားရအောင် မြန်မြန်လာပါတဲ့ဗျို့!”"]),
    ("08_nar",    "nar",    0.28, ["တစ်လွှတ်တော်လုံး ငြိမ်ကျပြီးမှ ဝိုင်းအော်ရယ်ပစ်လိုက်ကြတယ်။", "စာရေးကြီး အရှက်ကွဲပြီး လူရှင်းတဲ့နေရာ ဆွဲခေါ်ကာ", "စကားတောင်စားရဲ့ ထိပ်ကို တစ်ချက်ပုတ်လိုက်တယ်။"]),
    ("09_scribe", "scribe", 0.28, ["“ဟဲ့ကောင်… နောက်တစ်ခါ လူပရိသတ်ရှေ့မှာ အော်ဟစ်ပြီး မခေါ်နဲ့ကွ။", "အရေးကြီးရင် မျက်ရိပ်မျက်ခြေ မျက်စပစ်ပြီးပဲ ခေါ်ရမယ်၊ ကြားလား?”"]),
    ("10_skt",    "skt",    0.60, ["“ဟုတ်ကဲ့ပါ သခင်… နောက်ဆိုရင် မျက်စပစ်ပြီးပဲ ခေါ်ပါ့မယ်။”"]),
    ("11_nar",    "nar",    0.25, ["အဲဒီလို ကတိပေးပြီး သိပ်မကြာခင်ပဲ။", "နေ့လယ်ခင်းတစ်ခုမှာ အိမ်နားလေးတင် မီးအကြီးအကျယ် လောင်ပါတော့တယ်။", "စာရေးကြီးကတော်က ကြောက်လန့်တကြား အော်ခိုင်းတယ်။"]),
    ("12_wife",   "wife",   0.26, ["“မောင်စကားတောင်စားရေ…", "အိမ်ထဲက ပေါ့ပေါ့ပါးပါး ပစ္စည်းတွေကိုသာ အပြင်မြန်မြန် သယ်ထုတ်ဟေ့!”"]),
    ("13_nar",    "nar",    0.26, ["ကတော်ကတော့ ရွှေတွေ၊ ငွေတွေကို ယူစေချင်တာပါ။", "ဒါပေမဲ့ စကားတောင်စားက အိမ်အောက်ဆင်းပြီး", "ဟောင်းနွမ်းနေတဲ့ ဖွဲတောင်းကြီးတွေကို ထမ်းသယ်ထုတ်နေတယ်။"]),
    ("14_wife",   "wife",   0.26, ["“ဟဲ့… ပေါ့ပေါ့ပါးပါးကို သယ်ပါဆိုတာကို", "ဘာလို့ အဲဒီဖွဲတောင်းကြီးတွေကို သယ်နေရတာလဲ?”"]),
    ("15_skt",    "skt",    0.28, ["“ရွှေတွေ ငွေတွေက လေးတယ်လေ ကတော်။", "ဒီဖွဲတောင်းတွေက အပေါ့ဆုံးမို့ သယ်နေတာပါ။”"]),
    ("16_nar",    "nar",    0.22, ["ကတော်မှာ စိတ်ဆိုးလွန်းလို့ အသံတောင် တုန်သွားတယ်။"]),
    ("17_wife",   "wife",   0.35, ["“တော်ပြီ… မင်း မသယ်နဲ့တော့!", "နန်းတော်က စာရေးကြီးကိုသာ မြန်မြန်သွားခေါ်ပေးစမ်း!”"]),
    ("18_nar",    "nar",    0.35, ["စကားတောင်စားလည်း နန်းတော်ကို အပြေးအလွှား ရောက်သွားတယ်။", "ဒီတစ်ခါတော့ သူ အသံတစ်ချက်မှ မထွက်ဘူး။", "လှေကားထိပ်မှာထိုင်ပြီး မျက်လုံးတစ်ဖက် တဖျတ်ဖျတ် မျက်စပစ်ပြနေတော့တယ်။"]),
    ("19_nar",    "nar",    0.32, ["တစ်နာရီကြာတယ်… နှစ်နာရီကြာတယ်…", "နေဝင်ခါနီးအထိ မျက်ခုံးလှုပ် မျက်စပစ်နေတုန်းပဲ။", "ညနေရောက်မှ စာရေးကြီး တွေ့သွားတယ်။"]),
    ("20_scribe", "scribe", 0.25, ["“ဟဲ့… မောင်မင်း ဒီမှာထိုင်ပြီး မျက်ခုံးကြီး ဘာလို့ လှုပ်နေရတာလဲ?”"]),
    ("21_skt",    "skt",    0.25, ["“အိမ်နားမှာ မီးလောင်နေပါတယ် သခင်။”"]),
    ("22_nar",    "nar",    0.22, ["စာရေးကြီး အပြင်ကြည့်လိုက်တော့ မီးခိုးတောင် မတွေ့ရဘူး။"]),
    ("23_scribe", "scribe", 0.22, ["“ဟဲ့… ဘယ်တုန်းက လောင်တာလဲ?”"]),
    ("24_skt",    "skt",    0.24, ["“နေ့လယ်ကတည်းကပါ သခင်။”"]),
    ("25_scribe", "scribe", 0.24, ["“မင်းရောက်နေတာ ဘယ်လောက်ကြာပြီလဲ?”"]),
    ("26_skt",    "skt",    0.35, ["“နေ့လယ်ကတည်းကပါ။ သခင်က မျက်စနဲ့ပဲ ခေါ်ရမယ်ဆိုလို့", "နေ့လယ်ကတည်းက ထိုင်ပြီး မျက်စပစ်ခေါ်နေတာပါ။”"]),
    ("27_nar",    "nar",    0.28, ["စာရေးကြီး အိမ်ပြေးပြန်တော့ မီးက ငြိမ်းပြီးသွားပါပြီ။", "ကတော်က ဒေါသပေါက်ကွဲပြီး နှင်ထုတ်တော့တယ်။"]),
    ("28_wife",   "wife",   0.26, ["“အိမ်မှာ အရေးကြောင်းရှိလည်း အသုံးမကျ၊ စကားကလည်း ကတ်လွန်းတယ်!", "မင်း ဒီနေ့ပဲ အိမ်ပေါ်က ဆင်းသွားတော့!”"]),
    ("29_nar",    "nar",    0.22, ["ဒါပေမဲ့ စကားတောင်စားက ခေါင်းမာမာနဲ့ ပြန်ပြောတယ်။"]),
    ("30_skt",    "skt",    0.45, ["“လနှစ်လ မြင်မှပဲ သွားပါ့မယ် ကတော်။”"]),
    ("31_nar",    "nar",    0.30, ["အဲဒီလိုပြောပြီး အိမ်ပေါ်မှာ အေးအေးဆေးဆေး ဆက်နေနေတော့တာပဲ။", "နောက်တစ်နေ့ ဈေးသွားခါနီး ကတော်က ကလေးကို ပုခက်ထဲသိပ် မှာခဲ့တယ်။"]),
    ("32_wife",   "wife",   0.30, ["“မောင်စကားတောင်စားရေ… ငါ ဈေးသွားလိုက်ဦးမယ်။", "ကလေးကို သေသေချာချာ ကြည့်ရစ်ပါ။”"]),
    ("33_nar",    "nar",    0.30, ["ကတော် ထွက်သွားပြီး ခဏအကြာမှာပဲ ကလေးက နိုးလာတယ်။", "ငိုရင်းနဲ့ ပုခက်ပေါ်ကနေ ဗုန်းခနဲ လိမ့်ကျသွားတယ်။", "စကားတောင်စားက လက်ပိုက်ပြီး သေသေချာချာ ထိုင်ကြည့်နေတယ်။"]),
    ("34_nar",    "nar",    0.32, ["နောက်တော့ ကလေးက လေးဖက်ထောက် သွားရင်း", "လှေကားပေါက်ဝကနေ ဒလိမ့်ဒလိမ့် လိမ့်ကျသွားပြန်တယ်။", "စကားတောင်စားက မျက်တောင်တောင် မခတ်ဘဲ ရပ်ကြည့်နေတယ်။"]),
    ("35_nar",    "nar",    0.24, ["ကတော် ဈေးက ပြန်ရောက်လာတော့ ကလေးက ထိပ်ပေါက် ငိုယိုနေတာမြင်လို့", "ရင်ဘတ်ကိုတီးပြီး အော်ငေါက်တယ်။"]),
    ("36_wife",   "wife",   0.26, ["“ကလေးကို ကြည့်ရစ်ပါလို့ မှာထားတာကို မင်း မကြည့်လို့ ဒီလိုဖြစ်ရတာလား!”"]),
    ("37_nar",    "nar",    0.22, ["စကားတောင်စားက မျက်နှာတည်တည်နဲ့ ရှင်းပြတယ်။"]),
    ("38_skt",    "skt",    0.55, ["“ရွှေကြက်ယက်ဘုရား စူးရပါစေရဲ့ ကတော်။ ကျွန်တော် တစ်ချိန်လုံး ကြည့်နေပါတယ်။", "ပထမ ပုခက်ပေါ်က ကျတယ်။ ပြီးတော့ လှေကားကနေ ဒလိမ့်ဒလိမ့် ကျသွားတယ်။", "ကျွန်တော်လည်း မှာထားတဲ့အတိုင်း စေ့စေ့စပ်စပ်ပဲ ကြည့်နေပါတယ်!”"]),
    ("39_nar",    "nar",    0.30, ["အဲဒီနေ့ည ရောက်တော့ စာရေးကြီးက လသာနေတာမြင်ပြီး ဉာဏ်ထွက်သွားတယ်။", "ရေအင်တုံထဲက လရိပ်ကို လက်ညှိုးထိုးပြပြီး ခေါ်ပြောလိုက်တယ်။"]),
    ("40_scribe", "scribe", 0.30, ["“ဟဲ့… မောင်စကားတောင်စား။ မိုးပေါ်မှာ လတစ်လ၊ ရေအင်တုံထဲမှာ လတစ်လ…", "ပေါင်းရင် လနှစ်လ ရှိပြီ။ ကဲ… မင်းအိမ် မင်းပြန်တော့!”"]),
    ("41_nar",    "nar",    0.22, ["စကားတောင်စားက မိုးပေါ်ကြည့်လိုက်၊ ရေထဲကြည့်လိုက်နဲ့ မျက်လုံးပြူးသွားတယ်။"]),
    ("42_skt",    "skt",    0.28, ["“ဟုတ်ပါ့… လနှစ်လ ပြည့်သွားပြီပဲ!”"]),
    ("43_nar",    "nar",    0.22, ["ပြီးတော့ မျက်နှာငယ်လေးနဲ့ ထပ်တောင်းဆိုသေးတယ်။"]),
    ("44_skt",    "skt",    0.30, ["“ဒါပေမဲ့… နောက်ထပ် နှစ်လလောက် ထပ်နေပါရစေဦးလား သခင်?”"]),
    ("45_nar",    "nar",    0.22, ["ကတော်ကတော့ လက်အုပ်ချီပြီး အော်ပြောလိုက်တော့တယ်။"]),
    ("46_wife",   "wife",   0.50, ["“အလို မောင်မင်းကြီးသားရယ်… မောင့်ခြေဖျားကို ဦးသုံးကြိမ်ချပါရဲ့။", "ကြွတော်မူပါတော့ရှင်!”"]),
    ("47_nar",    "nar",    1.10, ["အဲဒီနေ့ကစပြီး စကားတောင်စားဟာ သူ့အိမ်သူ ပြန်သွားခဲ့ပေမဲ့…", "မြန်မာလူမျိုးတွေကြားမှာတော့ စကားကို ကပ်ပဲ့တိကျလွန်းရင်", "“စကားတောင်စား” လို့ အခုထိ တင်စားခေါ်ဝေါ်နေကြဆဲပါပဲ။"]),
]

def load_trim_norm(mp3_path):
    tmp_wav = mp3_path + ".tmp.wav"
    # Active broadcast loudness normalization (-14.5 LUFS) + slight clean high-pass
    subprocess.run([
        FFMPEG, "-y", "-i", mp3_path,
        "-af", "highpass=f=75,loudnorm=I=-14.5:TP=-1.5:LRA=9,aresample=44100",
        "-ac", "1", tmp_wav
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sr, data = wavfile.read(tmp_wav)
    os.remove(tmp_wav)
    x = data.astype(np.float32) / 32768.0
    # Trim dead leading/trailing silence (<0.012 RMS)
    win = int(0.02 * SR)
    abs_x = np.abs(x)
    idx = np.where(abs_x > 0.012)[0]
    if len(idx) > 0:
        i0 = max(0, idx[0] - int(0.03 * SR))
        i1 = min(len(x), idx[-1] + int(0.05 * SR))
        x = x[i0:i1]
    return x

segs = []
timeline = []
cur_t = 0.25  # tiny opening breath
segs.append(np.zeros(int(cur_t * SR), dtype=np.float32))

for cid, spk, gap, caps in SCRIPT_META:
    mp3 = f"skt_audio/{cid}.mp3"
    x = load_trim_norm(mp3)
    dur = len(x) / SR
    st = cur_t
    en = cur_t + dur
    segs.append(x)
    segs.append(np.zeros(int(gap * SR), dtype=np.float32))
    timeline.append({
        "id": cid, "speaker": spk, "start": round(st, 3),
        "end": round(en, 3), "dur": round(dur, 3), "captions": caps
    })
    cur_t = en + gap
    print(f"{cid:10s} [{spk:6s}] {st:6.2f}s -> {en:6.2f}s  ({dur:5.2f}s)")

vo = np.concatenate(segs)
total_dur = len(vo) / SR
wavfile.write("skt_audio/vo_master.wav", SR, np.clip(vo * 32767.0, -32768, 32767).astype(np.int16))
print(f"TOTAL DURATION: {total_dur:.3f}s ({total_dur/60:.2f} min)")

with open("skt_audio/timeline.json", "w", encoding="utf-8") as f:
    json.dump({"duration": round(total_dur, 3), "lines": timeline}, f, ensure_ascii=False, indent=2)

# --- Synthesize playful Burmese pentatonic pattala/saung underscore + selective diegetic SFX ---
N = len(vo)
t_arr = np.arange(N, dtype=np.float32) / SR
music = np.zeros(N, dtype=np.float32)

# Burmese bright C-major pentatonic frequencies (pattala / Burmese harp register)
SCALE = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]
rng = np.random.default_rng(1790)

def add_note(buf, t0, freq, dur=0.28, amp=0.045, bright=True):
    i0 = int(t0 * SR)
    m = int(dur * SR)
    if i0 < 0 or i0 >= N:
        return
    m = min(m, N - i0)
    tt = np.arange(m, dtype=np.float32) / SR
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * (8.5 if bright else 4.5))
    sig = np.sin(2 * np.pi * freq * tt) + (0.35 * np.sin(4 * np.pi * freq * tt) if bright else 0.15 * np.sin(4 * np.pi * freq * tt))
    buf[i0:i0+m] += (sig * env * amp).astype(np.float32)

def add_drum(buf, t0, freq=125.0, dur=0.14, amp=0.075):
    i0 = int(t0 * SR)
    m = int(dur * SR)
    if i0 < 0 or i0 >= N:
        return
    m = min(m, N - i0)
    tt = np.arange(m, dtype=np.float32) / SR
    f = freq * (1.0 + 1.2 * np.exp(-tt * 38.0))
    phase = 2 * np.pi * np.cumsum(f) / SR
    buf[i0:i0+m] += (np.sin(phase) * np.exp(-tt * 24.0) * amp).astype(np.float32)

# Gentle looping comedic motif
mel = [0, 2, 3, 4, 3, 2, 1, 0,  4, 5, 4, 3, 2, 3, 1, 0]
t_beat = 0.0
step = 0
beat_len = 0.34
# Shift tempo/mood gently per act
t_fire = timeline[10]["start"]
t_wink = timeline[17]["start"]
t_moon = timeline[38]["start"]
while t_beat < total_dur - 0.5:
    if t_beat < t_moon:
        idx = mel[step % len(mel)]
        add_note(music, t_beat, SCALE[idx], dur=0.28, amp=0.036, bright=True)
        if step % 4 == 0:
            add_drum(music, t_beat, 118.0, 0.14, 0.052)
        if step % 4 == 2:
            add_drum(music, t_beat, 175.0, 0.10, 0.036)
        # Subtle woodblock accent during winking wait
        if t_wink <= t_beat < timeline[19]["start"] and step % 2 == 0:
            add_note(music, t_beat, 980.0 if (step % 4 == 0) else 820.0, dur=0.06, amp=0.030, bright=True)
        t_beat += beat_len
    else:
        # Serene magical Burmese harp arpeggio during moonlit finale!
        idx = [0, 2, 4, 5, 4, 2][step % 6]
        add_note(music, t_beat, SCALE[idx] * 0.5, dur=0.85, amp=0.032, bright=False)
        add_note(music, t_beat + 0.18, SCALE[idx], dur=0.65, amp=0.025, bright=False)
        t_beat += 0.52
    step += 1

# Gentle low-pass on music so Burmese VO stays crystal clear!
b_lp, a_lp = butter(3, 2800.0 / (SR / 2.0), btype="low")
music = filtfilt(b_lp, a_lp, music).astype(np.float32)

# Duck music automatically under active voiceover energy
sfx = np.zeros(N, dtype=np.float32)
def add_gong(t0, amp=0.22, f0=148.0, dur=2.2):
    i0 = int(t0 * SR)
    m = min(int(dur * SR), N - i0)
    if i0 < 0 or m <= 0:
        return
    tt = np.arange(m, dtype=np.float32) / SR
    sig = (np.sin(2*np.pi*f0*tt) + 0.55*np.sin(2*np.pi*f0*1.51*tt) + 0.3*np.sin(2*np.pi*f0*2.13*tt)) * np.exp(-tt * 1.45)
    sfx[i0:i0+m] += (sig * amp).astype(np.float32)

def add_bonk(t0, amp=0.28):
    i0 = int(t0 * SR)
    m = min(int(0.24 * SR), N - i0)
    if i0 < 0 or m <= 0:
        return
    tt = np.arange(m, dtype=np.float32) / SR
    f = 460.0 * np.exp(-tt * 14.0) + 120.0
    sfx[i0:i0+m] += (np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt * 12.0) * amp).astype(np.float32)

def add_boing(t0, amp=0.16):
    i0 = int(t0 * SR)
    m = min(int(0.45 * SR), N - i0)
    if i0 < 0 or m <= 0:
        return
    tt = np.arange(m, dtype=np.float32) / SR
    f = 240.0 + 170.0 * np.sin(2*np.pi*9.5*tt) * np.exp(-tt*3.0) + 140.0 * tt
    sfx[i0:i0+m] += (np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt * 4.5) * amp).astype(np.float32)

def add_fire_bed(t0, t1, amp=0.055):
    i0, i1 = int(t0 * SR), min(N, int(t1 * SR))
    if i1 <= i0:
        return
    m = i1 - i0
    noise = rng.standard_normal(m).astype(np.float32)
    b, a = butter(2, [350/(SR/2), 1800/(SR/2)], btype="band")
    bed = filtfilt(b, a, noise).astype(np.float32)
    # Soft fade edges
    fade = min(int(0.5*SR), m//4)
    env = np.ones(m, dtype=np.float32)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    sfx[i0:i1] += bed * env * amp

# Place selective tasteful diegetic SFX on EXACT timeline moments!
add_gong(0.05, amp=0.22, f0=140.0, dur=2.6)
add_bonk(timeline[7]["start"] + 4.4, amp=0.26)        # Head bonk in Hluttaw!
add_fire_bed(timeline[10]["start"] + 1.5, timeline[17]["start"], amp=0.05)  # Fire crackle bed
add_bonk(timeline[32]["start"] + 2.8, amp=0.28)       # Baby thuds off cradle!
add_bonk(timeline[33]["start"] + 2.2, amp=0.24)       # Baby tumbles down stairs!
add_bonk(timeline[33]["start"] + 2.6, amp=0.20)
add_bonk(timeline[33]["start"] + 2.9, amp=0.18)
add_boing(timeline[40]["start"] + 1.2, amp=0.16)      # Shocked "Two Moons!"
add_gong(total_dur - 1.6, amp=0.24, f0=132.0, dur=1.6)

# Duck music cleanly under VO
env_vo = np.abs(vo)
b_env, a_env = butter(2, 6.0 / (SR / 2.0), btype="low")
env_vo = np.clip(filtfilt(b_env, a_env, env_vo) * 6.0, 0.0, 1.0)
music_duck = music * (1.0 - 0.55 * env_vo)

mix = vo * 0.92 + music_duck * 0.85 + sfx * 0.80
peak = float(np.max(np.abs(mix)))
if peak > 0.92:
    mix = mix * (0.90 / peak)

wavfile.write("skt_audio/final_mix.wav", SR, (mix * 32767.0).astype(np.int16))
rms = float(np.sqrt(np.mean(mix ** 2)))
print(f"FINAL MIX OK: peak={np.max(np.abs(mix)):.3f}, rms={rms:.3f}, dur={total_dur:.2f}s ({total_dur/60:.2f} min)")
