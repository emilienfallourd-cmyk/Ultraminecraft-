"""Personnages originaux de Morne-Brume : sculpture par champs de distance, vêtements en couches, squelette, poids.
python gens.py [noms] -> $MB_GENS/nom.npz ; python gens.py assemble -> ../data/gens.txt"""
import sys, os, json, math, struct, zlib, base64, numpy as np, warnings; warnings.filterwarnings('ignore')
import fast_simplification
import sculpt as S
from sculpt import Sculpt, UN, SUB, fbm
OUT = os.environ.get('MB_GENS', '/tmp/gens'); os.makedirs(OUT, exist_ok=True)
V = np.array
# squelette, x devant, y haut, z a gauche (metres, pour 1,76 m)
OS = [('bassin', None, (0, .95, 0)), ('dos', 'bassin', (0, 1.08, 0)), ('torse', 'dos', (0, 1.25, 0)), ('cou', 'torse', (-.015, 1.475, 0)), ('tete', 'cou', (-.012, 1.575, 0)), ('machoire', 'tete', (.005, 1.600, 0)), ('oeilG', 'tete', (.0790, 1.6470, .0315)), ('oeilD', 'tete', (.0790, 1.6470, -.0315))]
for s, z in (('G', 1), ('D', -1)):
    OS += [('bras' + s, 'torse', (-.005, 1.415, .185 * z)), ('avant' + s, 'bras' + s, (-.015, 1.195, .335 * z)), ('main' + s, 'avant' + s, (.015, 1.005, .470 * z)), ('cuisse' + s, 'bassin', (0, .92, .092 * z)), ('tibia' + s, 'cuisse' + s, (.005, .49, .108 * z)), ('pied' + s, 'tibia' + s, (-.015, .085, .112 * z))]
IX = {b[0]: i for i, b in enumerate(OS)}; POS = V([b[2] for b in OS])
BOUT = {'main': (.03, .90, .545), 'pied': (.13, .02, .125), 'tete': (0, 1.74, 0), 'machoire': (.09, 1.555, 0), 'oeil': None}


def sc_():
    s = Sculpt()
    for n, p, q in OS: s.bone(n, p, q)
    return s


def maille(sc, h, tri, lo=None, hi=None, plis=None):
    v, f, P, Q = S.mesh(sc, h, lo, hi)
    if len(f) > tri: v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1 - tri / len(f), agg=4); v = v.astype(np.float64)
    for _ in range(2): d = S.fieldv(P, Q, v)[0]; n = S.grad(P, Q, v, h * .5).astype(np.float64); v = v - n * np.clip(d, -h, h)[:, None]
    n = S.grad(P, Q, v, h * .7).astype(np.float64); tg = S.fieldv(P, Q, v)[2]
    if plis is not None:
        e = .004; g = np.zeros_like(v); a = plis(v)
        t = np.cross(n, [0.3, 1, .2]); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; b = np.cross(n, t); da = (plis(v + t * e) - a) / e; db = (plis(v + b * e) - a) / e
        v = v + n * a[:, None]; n = n - t * da[:, None] - b * db[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]
    # orientation des faces selon les normales
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); k = (fn * n[f].mean(1)).sum(1) < 0; f = f.copy(); f[k] = f[k][:, ::-1]
    return dict(v=v, f=f, n=n, t=tg, P=P, Q=Q)


def coupe(m, o, d, ou=None):
    """retire ce qui depasse le plan (origine o, normale d) ; ou : predicat de zone sur les sommets"""
    v, f, n, t = m['v'], m['f'], m['n'], m['t']; s = d(v) if callable(d) else (v - V(o)) @ (V(d) / np.linalg.norm(d)); z = np.ones(len(v), bool) if ou is None else ou(v); s = np.where(z, s, -1.)
    dehors = s > 0; k = dehors[f].sum(1); garde = [f[k == 0]]; nv, nn, nt = [v], [n], [t]; c = len(v)
    for tri in f[(k == 1) | (k == 2)]:
        q = list(tri); seul = dehors[tri].sum() == 1; i = [j for j in range(3) if dehors[q[j]] == seul][0]; a, b, e = q[i], q[(i + 1) % 3], q[(i + 2) % 3]
        def ent(p, r): w = s[p] / (s[p] - s[r]); return v[p] * (1 - w) + v[r] * w, n[p] * (1 - w) + n[r] * w, t[p]
        if min(abs(s[a] - s[b]), abs(s[a] - s[e])) < 1e-9: continue
        x, y = ent(a, b), ent(a, e); nv.append(V([x[0], y[0]])); nn.append(V([x[1], y[1]])); nt.append(V([x[2], y[2]]))
        garde.append(V([[c, b, e], [c, e, c + 1]]) if seul else V([[a, c, c + 1]])); c += 2
    F = np.vstack(garde); VV = np.vstack(nv); NN = np.vstack(nn); T = np.concatenate(nt); u, inv = np.unique(F, return_inverse=True); m.update(v=VV[u], n=NN[u], t=T[u], f=inv.reshape(-1, 3)); return m


def encolure(rx=.070, rz=.066, av=0., y=1.38):
    """ouverture du col : cylindre elliptique autour du cou, avance de av vers la gorge"""
    return lambda v: np.where(v[:, 1] > y, .068 * (1 - np.sqrt(((v[:, 0] + .012 - av) / (rx + av)) ** 2 + (v[:, 2] / rz) ** 2)), -.05)


def poids(v, rig=None):
    if rig is not None: J = np.zeros((len(v), 4), np.uint8); W = np.zeros((len(v), 4)); J[:, 0] = IX[rig]; W[:, 0] = 1; return J, W
    D = np.full((len(v), len(OS)), 9.)
    for i, (n, p, q) in enumerate(OS):
        if n in ('machoire', 'oeilG', 'oeilD'): continue
        ch = [j for j, b in enumerate(OS) if b[1] == n and b[0] not in ('machoire', 'oeilG', 'oeilD') and not (n in ('bassin', 'torse') and b[0][:-1] in ('cuisse', 'bras'))]
        a = V(q); b = POS[ch[0]] if ch else V(BOUT.get(n[:-1], BOUT.get(n))) * (1, 1, -1 if n.endswith('D') and n[:-1] in ('main', 'pied') else 1)
        t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.linalg.norm(v - a - t[:, None] * (b - a), axis=1); r = dict(bassin=.13, dos=.13, torse=.15, cou=.05, tete=.09).get(n, dict(bras=.05, avant=.04, main=.03, cuisse=.08, tibia=.05, pied=.04).get(n[:-1], .05))
        if n[-1] in 'GD' and n[:-1] in ('bras', 'avant', 'main', 'cuisse', 'tibia', 'pied'): d = d + np.maximum(0, -v[:, 2] * (1 if n[-1] == 'G' else -1)) * 3
        if n[:-1] in ('bras', 'avant', 'main'): d = d + np.maximum(0, 1.33 - v[:, 1]) * np.maximum(0, .17 - abs(v[:, 2])) * 60 + np.maximum(0, .14 - abs(v[:, 2])) * 2.
        if n in ('bassin', 'dos', 'torse'): d = d + np.maximum(0, abs(v[:, 2]) - .185) * 3 + np.maximum(0, .86 - v[:, 1]) * 2
        if n[:-1] == 'cuisse': d = d + np.maximum(0, v[:, 1] - .93) * 3
        D[:, i] = np.maximum(d - r * .55, .001)
    W = np.exp(-(D - D.min(1)[:, None]) / .017); J = np.argsort(-W, 1)[:, :4]; W = np.take_along_axis(W, J, 1); W /= W.sum(1)[:, None]
    # machoire : sous la ligne des levres, a l'avant du visage
    x, y, z = v.T; k = np.clip((1.5790 - y + (x - .09) * .02) / .0035, 0, 1) * np.clip((x - .012) / .040, 0, 1) * np.clip((y - 1.515) / .022, 0, 1) * (abs(z) < .075)
    q = k > .01; W[q, 3] = 0; W[q] /= W[q].sum(1)[:, None]; W[q] *= (1 - k[q])[:, None]; J[q, 3] = IX['machoire']; W[q, 3] = k[q]
    return J.astype(np.uint8), W


