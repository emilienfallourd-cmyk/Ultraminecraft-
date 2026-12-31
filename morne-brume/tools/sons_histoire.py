"""Sons de l'histoire, entièrement synthétisés : carillon, rotor, cris, voix imitées, musique (compositions originales)"""
import numpy as np, subprocess, sys
from scipy import signal as sg
SR = 32000; rng = np.random.default_rng(12); O = '../son/'
T = lambda d: np.arange(int(d * SR)) / SR
def f_(a, lo, hi, o=2): return sg.sosfilt(sg.butter(o, [lo / (SR / 2), min(hi / (SR / 2), .98)], 'band', output='sos'), a)
def lp(a, f, o=2): return sg.sosfilt(sg.butter(o, f / (SR / 2), output='sos'), a)
def bruit(n): return rng.standard_normal(n)
def env(n, a, d, s=1.): t = np.arange(n) / SR; return np.clip(t / a, 0, 1) * np.clip((n / SR - t) / d, 0, 1) ** s
def mix(*L):
    n = max(len(a) + int(o * SR) for a, o, g in L); r = np.zeros(n)
    for a, o, g in L: i = int(o * SR); r[i:i + len(a)] += a * g
    return r
def rev(a, t=2., w=.3, f=3000, pre=.02):
    n = int(t * SR); h = bruit(n) * np.exp(-np.arange(n) / SR * 5.5 / t); h = lp(h, f); h /= np.sqrt((h ** 2).sum()); b = sg.fftconvolve(np.r_[np.zeros(int(pre * SR)), a, np.zeros(n)], h); r = np.r_[a, np.zeros(len(b) - len(a))] + b * w; return r[:len(a) + n]
def out(n, a, br='96k', norm=.89): a = (a / (np.abs(a).max() + 1e-9) * norm).astype(np.float32); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', br, O + n + '.mp3'], input=a.tobytes(), check=True); print(n, round(len(a) / SR, 1), 's', flush=True)
def boucle(a, x=2.): k = int(x * SR); w = np.linspace(0, 1, k); a = a.copy(); a[:k] = a[:k] * np.sqrt(w) + a[-k:] * np.sqrt(1 - w); return a[:-k]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def cloche(m, d=3.2, v=1.):
    f = hz(m); t = T(d); return v * sum(g * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t * a) for k, g, a, p in ((.5, .35, .9, 0), (1, 1, 1.1, .3), (1.19, .45, 1.6, .9), (1.5, .28, 2.0, .2), (2.0, .55, 2.2, .5), (2.52, .22, 3.4, 1.), (3.01, .18, 4.4, .1), (4.1, .12, 7., .7))) * np.clip(t / .003, 0, 1)
# air d'ouverture et air de fermeture : mélodies composées pour le jeu
OUV = [(0, 62), (.42, 69), (.84, 66), (1.26, 74), (2.1, 71), (2.52, 64), (3.36, 69)]; FER = [(0, 74), (.5, 69), (1.0, 71), (1.5, 62), (2.4, 66), (2.9, 64), (3.4, 57), (4.4, 62)]
def air(N, v=1.): return rev(mix(*[(cloche(m), o, v) for o, m in N]), 3., .35, 5000)
def voix(d, f0, F, souffle=.12, rau=0., vib=(5.2, .012)):
    """source glottique + formants mobiles : F = [(t, F1, F2, F3)]"""
    t = T(d); n = len(t); f = np.interp(t, *zip(*f0)) * (1 + vib[1] * np.sin(2 * np.pi * vib[0] * t) + .012 * lp(bruit(n), 18) * 18); p = np.cumsum(f) / SR; s = 2 * (p % 1) - 1; s = lp(s, 3800) + bruit(n) * souffle
    if rau: s = s * (1 - rau * .5 * (1 + sg.square(2 * np.pi * np.cumsum(f * .5) / SR))) + rau * .5 * bruit(n) * np.abs(s)
    r = np.zeros(n); B = int(.02 * SR); F = np.array(F, float); w = np.hanning(2 * B); L = []
    for i in range(0, n - 2 * B, B):
        x = s[max(0, i - B):i + 2 * B]; tt = i / SR; y = np.zeros(len(x))
        for j, (bw, g) in enumerate(((90, 1.), (120, .75), (180, .45))): c = np.interp(tt, F[:, 0], F[:, j + 1]); rr = np.exp(-np.pi * bw / SR); y += g * sg.lfilter([1 - rr], [1, -2 * rr * np.cos(2 * np.pi * c / SR), rr * rr], x)
        r[i:i + 2 * B] += y[-2 * B:] * w
    return r
