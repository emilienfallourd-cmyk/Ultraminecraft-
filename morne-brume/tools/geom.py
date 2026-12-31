"""Outils de modelage du parc : solides aux aretes adoucies, tournage, balayage, coussins, toiles ; normales par angle, fil du bois, occlusion.
Repere : y vers le haut, metres. Un objet = Piece() ; chaque solide recoit une matiere (M de atelier.js) et une couleur sRGB."""
import numpy as np, math
import bpy  # rend disponibles les modules de calcul mathutils
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
FIN = [1.0]  # finesse : 1 = modele complet, .5 = version telephone


def ns(n, mini=3): return max(mini, int(round(n * FIN[0])))


def rot(rx=0, ry=0, rz=0):
    c, s = math.cos, math.sin
    X = np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]]); Y = np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]]); Z = np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]])
    return Y @ X @ Z


def hexa(c): return ((c >> 16) & 255, (c >> 8) & 255, c & 255) if isinstance(c, int) else c


class Piece:
    def __init__(s): s.p = []; s.pile = [(np.eye(3), np.zeros(3))]; s.R = np.random.default_rng(7)

    # --- pile de transformations : with-less, on empile et on depile
    def va(s, x=0, y=0, z=0, rx=0, ry=0, rz=0, e=1.):
        A, b = s.pile[-1]; s.pile.append((A @ rot(rx, ry, rz) * e, b + A @ np.array([x, y, z], float))); return s

    def rend(s, n=1):
        for _ in range(n): s.pile.pop()
        return s

    def ajoute(s, m, c, V, F, uv=None, angle=38, fibre=None, dec=True):
        """V sommets, F faces (triangles ou quads), uv par coin ou None (projection en metres, fil selon la plus grande longueur)"""
        V = np.asarray(V, float); T = []; U = []
        for k, f in enumerate(F):
            u = uv[k] if uv is not None else None
            for i in range(1, len(f) - 1): T.append((f[0], f[i], f[i + 1])); U.append((u[0], u[i], u[i + 1]) if u is not None else None)
        T = np.array(T, int); a, b, c_ = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.cross(b - a, c_ - a); ar = np.linalg.norm(n, axis=1); ok = ar > 1e-12; T = T[ok]; n = n[ok] / ar[ok, None]; ar = ar[ok]
        if uv is None:
            e = V.max(0) - V.min(0); f0 = int(np.argmax(e)) if fibre is None else fibre; o = s.R.uniform(0, 7, 2) if dec else np.zeros(2); W = V[T]; U = np.zeros((len(T), 3, 2)); ax = np.argmax(np.abs(n), 1)
            for k in range(3):
                r = [i for i in range(3) if i != k]; q = ax == k
                if f0 in r: u_, v_ = f0, [i for i in r if i != f0][0]
                else: u_, v_ = r
                U[q, :, 0] = W[q][:, :, u_] + o[0]; U[q, :, 1] = W[q][:, :, v_] + o[1]
        else: U = np.array([u for u, k in zip(U, ok) if k], float)
        # normales : moyenne ponderee par l'aire des faces voisines a moins de `angle`
        N = np.zeros((len(T), 3, 3)); co = math.cos(math.radians(angle)); vo = {}
        for i, t in enumerate(T):
            for v in t: vo.setdefault(v, []).append(i)
        for v, L in vo.items():
            L = np.array(L); nn = n[L]; w = (nn @ nn.T > co); q = (w * ar[L][None]) @ nn; q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
            for j, i in enumerate(L): N[i][T[i] == v] = q[j]
        A, b_ = s.pile[-1]; e = abs(np.linalg.det(A)) ** (1 / 3); s.p.append(dict(m=m, c=hexa(c), P=(V[T] @ A.T + b_).reshape(-1, 3), N=(N @ A.T / e).reshape(-1, 3), U=U.reshape(-1, 2))); return s

    # --- solides
    def boite(s, m, c, x, y, z, sx, sy, sz, r=.006, k=1, rx=0, ry=0, rz=0, fibre=None, gonfle=0., angle=38, base=True):
        """pave aux aretes arrondies ; (x, y, z) = centre de la base (ou centre si base=False)"""
        h = np.array([sx, sy, sz]) / 2; r = min(r, h.min() * .98); k = max(1, int(round(k * FIN[0]))); i = np.concatenate([np.linspace(-1, 0, k + 1), np.linspace(0, 1, k + 1)]); g = len(i); V = []; F = []; mil = 0
        if gonfle: mil = ns(6, 2)
        for ax in range(3):
            u, v = [(1, 2), (2, 0), (0, 1)][ax]
            for sg in (-1, 1):
                def L(q):
                    H = h[q] - r; a = np.concatenate([-H + r * np.linspace(-1, 0, k + 1), np.linspace(-H, H, mil + 2)[1:-1] if mil else [], H + r * np.linspace(0, 1, k + 1)]); return a
                a, b = L(u), L(v); o = len(V); nb = len(b)
                for p in a:
                    for q in b: w = np.zeros(3); w[ax] = sg * h[ax]; w[u] = p; w[v] = q; V.append(w)
                for p in range(len(a) - 1):
                    for q in range(nb - 1): f = (o + p * nb + q, o + (p + 1) * nb + q, o + (p + 1) * nb + q + 1, o + p * nb + q + 1); F.append(f if sg > 0 else f[::-1])
        V = np.array(V); C = np.clip(V, -(h - r), h - r); d = V - C; l = np.linalg.norm(d, axis=1, keepdims=True); V = C + np.where(l > 1e-9, d / np.maximum(l, 1e-9) * r, 0)
        if gonfle: t = V / h; V = V * (1 + 0 * t) + np.stack([(1 - t[:, 1] ** 2) * (1 - t[:, 2] ** 2) * t[:, 0], (1 - t[:, 0] ** 2) * (1 - t[:, 2] ** 2) * t[:, 1], (1 - t[:, 0] ** 2) * (1 - t[:, 1] ** 2) * t[:, 2]], 1) * gonfle
        V, F = soude(V, F); s.va(x, y + (sy / 2 if base else 0), z, rx, ry, rz); s.ajoute(m, c, V, F, angle=angle, fibre=fibre); return s.rend()

    def tour(s, m, c, prof, seg=20, x=0, y=0, z=0, rx=0, ry=0, rz=0, angle=38, arc=6.283185, uvk=1., cote=None, doux=0):
        """solide de revolution, profil [(r, y)...] de bas en haut ; cote(a) deforme le rayon"""
        if doux: k_ = max(1, int(round(doux * FIN[0]))); q_ = courbe(np.array([(a, b, 0) for a, b in prof], float), np.zeros(len(prof)), k_)[0]; prof = [(a, b) for a, b, _ in q_]
        seg = ns(seg, 6); prof = [(max(r, 0), h) for r, h in prof]; L = np.concatenate([[0], np.cumsum([math.dist(prof[i], prof[i + 1]) for i in range(len(prof) - 1)])]); rm = max(r for r, _ in prof); V = []; F = []; UV = []; n = seg + 1
        for i, (r, h) in enumerate(prof):
            for j in range(n): a = arc * j / seg; q = r * (cote(a, h) if cote else 1); V.append((math.cos(a) * q, h, math.sin(a) * q))
        for i in range(len(prof) - 1):
            for j in range(seg):
                f = (i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1); F.append(f); UV.append([(L[q // n] * uvk, (q % n) / seg * rm * 6.283 * uvk) for q in f])
        if arc > 6.28: V, F = soude(np.array(V), F, garde=True)
        s.va(x, y, z, rx, ry, rz); s.ajoute(m, c, V, F, uv=UV, angle=angle); return s.rend()

    def cyl(s, m, c, a, b, r0, r1=None, seg=16, ch=.12, angle=38):
        """cylindre chanfreine de a vers b"""
        a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; d = b - a; L = np.linalg.norm(d); d /= L; e = min(ch * min(r0, r1), L * .3); u = np.array([0, 1., 0]) if abs(d[1]) < .95 else np.array([1., 0, 0]); x = np.cross(u, d); x /= np.linalg.norm(x); z = np.cross(x, d); A, B = s.pile[-1]; s.pile.append((A @ np.stack([x, d, z], 1), B + A @ a))
        s.tour(m, c, [(0, 0), (r0 - e, 0), (r0, e), (r1, L - e), (r1 - e, L), (0, L)] if e > 1e-5 else [(0, 0), (r0, 0), (r1, L), (0, L)], seg, angle=angle); return s.rend()

    def tube(s, m, c, pts, r, seg=10, lisse=4, bout=True, ferme=False, plat=None, angle=50):
        """tube le long d'une ligne ; r : rayon ou liste ; lisse : points intermediaires (Catmull-Rom) ; plat : (kx, kz) section ovale"""
        P = np.array(pts, float); n0 = len(P); R = np.array(r if hasattr(r, '__len__') else [r] * n0, float)
        if lisse > 1 and n0 > 2: P, R = courbe(P, R, max(1, int(round(lisse * (.5 + .5 * FIN[0])))), ferme)
        n = len(P); seg = ns(seg, 5); D = np.gradient(P, axis=0) if not ferme else np.roll(P, -1, 0) - np.roll(P, 1, 0); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-12; u = np.array([0, 1., 0]) if abs(D[0][1]) < .9 else np.array([1., 0, 0]); X = np.cross(u, D[0]); X /= np.linalg.norm(X); V = []; L = 0; UL = []
        kx, kz = plat or (1, 1)
        for i in range(n):
            X = X - D[i] * (X @ D[i]); X /= np.linalg.norm(X) + 1e-12; Z = np.cross(D[i], X); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0; UL.append(L)
            for j in range(seg): a = 6.283185 * j / seg; V.append(P[i] + (X * math.cos(a) * kx + Z * math.sin(a) * kz) * R[i])
        F = []; UV = []; m_ = n if ferme else n - 1; rm = R.max() * 6.283
        for i in range(m_):
            i2 = (i + 1) % n
            for j in range(seg): j2 = (j + 1) % seg; F.append((i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j)); u0, u1 = UL[i], UL[i] + (np.linalg.norm(P[i2] - P[i])); UV.append([(u0, j / seg * rm), (u0, (j + 1) / seg * rm), (u1, (j + 1) / seg * rm), (u1, j / seg * rm)])
        if bout and not ferme:
            for i, sg in ((0, 1), (n - 1, -1)): V.append(P[i] - D[i] * sg * R[i] * .25); q = len(V) - 1; F += [((q, i * seg + (j + 1) % seg, i * seg + j) if sg > 0 else (q, i * seg + j, i * seg + (j + 1) % seg)) for j in range(seg)]; UV += [[(0, 0), (.01, 0), (0, .01)]] * seg
        return s.ajoute(m, c, V, F, uv=UV, angle=angle)

    def decoupe(s, m, c, poly, ep, r=.004, x=0, y=0, z=0, rx=0, ry=0, rz=0, angle=30, fibre=None):
        """plaque decoupee : contour 2D (x, y) extrude de ep selon z, aretes chanfreinees"""
        P = np.array(poly, float); a = P[:, 0] @ np.roll(P[:, 1], -1) - P[:, 1] @ np.roll(P[:, 0], -1); P = P if a > 0 else P[::-1]; n = len(P); r = min(r, ep * .45); e1 = np.roll(P, -1, 0) - P; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-12; nr = np.stack([e1[:, 1], -e1[:, 0]], 1); b = nr + np.roll(nr, 1, 0); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True) ** 2, .3) / 2; I = P - b * r
        h = ep / 2; V = [(*p, h) for p in I] + [(*p, h - r) for p in P] + [(*p, -h + r) for p in P] + [(*p, -h) for p in I]; F = []
        for k in range(3):
            for i in range(n): j = (i + 1) % n; F.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j))
        for t in tessellate_polygon([[Vector((*p, 0)) for p in I]]):
            q = [I[i] for i in t]; o = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]); t = t if o > 0 else t[::-1]; F.append(tuple(t)); F.append(tuple(3 * n + i for i in t[::-1]))
        s.va(x, y, z, rx, ry, rz); s.ajoute(m, c, V, F, angle=angle, fibre=fibre); return s.rend()

    def toile(s, m, c, f, nu, nv, ep=.0, angle=70, uvk=None, ferme_u=False):
        """surface f(u, v) -> point, u et v dans [0, 1] ; ep : epaisseur (0 = deux faces confondues)"""
        nu, nv = ns(nu, 2), ns(nv, 2); G = np.array([[f(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)], float); lu = np.linalg.norm(np.diff(G, axis=0), axis=2).sum(0).mean(); lv = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1).mean(); lu, lv = uvk or (lu, lv); gu = np.gradient(G, axis=0); gv = np.gradient(G, axis=1); N = np.cross(gu, gv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12; e = max(ep, .0024) / 2; n = nv + 1; V = np.concatenate([(G + N * e).reshape(-1, 3), (G - N * e).reshape(-1, 3)]); o = len(V) // 2; F = []; UV = []; q = lambda i, j: (i / nu * lu, j / nv * lv)
        for i in range(nu):
            for j in range(nv): a = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; k = [x * n + y for x, y in a]; F.append(k); UV.append([q(*x) for x in a]); F.append([o + x for x in k[::-1]]); UV.append([q(*x) for x in a[::-1]])
        B = [[(i, 0) for i in range(nu + 1)], [(nu, j) for j in range(nv + 1)], [(i, nv) for i in range(nu, -1, -1)], [(0, j) for j in range(nv, -1, -1)]]
        for L in (B if ep > .002 else []):
            for a, b in zip(L[:-1], L[1:]): i, j = a[0] * n + a[1], b[0] * n + b[1]; F.append((i, o + i, o + j, j)); UV.append([q(*a), q(*a), q(*b), q(*b)])
        return s.ajoute(m, c, V, F, uv=UV, angle=angle)

    def boule(s, m, c, x, y, z, r, seg=16, e=(1, 1, 1), bas=0., haut=1.):
        k = max(4, seg // 2); P = [(math.sin(math.pi * t) * r, -math.cos(math.pi * t) * r) for t in np.linspace(bas, haut, k + 1)]; A, b = s.pile[-1]; s.pile.append((A @ np.diag(np.array(e, float)), b + A @ np.array([x, y, z], float))); q = len(s.p); s.tour(m, c, P, seg, angle=80); s.pile.pop(); N = s.p[q]['N'] / (np.array(e) ** 2 if s.pile[-1][0] is None else 1); s.p[q]['N'] = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); return s

    def balaye(s, m, c, prof, pts, ferme=False, angle=38):
        """moulure : section 2D (dehors, haut) promenee le long d'une ligne horizontale, coins en onglet"""
        P = np.array(pts, float); n = len(P); Q = np.array(prof, float); k = len(Q); V = []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); SQ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        for i in range(n):
            a = P[i] - P[i - 1] if i or ferme else P[1] - P[0]; b = P[(i + 1) % n] - P[i] if i < n - 1 or ferme else a; a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); na, nb = np.array([-a[2], 0, a[0]]), np.array([-b[2], 0, b[0]]); w = na + nb; w = w / max(w @ na, .2)
            for x, y in Q: V.append(P[i] + w * x + np.array([0, y, 0]))
        F = []; UV = []
        for i in range(n if ferme else n - 1):
            j = (i + 1) % n; l1 = L[i] + np.linalg.norm(P[j] - P[i])
            for q in range(k - 1): F.append((i * k + q, j * k + q, j * k + q + 1, i * k + q + 1)); UV.append([(L[i], SQ[q]), (l1, SQ[q]), (l1, SQ[q + 1]), (L[i], SQ[q + 1])])
        if not ferme: F += [tuple(range(k)), tuple((n - 1) * k + q for q in range(k - 1, -1, -1))]; UV += [[tuple(x) for x in Q], [tuple(x) for x in Q[::-1]]]
        return s.ajoute(m, c, V, F, uv=UV, angle=angle)

    def copie(s, i0, f):
        """recopie les solides ajoutes depuis i0 : f(P, N) -> (P, N)"""
        for q in list(s.p[i0:]): P, N = f(q['P'].copy(), q['N'].copy()); s.p.append({**q, 'P': P, 'N': N, **({} if np.linalg.det(np.linalg.lstsq(np.c_[q['P'], np.ones(len(q['P']))], P, rcond=None)[0][:3].T + 1e-9 * np.eye(3)) >= 0 else {'inv': 1})})
        return s

    def miroir(s, i0, ax=0):
        """symetrique des solides ajoutes depuis i0 (axe ax), faces remises a l'endroit"""
        for q in list(s.p[i0:]):
            P, N, U = q['P'].copy(), q['N'].copy(), q['U'].copy(); P[:, ax] *= -1; N[:, ax] *= -1; o = np.arange(len(P)).reshape(-1, 3)[:, ::-1].ravel(); s.p.append({**q, 'P': P[o], 'N': N[o], 'U': U[o]})
        return s

    # --- sortie
    def finit(s, sol=True, rayons=40, portee=.45):
        """fusionne par matiere, calcule l'occlusion par sommet -> {matiere: (P, N, U, C, A, I)}"""
        T = np.concatenate([q['P'] for q in s.p]); bv = BVHTree.FromPolygons([Vector(v) for v in T], [(i, i + 1, i + 2) for i in range(0, len(T), 3)]); y0 = T[:, 1].min(); k = np.arange(rayons) + .5; ph = np.arccos(1 - k / rayons); th = np.pi * (1 + 5 ** .5) * k; H = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); o = {}
        for m in dict.fromkeys(q['m'] for q in s.p):
            Q = [q for q in s.p if q['m'] == m]; P = np.concatenate([q['P'] for q in Q]); N = np.concatenate([q['N'] for q in Q]); U = np.concatenate([q['U'] for q in Q]); C = np.concatenate([np.tile(q['c'], (len(q['P']), 1)) for q in Q]); cle = np.c_[np.round(P * 5000), np.round(N * 60), np.round(U * 2000), C].astype(np.int64); _, i, inv = np.unique(cle, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); ce = np.repeat(P.reshape(-1, 3, 3).mean(1), 3, 0) - P; W_ = np.zeros((len(i), 3)); np.add.at(W_, inv, ce); W_ /= np.bincount(inv)[:, None]; W_ *= np.minimum(.07 / (np.linalg.norm(W_, axis=1, keepdims=True) + 1e-9), .55); P, N, U, C = P[i], N[i], U[i], C[i]; A = np.ones(len(P)); mem = {}
            for j in range(len(P)):
                n = N[j] / (np.linalg.norm(N[j]) + 1e-9); c_ = (*np.round(P[j] * 1000).astype(int), *np.round(n * 8).astype(int))
                if c_ in mem: A[j] = mem[c_]; continue
                u = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); D = H[:, :1] * u + H[:, 1:2] * n + H[:, 2:] * np.cross(n, u); p = P[j] + W_[j] + n * .004; g = 0.; pv = Vector(p)
                for d, w in zip(D, H[:, 1]):
                    h = bv.ray_cast(pv, Vector(d), portee)[3]; t = h if h is not None else portee
                    if sol and d[1] < -1e-3: t = min(t, max(p[1] - y0, 0) / -d[1])
                    g += w * min(t / portee, 1) ** .6
                A[j] = mem[c_] = g / H[:, 1].sum()
            o[m] = (P, N, U, C, np.clip(.22 + .82 * A, 0, 1), inv.reshape(-1, 3))
        return o