def tete(sc, g):
    """visage : volumes osseux, paupieres, nez, levres, oreilles ; g : variations individuelles"""
    G = lambda k, d: g.get(k, d); w = G('large', 1.); j = G('machoire', 1.); nz = G('nez', 1.); lv = G('levres', 1.); jo = G('joues', 0.); mn = G('menton', 1.); ag = G('age', .3)
    sc.ell((-.010, 1.676, 0), (.099, .088, .0755 * w), 'tete', k=.02); sc.ell((.030, 1.640, 0), (.066, .090, .0640 * w), 'tete', k=.035); sc.ell((-.035, 1.640, 0), (.066, .070, .066 * w), 'tete', k=.03)
    sc.chain([(-.008, 1.602, .0545 * w), (.014, 1.569, .0455 * w * j), (.052, 1.551, .0275 * j), (.078, 1.546, .008)], [.0155, .0155 * j, .0150 * j, .0165], 'tete', k=.034); sc.ell((.084, 1.549, 0), (.0145 * mn, .0140 * mn, .0165 * j), 'tete', k=.018); sc.ell((.036, 1.580, .024), (.036, .028, .028), 'tete', k=.03)
    sc.ell((.061, 1.622, .0455 * w), (.021, .013, .019), 'tete', k=.026); sc.ell((.050, 1.594, .0385 * w), (.024 + .008 * jo, .022 + .010 * jo, .014 + .013 * jo), 'tete', k=.026); sc.ell((.080, 1.586, 0), (.0225, .024, .030), 'tete', k=.022)
    sc.chain([(.0915, 1.6640, .010), (.0885, 1.6685, .028), (.0720, 1.6660, .048 * w), (.050, 1.654, .062 * w)], [.0080 * G('arcade', 1.), .0084 * G('arcade', 1.), .0078 * G('arcade', 1.), .0065], 'tete', k=.018); sc.ell((.082, 1.700, 0), (.018, .030, .045), 'tete', k=.03)
    sc.ell((.1020, 1.6460, .0330), (.0165, .0135, .0190), 'tete', k=.014, op=SUB); sc.ell((.0790, 1.6470, .0315), (.01400, .01400, .01400), 'tete', k=.006); y = 1.6459; sc.ell((.0945, y, .0325), (.0130, .0038 * G('yeux', 1.), .0127), 'tete', k=.0022, op=SUB, tag=2); sc.ell((.0790, 1.6470, .0315), (.01245, .01245, .01245), 'tete', k=.001, op=SUB, tag=2)
    sc.chain([(.0915, 1.6545, .0165), (.0925, 1.6570, .0300), (.0850, 1.6540, .0445)], [.0024, .0030, .0022], 'tete', k=.004)
    sc.chain([(.0905, 1.6640, 0), (.0985, 1.6480, 0), (.1090 + .004 * (nz - 1), 1.6270, 0), (.1165 * (1 + .03 * (nz - 1)), 1.6120, 0)], [.0076, .0068, .0078 * nz, .0098 * nz], 'tete', k=.011); sc.ell((.1030, 1.6085, .0115 * nz), (.0105, .0078, .0064 * nz), 'tete', k=.0065); sc.ell((.1085, 1.6015, .0062 * nz), (.0058, .0040, .0032 * nz), 'tete', k=.003, op=SUB, tag=2); sc.ell((.104, 1.5985, 0), (.007, .010, .0035), 'tete', k=.008)
    sc.chain([(.1035, 1.5842, 0), (.1020, 1.5850, .0055), (.0965, 1.5835, .0140), (.0850, 1.5795, .0250)], [.0044 * lv, .0050 * lv, .0042 * lv, .0018], 'tete', k=.0045, tag=1); sc.chain([(.1020, 1.5738, 0), (.0965, 1.5738, .0110), (.0850, 1.5782, .0238)], [.0060 * lv, .0052 * lv, .0018], 'tete', k=.0045, tag=1)
    sc.ell((.096, 1.57905, 0), (.024, .0010, .0236), 'tete', k=.0022, op=SUB, tag=2); sc.ell((.1015, 1.5625, 0), (.0075, .0046, .012), 'tete', k=.012, op=SUB)
    if ag > .2: sc.chain([(.0985, 1.6050, .0215), (.0880, 1.5930, .0300), (.0780, 1.5800, .0345)], [.0022 * ag, .0024 * ag, .0008], 'tete', k=.011, op=SUB); [sc.chain([(.0985 - .0025 * i, 1.690 + .0095 * i, .004), (.0940 - .003 * i, 1.6915 + .0095 * i, .030)], [.0014 * ag, .0006], 'tete', k=.004, op=SUB) for i in range(3)]; sc.ell((.088, 1.634, .030), (.009, .0030 * ag, .012), 'tete', k=.008)
    sc.ell((-.010, 1.6330, .0785 * w), (.0165, .0305, .0062), 'tete', k=.007, rot=(-12, 22, 4)); sc.ell((-.004, 1.6350, .0850 * w), (.0088, .0185, .0052), 'tete', k=.004, op=SUB, rot=(-12, 22, 4)); sc.ell((.001, 1.6060, .0755 * w), (.0075, .0088, .0045), 'tete', k=.005); sc.ell((.0045, 1.6300, .0800 * w), (.0040, .0075, .0035), 'tete', k=.004)
    c = G('cou', 1.); sc.chain([(-.030, 1.605, 0), (-.026, 1.540, 0), (-.016, 1.468, 0), (-.010, 1.405, 0)], [.050 * c, .0500 * c, .057 * c, .070 * c], 'cou', k=.03); sc.chain([(-.018, 1.598, .044 * c), (.006, 1.540, .034 * c), (.030, 1.468, .014)], [.010, .0105, .010], 'cou', k=.018); sc.ell((.030, 1.533, 0), (.012, .014, .009), 'cou', k=.014); sc.ell((.046, 1.452, 0), (.014, .012, .011), 'cou', k=.014, op=SUB)


def mains(sc, k=1.):
    M = V((.015, 1.005, .470)); B = V((.03, .90, .545)); d = (B - M) / np.linalg.norm(B - M); a = V((1., .05, 0)); a -= d * (a @ d); a /= np.linalg.norm(a); n = np.cross(d, a); sc.ell(M + d * .052, (.040 * k, .050, .0165 * k), 'mainG', k=.02, rot=(8, 0, -35))
    sc.cone(M - d * .02, M + d * .03, .0245 * k, .028 * k, 'mainG', k=.02, fl=n, f=.72)
    for i, (o, L, r) in enumerate(((.029, .072, .0086), (.0100, .082, .0090), (-.0090, .076, .0086), (-.0265, .058, .0076))):
        p = M + d * .083 + a * o * k; q = p + d * L * .42 + a * o * .10 - n * .005 * (1 + i * .4); r_ = q + d * L * .34 - n * (.015 + .004 * i); e = r_ + d * L * .20 - n * (.018 + .003 * i); sc.chain([p - d * .02, p, q, r_, e], [r * 1.1 * k, r * 1.08 * k, r * 1.0 * k, r * .92 * k, r * .78 * k], 'mainG', k=.006, n=10); sc.ell(q + n * r * .25, (r * 1.08, r * 1.0, r * 1.0), 'mainG', k=.005)
    p = M + d * .025 + a * .026 * k; sc.chain([p, p + d * .030 + a * .024, p + d * .058 + a * .030 - n * .006, p + d * .080 + a * .030 - n * .014], [.0145 * k, .0125 * k, .0100 * k, .0080 * k], 'mainG', k=.012, n=8)


