# Grandma's voice notes of 7, 8 and 9 Dec 2026 (each word said twice): the Yalda reel's lines, salâm (to replace the
# old word_salaam.mp3, which said another word), shab-e yaldâ, six taarof words, and Levels 6 (sayings) and 7 (verbs).
# The take with no clipping (or the least) is used, checked by transcribing every part (Whisper small, takes30.py).
# Cut from each note at its own sample rate (d1.wav, d2.wav, d3.wav, mono).
import subprocess, re, wave, numpy as np, sys
SP = sys.argv[1]; OUTD = SP + "out/"
X = {}
for d in ("d1", "d2", "d3"):
    w = wave.open(SP + d + ".wav"); X[d] = (w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768)
PICKS = [("reel_hafez_1", "d1", 1.60, 3.80),        # ey hâfez-e shirâzi
         ("reel_hafez_2", "d1", 5.11, 7.21),        # to mahram-e har râzi
         ("reel_niyat_kon", "d1", 15.18, 16.25),    # niyyat kon!
         ("reel_yalda_mobaarak", "d1", 23.07, 25.17),  # shab-e yaldâ mobârak!
         ("word_salaam", "d1", 27.71, 28.69),
         ("word_shabe_yaldaa", "d1", 30.01, 31.22),
         ("word_na_mersi", "d1", 34.60, 36.35),
         ("word_sir_shodam", "d1", 40.39, 41.81),
         ("word_aval_shomaa", "d1", 47.71, 48.95),
         ("word_hesaab_baa_man", "d1", 49.99, 51.43),
         ("word_mozaahem_nemishavam", "d1", 57.48, 59.40),
         ("word_cheshm_hatman", "d1", 60.25, 62.53),
         ("word_bah_bah", "d2", 3.12, 4.16),
         ("word_mobaarak_baashe", "d2", 5.33, 6.94),
         ("word_aafiyat_baashe", "d2", 13.05, 14.87),
         ("word_khosh_umadi", "d2", 15.64, 16.93),
         ("word_sobh_bekheyr", "d2", 20.00, 21.15),
         ("word_shab_bekheyr", "d2", 26.17, 27.68),
         ("word_telefon", "d2", 28.81, 29.79),
         ("word_khordan", "d2", 32.87, 34.15),
         ("word_nushidan", "d2", 36.80, 38.16),
         ("word_raftan", "d2", 40.77, 41.87),
         ("word_aamadan", "d2", 44.62, 45.79),
         ("word_didan", "d2", 48.30, 49.40),
         ("word_shenidan", "d2", 51.92, 53.19),
         ("word_goftan", "d3", 0.82, 2.22),
         ("word_khaandan", "d3", 7.36, 8.73),
         ("word_neveshtan", "d3", 11.71, 13.09),
         ("word_davidan", "d3", 13.80, 15.19),
         ("word_khaabidan", "d3", 17.70, 19.16),
         ("word_baazi_kardan", "d3", 23.91, 25.67),
         ("word_daashtan", "d3", 26.24, 27.65),
         ("word_khaastan", "d3", 32.48, 33.96),
         ("word_dust_daashtan", "d3", 34.62, 36.35)]
def loud(p):
    r = subprocess.run(["ffmpeg","-v","info","-i",p,"-af","apad=pad_dur=1,ebur128=framelog=quiet","-f","null","-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
TARGET = -25.5
for name, d, a, b in PICKS:
    sr, x = X[d]
    s, e = a - 0.10, b + 0.15; dur = e - s; c = int((np.abs(x[int(s * sr):int(e * sr)]) > 0.98).sum()); tmp = OUTD + "tmp.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{s:.3f}","-to",f"{e:.3f}","-i",SP + d + ".wav","-af","highpass=f=70" + (",adeclip" if c else ""),"-ac","1","-ar","24000",tmp], check=True)
    Lu = loud(tmp); out = OUTD + name + ".mp3"
    af = f"volume={TARGET-Lu:.2f}dB,alimiter=limit=0.70:level=disabled,afade=t=in:d=0.02,afade=t=out:st={dur-0.06:.3f}:d=0.06"
    subprocess.run(["ffmpeg","-v","error","-y","-i",tmp,"-af",af,"-ac","1","-ar","24000","-b:a","64k",out], check=True)
    print(f"{name:<26} {d} {s:6.2f}-{e:6.2f} ({dur:.2f}s) clipped {c} -> {loud(out):.1f} LUFS")