def cri(d, h, rau): return voix(d, [(0, h * .8), (.12, h), (d * .55, h * 1.12), (d, h * .62)], [(0, 700, 1300, 2700), (.2, 950, 1500, 2900), (d, 800, 1250, 2600)], .20, rau, (6.5, .02)) * env(int(d * SR), .05, d * .4)
A = (760, 1250, 2550); E_ = (480, 1850, 2600); I = (300, 2250, 3000); OO = (430, 850, 2400); U = (320, 1750, 2300); X = (520, 1450, 2450)
def phrase(syl, f, rau=0., v=.17, chute=.8):
    L = []; o = 0
    for i, s in enumerate(syl):
        d = v * (1.25 if i == len(syl) - 1 else 1) * (1 + .15 * rng.random()); k = f * (1 + .10 * np.sin(i * 1.7)) * np.interp(i, [0, len(syl) - 1], [1.08, chute]); a = voix(d, [(0, k), (d, k * .96)], [(0, *s), (d * .5, *s), (d, *X)], .08, rau) * env(int(d * SR), .025, .05); L.append((a, o, 1)); L.append((f_(bruit(int(.04 * SR)), 1800, 6500) * env(int(.04 * SR), .004, .03), o - .02 if o else 0, .02)); o += d * .93
    return mix(*L)
SUIVEZ = [U, I, E_, A, E_, OO, E_]          # « Suivez-moi, restez groupés »
def rotor():
    t = T(4.); f = 12.; p = (t * f) % 1; b = np.exp(-p * 7) * lp(bruit(len(t)), 260) * 9 + .9 * np.exp(-p * 9) * np.sin(2 * np.pi * 46 * t); tu = sum(g * np.sin(2 * np.pi * k * t + i) for i, (k, g) in enumerate(((620, .03), (1240, .02), (1875, .016), (312, .03)))); return boucle(b + tu + .12 * f_(bruit(len(t)), 300, 2400), .5)
def corde(m, d, a=.9, r=1.6, br=1500):
    t = T(d); f = hz(m); s = sum(sg.sawtooth(2 * np.pi * f * (1 + c) * t + i * 2.1 + .02 * np.sin(2 * np.pi * (4.8 + i * .1) * t)) for i, c in enumerate((-.004, -.0015, .0012, .0035))) / 4; return lp(s, br) * env(len(t), a, r)
def marimba(m, v=1.): t = T(1.6); f = hz(m); return v * (np.sin(2 * np.pi * f * t) * np.exp(-t * 4.2) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 14) + .08 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 30))
def flute(m, d, v=1.): t = T(d); f = hz(m) * (1 + .006 * np.sin(2 * np.pi * 5 * t) * np.clip(t / .5, 0, 1)); p = 2 * np.pi * np.cumsum(f) / SR; return v * ((np.sin(p) + .22 * np.sin(2 * p) + .06 * np.sin(3 * p)) + .10 * f_(bruit(len(t)), hz(m) * .9, hz(m) * 2.2)) * env(len(t), .09, .25)
def jour():
    ACC = [(50, 57, 62, 66), (47, 54, 62, 66), (43, 55, 59, 62), (45, 52, 57, 64), (50, 57, 64, 66), (52, 55, 59, 67), (43, 50, 59, 66), (45, 57, 61, 64)]; L = []; D = 6.
    for i, a in enumerate(ACC):
        for m in a: L.append((corde(m, D + 1.6, 1.4, 2., 1100), i * D, .12))
        for k, m in enumerate((a[1] + 12, a[2] + 12, a[3] + 12, a[2] + 12, a[1] + 24, a[3] + 12)): L.append((marimba(m, .20 * (1 if k else 1.3)), i * D + k * 1.0 + (.02 if k % 2 else 0), 1))
    for o, m, d in ((6, 74, 1.8), (8, 78, .9), (9, 76, 2.6), (12, 74, .9), (13, 71, 3.4), (18.5, 69, 1.3), (20, 73, .9), (21, 76, 2.6), (24, 78, 1.8), (26, 81, .9), (27, 79, 2.4), (30, 76, 1.8), (32, 74, 3.2), (37, 71, 1.4), (38.5, 74, .9), (39.5, 78, 2.2), (42, 76, 1.8), (44, 73, 1.), (45, 69, 2.6)): L.append((flute(m, d), o, .13))
    a = rev(mix(*L), 3., .4, 3600); return boucle(a[:int(50 * SR)], 2.)
def nuit():
    d = 34.; t = T(d); a = sum(g * np.sin(2 * np.pi * f * t + 2.2 * np.sin(2 * np.pi * r * t)) for f, g, r in ((36.7, .7, .05), (38.9, .45, .031), (73.8, .2, .07), (55.4, .3, .043))); g_ = f_(bruit(len(t)), 180, 420) * .25 * (.5 + .5 * np.sin(2 * np.pi * .06 * t)) ** 2; L = [(a, 0, .8), (g_, 0, 1)]
    for o, m in ((4, 74), (11, 75), (17.5, 68), (24, 81)): x = T(5.); L.append((sum(np.sin(2 * np.pi * hz(m) * k * x * (1 - .008 * x)) for k in (1, 1.014, 2.76)) * env(len(x), 2.2, 2.4), o, .05))
    return boucle(rev(mix(*L), 4., .5, 1800)[:int(d * SR)], 2.5)