def corps(sc, g, bras=1., jambes=True, torse=False):
    """peau visible : bras, mains, jambes"""
    m = g.get('muscle', 1.); sc.chain([(-.007, 1.385, .197), (-.010, 1.33, .243), (-.013, 1.25, .298), (-.015, 1.195, .335)], [.038 * m, .047 * m, .042 * m, .037 * m], 'brasG', k=.03); sc.ell((-.012, 1.30, .262), (.044 * m, .062, .040 * m), 'brasG', k=.03, rot=(0, 0, -34)); sc.chain([(-.015, 1.195, .335), (-.004, 1.140, .374), (.008, 1.065, .427), (.015, 1.005, .470)], [.037 * m, .0405 * m, .031 * m, .0235 * m], 'avantG', k=.02); sc.ell((-.034, 1.193, .338), (.014, .018, .014), 'avantG', k=.016); mains(sc, g.get('mains', 1.))
    if jambes: sc.chain([(0, .90, .092), (.006, .72, .100), (.005, .53, .107)], [.088, .073, .054], 'cuisseG', k=.03); sc.chain([(.005, .53, .107), (.008, .49, .108), (-.010, .40, .110), (-.020, .25, .111), (-.015, .10, .112)], [.053, .050, .050, .040, .031], 'tibiaG', k=.02); sc.ell((-.030, .365, .110), (.034, .080, .040), 'tibiaG', k=.03); sc.ell((.034, .490, .108), (.020, .028, .026), 'tibiaG', k=.02)


def tronc(sc, g, e=0., bas=.93, k=.05):
    v = g.get('ventre', 0.); ep = g.get('epaules', 1.); h = g.get('hanches', 1.); f = g.get('fem', 0.)
    sc.chain([(-.004, bas, 0), (-.002, 1.00, 0), (.002, 1.08, 0), (0, 1.18, 0), (-.004, 1.29, 0), (-.010, 1.352, 0), (-.014, 1.378, 0)], [(.158 + .020 * f) * h + e, (.150 + .012 * f) * h + e + .012 * v, .140 - .014 * f + e + .022 * v, .146 - .010 * f + e + .014 * v, .158 - .010 * f + e, .146 * ep + e, .074 + e], 'torse', k=k * .8, fl=(1, 0, 0), f=.70)
    sc.chain([(-.018, 1.424, .046), (-.014, 1.408, .112), (-.006, 1.390, .170 * ep)], [.036 + e, .037 + e, .043 + e], 'torse', k=.028); sc.ell((-.055, 1.33, .075), (.055 + e, .085, .070), 'torse', k=.05)
    if v: sc.ell((.050 + .030 * v, 1.085, 0), (.085 + .045 * v + e, .115, .115 + .02 * v + e), 'dos', k=.08)
    if f: sc.ell((.072, 1.285, .062), (.052 * f + e, .058, .056), 'torse', k=.045); sc.ell((.066, 1.290, 0), (.040 + e, .050, .05), 'torse', k=.04)
    else: sc.ell((.055, 1.315, .068), (.050 + e, .055, .070), 'torse', k=.05)


def manche(sc, L=.45, r=.062, ev=1.12, e=0.):
    P = [V((-.005, 1.398, .176)), V((-.015, 1.195, .335)), V((.015, 1.005, .470))]; t = L * 2; q = P[0] + (P[1] - P[0]) * min(t, 1) if t <= 1 else P[1] + (P[2] - P[1]) * (t - 1)
    if t <= 1: sc.chain([P[0], (P[0] + q) / 2, q, q + (P[1] - P[0]) * .16], [r + e, r * (1 + ev) / 2 + e, r * ev + e, r * ev + e], 'brasG', k=.045)
    else: d = (P[2] - P[1]); sc.chain([P[0], (P[0] + P[1]) / 2, P[1], q, q + d * .14], [r + e, r * .96 + e, r * .88 + e, r * .78 * ev + e, r * .78 * ev + e], 'avantG', k=.04)
    d = (P[1] - P[0]) if t <= 1 else (P[2] - P[1]); return q, d / np.linalg.norm(d)


def plis_(ax, a=.0042, f=1., gr=0):
    """plis de vetement : bruit etire, plus fort aux articulations"""
    def F(v):
        X = v * V([9., 21., 9.]) * f + gr; w = fbm(X + .7 * fbm(v * 6 + gr, 1., 2, gr)[:, None], 1., 3, 40 + gr); w = 1 - abs(w) * 2.4; w = np.sign(w) * abs(w) ** 1.3
        lieu = np.zeros(len(v)) + .55
        for c, r in ax: lieu = np.maximum(lieu, np.exp(-(((v - V(c)) * (1, 1, 1)) ** 2).sum(1) / r ** 2)); c2 = V(c) * (1, 1, -1); lieu = np.maximum(lieu, np.exp(-((v - c2) ** 2).sum(1) / r ** 2))
        y = v[:, 1]; return a * w * lieu + (.0075 * np.exp(-((y - 1.035) / .030) ** 2) * (abs(v[:, 2]) < .24) if gr != 3 else 0)
    return F


def cheveux(g, h=.0042, tri=9000):
    """coiffures : coque autour du crane, creusee de meches"""
    st = g['coupe']; w = g.get('large', 1.)
    if st == 'chauve': return None
    sc = sc_(); e = dict(court=.013, ras=.0060, carre=.016, queue=.012, couronne=.007, long=.014, chignon=.013)[st]
    if st != 'couronne': sc.ell((-.013, 1.684, 0), (.100 + e, .087 + e, .076 * w + e), 'tete', k=.02); sc.ell((-.042, 1.640, 0), (.068 + e, .068, .068 * w + e), 'tete', k=.03)
    else: sc.chain([(.012, 1.655, .071 * w), (-.045, 1.652, .062 * w), (-.098, 1.655, 0)], [.014, .022, .024], 'tete', k=.02)
    if st in ('court', 'ras'): sc.chain([(.016, 1.655, .073 * w), (.010, 1.630, .073 * w)], [.007, .004], 'tete', k=.012)
    if st == 'court': sc.chain([(.070, 1.728, -.045), (.082, 1.733, 0), (.066, 1.734, .045)], [.021, .025, .019], 'tete', k=.022)
    if st in ('carre', 'long'): sc.chain([(.030, 1.705, .062 * w), (.020, 1.650, .083 * w), (.010, 1.590, .084 * w), (.012, 1.545 - (.08 if st == 'long' else 0), .078)], [.020, .019, .020, .015], 'tete', k=.02); sc.chain([(-.060, 1.690, .040), (-.085, 1.610, .042), (-.085, 1.545 - (.10 if st == 'long' else 0), .040)], [.045, .042, .030], 'tete', k=.04)
    if st == 'queue': sc.chain([(-.105, 1.690, 0), (-.150, 1.680, 0), (-.168, 1.620, 0), (-.158, 1.530, 0), (-.140, 1.455, 0)], [.022, .026, .030, .024, .006], 'tete', k=.015)
    if st == 'chignon': sc.ell((-.118, 1.712, 0), (.036, .036, .038), 'tete', k=.012)
    # degage le visage
    if st != 'couronne': sc.ell((.108, 1.632, 0), (.068, .074 if st != 'ras' else .079, .064 * w), 'tete', k=.010, op=SUB); sc.ell((.060, 1.590, .066), (.046, .064 if st in ('court', 'ras', 'queue', 'chignon') else .02, .045), 'tete', k=.01, op=SUB)
    if st in ('court', 'ras', 'queue', 'chignon'): sc.ell((.0, 1.560, .070), (.070, .048, .060), 'tete', k=.01, op=SUB); sc.ell((-.010, 1.633, .083 * w), (.022, .033, .016), 'tete', k=.005, op=SUB)
    def mech(v):
        q = v - V((-.02, 1.70, 0)); a = np.arctan2(q[:, 2], q[:, 0] if st != 'queue' else -q[:, 1] * 2); b = np.linalg.norm(q, axis=1); X = np.stack([a * (22 if st != 'ras' else 40), q[:, 1] * 9, q[:, 0] * (9 if st != 'queue' else 14)], 1); return (fbm(X, 1., 3, 71) * .0034 + fbm(X * 2.7, 1., 2, 72) * .0016) * (1 if st != 'ras' else .5)
    return maille(sc, h, tri, plis=mech)