def soude(V, F, garde=False):
    q = np.round(V * 1e5).astype(np.int64); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); G = [tuple(int(inv[k]) for k in f) for f in F]
    return V[i], (G if garde else [f for f in G if len(set(f)) > 2])


def courbe(P, R, k, ferme=False):
    n = len(P); o = []; r = []; g = lambda i: P[i % n] if ferme else P[min(max(i, 0), n - 1)]; h = lambda i: R[i % n] if ferme else R[min(max(i, 0), n - 1)]
    for i in range(n if ferme else n - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(k): t = j / k; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); r.append(h(i) + (h(i + 1) - h(i)) * t)
    if not ferme: o.append(P[-1]); r.append(R[-1])
    return np.array(o), np.array(r)


def arrondi(pts, r, k=4):
    """contour 2D aux coins arrondis"""
    P = np.array(pts, float); n = len(P); o = []; k = ns(k, 1)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; q = r[i] if hasattr(r, '__len__') else r; q = min(q, np.linalg.norm(a - b) * .49, np.linalg.norm(c - b) * .49)
        if q < 1e-5: o.append(b); continue
        p0, p1 = b + (a - b) / np.linalg.norm(a - b) * q, b + (c - b) / np.linalg.norm(c - b) * q
        for j in range(k + 1): t = j / k; o.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1)
    return np.array(o)


def rect(w, h, r=.02, k=4, cx=0, cy=0): return arrondi([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], r, k)