def traque():
    d = 16.; L = []
    for i in range(int(d / .5)): x = T(.35); L.append((np.sin(2 * np.pi * np.cumsum(np.linspace(78, 38, len(x))) / SR) * np.exp(-x * 9), i * .5, 1. if i % 4 == 0 else .45))
    for i in range(int(d / .25)): L.append((f_(bruit(int(.05 * SR)), 2500, 7000) * env(int(.05 * SR), .002, .045), i * .25, .05 + .05 * (i % 4 == 2)))
    for i in range(4):
        for m in (38 + (i % 2), 45 + (i % 2), 51): L.append((corde(m, 4.4, .3, .5, 800) * (.6 + .4 * sg.square(2 * np.pi * 4 * T(4.4))), i * 4, .16))
    return boucle(rev(mix(*L), 1.2, .18, 2500)[:int((d + 1) * SR)], 1.)
def claque(): return rev(mix(*[(f_(bruit(int(.03 * SR)), 1400, 5200) * env(int(.03 * SR), .001, .028, 2), o, g) for o, g in ((0, 1), (.055, .5), (.42, .9), (.47, .45))]), .5, .2)
D = dict(
    carillon=lambda: air(OUV), fermeture=lambda: air(FER), rotor=rotor,
    faux_carillon=lambda: rev(mix(*[(voix(.5, [(0, hz(m) * .97), (.06, hz(m) * 1.02), (.5, hz(m) * .96)], [(0, 900, 1500, 2600), (.5, 600, 1200, 2400)], .25, .55, (22, .03)) * env(int(.5 * SR), .02, .3), o * 1.08, 1) for o, m in OUV]), 2.6, .5, 2600),
    cri1=lambda: rev(cri(1.5, 640, .25), 3.4, .8, 2400), cri2=lambda: rev(mix((cri(.7, 560, .3), 0, .8), (cri(1.9, 720, .45), .8, 1)), 3.6, .8, 2200), cri3=lambda: rev(mix((cri(1.2, 590, .7), 0, 1), (f_(bruit(int(.9 * SR)), 300, 1600) * env(int(.9 * SR), .05, .6) * (1 + sg.square(2 * np.pi * 31 * T(.9))) * .5, 1.0, .9)), 2.6, .5, 2600),
    voix_a=lambda: rev(phrase(SUIVEZ, 118), .5, .12), voix_fausse=lambda: rev(phrase(SUIVEZ, 112, .55), 1.4, .35, 2600), voix_brisee=lambda: rev(mix((phrase(SUIVEZ[:4], 112, .6), 0, 1), (phrase(SUIVEZ[:4], 112, .6), .95, 1), (f_(bruit(int(1.1 * SR)), 200, 1100) * (np.exp(-((T(1.1) * 26) % 1) * 8)) * env(int(1.1 * SR), .1, .5) * 3, 1.9, .9)), 1.6, .35, 2200),
    voix_o=lambda: rev(mix((phrase([A, (620, 1050, 2500)], 205, .5, .30, .7), 0, 1), (phrase([A, (620, 1050, 2500)], 196, .62, .34, .6), 1.5, .9)), 1.8, .4, 2600), chute=lambda: rev(mix((f_(bruit(int(.25 * SR)), 500, 6000) * env(int(.25 * SR), .002, .24, 2), 0, 1), (f_(bruit(int(.5 * SR)), 2500, 9000) * env(int(.5 * SR), .02, .45, 2), .05, .7), (lp(bruit(int(.2 * SR)), 260) * env(int(.2 * SR), .002, .19, 2), 0, 2)), .9, .3, 5000),
    telephone=lambda: mix(*[(sum(np.sin(2 * np.pi * f * T(1.) * 1.) for f in (1180, 1490, 2210)) * (.6 + .4 * sg.square(2 * np.pi * 21 * T(1.))) * env(int(SR), .01, .06), o, 1) for o in (0, 2.)]),
    frappe=lambda: rev(mix(*[(lp(bruit(int(.12 * SR)), 480) * env(int(.12 * SR), .002, .11, 2), o, 1) for o in (0, .26, .50)]), .7, .3, 1500), griffes=claque,
    coeur=lambda: mix(*[(np.sin(2 * np.pi * 48 * T(.16)) * env(int(.16 * SR), .01, .13, 2), o, g) for o, g in ((0, 1), (.24, .7))]), jour_=jour, nuit_=nuit, traque=traque)
NOM = dict(jour_='theme_jour', nuit_='theme_nuit')
if __name__ == '__main__':
    for n in sys.argv[1:] or D: out(NOM.get(n, n), D[n](), '112k' if n in ('jour_',) else '80k')