def ao(m, champs, ech=.07):
    a = np.ones(len(m['v']))
    for P, Q in champs: a = np.minimum(a, S.occl(P, Q, m['v'].astype(np.float64), m['n'].astype(np.float64), ech))
    return np.clip(a, .12, 1)


def lin(h): c = V([(h >> 16) & 255, (h >> 8) & 255, h & 255]) / 255; return c
def rev(pts, n=40, c=(0, 0), k=1.):
    """tour autour de l'axe vertical, sommets et normales"""
    P = V(pts, float); m = len(P); a = np.linspace(0, 2 * np.pi, n, endpoint=False); v = np.stack([c[0] + np.outer(np.cos(a), P[:, 0]) * k, np.tile(P[:, 1], (n, 1)), np.outer(np.sin(a), P[:, 0])], -1).reshape(-1, 3); f = []
    for i in range(n):
        for j in range(m - 1): p, q = i * m + j, (i + 1) % n * m + j; f += [[p, q, q + 1], [p, q + 1, p + 1]]
    return v, V(f)
def objet_(v, f, col, mat, rig, ang=40):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v); [np.add.at(n, f[:, i], fn) for i in range(3)]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; return dict(v=v, f=f, n=n, t=np.zeros(len(v)), c=np.tile(lin(col), (len(v), 1)), mat=mat, rig=rig, a=np.ones(len(v)))
def tubeP(pts, r, n=8, k=1.):
    P = V(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; u = np.cross(T, [0.13, .9, .31]); u /= np.linalg.norm(u, axis=1)[:, None]; b = np.cross(T, u); r = np.broadcast_to(r, len(P)); a = np.linspace(0, 2 * np.pi, n, endpoint=False); v = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * b[:, None])).reshape(-1, 3); f = []
    for i in range(len(P) - 1):
        for j in range(n): p, q = i * n + j, i * n + (j + 1) % n; f += [[p, q, q + n], [p, q + n, p + n]]
    return v, V(f)


def yeux(cs):
    v, f = [], []; n = 14
    out = []
    for s, z in (('G', .0315), ('D', -.0315)):
        a = np.linspace(0, np.pi, n + 1); P = [(math.sin(t) * .01225, math.cos(t) * .01225) for t in a]; v, f = rev(P, 22); v2 = v.copy(); v = np.stack([v2[:, 1], v2[:, 0], v2[:, 2]], 1); f = f[:, ::-1]; m = objet_(v + V((.0790, 1.6470, z)), f, cs, 'oeil', 'oeil' + s); m['n'] = v / np.linalg.norm(v, axis=1)[:, None]; out.append(m)
    return out


def chapeau(st, col, ruban, w=1.):
    o = []; c = (-.012, 0)
    if st == 'paille': P = [(.001, 1.822), (.040, 1.823), (.066, 1.815), (.080, 1.795), (.092 * w, 1.728), (.097 * w, 1.717), (.130, 1.711), (.168, 1.706), (.172, 1.703), (.168, 1.701), (.130, 1.705), (.094 * w, 1.710)]; v, f = rev(P, 48, c, 1.18); v[:, 1] += .010 * np.cos(np.arctan2(v[:, 2], v[:, 0]) * 2) * np.clip((np.hypot(v[:, 0], v[:, 2]) - .10) / .07, 0, 1); o.append(objet_(v, f, col, 'paille', 'tete')); P = [(.0935 * w, 1.722), (.0955 * w, 1.724), (.0905 * w, 1.752), (.088 * w, 1.752)]; v, f = rev(P, 48, c, 1.18); o.append(objet_(v, f[:, ::-1], ruban, 'tissu', 'tete'))
    if st == 'capeline': P = [(.001, 1.806), (.050, 1.806), (.078, 1.790), (.094 * w, 1.735), (.099 * w, 1.718), (.150, 1.716), (.205, 1.696), (.212, 1.690), (.205, 1.691), (.150, 1.710), (.096 * w, 1.712)]; v, f = rev(P, 56, c, 1.15); a = np.arctan2(v[:, 2], v[:, 0]); v[:, 1] += (.014 * np.sin(a * 3) - .012 * np.cos(a)) * np.clip((np.hypot(v[:, 0], v[:, 2]) - .10) / .1, 0, 1); o.append(objet_(v, f, col, 'paille', 'tete')); P = [(.096 * w, 1.722), (.098 * w, 1.724), (.093 * w, 1.760), (.090 * w, 1.760)]; v, f = rev(P, 48, c, 1.15); o.append(objet_(v, f[:, ::-1], ruban, 'tissu', 'tete'))
    if st == 'bob': P = [(.001, 1.800), (.058, 1.798), (.082, 1.786), (.092 * w, 1.740), (.098 * w, 1.712), (.128, 1.680), (.130, 1.677), (.126, 1.679), (.094 * w, 1.708)]; v, f = rev(P, 44, c, 1.16); o.append(objet_(v, f, col, 'tissu', 'tete')); [o.append(objet_(*tubeP([(c[0] + math.cos(a) * r * 1.16, y, math.sin(a) * r) for a in np.linspace(0, 6.283, 45)], .0012, 5), ruban, 'tissu', 'tete')) for r, y in ((.108, 1.703), (.117, 1.693), (.125, 1.684))]
    if st == 'casque':
        o.append(objet_(*tubeP([(-.012 - .012 * abs(math.cos(a)), 1.655 + math.sin(a) * .122, math.cos(a) * .096) for a in np.linspace(0, np.pi, 26)], .0065, 8), 0x23282a, 'plastique', 'tete'))
        for z in (1, -1):
            P = [(.001, .0), (.026, .0), (.034, .006), (.036, .016), (.030, .030), (.018, .034), (.001, .035)]; v, f = rev(P, 26); v = np.stack([v[:, 0] * .95 - .010, v[:, 2] * 1.15 + 1.636, (v[:, 1] + .071) * z], 1); o.append(objet_(v, f if z > 0 else f[:, ::-1], 0x2c5a4b, 'plastique', 'tete'))
        o.append(objet_(*tubeP([(.010, 1.622, .100), (.060, 1.596, .088), (.098, 1.582, .058), (.108, 1.580, .036)], [.003, .0025, .0025, .003], 6), 0x23282a, 'plastique', 'tete')); v, f = rev([(.001, -.012), (.009, -.009), (.011, 0), (.009, .009), (.001, .012)], 12); o.append(objet_(v + V((.110, 1.580, .030)), f, 0x151718, 'tissu', 'tete'))
    return o


def lunettes(st, monture, w=1.):
    o = []; r = (.0205, .0175) if st == 'ronde' else (.0235, .0190)
    for s in (1, -1):
        P = [(.1040 - .010 * abs(math.cos(a)) * (.6 if math.cos(a) * s > 0 else .1), 1.6455 + math.sin(a) * r[1] * (1 if st == 'ronde' or math.sin(a) > 0 else 1.15), (.0335 + math.cos(a) * r[0] * s) * s) for a in np.linspace(0, 6.283, 33)]; o.append(objet_(*tubeP(P, .0015, 7), monture, 'poli', 'tete')); Q = V(P[:-1]); c = Q.mean(0) + V((.002, 0, 0)); v = np.vstack([Q, c]); f = V([[i, (i + 1) % 32, 32] for i in range(32)]); m = objet_(v, f, 0x3a2a1c if st == 'soleil' else 0xdfe8ea, 'verreS' if st == 'soleil' else 'verreC', 'tete'); m['n'] = np.tile(V((1., 0, 0)), (33, 1)); o.append(m)
        o.append(objet_(*tubeP([(.094, 1.650, .0565 * s), (.070, 1.651, .0735 * s * w), (.020, 1.650, .0815 * s * w), (-.012, 1.645, .0825 * s * w), (-.024, 1.630, .080 * s * w)], .0015, 6), monture, 'poli', 'tete'))
    o.append(objet_(*tubeP([(.1050, 1.649, .0135), (.1085, 1.6515, 0), (.1050, 1.649, -.0135)], .0014, 6), monture, 'poli', 'tete')); return o


