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

# 3) opening the book, in step with the page (FLIPS in site/yalda.html): a soft thump and whoosh as the cover swings
#    open, then for every page that flicks over a paper flutter, a santur note a step higher and a daf tap, coming faster
#    and faster over a swelling pad and a rising shimmer, a daf roll into the climax at 2.5 s, and then the climax:
#    a deep frame-drum hit, a bell chord, a santur roll up the scale and a ringing shimmer.
LAND = 2.5; x = np.zeros(int((LAND + 2.6) * SR)); s = np.zeros_like(x)
FLIPS = []; t = 0.40
while t < 2.1:
    p = (t - 0.4) / 1.7; FLIPS.append((t, 0.5 - 0.3 * p)); t += 0.26 - 0.19 * p ** 0.7
FLIPS.append((2.12, 0.38))
BPF = butter(2, [1500, 7000], "bp", fs=SR, output="sos")
def flutter(d):   # a page turning: a quick papery rustle that swells and drops
    tt = T(d); n = sosfilt(BPF, rng.standard_normal(len(tt)))
    return n * np.sin(np.pi * tt / d) ** 1.5 * (1 + 0.6 * np.sin(2 * np.pi * 38 * tt)) * 0.18
def dum(g=1.0, f0=60):
    tt = T(0.6); return np.sin(2 * np.pi * np.cumsum(f0 + 55 * np.exp(-tt * 28)) / SR) * np.exp(-tt * 7) * g
TBP = butter(2, [1100, 4200], "bp", fs=SR, output="sos")
def tak(g=1.0):
    tt = T(0.12); return sosfilt(TBP, rng.standard_normal(len(tt))) * np.exp(-tt * 45) * g * 0.45
# the cover opening
put(x, 0.02, dum(0.5, 48)); ot = T(0.5); put(x, 0.0, sosfilt(butter(2, [300, 3000], "bp", fs=SR, output="sos"), rng.standard_normal(len(ot))) * np.sin(np.pi * ot / 0.5) ** 2 * 0.22)
put(s, 0.05, santur(hz(57), 1.6, 0.7)); put(s, 0.05, santur(hz(64), 1.6, 0.5))
# a page at a time, each note one step higher up A harmonic minor
SCALE = [57, 59, 60, 62, 64, 65, 68, 69, 71, 72, 74, 76, 77, 80, 81, 83, 84]
for k, (ft, fd) in enumerate(FLIPS[:-1]):
    p = k / (len(FLIPS) - 2)
    put(x, ft, flutter(fd * 0.8), 0.7 + 0.5 * p)
    put(s, ft, santur(hz(SCALE[min(k + 2, len(SCALE) - 1)] + 12), 1.0, 0.45 + 0.65 * p))
    put(x, ft, tak(0.5 + 0.6 * p))
    if k % 2 == 0: put(x, ft, dum(0.25 + 0.45 * p))
put(x, FLIPS[-1][0], flutter(0.38), 1.2)
# the swell under it all: a pad that grows, a shimmer that rises, and a daf roll for the last 0.35 s
put(x, 0, pad((57, 60, 64, 69), LAND + 0.25, LAND * 0.95, 0.25), 1.2)
rt = T(LAND); put(x, 0, sosfilt(butter(2, [1200, 9000], "bp", fs=SR, output="sos"), rng.standard_normal(len(rt))) * (rt / LAND) ** 2.6 * 0.4)
for q in range(9): put(x, LAND - 0.36 + q * 0.04, tak(0.5 + 0.1 * q))
# the climax
put(x, LAND, dum(1.6, 52)); put(x, LAND, dum(0.9, 75))
for n, g in ((69, 1.0), (76, 0.7), (81, 0.6), (88, 0.45), (93, 0.3)): put(x, LAND, bell(hz(n), 2.6), g)
for i, n in enumerate((57, 64, 69, 72, 76, 81, 84, 88, 93)): put(s, LAND + i * 0.03, santur(hz(n), 2.4, 1.1))
put(x, LAND, pad((57, 64, 69, 72, 76), 2.5, 0.03, 1.8), 1.5)
sh = T(2.4); put(x, LAND, sum(np.sin(2 * np.pi * hz(n) * sh + j) for j, n in enumerate((100, 105, 108, 112))) / 4 * np.exp(-sh * 2.0) * 0.25)
y = room(x + s * 0.9, 0.28); n = int(0.5 * SR); y[-n:] *= np.linspace(1, 0, n)
wav("/tmp/_op.wav", y); mp3("/tmp/_op.wav", "yalda_open.mp3", -17)
