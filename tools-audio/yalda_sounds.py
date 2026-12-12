# The Yalda page's sounds (learnalefba.com/yalda):
#   yalda_sparkle.mp3  a soft glitter of high bells, as the page begins
#   yalda_hafez.mp3    Grandma: "ey hâfez-e shirâzi, to mahram-e har râzi" (from her voice note of 7 Dec 2026, cut50.py)
#   yalda_open.mp3     opening the book: santur and a swell that build for 2.5 s, then a bright chime as the fâl lands
# python3 yalda_sounds.py <folder with reel_hafez_1.mp3 and reel_hafez_2.mp3> <out folder>
import numpy as np, subprocess, sys, wave, re
from scipy.signal import butter, sosfilt, fftconvolve
SRC, OUT = sys.argv[1], sys.argv[2]
SR = 48000; rng = np.random.default_rng(21)
T = lambda d: np.arange(int(d * SR)) / SR
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def put(buf, at, sig, g=1.0):
    i = int(round(at * SR)); j = min(len(buf), i + len(sig))
    if j > i: buf[i:j] += sig[: j - i] * g
def santur(f, d=1.6, vel=1.0):
    t = T(d); x = np.zeros(len(t))
    for det in (-0.0012, 0.0012):
        for k in range(1, 9):
            fk = f * k * (1 + 0.0004 * k * k) * (1 + det)
            if fk > 12000: break
            x += np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * (1 / k ** 1.1) * np.exp(-t * (1.8 + 1.5 * k))
    x += 0.12 * rng.standard_normal(len(t)) * np.exp(-t * 400)
    return x * np.minimum(1, t * 3000) * vel * 0.33
def bell(f, d=2.4):
    t = T(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dcy) for m, a, dcy in ((1, 1, 1.6), (2.76, 0.4, 3), (5.4, 0.2, 5))) * 0.25
def ping(f, d=0.9):  # a tiny glassy tinkle
    t = T(d); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 7) * np.minimum(1, t * 4000) * 0.2
def saw(f, d):
    t = T(d); x = np.zeros(len(t))
    for k in range(1, 30):
        if f * k > 3000: break
        x += np.sin(2 * np.pi * f * k * t) / k
    return x
def pad(notes, d, a, r):
    t = T(d); env = np.minimum(1, t / a) * np.minimum(1, (d - t) / r)
    return sum(sum(saw(hz(n) * (1 + c), d) for c in (-0.004, 0, 0.004)) / 3 for n in notes) * env * 0.07
def room(x, amt=0.25):
    it = T(1.2); ir = rng.standard_normal(len(it)) * np.exp(-it * 4.5); ir /= np.sqrt((ir ** 2).sum())
    return x + fftconvolve(x, ir)[: len(x)] * amt
def wav(path, x):
    x = x * (0.9 / np.abs(x).max())
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
def loud(p):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", p, "-af", "apad=pad_dur=1,ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
def mp3(src, name, target):
    out = OUT + "/" + name; L = loud(src)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"volume={target - L:.2f}dB,alimiter=limit=0.89:level=disabled", "-ac", "1", "-ar", "44100", "-b:a", "96k", out], check=True)
    print(name, f"{loud(out):.1f} LUFS")

# 1) the sparkle: a quick shower of little pings, rising, over a soft shimmer
x = np.zeros(int(1.6 * SR))
notes = [88, 91, 95, 93, 96, 100, 98, 103, 100, 105]
for k, n in enumerate(notes): put(x, 0.02 + k * 0.055 + rng.uniform(0, 0.015), ping(hz(n)), 0.7 + 0.3 * rng.random())
st = T(1.2); put(x, 0, sosfilt(butter(2, 7000, "hp", fs=SR, output="sos"), rng.standard_normal(len(st))) * np.sin(np.pi * st / 1.2) ** 2 * 0.05)
put(x, 0.55, bell(hz(93), 1.0), 0.5)
wav("/tmp/_sp.wav", room(x, 0.3)); mp3("/tmp/_sp.wav", "yalda_sparkle.mp3", -24)

# 2) Grandma's line: the two halves, with the small pause of the comma between them
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16) / 32768
a, b = load(SRC + "/reel_hafez_1.mp3"), load(SRC + "/reel_hafez_2.mp3")
v = np.concatenate([a[: int(2.36 * SR)], np.zeros(int(0.12 * SR)), b[int(0.06 * SR):]])
wav("/tmp/_gm.wav", v); mp3("/tmp/_gm.wav", "yalda_hafez.mp3", -20)

# 3) opening the book: 2.5 s of santur getting faster and higher over a swelling pad and a rising shimmer,
#    then the landing: a bell chord, a santur roll and a soft frame-drum hit, ringing out
LAND = 2.5; x = np.zeros(int((LAND + 2.4) * SR)); s = np.zeros_like(x)
ARP = [69, 72, 76, 81]; t = 0.0; k = 0
while t < LAND - 0.05:
    p = t / LAND; step = 0.22 - 0.15 * p                      # the notes come faster and faster
    put(s, t, santur(hz(ARP[k % 4] + 12 * (k // 4 % 2) + (5 if p > 0.6 else 0)), 1.0, 0.45 + 0.6 * p)); k += 1; t += step
put(x, 0, pad((57, 60, 64, 69), LAND + 0.3, LAND * 0.9, 0.3), 1.0)
rt = T(LAND); put(x, 0, sosfilt(butter(2, [900, 7000], "bp", fs=SR, output="sos"), rng.standard_normal(len(rt))) * (rt / LAND) ** 2.4 * 0.32)
for q in range(6): put(x, LAND - 0.3 + q * 0.05, sosfilt(butter(2, [700, 2800], "bp", fs=SR, output="sos"), rng.standard_normal(int(0.06 * SR))) * np.exp(-T(0.06) * 60) * (0.2 + 0.1 * q))
dt = T(0.5); dum = np.sin(2 * np.pi * np.cumsum(70 + 40 * np.exp(-dt * 30)) / SR) * np.exp(-dt * 8) * 0.9
put(x, LAND, dum, 1.2)
for n, g in ((81, 0.9), (88, 0.6), (93, 0.5), (100, 0.3)): put(x, LAND, bell(hz(n)), g)
for i, n in enumerate((57, 64, 69, 72, 76, 81, 84, 88)): put(s, LAND + i * 0.035, santur(hz(n), 2.2, 1.0))
put(x, LAND, pad((57, 64, 69, 72), 2.3, 0.05, 1.6), 1.3)
sh = T(2.0); put(x, LAND, sum(np.sin(2 * np.pi * hz(n) * sh + j) for j, n in enumerate((100, 105, 108, 112))) / 4 * np.exp(-sh * 2.4) * 0.2)
y = room(x + s * 0.9, 0.25); n = int(0.4 * SR); y[-n:] *= np.linspace(1, 0, n)
wav("/tmp/_op.wav", y); mp3("/tmp/_op.wav", "yalda_open.mp3", -19)
