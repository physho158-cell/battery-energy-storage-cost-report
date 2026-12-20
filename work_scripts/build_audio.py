import os, math, subprocess
import numpy as np
import scipy.io.wavfile as wavfile
from scipy.signal import butter, lfilter

SR = 44100
FFMPEG = ".venv/bin/ffmpeg"
MP3_IN = "google_drive/ElevenLabs_2026-12-19T12_47_59__s50_sim75_v4.mp3"
VO_WAV = "work_audio_vo_norm.wav"
OUT_WAV = "work_audio_final.wav"

# 1. Normalize voiceover to -16 LUFS, 44.1 kHz mono
subprocess.run([
    FFMPEG, "-y", "-i", MP3_IN,
    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", VO_WAV
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

sr_r, vo_i16 = wavfile.read(VO_WAV)
vo = vo_i16.astype(np.float32) / 32768.0
N = len(vo)
DUR = N / SR
print(f"VO normalized: {DUR:.3f}s, {N} samples, peak={np.max(np.abs(vo)):.3f}, rms={np.sqrt(np.mean(vo**2)):.3f}")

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

rng = np.random.default_rng(1932)

# --- Synthesize subtle comedic historical march underscore ---
music = np.zeros(N, dtype=np.float32)
bpm = 112.0
beat_s = 60.0 / bpm
# Light pizzicato bass notes (A minor / quirky military march feel)
notes_hz = [110.0, 164.81, 130.81, 146.83, 110.0, 164.81, 196.0, 164.81]
k = 0
t = 0.0
while t < DUR - 3.6:
    f = notes_hz[k % len(notes_hz)]
    ln = int(0.32 * SR)
    tt = np.arange(ln) / SR
    pluck = (np.sin(2*np.pi*f*tt) + 0.35*np.sin(4*np.pi*f*tt)) * np.exp(-tt * 11.0)
    add_sfx(music, t, pluck, gain=0.14)
    # Soft brush snare on off-beats
    if k % 2 == 1:
        sn_ln = int(0.08 * SR)
        st = np.arange(sn_ln) / SR
        sn = bp(rng.standard_normal(sn_ln), 1800, 6500) * np.exp(-st * 38.0)
        add_sfx(music, t, sn, gain=0.055)
    # Light marimba/woodblock accent every 4 beats
    if k % 4 == 0:
        wb_ln = int(0.07 * SR)
        wt = np.arange(wb_ln) / SR
        wb = np.sin(2*np.pi*660*wt) * np.exp(-wt * 55.0)
        add_sfx(music, t, wb, gain=0.03)
    t += beat_s
    k += 1

# Gentle fade-out into the dramatic pause before 61.11s sting
fade_i0 = int(57.8 * SR)
fade_i1 = int(58.8 * SR)
music[fade_i0:fade_i1] *= np.linspace(1.0, 0.0, fade_i1-fade_i0)
music[fade_i1:] = 0.0

# --- Selective diegetic SFX track ---
sfx = np.zeros(N, dtype=np.float32)

def make_gunshot():
    ln = int(0.14 * SR)
    tt = np.arange(ln) / SR
    crack = bp(rng.standard_normal(ln), 600, 5800) * np.exp(-tt * 42.0)
    thump = np.sin(2*np.pi*(160 * np.exp(-tt*22))*tt) * np.exp(-tt * 28.0)
    return (crack * 0.78 + thump * 0.65).astype(np.float32)

def make_burst(n_shots=6, interval=0.105):
    tot = int((n_shots * interval + 0.35) * SR)
    out = np.zeros(tot, dtype=np.float32)
    shot = make_gunshot()
    for i in range(n_shots):
        add_sfx(out, i * interval, shot, gain=rng.uniform(0.85, 1.0))
    return out

def make_pin_drop():
    ln = int(0.18 * SR)
    tt = np.arange(ln) / SR
    thud = np.sin(2*np.pi*(240 * np.exp(-tt*30))*tt) * np.exp(-tt * 32.0)
    click = np.sin(2*np.pi*1650*tt) * np.exp(-tt * 75.0) * 0.45
    return (thud * 0.7 + click).astype(np.float32)

def make_woodblock(freq=520):
    ln = int(0.12 * SR)
    tt = np.arange(ln) / SR
    return (np.sin(2*np.pi*freq*tt) + 0.4*np.sin(2*np.pi*freq*1.92*tt)) * np.exp(-tt * 40.0)

def make_gavel():
    ln = int(0.28 * SR)
    tt = np.arange(ln) / SR
    hit = np.sin(2*np.pi*(180*np.exp(-tt*18))*tt) * np.exp(-tt*20.0)
    wood = bp(rng.standard_normal(ln), 400, 1800) * np.exp(-tt*50.0)
    return (hit * 0.85 + wood * 0.55).astype(np.float32)

def make_bolt_clack():
    tot = int(0.38 * SR)
    out = np.zeros(tot, dtype=np.float32)
    for dt, f in [(0.0, 2200), (0.14, 1750)]:
        ln = int(0.08 * SR)
        tt = np.arange(ln) / SR
        c = (bp(rng.standard_normal(ln), 1200, 6200) * 0.7 + np.sin(2*np.pi*f*tt) * 0.35) * np.exp(-tt * 55.0)
        add_sfx(out, dt, c)
    return out

def make_whoosh(dur=0.28):
    ln = int(dur * SR)
    tt = np.arange(ln) / SR
    env = np.sin(np.pi * np.clip(tt/dur, 0, 1)) ** 1.5
    return bp(rng.standard_normal(ln), 320, 2200) * env

def make_jam_clunk():
    ln = int(0.45 * SR)
    tt = np.arange(ln) / SR
    clunk = np.sin(2*np.pi*135*tt) * np.exp(-tt*22.0) * 0.8
    ring = (np.sin(2*np.pi*880*tt) + 0.6*np.sin(2*np.pi*1310*tt)) * np.exp(-tt*14.0) * 0.4
    scrape = bp(rng.standard_normal(ln), 1800, 4800) * np.exp(-tt*18.0) * 0.5
    return (clunk + ring + scrape).astype(np.float32)

def make_slide_whistle_down():
    ln = int(0.58 * SR)
    tt = np.arange(ln) / SR
    freqs = 1400 * np.exp(-tt * 2.4)
    phase = 2 * np.pi * np.cumsum(freqs) / SR
    env = np.sin(np.pi * np.clip(tt/0.58, 0, 1)) ** 0.7
    return (np.sin(phase) * env).astype(np.float32)

def make_sad_horn():
    tot = int(1.05 * SR)
    out = np.zeros(tot, dtype=np.float32)
    for dt, f, d in [(0.0, 233.0, 0.32), (0.34, 220.0, 0.32), (0.68, 196.0, 0.36)]:
        ln = int(d * SR)
        tt = np.arange(ln) / SR
        w = (np.sin(2*np.pi*f*tt) + 0.45*np.sin(4*np.pi*f*tt) + 0.25*np.sin(6*np.pi*f*tt))
        w = lp(w, 950)
        env = np.minimum(1.0, tt/0.03) * np.exp(-tt * 3.2)
        add_sfx(out, dt, w * env, 0.5)
    return out

def make_closing_sting():
    ln = int(0.82 * SR)
    tt = np.arange(ln) / SR
    # Comedic brass+timpani ba-dum punch
    hit1 = np.sin(2*np.pi*(110*np.exp(-tt*4))*tt) * np.exp(-tt*6.0)
    chord = (np.sin(2*np.pi*220*tt) + 0.6*np.sin(2*np.pi*261.63*tt) + 0.5*np.sin(2*np.pi*329.63*tt)) * np.exp(-tt*4.5)
    chord = lp(chord, 1600)
    return (hit1 * 0.65 + chord * 0.45).astype(np.float32)

# Place SFX tightly onto storyboard beats
add_sfx(sfx, 0.05, make_whoosh(0.35), gain=0.22)
add_sfx(sfx, 1.85, make_woodblock(480), gain=0.45)       # Emu pops in!
add_sfx(sfx, 7.05, make_whoosh(0.24), gain=0.25)         # Cut to War Office
add_sfx(sfx, 10.72, make_gavel(), gain=0.58)             # Parliament gavel!
add_sfx(sfx, 11.02, make_gavel(), gain=0.42)
add_sfx(sfx, 14.32, make_pin_drop(), gain=0.58)          # Map pin drop 1!
add_sfx(sfx, 16.70, make_whoosh(0.26), gain=0.26)        # Flank arrow whoosh
add_sfx(sfx, 18.20, make_whoosh(0.22), gain=0.22)
add_sfx(sfx, 21.45, make_bolt_clack(), gain=0.52)        # Lewis gun bolt rack!
add_sfx(sfx, 23.30, make_woodblock(880), gain=0.35)      # Pan mag click!
add_sfx(sfx, 24.80, make_whoosh(0.24), gain=0.22)
add_sfx(sfx, 32.02, make_gavel(), gain=0.35)             # "FIRE!" impact
add_sfx(sfx, 33.58, make_burst(8, 0.105), gain=0.55)     # Rapid Lewis gunfire!
add_sfx(sfx, 35.50, make_whoosh(0.32), gain=0.34)        # Emus scatter!
add_sfx(sfx, 38.22, make_jam_clunk(), gain=0.58)         # GUN JAMS!
add_sfx(sfx, 40.35, make_slide_whistle_down(), gain=0.32)# Major panic!
add_sfx(sfx, 42.90, make_gavel(), gain=0.42)             # Parliament laughs!
add_sfx(sfx, 44.60, make_burst(6, 0.115), gain=0.42)     # Second wave gunfire
add_sfx(sfx, 46.80, make_burst(5, 0.115), gain=0.38)
add_sfx(sfx, 48.55, make_whoosh(0.35), gain=0.28)        # Sunset sprint
add_sfx(sfx, 50.85, make_pin_drop(), gain=0.52)          # Double pin stats!
add_sfx(sfx, 51.12, make_pin_drop(), gain=0.45)
add_sfx(sfx, 53.35, make_sad_horn(), gain=0.42)          # Retreat horn!
add_sfx(sfx, 55.05, make_whoosh(0.28), gain=0.25)
add_sfx(sfx, 61.10, make_closing_sting(), gain=0.62)     # Closing emu punchline sting!

# Mix: VO dominates cleanly + subtle music + hearable selective SFX
mix = vo * 0.92 + music * 0.22 + sfx * 0.56
# Soft limiter so zero clipping
peak = np.max(np.abs(mix))
if peak > 0.96:
    mix = np.tanh(mix / peak * 1.15) * 0.94

wavfile.write(OUT_WAV, SR, (np.clip(mix, -1.0, 1.0) * 32767).astype(np.int16))
print(f"Mixed audio written: {OUT_WAV}, peak={np.max(np.abs(mix)):.3f}, rms={np.sqrt(np.mean(mix**2)):.3f}")