def sangle(pts, l, col, mat, rig, ep=.0022):
    """ruban plat epousant des points donnes avec leur normale : (x, y, z, nx, ny, nz)"""
    P = V([p[:3] for p in pts], float); N = V([p[3:] for p in pts], float); T = np.gradient(P, axis=0); B = np.cross(T, N); B /= np.linalg.norm(B, axis=1)[:, None]; v = np.concatenate([P + B * l / 2, P - B * l / 2, P + B * l / 2 + N * ep, P - B * l / 2 + N * ep]); n = len(P); f = []
    for i in range(n - 1):
        for a, b in ((2, 3), (0, 2), (3, 1)): p, q = a * n + i, b * n + i; f += [[p, q, q + 1], [p, q + 1, p + 1]]
    m = objet_(v, V(f), col, mat, rig); return m


def boite(c, d, col, mat, rig, ry=0., rz=0.):
    v = V([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * V(d); F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; q = []; f = []
    for k in F: i = len(q); q += [v[j] for j in k]; f += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    q = V(q); a, b = math.cos(rz), math.sin(rz); q = np.stack([q[:, 0] * a - q[:, 1] * b, q[:, 0] * b + q[:, 1] * a, q[:, 2]], 1); a, b = math.cos(ry), math.sin(ry); q = np.stack([q[:, 0] * a + q[:, 2] * b, q[:, 1], -q[:, 0] * b + q[:, 2] * a], 1); f = V(f); fn = np.cross(q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]); s = (fn * q[f].mean(1)).sum(1) < 0; f[s] = f[s][:, ::-1]; return objet_(q + V(c), f, col, mat, rig)


GENS = dict(
    anselme=dict(taille=1.80, peau=0x7a4f35, levre=0x6b3a30, poil=0x2a2422, iris=0x3a2416, tete=dict(large=1.02, nez=1.22, levres=1.28, machoire=1.04, age=.8, joues=.2), corps=dict(ventre=.25, epaules=1.04, muscle=1.04), coupe=dict(coupe='ras', large=1.02), barbe=.5, haut=('chemise', 0x2c5a4b, 0xefe4c8), bas=('pantalon', 0xd8c8a0), souliers=0x5a3622, chapeau=('paille', 0xe2c88f, 0x2c5a4b), badge=1, montre=1),
    loic=dict(taille=1.77, peau=0xc99572, levre=0xa8645a, poil=0x5a3a22, iris=0x5a7a8a, tete=dict(large=.99, nez=1.02, machoire=1.05, menton=1.1, age=.35), corps=dict(muscle=1.02), coupe=dict(coupe='court', large=.99), haut=('polo', 0xb8573a, 0xefe4c8), bas=('pantalon', 0x5b5648), souliers=0x2a2522, chapeau=('casque', 0, 0), lunettes=('soleil', 0xb08a4a), badge=1, montre=1),
    ines=dict(taille=1.70, peau=0xb98a66, levre=0xa45a50, poil=0x1d1613, iris=0x4a3018, tete=dict(large=.94, nez=.84, levres=1.12, machoire=.82, menton=.84, yeux=1.22, cou=.82, age=0., arcade=.72, joues=.12), corps=dict(fem=.8, epaules=.88, muscle=.80, mains=.88, hanches=1.0), coupe=dict(coupe='queue', large=.95), haut=('tshirt', 0xe9dfc8, 0xc4623a), gilet=0x6f7a58, bas=('short', 0x7d6a4c), souliers=0x6b4a30, chaussettes=0xd9d2c0, appareil=1),
    armand=dict(taille=1.71, peau=0xd7a586, levre=0xb56f64, poil=0x9a948c, iris=0x6a7f6a, tete=dict(large=1.07, nez=1.18, joues=1., machoire=1.10, age=.9, cou=1.12), corps=dict(ventre=1.15, muscle=.98), coupe=dict(coupe='couronne', large=1.07), moustache=0x9a948c, haut=('chemise', 0xcfe0e0, 0x3f7f86, 'raye'), bas=('short', 0xc7b48a), souliers=0x7a5236, chaussettes=0xe9e2d2, chapeau=('bob', 0xe6d8b6, 0xb89f6a), montre=1),
    odile=dict(taille=1.63, peau=0xdcae92, levre=0xb84a48, poil=0xb9b2a8, iris=0x4f6f86, tete=dict(large=.99, nez=.98, joues=.5, levres=1.05, machoire=.88, menton=.88, cou=.86, age=.55, yeux=1.10, arcade=.78), corps=dict(fem=.9, ventre=.35, epaules=.88, muscle=.82, mains=.86, hanches=1.06), coupe=dict(coupe='carre', large=.99), haut=('robe', 0xe7d4ae, 0xc4623a, 'fleurs'), souliers=0xa86a42, chapeau=('capeline', 0xead7a6, 0xc4623a), lunettes=('ronde', 0x9a5a3a), collier=1),
    basile=dict(taille=1.84, peau=0xe0b497, levre=0xb0726a, poil=0x6a4a2e, iris=0x4a4a3a, tete=dict(large=.93, nez=1.10, machoire=.95, menton=1.05, age=.45, cou=.92), corps=dict(epaules=.95, muscle=.84), coupe=dict(coupe='court', large=.93), barbe=.25, haut=('veste', 0xe4d9c0, 0xf1ece0), bas=('pantalon', 0xe0d4ba), souliers=0x6a452c, lunettes=('ronde', 0x3a2a1c), carnet=1),
    solene=dict(taille=1.73, peau=0x5a3826, levre=0x5a2c26, poil=0x14100e, iris=0x2a180e, tete=dict(large=.97, nez=1.08, levres=1.25, machoire=.86, menton=.88, yeux=1.16, cou=.84, age=.15, arcade=.78), corps=dict(fem=.7, epaules=.92, muscle=.90, mains=.90), coupe=dict(coupe='chignon', large=.97), haut=('chemise', 0x8a7a55, 0x5f5238), bas=('pantalon', 0x4d4a3a), souliers=0x3a2a20, badge=1, montre=1))


def fait(nom, FIN=1.):
    g = GENS[nom]; T = []; hT = .0021 if FIN >= 1 else .0032; peau = lin(g['peau']); lev = lin(g['levre']); poil = lin(g['poil']); haut = g['haut']; st = haut[0]
    def met(m, mat, col=None, rig=None): m['mat'] = mat; m['rig'] = rig; m['c'] = np.tile(lin(col), (len(m['v']), 1)) if col is not None else m['c']; m['a'] = None; T.append(m); return m
    # visage, cou
    sc = sc_(); tete(sc, g['tete']); H = maille(sc, hT, int(15000 * FIN), lo=(-.13, 1.39, 0), hi=(.14, 1.79, .11)); coupe(H, (0, 1.405, 0), (0, -1, 0)); v = H['v']; c = np.tile(peau, (len(v), 1)); x, y, z = v.T; az = abs(z)
    def vers(col, k): nonlocal c; k = np.clip(k, 0, 1)[:, None]; c = c * (1 - k) + col * k
    rouge = peau * V([1.10, .84, .80]); gau = lambda cx, cy, cz, r: np.exp(-(((x - cx) ** 2 + (y - cy) ** 2 + (az - cz) ** 2) / r ** 2)); vers(rouge, .55 * gau(.070, 1.612, .046, .022) + .6 * gau(.112, 1.610, .004, .016) + .5 * gau(-.004, 1.633, .082, .024)); vers(peau * .72, .55 * gau(.085, 1.640, .031, .013) * (y < 1.642)); vers(peau * .82, .35 * (fbm(v * 60, 1., 3, 5) > .25) * (g['tete'].get('age', 0) + .15)); vers(peau * 1.10, .5 * gau(.100, 1.700, .0, .045))
    lv = g['tete'].get('levres', 1.); L = np.clip(1 - (((y - 1.5792) / (.0092 * lv)) ** 2 + (az / .0262) ** 2), 0, 1) ** .45 * (x > .075); vers(lev, L * .92); vers(V([.20, .06, .05]), ((abs(y - 1.57905) < .0016) & (az < .0225) & (x > .060) & (x < .1005)) * .75); vers(V([.10, .05, .04]), gau(.1075, 1.6005, .0062, .0045) * .8)
    if g.get('barbe'): b = np.clip((1.606 - y) / .02, 0, 1) * np.clip((x + .005) / .02, 0, 1) * np.clip((y - 1.528) / .015, 0, 1) * (1 - L) * (.55 + .45 * (fbm(v * 420, 1., 2, 8) > 0)); b *= 1 - .75 * gau(.095, 1.590, .036, .010); vers(poil * .9 + peau * .1, b * g['barbe'])
    if g['coupe']['coupe'] in ('ras', 'court', 'queue', 'chignon'): vers(poil * .7 + peau * .3, np.clip((y - 1.690 + (x < .055) * .05 + .06 * (x < 0)) / .02, 0, 1) * np.clip((.085 - x) / .02, 0, 1) * .8)
    H['c'] = np.clip(c, 0, 1); met(H, 'peau')
    # sourcils, moustache, cils
    w = g['tete'].get('large', 1.); s2 = sc_(); f_ = g['corps'].get('fem', 0); 
    def peau_(y, z, d=0.):
        a, b = .03, .15
        for _ in range(24): m_ = (a + b) / 2; (a, b) = (m_, b) if S.fieldv(H['P'], H['Q'], V([[m_, y, z]], float))[0][0] < 0 else (a, m_)
        return (a + d, y, z)
    s2.chain([peau_(1.6600, .0120), peau_(1.6655, .0240), peau_(1.6665, .0370), peau_(1.6605, .0500 * w)], [.0022 - .0007 * f_, .0026 - .0010 * f_, .0021 - .0007 * f_, .0008], 'tete', k=.003)
    if g.get('moustache'): s2.chain([peau_(1.5930, .001), peau_(1.5920, .0120), peau_(1.5865, .0230), peau_(1.5775, .0320)], [.0056, .0072, .0058, .0020], 'tete', k=.004)
    met(maille(s2, .0016, int(1500 * FIN), plis=lambda v: .0009 * np.sin(v[:, 1] * 2600 + v[:, 2] * 1700 + 3 * fbm(v * 300, 1., 2, 3))), 'cheveux', g['poil'], None)
    s3 = sc_(); s3.chain([(.0925, 1.6500, .0205), (.0935, 1.6530, .0310), (.0850, 1.6500, .0432)], [.0009, .0013, .0010], 'tete', k=.001); met(maille(s3, .0008, 420), 'cheveux', 0x120c0a, None)
    ch = cheveux(g['coupe'], .0036 if FIN >= 1 else .005, int(8000 * FIN)); 
    if ch is not None:
        if g.get('chapeau', ('',))[0] in ('paille', 'capeline', 'bob'): coupe(ch, (0, 1.735, 0), (0, 1, 0))
        met(ch, 'cheveux', g['poil'], None)
    T.extend(yeux(g['iris']))
    # corps
    C = g['corps']; court = g.get('bas', ('robe',))[0] in ('short', 'robe'); sc = sc_(); corps(sc, C, jambes=court); K = maille(sc, .0042 if FIN >= 1 else .006, int(13000 * FIN)); coupe(K, (0, 1.36, .16), (0, .45, -1), ou=lambda v: v[:, 2] > 0) if 0 else None; v = K['v']; c = np.tile(peau, (len(v), 1)); y = v[:, 1]; d = np.linalg.norm((v - V((.02, .93, .53))) * 1, axis=1); d = np.minimum(d, np.linalg.norm(v - V((.02, .93, -.53)), axis=1)); c = c * (1 - .16 * np.exp(-(d / .06) ** 2))[:, None] * V([1.0, .975, .96]); K['c'] = np.clip(c, 0, 1); met(K, 'peau')
    champs = []; pl = [((-.015, 1.20, .335), .09), ((0, 1.40, .17), .09), ((.05, 1.02, .05), .12)]
    def garde(m): champs.append((m['P'], m['Q'])); return m
    e = .010; ep = .0; k_ = 'tissu' + {'raye': '1', 'fleurs': '2'}.get(haut[3] if len(haut) > 3 else '', '')
    if st == 'robe':
        s = sc_(); tronc(s, C, e, 1.0); s.chain([(0, 1.06, 0), (0, .95, 0), (0, .80, 0), (.004, .62, 0), (.006, .45, 0)], [.155, .190, .222, .262, .300], 'bassin', k=.06, fl=(1, 0, 0), f=.80); q, d = manche(s, .26, .060, 1.18, .006); m = maille(s, .0060, int(9000 * FIN), plis=lambda v: plis_(pl, .004)(v) + .016 * np.clip((1.0 - v[:, 1]) / .5, 0, 1) * np.sin(np.arctan2(v[:, 2], v[:, 0]) * 13 + .8 * np.sin(v[:, 1] * 9))); coupe(m, q, d, ou=lambda v: v[:, 2] > .19); coupe(m, q * (1, 1, -1), d * (1, 1, -1), ou=lambda v: v[:, 2] < -.19); coupe(m, (0, .56, 0), (0, -1, 0), ou=lambda v: abs(v[:, 2]) < .40); coupe(m, 0, encolure(.074, .074, .012)); garde(met(m, k_, haut[1]))
        s = sc_(); [s.chain([(-.004 + .112 * math.cos(a) * 0, 1.055, 0), (-.004, 1.075, 0)], [.158 + .022 * C.get('ventre', 0), .157 + .022 * C.get('ventre', 0)], 'dos', k=.02, fl=(1, 0, 0), f=.72) for a in (0,)]; m = maille(s, .004, 2200); coupe(m, (0, 1.045, 0), (0, -1, 0)); coupe(m, (0, 1.088, 0), (0, 1, 0)); met(m, 'cuir', haut[2])
    else:
        L, R, ev = dict(chemise=(.31, .057, 1.12), polo=(.29, .057, 1.06), tshirt=(.27, .053, 1.04), veste=(.93, .059, 1.04))[st]; s = sc_(); tronc(s, C, e + (.012 if st == 'veste' else 0), .93); q, d = manche(s, L, R, ev, .004 if C.get('fem') else .006); hx = .945 if st in ('chemise', 'polo') else .93 if st == 'tshirt' else .86
        if st == 'veste': s.chain([(0, .95, 0), (0, .84, 0)], [.182, .192], 'bassin', k=.05, fl=(1, 0, 0), f=.74); s.chain([(.135, 1.47, 0), (.150, 1.36, 0), (.160, 1.24, 0)], [.075, .052, .018], 'torse', k=.006, op=SUB)
        m = maille(s, .0052 if FIN >= 1 else .008, int(11000 * FIN), plis=plis_(pl, .0078 if st != 'veste' else .0072, gr=sum(map(ord, nom)) % 17)); coupe(m, q, d, ou=lambda v: v[:, 2] > .19 if L < .6 else v[:, 2] > .30); coupe(m, q * (1, 1, -1), d * (1, 1, -1), ou=lambda v: v[:, 2] < -.19 if L < .6 else v[:, 2] < -.30); coupe(m, (0, hx, 0), (0, -1, 0), ou=lambda v: abs(v[:, 2]) < .30); coupe(m, 0, encolure(*((.070, .068, .010) if st == 'tshirt' else (.082, .077, .006)))); garde(met(m, k_, haut[1]))
        P, Q = m['P'], m['Q']
        def surf(y, z, av=1, d=.003):
            a, b = 0., .35 * av
            for _ in range(26): c_ = (a + b) / 2; (a, b) = (c_, b) if S.fieldv(P, Q, V([[c_, y, z]], float))[0][0] < 0 else (a, c_)
            n = S.grad(P, Q, V([[a, y, z]], float), .01)[0]; return (a + n[0] * d, y + n[1] * d, z + n[2] * d, *n)
        # col, patte de boutonnage, boutons, poches, ecusson
        if st in ('chemise', 'polo', 'veste'):
            if True:
                for s_ in (1, -1):
                    B = []; F = []; n_ = 22
                    for i in range(n_ + 1):
                        a = lerp_(.10, math.pi, i / n_); r0 = V((-.012 + math.cos(a) * .078, 1.470 - .024 * math.cos(a), math.sin(a) * .073 * s_)); h_ = .034; o_ = V((math.cos(a), 0, math.sin(a) * s_)); av_ = max(0, math.cos(a)); 
                        def hors(p):
                            for _ in range(40):
                                if S.fieldv(P, Q, p[None].astype(float))[0][0] > .0095: break
                                p = p + V((0, .0022, 0)) + o_ * .0006
                            return p
                        B += [r0, r0 + V((0, h_ * (1 - .35 * av_), 0)) + o_ * .004, r0 + V((0, h_ * (1 - .35 * av_) - .003, 0)) + o_ * .010, hors(r0 + o_ * (.018 + .008 * av_) + V((0, .010 - .010 * av_, 0))), hors(r0 + o_ * (.028 + .020 * av_) + V((0, -.014 - .024 * av_, 0)))]
                        if i: k = (i - 1) * 5; F += [[k + j, k + j + 1, k + j + 6] for j in range(4)] + [[k + j, k + j + 6, k + j + 5] for j in range(4)]
                    T.append(objet_(V(B), V(F) if s_ > 0 else V(F)[:, ::-1], haut[2], 'tissu', None))
            Y = np.linspace(1.425 if st != 'veste' else 1.24, hx + .012, 16); T.append(sangle([surf(y, .004, d=.0024) for y in Y], .030, haut[1], 'tissu', None))
            for y in np.linspace(1.40 if st != 'veste' else 1.20, hx + .06, 6 if st == 'chemise' else 3): p = surf(y, .004, d=.0052); a_, f__ = rev([(.0001, .0014), (.0045, .0014), (.0055, 0), (.0001, 0)], 12); N_ = V(p[3:]); u = np.cross(N_, (0, 1, 0)); u /= np.linalg.norm(u); w_ = np.cross(N_, u); T.append(objet_(V(p[:3]) + a_[:, [0]] * u + a_[:, [2]] * w_ + a_[:, [1]] * N_, f__, 0xf2ead8 if st != 'veste' else 0x6b4a30, 'plastique', None))
            for s_ in ((1, -1) if st != 'polo' else (1,)):
                for a_, b_, l_ in ((1.330, 1.262, .062), (1.338, 1.316, .068)): T.append(sangle([surf(y, .074 * s_, d=.0030 + (.0016 if l_ > .064 else 0)) for y in np.linspace(a_, b_, 6)], l_, haut[1], 'tissu', None))
        if st == 'veste':
            for s_ in (1, -1): T.append(sangle([surf(y, z * s_, d=.006) for y, z in ((1.40, .062), (1.36, .060), (1.31, .048), (1.26, .030), (1.22, .014))], .052, haut[1], 'tissu', None))
            s = sc_(); tronc(s, C, .004, .95); m = maille(s, .006, 3000, plis=plis_(pl, .003)); coupe(m, (0, 1.10, 0), (0, -1, 0)); coupe(m, 0, encolure()); met(m, 'tissu', haut[2]); st = 'veste'
        if g.get('badge'): p = surf(1.352, -.075, d=.006); T.append(boite(p[:3], (.004, .020, .058), 0xd9a441, 'poli', 'torse', ry=.30)); T.append(boite(V(p[:3]) + V((.0014, 0, 0)), (.004, .014, .050), 0x2c5a4b, 'plastique', 'torse', ry=.30))
        if g.get('gilet'):
            s = sc_(); tronc(s, C, .021, .95); m = maille(s, .0055, int(6000 * FIN), plis=plis_(pl, .0045, gr=5)); coupe(m, (0, .965, 0), (0, -1, 0)); coupe(m, 0, encolure(.085, .085, .02)); [coupe(m, (0, 1.38, .158 * a), (0, .25, a)) for a in (1, -1)]; coupe(m, 0, lambda v: np.where(v[:, 0] > 0, .040 + .05 * np.clip((v[:, 1] - 1.25) / .2, 0, 1) - abs(v[:, 2]), -1.)); garde(met(m, 'tissu', g['gilet'])); P, Q = m['P'], m['Q']
            for s_ in (1, -1):
                for y0, h_, l_ in ((1.09, .085, .080), (1.27, .062, .062)): T.append(sangle([surf(y, .098 * s_, d=.007) for y in np.linspace(y0, y0 - h_, 6)], l_, g['gilet'], 'tissu', None)); T.append(sangle([surf(y, .098 * s_, d=.0095) for y in np.linspace(y0 + .006, y0 - .018, 4)], l_ + .006, g['gilet'], 'tissu', None))
        if g.get('appareil'):
            A = [surf(y, z, d=.012) for y, z in ((1.44, .060), (1.36, .056), (1.27, .048), (1.18, .036))]; [T.append(sangle([(a[0], a[1], a[2] * s_, a[3], a[4], a[5] * s_) for a in A], .024, 0x3a2f28, 'cuir', None)) for s_ in (1, -1)]; o = V(surf(1.165, 0, d=.034)[:3]); T += [boite(o, (.040, .078, .128), 0x1c1e1f, 'plastique', 'torse'), boite(o + V((0, .046, 0)), (.034, .022, .048), 0x1c1e1f, 'plastique', 'torse'), boite(o + V((.001, .020, 0)), (.041, .012, .126), 0xb9bcba, 'poli', 'torse')]; v, f = rev([(.001, 0), (.030, 0), (.031, .03), (.028, .034), (.030, .036), (.030, .058), (.026, .060), (.024, .054), (.001, .050)], 26); T.append(objet_(o + V((.018, -.004, 0)) + np.stack([v[:, 1], v[:, 0], v[:, 2]], 1), f[:, ::-1], 0x202224, 'plastique', 'torse'))
    if g.get('bas'):
        b = g['bas']; s = sc_(); h_ = C.get('hanches', 1.); f_ = C.get('fem', 0); vt = C.get('ventre', 0); s.chain([(0, 1.03 - .02 * vt, 0), (-.004, .97, 0), (-.006, .90, 0)], [(.150 + .008 * f_) * h_ + .010 * vt, (.164 + .018 * f_) * h_ + .008 * vt, .150 * h_], 'bassin', k=.05, fl=(1, 0, 0), f=.74); s.ell((-.055, .925, .062), (.068, .080, .074), 'bassin', k=.05); vt and s.ell((.045, 1.02, 0), (.08 + .025 * vt, .07, .12), 'bassin', k=.06); lg = b[0] == 'pantalon'
        s.chain([(0, .905, .088), (.004, .75, .099), (.005, .62, .104), (.004, .50, .108)] + ([(-.004, .36, .111), (-.010, .20, .112), (-.008, .06, .112), (-.008, .02, .112)] if lg else [(.0, .46, .108)]), [.093, .086, .078, .070, .066, .064, .068, .068] if lg else [.090, .085, .081, .080, .081], 'cuisseG', k=.035); m = maille(s, .0056 if FIN >= 1 else .008, int(9000 * FIN), plis=plis_([((.02, .50, .108), .11), ((.0, .10, .112), .10), ((.03, .90, .05), .10)], .0072, gr=3)); coupe(m, (0, .032 if lg else .545, 0), (0, -1, 0)); coupe(m, (0, 1.015, 0), (0, 1, 0)); garde(met(m, 'tissu', b[1])); P, Q = m['P'], m['Q']
        if st != 'veste':
            r_ = []; 
            for a in np.linspace(0, 6.283, 41):
                lo, hi = 0., .32; dd = V((math.cos(a), 0, math.sin(a)))
                for _ in range(24): c_ = (lo + hi) / 2; (lo, hi) = (c_, hi) if S.fieldv(P, Q, (V((0, .995, 0)) + dd * c_)[None].astype(float))[0][0] < 0 else (lo, c_)
                r_.append((*(V((0, .995, 0)) + dd * (lo + .003)), *dd))
            T.append(sangle(r_, .034, 0x4a2f1f, 'cuir', None, .004)); p = max(r_, key=lambda q: q[0]); T.append(boite(V(p[:3]) + V((.005, 0, 0)), (.004, .036, .046), 0xb98f4a, 'poli', 'bassin'))
    # chaussures, chaussettes
    s = sc_(); s.chain([(-.030, .125, .112), (-.028, .080, .112), (-.036, .045, .112)], [.042, .040, .036], 'piedG', k=.02); s.chain([(-.050, .042, .112), (.020, .046, .114), (.095, .036, .120), (.150, .032, .124)], [.036, .042, .043, .031], 'piedG', k=.02, fl=(0, 1, 0), f=.86); s.ell((.045, .066, .114), (.060, .030, .034), 'piedG', k=.02); m = maille(s, .0042, int(4200 * FIN), plis=lambda v: .0012 * np.sin(v[:, 0] * 260) * np.exp(-((v[:, 0] - .085) / .03) ** 2)); coupe(m, (0, .012, 0), (0, -1, 0)); coupe(m, (0, .118 if not court else .112, 0), (0, 1, 0)); met(m, 'cuir', g['souliers'])
    s = sc_(); s.chain([(-.058, .012, .112), (.020, .012, .114), (.095, .012, .120), (.152, .012, .124)], [.034, .034, .041, .031], 'piedG', k=.02, fl=(0, 1, 0), f=.36); m = maille(s, .0040, 1500); coupe(m, (0, .001, 0), (0, -1, 0)); met(m, 'plastique', 0x2a2420)
    if g.get('chaussettes'): s = sc_(); s.chain([(-.026, .10, .112), (-.022, .19, .112), (-.022, .22, .112)], [.040, .044, .048], 'tibiaG', k=.02); m = maille(s, .004, 1800, plis=lambda v: .0007 * np.sin(v[:, 1] * 420)); coupe(m, (0, .205, 0), (0, 1, 0)); met(m, 'tissu', g['chaussettes'])
    if g.get('chapeau'): T += chapeau(*g['chapeau'], g['tete'].get('large', 1.))
    if g.get('lunettes'): T += lunettes(*g['lunettes'], g['tete'].get('large', 1.))
    if g.get('collier'): P, Q = T[[i for i, t in enumerate(T) if t['mat'].startswith('tissu')][0]]['P'], None; [T.append((lambda v, f: objet_(v * .0062 + V((.052 + .050 * math.cos(a * .9) - .02, 1.452 - .050 * math.cos(a * .9), math.sin(a) * .066)), f, 0xc4623a if i % 2 else 0xe9d2a4, 'plastique', 'torse'))(*rev([(.001, -1), (.7, -.7), (1, 0), (.7, .7), (.001, 1)], 8))) for i, a in enumerate(np.linspace(-1.5, 1.5, 23))]
    M, A_, B_ = V((.015, 1.005, .470)), V((-.015, 1.195, .335)), 0; u = (M - A_) / np.linalg.norm(M - A_)
    if g.get('montre'): a = np.cross(u, (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(u, a); c0 = M - u * .030; T.append(objet_(*tubeP([c0 + a * math.cos(t) * .029 + b * math.sin(t) * .0265 for t in np.linspace(0, 6.283, 25)], .0040, 6), 0x3a2a20, 'cuir', 'avantG')); v, f = rev([(.0001, .006), (.013, .006), (.016, .004), (.016, 0)], 20); n = a; T.append(objet_(c0 + n * .028 + v[:, [0]] * u + v[:, [2]] * b + v[:, [1]] * n, f, 0xe6d8b6, 'poli', 'avantG'))
    if g.get('carnet'): o = V((.05, .905, -.545)); T.append(boite(o, (.105, .150, .012), 0x7a2f22, 'cuir', 'mainD', ry=.2)); T.append(boite(o, (.100, .144, .0135), 0xf1ead6, 'plastique', 'mainD', ry=.2))
    # occlusion, poids, dessous sombres
    for m in T:
        if m.get('a') is None: m['a'] = ao(m, champs + ([(m['P'], m['Q'])] if 'P' in m else [])) if len(m['v']) else np.ones(0); m['a'] = m['a'] if m['mat'] != 'peau' else .58 + .42 * m['a']
        m['J'], m['W'] = poids(m['v'], m.get('rig')) if m.get('rig') else poids(m['v'])
        if m['mat'] == 'cheveux' or m['mat'] == 'paille': m['J'], m['W'] = (lambda J, W: (J, W))(*poids(m['v'], 'tete')) if nom != 'ines' or m['mat'] == 'paille' else poids(m['v'], 'tete')
    if g['tete'].get('age') is not None: pass
    fus = {}
    for m in T: fus.setdefault(m['mat'], []).append(m)
    o = []
    for k, L in fus.items(): n = np.cumsum([0] + [len(m['v']) for m in L]); o.append(dict(mat=k, v=np.vstack([m['v'] for m in L]), n=np.vstack([m['n'] for m in L]), c=np.vstack([m['c'] for m in L]), a=np.concatenate([m['a'] for m in L]), J=np.vstack([m['J'] for m in L]), W=np.vstack([m['W'] for m in L]), f=np.vstack([m['f'] + n[i] for i, m in enumerate(L)])))
    return o


def lerp_(a, b, t): return a + (b - a) * t


def ecris(nom):
    for suf, F in (('', 1.), ('_l', .30)): T = fait(nom, F); np.savez_compressed(f'{OUT}/{nom}{suf}.npz', mats=[t['mat'] for t in T], **{f'{k}{i}': t[k].astype(np.float32 if k in 'vncaW' else np.int32) for i, t in enumerate(T) for k in 'vncaJWf'}); print(nom + suf, sum(len(t['f']) for t in T), 'triangles', {t['mat']: len(t['f']) for t in T}, flush=True)


def assemble():
    h = {'os': OS, 'gens': {}}; D = bytearray()
    def met(a): D.extend(b'\0' * (-len(D) % 4)); o = len(D); D.extend(a.tobytes()); return o
    for nom in GENS:
        g = h['gens'][nom] = dict(taille=GENS[nom]['taille'], lod=[])
        for suf in ('', '_l'):
            Z = np.load(f'{OUT}/{nom}{suf}.npz'); L = []
            for i, m in enumerate(Z['mats']):
                q = lambda k: Z[f'{k}{i}']; W = np.round(q('W') * 255).astype(int); W[:, 0] += 255 - W.sum(1); f = q('f'); L.append([str(m), len(q('v')), f.size, 4 if len(q('v')) > 65535 else 2, [met(np.round(q('v') * 12000).astype(np.int16)), met(np.round(np.clip(q('n'), -1, 1) * 127).astype(np.int8)), met(np.round(np.clip(q('c'), 0, 1) * 255).astype(np.uint8)), met(np.round(q('a') * 255).astype(np.uint8)), met(q('J').astype(np.uint8)), met(np.clip(W, 0, 255).astype(np.uint8)), met(f.astype(np.uint32 if len(q('v')) > 65535 else np.uint16))]])
            g['lod'].append(L)
    j = json.dumps(h, separators=(',', ':')).encode(); j += b' ' * (-(len(j) + 4) % 4); z = base64.b64encode(zlib.compress(struct.pack('<I', len(j)) + j + bytes(D), 9)); open('../data/gens.txt', 'wb').write(z); print('gens', round(len(D) / 1e6, 2), 'Mo ->', round(len(z) / 1e6, 2))


if __name__ == '__main__':
    A = sys.argv[1:] or list(GENS)
    if A == ['assemble']: assemble()
    else: [ecris(n) for n in A]
