"""Bibliotheque de pieces du parc de Morne-Brume : mobilier, luminaires, bagages, materiel de 1993. Dessins originaux.
python kit.py [noms...]  -> cache de chaque piece ; python kit.py assemble -> ../data/kit.bin et kit_tel.bin"""
import sys, os, json, time
from geom import *
import geom
CA = os.environ.get('MB_KIT', '/tmp/mb_kit'); os.makedirs(CA, exist_ok=True)
TECK, ACAJOU, MIEL, BLANC, IVOIRE, CREME = 0xb58a58, 0x8a4f30, 0xc99c62, 0xffffff, 0xf2ecdc, 0xe4d9bd
VG, CU, LAITON, FER, NOIR, GRIS = 0x4f7f6e, 0x8a5433, 0xc29a4c, 0x2f3a36, 0x262421, 0x8b8d88
BOUT, CORAIL, OCRE, SARC, LIN, BEIGE = 0x2c5a4b, 0xc8694a, 0xd2a14e, 0x3b7a80, 0xe6dcc4, 0xc9bfa2
K = {}


def piece(f): K[f.__name__] = f; return f


def pied(p, x, z, h, r=.022, c=TECK, m='verni', ec=(0, 0)):
    """pied tourne : bagues, fuseau, sabot de laiton"""
    prof = [(r * .62, 0), (r * .66, .035), (r * .70, .036), (r * .82, h * .20), (r * 1.02, h * .42), (r * .80, h * .60), (r * .78, h * .62), (r * 1.18, h * .645), (r * 1.18, h * .665), (r * .84, h * .69), (r * 1.05, h * .74), (r * 1.12, h * .78), (r * 1.12, h)]
    p.va(x, 0, z, rx=ec[1], rz=ec[0]); p.tour(m, c, prof, 14); p.tour('poli', LAITON, [(0, 0), (r * .70, 0), (r * .72, .003), (r * .73, .034), (r * .60, .035)], 14); p.rend()


def crosse(p, m, c, x, y, z, R, sens=1, a0=-math.pi / 2, tours=1.6, ep=.01, seg=30, ry=0):
    P = []; r = []
    for k in range(seg + 1): t = k / seg; a = a0 + sens * t * tours * 6.283; q = R * (1 - t) ** .85 + ep * .4; P.append((math.cos(a) * q, math.sin(a) * q, 0)); r.append(ep * (1 - .55 * t))
    p.va(x, y, z, ry=ry); p.tube(m, c, P, r, 7, 1); p.boule(m, c, *P[-1], ep * .95, 8); p.rend()


def vis(p, x, y, z, r=.006, m='poli', c=LAITON, rx=math.pi / 2, ry=0): p.va(x, y, z, rx=rx, ry=ry); p.tour(m, c, [(r, 0), (r, r * .25), (r * .7, r * .6), (0, r * .75)], 10); p.rend()


def coussin(p, c, x, y, z, sx, sy, sz, g=.02, m='tissu', rx=0, ry=0, rz=0, passe=None):
    """coussin gonfle a passepoil"""
    p.va(x, y, z, rx, ry, rz); p.boite(m, c, 0, 0, 0, sx, sy, sz, min(sy * .46, .045), 3, gonfle=g, angle=60)
    r = min(sy * .46, .045); b = [(math.cos(a) * r + x * (sx / 2 - r), math.sin(a) * r + z * (sz / 2 - r)) for x, z, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 4.712)) for a in np.linspace(a0, a0 + math.pi / 2, 5)]
    for yy in (sy * .28, sy * .72): p.tube(m, passe or c, [(x, yy, z) for x, z in b], .0048, 6, 1, ferme=True)
    p.rend()


# ================= sieges et tables
@piece
def chaise(p):
    for x in (-.20, .20): pied(p, x, .19, .43, .021); p.tube('verni', TECK, [(x, 0, -.24), (x, .22, -.205), (x * .99, .44, -.20), (x * .96, .70, -.235), (x * .92, .98, -.30)], [.015, .019, .021, .018, .013], 10, 5)
    p.decoupe('verni', TECK, arrondi([(-.235, -.215), (.235, -.215), (.255, .225), (-.255, .225)], .05), .035, .008, y=.435, rx=math.pi / 2); p.decoupe('rotin', BLANC, arrondi([(-.18, -.165), (.18, -.165), (.195, .175), (-.195, .175)], .04), .012, .004, y=.455, rx=math.pi / 2)
    for y, z, x in ((.62, -.222, .185), (.945, -.292, .182)): p.tube('verni', TECK, [(-x, y, z), (0, y + (.028 if y > .8 else 0), z - .028), (x, y, z)], .017, 9, 6, plat=(1, 1.5))
    p.toile('rotin', BLANC, lambda u, v: ((u - .5) * .345, .635 + v * .305, -.225 - v * .067 - .026 * (1 - (2 * u - 1) ** 2)), 8, 6, .008)
    for a, b in (((-.20, .16, .19), (-.20, .20, -.205)), ((.20, .16, .19), (.20, .20, -.205)), ((-.20, .18, 0), (.20, .18, 0))): p.tube('verni', TECK, [a, [(q + w) / 2 for q, w in zip(a, b)], b], [.009, .013, .009], 8, 4)
    crosse(p, 'poli', CU, 0, 1.0, -.318, .032, 1, ep=.005, seg=18); coussin(p, BOUT, 0, .458, .005, .37, .045, .36, .012, passe=OCRE)


@piece
def fauteuil(p):
    """fauteuil bas de rotin : arceaux ligatures, coussins de toile"""
    J = MIEL
    for s in (-1, 1): p.tube('verni', J, [(s * .33, 0, .32), (s * .34, .30, .34), (s * .355, .585, .33), (s * .37, .625, .18), (s * .37, .625, -.10), (s * .345, .66, -.27), (s * .29, .84, -.40), (s * .17, .945, -.455), (0, .965, -.47)], .019, 10, 6); p.tube('verni', J, [(s * .33, 0, -.30), (s * .345, .32, -.29), (s * .355, .64, -.255)], .019, 10, 4); p.tube('verni', J, [(s * .335, .11, .325), (s * .34, .13, 0), (s * .335, .11, -.30)], .012, 8, 4)
    for z in (.325, -.30): p.tube('verni', J, [(-.335, .27, z), (.335, .27, z)], .017, 10, 1); p.tube('verni', J, [(-.332, .10, z), (.332, .10, z)], .011, 8, 1)
    for s in (-1, 1):
        for z0 in np.linspace(-.20, .24, 5): p.tube('verni', J, [(s * .345, .27, z0), (s * .365, .615, z0 * 1.02)], .007, 6, 1)
        for y, z in ((.27, .325), (.27, -.30), (.62, -.255), (.60, .325), (.11, .325), (.11, -.30)):  # ligatures
            for k in range(4): p.va(s * .343, y - .018 + k * .012, z); p.tour('rotin', 0xd8b98a, [(.0215, 0), (.0245, .003), (.0245, .008), (.0215, .011)], 12); p.rend()
    p.toile('rotin', BLANC, lambda u, v: ((u - .5) * (.63 - .12 * v ** 2), .30 + v * .63, -.27 - v * .185 - .045 * (1 - (2 * u - 1) ** 2)), 10, 8, .010); p.boite('verni', J, 0, .262, .01, .62, .02, .60, .006)
    coussin(p, LIN, 0, .285, .035, .60, .125, .60, .028, passe=SARC); coussin(p, LIN, 0, .40, -.225, .57, .13, .46, .035, rx=math.pi / 2 - .30, passe=SARC); coussin(p, CORAIL, .10, .46, -.10, .36, .11, .34, .04, rx=1.15, rz=.12)


@piece
def canape(p):
    """canape colonial, cuir patine, joues de cannage"""
    L = 1.05; p.boite('verni', ACAJOU, 0, .20, 0, 2 * L, .09, .80, .014, 2)
    for x in (-L + .07, 0, L - .07):
        for z in (-.33, .33): pied(p, x, z, .205, .034, ACAJOU)
    for s in (-1, 1):
        p.decoupe('verni', ACAJOU, arrondi([(-.40, .27), (.41, .27), (.41, .56), (.36, .62), (-.30, .62), (-.41, .90), (-.47, .90), (-.40, .55)], [.01, .01, .05, .05, .08, .03, .03, .05]), .05, .012, x=s * (L - .025), ry=-math.pi / 2, y=0); p.decoupe('rotin', BLANC, rect(.60, .20, .02, cx=.04, cy=.44), .056, .004, x=s * (L - .025), ry=-math.pi / 2); crosse(p, 'poli', CU, s * (L + .004), .56, .37, .028, 1, ep=.005, seg=16, ry=math.pi / 2)
    p.boite('verni', ACAJOU, 0, .28, -.42, 2 * L - .06, .62, .045, .012, rx=-.10)
    for i in (-1, 0, 1):
        coussin(p, 0xa0572f, i * .655, .285, .055, .645, .19, .70, .022, 'cuir', passe=0x7c3f22); coussin(p, 0xa0572f, i * .655, .46, -.27, .635, .19, .46, .035, 'cuir', rx=math.pi / 2 - .24, passe=0x7c3f22)
        for a in (-.16, .16): p.boule('cuir', 0x7c3f22, i * .655 + a, .70, -.155, .013, 8, (1, 1, .5))
    coussin(p, OCRE, -.76, .50, -.04, .42, .13, .40, .045, rx=1.12, rz=-.18); coussin(p, BOUT, .78, .50, -.05, .42, .13, .40, .045, rx=1.12, rz=.15, passe=OCRE)


@piece
def table_basse(p):
    p.decoupe('verni', ACAJOU, rect(1.15, .62, .05), .035, .012, y=.40, rx=math.pi / 2); p.balaye('verni', ACAJOU, [(0, 0), (.012, .004), (.012, .055), (0, .06)], [(-.50, .325, -.24), (-.50, .325, .24), (.50, .325, .24), (.50, .325, -.24)], ferme=True)
    for x in (-.50, .50):
        for z in (-.24, .24): pied(p, x, z, .39, .026, ACAJOU)
    p.boite('rotin', BLANC, 0, .13, 0, .96, .015, .44, .005); p.balaye('verni', ACAJOU, [(0, 0), (.02, 0), (.02, .03), (0, .03)], [(-.48, .122, -.22), (-.48, .122, .22), (.48, .122, .22), (.48, .122, -.22)], ferme=True)
    for i, (c, a) in enumerate(((SARC, .1), (0x7a3c2a, -.12), (CREME, .22))): p.boite('laque', c, -.25, .418 + i * .022, .02, .30, .020, .22, .003, ry=a); p.boite('papier', IVOIRE, -.25, .4205 + i * .022, .023, .293, .015, .218, .001, ry=a)
    p.tour('laque', VG, [(0, 0), (.06, 0), (.085, .02), (.13, .055), (.135, .06), (.128, .06), (.08, .028), (0, .018)], 28, x=.27, y=.418)


@piece
def table_ronde(p):
    """table de terrasse, pietement de fonte en crosses, nappe"""
    p.tour('verni', TECK, [(0, 0), (.44, 0), (.452, .006), (.455, .018), (.445, .028), (0, .030)], 40, y=.715); p.tour('metal', FER, [(0, 0), (.09, 0), (.09, .012), (.04, .03), (.030, .10), (.036, .14), (.026, .20), (.026, .56), (.05, .60), (.16, .628), (.16, .64), (0, .64)], 20, y=.075)
    for k in range(3): a = k * 2.0944; p.va(ry=a); p.tube('metal', FER, [(0, .20, .02), (0, .17, .13), (0, .06, .25), (0, .012, .36)], [.018, .017, .015, .016], 8, 5); p.boule('metal', FER, 0, .014, .372, .022, 10, (1, .65, 1)); crosse(p, 'metal', FER, 0, .20, .115, .055, 1, ep=.008, seg=20, ry=-math.pi / 2); p.rend()
    f = lambda a: 1 + .035 * math.sin(a * 8 + .6) + .02 * math.sin(a * 13)
    def nap(u, v):
        a = -u * 6.2832; r = .46 * min(v / .62, 1); d = max(v - .62, 0) / .38; q = .46 + .055 * d * f(a) + .030 * d * math.sin(a * 11); return (math.cos(a) * (q if d else r), .7475 - .20 * d * (1 + .10 * math.sin(a * 4)) - .004 * (d > 0), math.sin(a) * (q if d else r))
    p.toile('tissu', IVOIRE, nap, 66, 13, 0, angle=80)


@piece
def couvert(p):
    """couvert pour deux, bougie sous verre, fleurs"""
    for s in (-1, 1):
        z = s * .27; p.tour('faience', IVOIRE, [(0, .004), (.075, .004), (.085, 0), (.09, .004), (.128, .018), (.132, .021), (.127, .022), (.088, .010), (0, .009)], 32, z=z); p.tour('faience', SARC, [(.118, .0178), (.1245, .0207), (.1185, .0195)], 32, z=z, y=.0006); p.tour('faience', IVOIRE, [(0, .012), (.055, .012), (.085, .024), (.088, .027), (.082, .026), (.054, .016), (0, .016)], 28, z=z)
        for x, m in ((-.165, 0), (.160, 1), (.185, 2)):
            if m == 0: p.tube('poli', 0xd9d8d2, [(x, .004, z + .09), (x, .006, z), (x, .010, z - .045)], [.005, .0032, .0045], 7, 3, plat=(1.3, .55)); [p.tube('poli', 0xd9d8d2, [(x + d, .010, z - .045), (x + d, .008, z - .095)], [.0016, .0009], 5, 1) for d in (-.0065, -.002, .0025, .007)]
            elif m == 1: p.decoupe('poli', 0xd9d8d2, [(-.008, -.09), (.008, -.09), (.0065, .01), (.011, .02), (.009, .09), (.002, .108), (-.006, .09), (-.006, .01)], .004, .0014, x=x, y=.003, z=z, rx=-math.pi / 2)
            else: p.tube('poli', 0xd9d8d2, [(x, .004, z + .09), (x, .006, z), (x, .010, z - .05)], [.005, .0032, .0040], 7, 3, plat=(1.3, .55)); p.boule('poli', 0xd9d8d2, x, .009, z - .068, .021, 12, (.72, .28, 1))
        p.decoupe('tissu', CORAIL, arrondi([(-.05, -.07), (.05, -.07), (.012, .07), (-.012, .07)], .008), .012, .004, y=.034, z=z, rx=-math.pi / 2, ry=.3)
        p.tour('verre', BLANC, [(0, .001), (.032, .001), (.033, .003), (.006, .010), (.0035, .02), (.0035, .085), (.012, .098), (.034, .125), (.040, .155), (.036, .195), (.035, .195), (.039, .155), (.033, .127), (.010, .102), (0, .100)], 24, x=.20 * -s, z=z - s * .13 + s * .02)
    p.tour('verre', BLANC, [(.032, 0), (.040, .01), (.040, .11), (.034, .14), (.0325, .14), (.038, .108), (.038, .012), (.030, .003)], 24, x=-.05); p.tour('poli', LAITON, [(0, 0), (.052, 0), (.054, .004), (.040, .009), (0, .011)], 24, x=-.05); p.cyl('laque', IVOIRE, (-.05, .010, 0), (-.05, .07, 0), .013); p.boule('lueur', 0xffb052, -.05, .086, 0, .006, 8, (.8, 2., .8))
    p.tour('laque', VG, [(0, 0), (.022, 0), (.034, .03), (.022, .07), (.014, .09), (.018, .10), (.015, .10), (.010, .09), (0, .085)], 18, x=.07)
    for k in range(5):
        a = k * 1.257; e = (.07 + math.cos(a) * .035, .17 + .02 * (k % 2), math.sin(a) * .035); p.tube('laque', 0x4c6b35, [(.07, .09, 0), (.07 + math.cos(a) * .012, .135, math.sin(a) * .012), e], .0014, 5, 3)
        for j in range(5): b = j * 1.257 + k; p.boule('laque', (CORAIL, 0xe9b7a0)[k % 2], e[0] + math.cos(b) * .009, e[1] + .003, e[2] + math.sin(b) * .009, .0085, 7, (1, .45, 1))


@piece
def chaise_longue(p):
    """bain de soleil en teck, matelas raye, serviette"""
    for s in (-1, 1): p.boite('bois', TECK, s * .32, .24, 0, .045, .075, 1.92, .01, 2); p.boite('bois', TECK, s * .32, 0, .74, .05, .28, .07, .01); p.boite('bois', TECK, s * .32, 0, -.66, .05, .28, .07, .01); p.tour('laque', NOIR, [(0, 0), (.085, 0), (.09, .006), (.09, .029), (.085, .035), (0, .035)], 22, x=s * .37 - (.035 if s < 0 else 0), y=.09, z=-.66, rz=-math.pi / 2)
    for i in range(14): p.boite('bois', TECK, 0, .305, -.13 + i * .078, .62, .018, .062, .004)
    p.va(0, .31, -.20, rx=.62); [p.boite('bois', TECK, 0, 0, -.05 - i * .078, .60, .018, .062, .004) for i in range(9)]; [p.boite('bois', TECK, s * .27, -.032, -.36, .035, .032, .76, .006) for s in (-1, 1)]; coussin(p, LIN, 0, .02, -.36, .60, .075, .74, .014, passe=SARC); [p.boite('tissu', SARC, x, .0245, -.36, .055, .078, .715, .03, 2, gonfle=.012) for x in (-.18, 0, .18)]; coussin(p, SARC, 0, .095, -.60, .44, .10, .22, .025); p.rend()
    coussin(p, LIN, 0, .325, .38, .60, .075, 1.12, .014, passe=SARC); [p.boite('tissu', SARC, x, .3295, .38, .055, .078, 1.095, .03, 2, gonfle=.012) for x in (-.18, 0, .18)]
    p.toile('tissu', CORAIL, lambda u, v: ((u - .5) * .50 + .02 * math.sin(v * 7), .418 + .007 * math.sin(u * 14 + v * 5) - .30 * max(v - .78, 0) ** 1.3 * 3.0, .42 + v * .68 - .19 * max(v - .78, 0)), 18, 20, .008)


@piece
def parasol(p):
    p.tour('basalte', BLANC, [(0, 0), (.27, 0), (.285, .02), (.28, .09), (.24, .11), (0, .11)], 24); p.cyl('poli', LAITON, (0, .10, 0), (0, .24, 0), .034, seg=18); p.cyl('verni', TECK, (0, .11, 0), (0, 2.62, 0), .022, seg=14); p.tour('verni', TECK, [(.022, 0), (.05, .01), (.05, .05), (.022, .06)], 18, y=1.92); p.tour('verni', TECK, [(.022, 0), (.05, .01), (.05, .05), (.022, .06)], 18, y=2.50); n = 8; R = 1.42
    for k in range(n): p.va(ry=k * 6.2832 / n); p.tube('verni', TECK, [(0, 2.535, .04), (0, 2.42, .70), (0, 2.215, R - .02)], .010, 7, 4, plat=(1, 1.5)); p.tube('verni', TECK, [(0, 1.95, .045), (0, 2.385, .74)], .008, 7, 1); p.boule('poli', LAITON, 0, 2.21, R, .012, 8); p.rend()
    def t(u, v):
        a = u * 6.2832; k = (u * n) % 1; c = math.sin(k * math.pi); r = R * v; y = 2.565 - .10 * v - .235 * v * v - .055 * c * v; q = math.cos(math.pi / n) / math.cos((k - .5) * 2 * math.pi / n); q = q * c + (1 - c) * 1; return (math.sin(a) * r * q, y, math.cos(a) * r * q)
    for k in range(n): p.toile('tissu', LIN if k % 2 else BOUT, lambda u, v, k=k: t((k + u) / n, .03 + .97 * v), 8, 9, .003, angle=60); p.toile('tissu', LIN if k % 2 else BOUT, lambda u, v, k=k: (lambda q: (q[0] * (1 + .01 * v), q[1] - v * (.13 + .05 * abs(math.sin(u * math.pi * 3))), q[2] * (1 + .01 * v)))(t((k + u) / n, 1)), 12, 3, .003, angle=60)
    p.tour('poli', CU, [(.028, 0), (.03, .02), (.012, .035), (.018, .055), (.012, .075), (0, .085)], 14, y=2.60)


@piece
def banc(p):
    """banc du parc : joues de lave taillee, lattes de teck, crosse de cuivre"""
    for s in (-1, 1): p.decoupe('basalte', BLANC, arrondi([(-.27, 0), (.27, 0), (.29, .40), (.22, .44), (-.13, .41), (-.27, .88), (-.36, .90), (-.31, .40)], [.02, .02, .05, .05, .07, .04, .04, .06]), .13, .018, x=s * .78, ry=-math.pi / 2); crosse(p, 'metal', VG, s * .855, .26, .02, .10, 1, ep=.011, seg=26, ry=math.pi / 2)
    for i in range(5): p.boite('bois', TECK, 0, .425 - abs(i - 2) * .003, -.12 + i * .083, 1.86, .032, .070, .008, 2)
    for i in range(4): t = i / 3; p.boite('bois', TECK, 0, .50 + t * .30, -.155 - t * .092, 1.86, .075, .030, .008, 2, rx=-.29)
    for x in (-.78, .78):
        for i in range(5): vis(p, x, .457 - abs(i - 2) * .003, -.12 + i * .083, .008, rx=0)
    p.boite('poli', LAITON, 0, .715, -.200, .16, .045, .004, .001, rx=-.29)


@piece
def poubelle(p):
    p.tour('metal', FER, [(0, 0), (.20, 0), (.205, .02), (.20, .05), (.19, .05)], 24, y=.06); p.tour('metal', FER, [(.21, 0), (.225, .008), (.225, .03), (.21, .038)], 24, y=.80); p.tour('metal', FER, [(.21, 0), (.222, .004), (.222, .02), (.21, .025)], 24, y=.42)
    for k in range(16): a = k / 16 * 6.2832; p.boite('bois', TECK, math.sin(a) * .205, .075, math.cos(a) * .205, .068, .76, .020, .006, ry=a)
    for a in (0, 2.094, 4.189): p.cyl('metal', FER, (math.sin(a) * .15, 0, math.cos(a) * .15), (math.sin(a) * .15, .08, math.cos(a) * .15), .018)
    for a in (.5, 2.0, 3.64, 5.14): p.cyl('metal', FER, (math.sin(a) * .20, .82, math.cos(a) * .20), (math.sin(a) * .20, 1.02, math.cos(a) * .20), .008)
    p.tour('metal', VG, [(.25, 0), (.262, .004), (.262, .014), (.18, .075), (.07, .115), (.02, .125), (.018, .15), (0, .16)], 26, y=1.01); p.tour('laque', NOIR, [(0, 0), (.185, 0), (.185, .70), (.18, .70), (.18, .01)], 20, y=.10)


@piece
def jardiniere(p):
    """grande jarre de terre cuite, frise de fougeres incisee"""
    def cote(a, h): return 1 + (.012 * math.sin(a * 24) if .30 < h < .44 else 0)
    p.tour('terre', 0xc07a50, [(0, 0), (.20, 0), (.215, .015), (.215, .05), (.24, .07), (.30, .22), (.325, .295), (.327, .30), (.335, .31), (.338, .37), (.335, .43), (.327, .44), (.322, .50), (.305, .56), (.31, .575), (.345, .585), (.352, .61), (.345, .635), (.31, .64), (.29, .62), (.285, .56)], 48, cote=cote, doux=2); p.tour('laque', 0x2c2118, [(0, .015), (.15, .02), (.287, 0)], 24, y=.565)
    for k in range(8): a = k * .7854; crosse(p, 'terre', 0xcf8a5e, math.sin(a) * .312, .235, math.cos(a) * .312, .040, 1 if k % 2 else -1, ep=.007, seg=16, ry=a)


# ================= signaletique et visite
@piece
def poteau_indic(p):
    """poteau indicateur : quatre fleches vierges (le jeu y ecrit)"""
    p.boite('basalte', BLANC, 0, -.2, 0, .42, .45, .42, .02, 2); p.tour('verni', TECK, [(.075, 0), (.075, .10), (.066, .12), (.062, 2.5), (.075, 2.52), (.075, 2.60), (.055, 2.62)], 14, y=.24); p.tour('metal', VG, [(.085, 0), (.09, .01), (.07, .05), (.02, .09), (0, .10)], 14, y=2.85); crosse(p, 'metal', VG, 0, 3.03, 0, .10, 1, ep=.012, seg=28)
    for i, a in enumerate((.35, -1.9, 2.6, -.6)):
        y = 2.62 - i * .30; p.va(0, y, 0, ry=a); p.decoupe('bois', MIEL, arrondi([(.03, -.105), (.86, -.105), (.985, 0), (.86, .105), (.03, .105)], [.01, .02, .02, .02, .01]), .036, .008, z=.082); p.balaye('laque', BOUT, [(0, 0), (.004, 0), (.004, .012), (0, .012)], [(.06, .083, .1005), (.84, .083, .1005)]); [vis(p, x, 0, .101, .010) for x in (.075,)]; p.rend()


@piece
def longue_vue(p):
    """lunette de belvedere sur colonne de lave"""
    p.boite('basalte', BLANC, 0, 0, 0, .46, .12, .46, .02, 2); p.tour('metal', VG, [(.15, 0), (.155, .02), (.10, .06), (.065, .14), (.055, .55), (.06, .85), (.085, .90), (.085, .93), (.05, .95), (.05, 1.02), (0, 1.02)], 24, y=.12)
    for s in (-1, 1): p.decoupe('metal', VG, arrondi([(-.035, 0), (.035, 0), (.045, .16), (-.045, .16)], .02), .018, .005, x=s * .145, y=1.12, ry=math.pi / 2); p.cyl('poli', LAITON, (s * .13, 1.24, 0), (s * .185, 1.24, 0), .028)
    p.boite('metal', VG, 0, 1.10, 0, .30, .035, .09, .010, 2); p.va(0, 1.25, 0, rx=-.06)
    p.boite('laque', BOUT, 0, -.085, -.02, .235, .165, .34, .035, 4); p.boite('poli', LAITON, 0, -.02, .152, .19, .06, .004, .001)
    for s in (-1, 1): p.va(s * .062, 0, 0, rx=-math.pi / 2); p.tour('laque', BOUT, [(.050, 0), (.050, .10), (.056, .12), (.060, .24), (.066, .245), (.066, .275), (.058, .28), (.054, .25), (0, .245)], 24, y=.10); p.tour('verre', 0x9fc4d0, [(.054, 0), (0, .004)], 20, y=.352); p.rend(); p.va(s * .036, .01, 0, rx=math.pi / 2); p.tour('laque', NOIR, [(.024, 0), (.024, .07), (.030, .075), (.032, .115), (.027, .12), (.020, .105), (0, .10)], 18, y=.17); p.rend()
    p.rend()


@piece
def borne_audio(p):
    """borne d'ecoute de l'audioguide : ecusson, pavillon de cuivre en coquille, numero"""
    p.boite('basalte', BLANC, 0, -.15, 0, .40, .40, .34, .025, 2); p.tour('verni', TECK, [(.055, 0), (.05, .02), (.045, .75), (.06, .78), (.06, .80)], 14, y=.25); p.decoupe('verni', ACAJOU, arrondi([(-.15, -.20), (.15, -.20), (.17, .12), (0, .22), (-.17, .12)], [.03, .03, .05, .06, .05]), .05, .012, y=1.24, z=.02, rx=-.22); p.decoupe('laque', IVOIRE, arrondi([(-.12, -.165), (.12, -.165), (.135, .10), (0, .175), (-.135, .10)], [.02, .02, .04, .05, .04]), .056, .004, y=1.24, z=.02, rx=-.22)
    p.va(0, 1.20, .055, rx=math.pi / 2 - .22); p.tour('poli', CU, [(.014, 0), (.018, .012), (.030, .026), (.052, .036), (.068, .040), (.066, .043), (.048, .040), (.026, .030), (.010, .012), (0, .010)], 28); p.rend(); crosse(p, 'poli', CU, 0, 1.36, .026, .030, 1, ep=.005, seg=18); p.boite('laque', CORAIL, .085, 1.10, .088, .030, .018, .014, .005, 2, rx=-.22); p.cyl('metal', VG, (0, 1.04, -.03), (0, .98, -.03), .02)


@piece
def presentoir(p):
    """presentoir a depliants"""
    for s in (-1, 1): p.decoupe('verni', TECK, arrondi([(-.20, 0), (.22, 0), (.20, .05), (-.02, 1.25), (-.10, 1.25), (-.18, .05)], .02), .022, .005, x=s * .34, ry=-math.pi / 2)
    R = np.random.default_rng(4); C = [SARC, CORAIL, OCRE, BOUT, 0x8a5a7a, CREME]
    for i in range(4):
        y = .18 + i * .26; z = .12 - i * .042; p.boite('verni', TECK, 0, y, z, .66, .012, .10, .003); p.boite('verni', TECK, 0, y, z + .046, .66, .07, .010, .003, rx=.12)
        for j in range(5):
            for k in range(4): c = C[(i * 2 + j) % 6]; q = R.normal(0, .010); p.boite('papier', c if k == 3 else IVOIRE, -.26 + j * .13, y + .013 + abs(q) * .4, z - .025 + k * .012, .105, .20, .003, .0008, rx=-.14, rz=q);
            p.boite('papier', IVOIRE, -.26 + j * .13, y + .15, z - .025 + .0135 - .021, .080, .022, .0012, .0003, rx=-.14)
    p.boite('verni', ACAJOU, 0, 1.19, -.055, .70, .10, .03, .008, 2); crosse(p, 'poli', CU, 0, 1.33, -.055, .05, 1, ep=.007, seg=22)


@piece
def banniere(p):
    """oriflamme de bienvenue : hampe, toile battue par le vent"""
    p.boite('basalte', BLANC, 0, -.3, 0, .50, .62, .50, .03, 2); p.tour('verni', TECK, [(.055, 0), (.052, 2.), (.042, 4.8), (.03, 4.85)], 14, y=.3); p.tour('poli', CU, [(.06, 0), (.065, .02), (.06, .10), (.05, .11)], 14, y=.32); p.tube('metal', VG, [(0, 4.75, 0), (.40, 4.80, 0), (.82, 4.72, 0)], [.018, .015, .011], 8, 5); crosse(p, 'metal', VG, .90, 4.66, 0, .085, -1, 1.2, ep=.011, seg=24); p.tube('metal', VG, [(0, 1.95, 0), (.80, 1.95, 0)], .010, 8, 1); crosse(p, 'metal', VG, 0, 5.28, 0, .13, 1, ep=.017, seg=28)
    f = lambda u, v: (.06 + u * .74, 4.71 + .05 * math.sin(u * 3.1) - v * 2.76, .055 * math.sin(v * 9 + u * 3) * math.sin(math.pi * v) + .025 * math.sin(u * 8 - v * 4) * (1 - .4 * v))
    p.toile('tissu', BOUT, f, 16, 40, .004); p.toile('tissu', OCRE, lambda u, v: (lambda q: (q[0], q[1], q[2] + .0045))(f(.06 + u * .05, v)), 2, 40, .003); p.toile('tissu', OCRE, lambda u, v: (lambda q: (q[0], q[1], q[2] - .0045))(f(.06 + u * .05, v)), 2, 40, .003)
    for s in (-1, 1): p.tube('tissu', LIN, [(lambda q: (q[0], q[1], q[2] + s * .005))(f(.5 + (.30 * (1 - t) ** .85) * math.cos(-1.57 + t * 10.5), .30 + .080 * (1 - t) ** .85 * math.sin(-1.57 + t * 10.5) * -1)) for t in np.linspace(0, 1, 40)], .012, 6, 1, plat=(1, .5))


# ================= luminaires
@piece
def lanterne_mur(p):
    p.decoupe('metal', VG, arrondi([(-.05, -.14), (.05, -.14), (.06, .10), (0, .17), (-.06, .10)], .02), .014, .004, y=.10, z=.007); p.tube('metal', VG, [(0, .06, .01), (0, .02, .09), (0, .12, .20), (0, .235, .225)], [.011, .010, .009, .008], 8, 6); crosse(p, 'metal', VG, 0, .10, .085, .035, 1, ep=.006, seg=18, ry=-math.pi / 2); p.va(0, 0, .225); lanterne(p, .10); p.rend()


def lanterne(p, y0, e=1.):
    p.va(0, y0, 0, e=e); p.tour('metal', VG, [(.07, .070), (.095, .068), (.095, .075), (.075, .09), (.03, .128), (.008, .14), (0, .141)], 6); p.tour('metal', VG, [(0, -.165), (.012, -.16), (.03, -.145), (.078, -.13), (.082, -.12), (.078, -.112), (0, -.112)], 6); p.tour('lueur', 0xffbf74, [(.030, -.10), (.046, -.07), (.048, 0), (.036, .05), (.014, .066)], 14)
    for k in range(6): a = k * 1.0472; p.cyl('metal', VG, (math.cos(a) * .074, -.115, math.sin(a) * .074), (math.cos(a) * .080, .075, math.sin(a) * .080), .0045, seg=6)
    p.tour('verre', 0xfff2dc, [(.066, -.112), (.072, .07)], 6); p.tour('metal', VG, [(.0775, -.024), (.081, -.022), (.081, -.016), (.0775, -.014)], 6); p.rend()


@piece
def lanterne_jardin(p):
    p.boite('basalte', BLANC, 0, -.15, 0, .26, .30, .26, .02, 2); p.tour('verni', TECK, [(.045, 0), (.04, .02), (.034, .62), (.045, .64)], 12, y=.14); p.tour('metal', VG, [(.05, 0), (.055, .015), (.02, .05), (.012, .08)], 12, y=.77); p.va(0, 1.0, 0); lanterne(p, 0, 1.25); p.rend()


@piece
def lampadaire(p):
    """grand luminaire du parc : fut de teck, crosse de fougere, lanterne suspendue"""
    p.boite('basalte', BLANC, 0, -.3, 0, .56, .85, .56, .035, 2); p.boite('beton', 0xb9b09a, 0, .55, 0, .48, .05, .48, .012, 2); p.tour('verni', TECK, [(.095, 0), (.09, .04), (.082, .10), (.075, 1.5), (.058, 3.2), (.05, 3.25)], 18, y=.6); [p.tour('poli', CU, [(r, 0), (r + .012, .01), (r + .012, .06), (r, .07)], 18, y=y) for y, r in ((.66, .088), (2.1, .074), (3.7, .058))]
    P = []; r = []
    for k in range(46): t = k / 45; a = math.pi - t * 9.4; q = .52 * (1 - t) ** .80 + .02; P.append((.55 + math.cos(a) * q, 4.40 + math.sin(a) * q, 0)); r.append(.042 * (1 - .60 * t))
    p.tube('metal', VG, [(0, 3.80, 0), (.005, 4.10, 0)] + P, [.046, .044] + r, 10, 1); p.boule('metal', VG, *P[-1], .03, 10)
    for k in range(3): t = .05 + k * .055; q = P[int(t * 45)]; a = math.pi - t * 9.4; p.tube('metal', VG, [q, (q[0] + math.cos(a) * .10, q[1] + math.sin(a) * .10 + .02, 0), (q[0] + math.cos(a + .5) * .16, q[1] + math.sin(a + .5) * .16, 0)], [.014, .010, .004], 6, 4)
    p.cyl('metal', VG, (1.055, 4.36, 0), (1.055, 4.05, 0), .009); p.va(1.055, 3.80, 0); lanterne(p, 0, 1.9); p.rend()


@piece
def suspension(p):
    """abat-jour tresse en nasse"""
    p.cyl('laque', NOIR, (0, 0, 0), (0, -.62, 0), .004, seg=6); p.tour('poli', LAITON, [(0, 0), (.05, 0), (.048, -.02), (.01, -.035)][::-1], 18); q = lambda t: (.055 + .235 * math.sin(math.pi * (.10 + .74 * t)) ** 1.1, -.62 - .44 * t)
    p.toile('rotin', BLANC, lambda u, v: (lambda r, y: (math.sin(u * 6.2832) * r, y, math.cos(u * 6.2832) * r))(*q(v)), 36, 14, .005)
    for t in (0, .5, 1.): r, y = q(t); p.va(0, y, 0); p.tour('verni', MIEL, [(r - .006, -.008), (r + .010, -.008), (r + .010, .008), (r - .006, .008)], 36); p.rend()
    p.boule('lueur', 0xffc37a, 0, -.86, 0, .055, 14); p.cyl('laque', NOIR, (0, -.62, 0), (0, -.80, 0), .02)


@piece
def lampe_chevet(p):
    p.tour('faience', SARC, [(0, 0), (.062, 0), (.068, .01), (.075, .05), (.088, .11), (.075, .17), (.035, .21), (.026, .235), (.030, .24)], 32, doux=4); p.tour('poli', LAITON, [(0, 0), (.032, 0), (.032, .012), (.010, .02), (.009, .06)], 16, y=.238); p.toile('tissu', IVOIRE, lambda u, v: (lambda r: (math.sin(u * 6.2832) * r, .27 + v * .185, math.cos(u * 6.2832) * r))(.155 - .06 * v), 32, 4, .003); p.boule('lueur', 0xffc680, 0, .345, 0, .034, 12)
    for y, r in ((.27, .156), (.455, .096)): p.tour('tissu', OCRE, [(r - .002, -.004), (r + .003, -.004), (r + .003, .008), (r - .002, .008)], 32, y=y)


# ================= bagages
@piece
def valise(p):
    """valise de cuir a sangles, etiquettes"""
    p.boite('cuir', 0xa8683a, 0, 0, 0, .66, .43, .19, .030, 3, gonfle=.004); p.tour('cuir', 0x6e3f22, [(0, 0)], 6) if 0 else None; p.decoupe('poli', LAITON, rect(.668, .438, .034, 5), .006, .002, y=.215, z=.012)
    for s in (-1, 1):
        p.balaye('cuir', 0x6e3f22, [(0, -.018), (.004, -.016), (.004, .016), (0, .018)], [(0, 0, 0), (1, 0, 0)]) if 0 else None
        p.boite('cuir', 0x6e3f22, s * .19, -.002, 0, .036, .436, .198, .004); p.boite('poli', LAITON, s * .19, .30, .101, .05, .045, .006, .002); p.boite('cuir', 0x6e3f22, s * .19, .312, .104, .030, .070, .004, .002)
        for y in (0, .40): p.boite('cuir', 0x6e3f22, s * .316, y - .003, 0, .050, .036, .198, .012, 2)
        p.boite('poli', LAITON, s * .10, .382, .097, .035, .030, .008, .002)
    p.tube('cuir', 0x6e3f22, [(-.09, .432, 0), (-.075, .472, 0), (0, .482, 0), (.075, .472, 0), (.09, .432, 0)], [.008, .011, .013, .011, .008], 9, 5); [p.boite('poli', LAITON, x, .428, 0, .03, .014, .03, .003) for x in (-.09, .09)]
    p.decoupe('papier', IVOIRE, rect(.12, .075, .006), .0015, .0004, x=-.03, y=.17, z=.1005, rz=.16); p.decoupe('papier', CORAIL, rect(.09, .055, .025), .0015, .0004, x=.06, y=.10, z=.1005, rz=-.22)


@piece
def valise_coque(p):
    p.boite('laque', 0x3a4a66, 0, .035, 0, .52, .68, .24, .055, 4); p.decoupe('poli', 0xb9bcbc, rect(.526, .686, .058, 6), .010, .003, y=.375)
    for s in (-1, 1): [p.boite('laque', 0x3a4a66, 0, .11 + i * .085, s * .119, .40, .022, .010, .0045, 2) for i in range(7)]; [p.tour('laque', NOIR, [(0, 0), (.026, 0), (.028, .004), (.028, .018), (.026, .022), (0, .022)], 14, x=x, y=.028, z=s * .09, rz=math.pi / 2) for x in (-.18, .20)]
    p.tube('laque', NOIR, [(-.07, .715, 0), (-.055, .748, 0), (0, .755, 0), (.055, .748, 0), (.07, .715, 0)], .011, 8, 5); [p.boite('poli', 0xb9bcbc, s * .15, .70, .010, .05, .024, .03, .005, 2) for s in (-1, 1)]; p.decoupe('laque', IVOIRE, rect(.05, .09, .008), .004, .001, x=.11, y=.655, z=.128, rz=.2)


@piece
def sac(p):
    """sac a dos de toile"""
    T, U = 0x7c8a55, 0x8a5a34; p.boite('tissu', T, 0, .02, 0, .34, .44, .19, .055, 4, gonfle=.035, angle=60); p.boite('tissu', T, 0, .08, .115, .25, .20, .08, .03, 3, gonfle=.014, angle=60); p.toile('tissu', T, lambda u, v: ((u - .5) * (.35 - .02 * v), .455 + .055 * math.sin(math.pi * min(v * 1.5, 1)) - .17 * max(v - .45, 0) * 1.6, -.10 + .245 * min(v * 1.45, 1) + .012 * math.sin(u * 9)), 10, 12, .010); [p.boite('tissu', T, s * .20, .07, .0, .07, .17, .12, .025, 3, gonfle=.012, angle=60) for s in (-1, 1)]
    for s in (-1, 1): p.tube('cuir', U, [(s * .07, .47, -.09), (s * .10, .40, -.17), (s * .12, .22, -.17), (s * .13, .07, -.09)], .016, 8, 6, plat=(1.3, .35)); p.boite('cuir', U, s * .065, .16, .160, .022, .24, .006, .002, rx=.05); p.boite('poli', LAITON, s * .065, .26, .168, .032, .026, .005, .002)
    p.tube('cuir', U, [(-.035, .475, -.09), (0, .53, -.10), (.035, .475, -.09)], .008, 7, 5); p.tube('tissu', CORAIL, [(-.19, .535, .02), (.19, .535, .02)], [.048, .048], 14, 1); [p.tube('cuir', U, [(x, .49, .02)] + [(x, .535 + .051 * math.sin(a), .02 + .051 * math.cos(a)) for a in np.linspace(-1.3, 4.4, 12)], .005, 5, 1) for x in (-.11, .11)]


@piece
def chariot(p):
    """chariot a bagages d'hotel : arceau de laiton, plateau de moquette"""
    p.boite('verni', ACAJOU, 0, .19, 0, 1.12, .035, .58, .012, 2); p.boite('moquette', BLANC, 0, .222, 0, 1.06, .012, .52, .004)
    for x in (-.52, .52):
        for z in (-.25, .25): p.cyl('poli', LAITON, (x, .22, z), (x, 1.55, z), .014, seg=14); p.boule('poli', LAITON, x, .235, z, .024, 12); p.tour('laque', NOIR, [(0, 0), (.062, 0), (.068, .006), (.068, .026), (.062, .032), (0, .032)], 20, x=x * .92 + .016, y=.07, z=z, rz=math.pi / 2); p.cyl('poli', 0xb9bcbc, (x * .92, .07, z), (x * .92, .19, z), .012)
    for z in (-.25, .25): p.tube('poli', LAITON, [(-.52, 1.54, z), (-.50, 1.70, z * .8), (-.30, 1.80, z * .4), (0, 1.83, 0)], .014, 12, 6); p.tube('poli', LAITON, [(.52, 1.54, z), (.50, 1.70, z * .8), (.30, 1.80, z * .4), (0, 1.83, 0)], .014, 12, 6)
    p.cyl('poli', LAITON, (-.46, 1.72, 0), (.46, 1.72, 0), .012); p.boule('poli', LAITON, 0, 1.86, 0, .03, 14)


# ================= chambre
@piece
def lit(p):
    """grand lit a colonnes tournees, moustiquaire relevee, couvre-lit a fougeres"""
    W, L = 1.72, 2.08
    for x in (-W / 2, W / 2):
        for z in (-L / 2, L / 2): p.tour('verni', ACAJOU, [(.030, 0), (.045, .02), (.045, .06), (.036, .08), (.052, .14), (.052, .52), (.040, .55), (.050, .58), (.034, .62), (.044, 1.05), (.030, 1.40), (.026, 1.44), (.036, 1.47), (.024, 1.50), (.020, 2.12), (.030, 2.14), (.030, 2.17), (0, 2.19)], 18, x=x, z=z)
    for s in (-1, 1): p.boite('verni', ACAJOU, s * W / 2, .24, 0, .045, .17, L - .08, .010, 2)
    p.boite('verni', ACAJOU, 0, .24, L / 2, W - .08, .20, .045, .010, 2); p.decoupe('verni', ACAJOU, arrondi([(-W / 2 + .04, .25), (W / 2 - .04, .25), (W / 2 - .04, .95), (W / 4, 1.10), (0, 1.22), (-W / 4, 1.10), (-W / 2 + .04, .95)], [.01, .01, .08, .3, .2, .3, .08], 6), .045, .012, z=-L / 2); p.decoupe('rotin', BLANC, rect(1.36, .42, .06, cx=0, cy=.78), .052, .004, z=-L / 2); crosse(p, 'poli', CU, 0, 1.07, -L / 2 + .034, .052, 1, ep=.008, seg=26)
    for z in (-L / 2, L / 2): p.cyl('verni', ACAJOU, (-W / 2, 2.14, z), (W / 2, 2.14, z), .014)
    for x in (-W / 2, W / 2): p.cyl('verni', ACAJOU, (x, 2.14, -L / 2), (x, 2.14, L / 2), .014)
    p.boite('tissu', IVOIRE, 0, .33, 0, W - .08, .25, L - .08, .05, 3, gonfle=.010); R = np.random.default_rng(11); ph = R.uniform(0, 6, 8)
    def drap(u, v):
        x = (u - .5) * (W + .26); z = -.42 + v * (L / 2 + .42 + .10); r = .012 * math.sin(x * 7 + ph[0] + z * 2) * math.sin(z * 5 + ph[1]) + .006 * math.sin(x * 17 + z * 9); y = .612 + r * .5; ex = abs(x) - (W / 2 - .035)
        if ex > 0: y -= ex * 1.9 + .010 * math.sin(z * 14); x = math.copysign(W / 2 - .02 + .055 * (1 - math.exp(-ex * 20)) + .008 * math.sin(z * 13), x)
        ez = z - (L / 2 - .04)
        if ez > 0: y -= ez * 1.6; z = L / 2 - .005 + .045 * (1 - math.exp(-ez * 20))
        return (x, y, z)
    p.toile('motif', BLANC, drap, 40, 36, .012, uvk=(1.98, 1.5)); p.toile('tissu', IVOIRE, lambda u, v: (lambda q: (q[0], q[1] + .012 + .016 * math.sin(v * math.pi), q[2]))(drap(u, v * .17)), 40, 6, .014)
    for s in (-1, 1): coussin(p, IVOIRE, s * .41, .60, -.70, .70, .15, .44, .05, rx=.28); coussin(p, (SARC, OCRE)[s > 0], s * .36, .70, -.52, .44, .13, .40, .045, rx=1.0, rz=s * .10)
    for x in (-W / 2, W / 2):  # moustiquaire nouee aux colonnes
        for z, k in ((-L / 2, 1), (L / 2, -1)):
            def voile(u, v, x=x, z=z, k=k): a = u * 6.283; n = 1 - .74 * math.exp(-((v - .56) / .16) ** 2); r = (.030 + .055 * n) * (1 + .20 * math.sin(a * 7)); return (x + math.cos(a) * r, 2.13 - v * 1.62, z + k * .05 * n + math.sin(a) * r)
            p.toile('voile', IVOIRE, voile, 28, 16, 0); p.tour('tissu', OCRE, [(.036, 0), (.046, .006), (.046, .018), (.036, .024)], 14, x=x, y=1.21, z=z + k * .013)
    for z in (-L / 2, L / 2): p.toile('voile', IVOIRE, lambda u, v, z=z: ((u - .5) * W, 2.14 - v * (.15 + .10 * abs(math.sin(u * math.pi * 3)) + .008 * math.sin(u * 60)), z + .012 * math.sin(u * 50) * v), 60, 5, 0)


@piece
def chevet(p):
    p.boite('verni', ACAJOU, 0, .20, 0, .46, .36, .38, .008, 2); p.decoupe('verni', ACAJOU, rect(.52, .43, .03), .026, .010, y=.573, rx=math.pi / 2)
    for x in (-.19, .19):
        for z in (-.15, .15): pied(p, x, z, .20, .022, ACAJOU)
    for y in (.39, .225): p.boite('verni', 0x9a5c38, 0, y, .19, .40, .145, .018, .006, 2); p.tube('poli', LAITON, [(-.04, y + .085, .200), (-.035, y + .070, .222), (.035, y + .070, .222), (.04, y + .085, .200)], .004, 7, 4); [p.boule('poli', LAITON, x, y + .087, .201, .009, 8) for x in (-.04, .04)]


@piece
def commode(p):
    p.boite('verni', ACAJOU, 0, .14, 0, 1.18, .74, .48, .010, 2); p.decoupe('verni', ACAJOU, rect(1.26, .54, .035), .030, .012, y=.895, rx=math.pi / 2); p.balaye('verni', ACAJOU, [(0, 0), (.022, .004), (.022, .06), (.008, .078), (0, .08)], [(-.59, .10, -.24), (-.59, .10, .24), (.59, .10, .24), (.59, .10, -.24)])
    for x in (-.53, .53):
        for z in (-.18, .18): pied(p, x, z, .14, .034, ACAJOU)
    for i in range(3):
        for s in (-1, 1): y = .20 + i * .222; p.boite('verni', 0x9a5c38, s * .287, y, .242, .555, .205, .020, .007, 2); p.boite('rotin', BLANC, s * .287, y + .03, .2485, .46, .145, .010, .003); p.tour('poli', LAITON, [(.006, 0), (.006, .014), (.017, .020), (.018, .027), (.012, .032), (0, .033)], 14, x=s * .287, y=y + .10, z=.252, rx=math.pi / 2)


@piece
def armoire(p):
    """armoire a portes persiennees"""
    p.boite('verni', ACAJOU, 0, .10, 0, 1.22, 1.96, .56, .010, 2); p.balaye('verni', ACAJOU, [(0, 0), (.014, .006), (.02, .03), (.05, .06), (.055, .085), (0, .09)], [(-.61, 2.03, -.28), (-.61, 2.03, .28), (.61, 2.03, .28), (.61, 2.03, -.28)]); p.boite('verni', ACAJOU, 0, 2.10, 0, 1.30, .02, .62, .006); p.balaye('verni', ACAJOU, [(0, 0), (.026, .004), (.026, .08), (.010, .10), (0, .10)], [(-.61, .08, -.28), (-.61, .08, .28), (.61, .08, .28), (.61, .08, -.28)])
    for x in (-.55, .55):
        for z in (-.22, .22): p.boule('verni', ACAJOU, x, .05, z, .055, 14, (1, .9, 1))
    for s in (-1, 1):
        x = s * .297; [p.boite('verni', TECK, x + d * .245, .22, .292, .075, 1.78, .026, .006, 2) for d in (-1, 1)]; [p.boite('verni', TECK, x, y, .292, .43, .085, .026, .006, 2) for y in (.22, 1.06, 1.915)]
        for a, b in ((.32, 1.045), (1.16, 1.90)): n = int((b - a) / .040); [p.boite('verni', TECK, x, a + .004 + i * .040, .290, .42, .047, .006, .002, rx=.50) for i in range(n)]
        p.tour('poli', LAITON, [(.006, 0), (.006, .014), (.017, .020), (.018, .027), (.012, .032), (0, .033)], 14, x=s * .045, y=1.10, z=.304, rx=math.pi / 2)


@piece
def miroir(p):
    """miroir ovale a cadre de rotin tresse"""
    p.va(0, 0, .02); E = [(math.cos(a) * .30, math.sin(a) * .42, 0) for a in np.linspace(0, 6.2832, 49)[:-1]]
    for q, d in ((0, .010), (2.1, .010), (4.2, .010)): p.tube('verni', MIEL, [(x * (1 + d * 2.6 * math.cos(i * .785 + q)), y * (1 + d * 1.9 * math.cos(i * .785 + q)), .010 * math.sin(i * .785 + q)) for i, (x, y, _) in enumerate(E)], .0085, 7, 2, ferme=True)
    p.decoupe('miroir', 0xdfe6e4, [(x * .99, y * .99) for x, y, _ in E], .006, .002, z=-.004); p.rend(); crosse(p, 'poli', CU, 0, .49, .02, .038, 1, ep=.007, seg=20)


@piece
def bureau(p):
    p.decoupe('verni', TECK, rect(1.22, .60, .03), .032, .010, y=.735, rx=math.pi / 2); p.decoupe('cuir', BOUT, rect(.72, .40, .015), .036, .003, y=.735, z=.03, rx=math.pi / 2); p.boite('verni', TECK, 0, .605, 0, 1.12, .115, .50, .006)
    for x in (-.54, .54):
        for z in (-.23, .23): pied(p, x, z, .72, .028)
    for s in (-1, 0, 1): p.boite('verni', MIEL, s * .37, .615, .252, .35, .095, .016, .005, 2); p.tour('poli', LAITON, [(.005, 0), (.005, .012), (.014, .017), (.014, .023), (0, .027)], 12, x=s * .37, y=.662, z=.259, rx=math.pi / 2)


@piece
def telephone(p):
    """telephone d'hotel de 1993 : combine, touches, voyant de message"""
    p.decoupe('laque', CREME, arrondi([(-.105, 0), (.105, 0), (.105, .032), (-.095, .070), (-.105, .066)], [.006, .006, .008, .012, .006]), .175, .007, ry=-math.pi / 2); p.va(0, .053, 0, rx=.18)
    for i in range(12): p.boite('laque', IVOIRE, .010 + (i % 3) * .021, .001, -.02 + (i // 3) * .019, .015, .006, .012, .0025, 2)
    [p.boite('laque', (GRIS, GRIS, CORAIL)[i], .010 + i * .021, .001, .060, .016, .005, .009, .002) for i in range(3)]; p.boite('papier', IVOIRE, .031, .0005, -.052, .062, .0015, .025, .0004); p.boite('lueur', 0xc8321e, .066, .001, -.075, .007, .004, .007, .001); p.rend()
    p.tube('laque', CREME, [(-.055, .080, -.085), (-.055, .096, -.055), (-.055, .100, 0), (-.055, .094, .055), (-.055, .076, .085)], [.016, .0145, .0125, .0145, .016], 12, 6, plat=(1.35, .8)); [p.va(-.055, .078 if s < 0 else .074, s * .078, rx=s * .12) and p.tour('laque', CREME, [(.021, -.016), (.027, -.012), (.027, .004), (.018, .014), (0, .016)], 18) and p.rend() for s in (-1, 1)]
    H = [(-.09 - .012 * math.cos(t * 3.1) + .010 * math.cos(t * 95), .012 + .010 * abs(math.sin(t * 95)) * 1., .09 - t * .16 + .0 * t) for t in np.linspace(0, 1, 150)]; p.tube('laque', CREME, H, .0022, 5, 1)


@piece
def tele(p):
    """televiseur a tube, coque a facettes, bouton rotatif, antenne interieure"""
    p.boite('laque', 0x3b3630, 0, .015, .10, .62, .50, .16, .022, 3); p.va(0, .28, -.02); q = [(.29, .225, .06), (.27, .205, -.08), (.17, .13, -.24), (.13, .10, -.29)]
    for (a, b, z0), (c, d, z1) in zip(q[:-1], q[1:]):
        V = [(-a, -b, z0), (a, -b, z0), (a, b, z0), (-a, b, z0), (-c, -d, z1), (c, -d, z1), (c, d, z1), (-c, d, z1)]; p.ajoute('laque', 0x2f2b26, V, [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], angle=20)
    p.ajoute('laque', 0x2f2b26, [(-.13, -.10, -.29), (.13, -.10, -.29), (.13, .10, -.29), (-.13, .10, -.29)], [(3, 2, 1, 0)]); [p.boite('laque', 0x211e1a, 0, -.06 + i * .018, -.20 + 0 * i, .30, .006, .03, .002) for i in range(8)]; p.rend()
    p.balaye('laque', 0x26221e, [(0, 0), (-.018, .0), (-.018, -.0)], [(0, 0, 0), (1, 0, 0)]) if 0 else None; W, H = .205, .165
    for a, b, l, h in ((0, H + .015, 2 * W + .06, .03), (0, -H - .015, 2 * W + .06, .03), (-W - .015, 0, .03, 2 * H), (W + .015, 0, .03, 2 * H)): p.boite('laque', 0x26221e, a - .055, .285 + b, .185, l, h, .022, .006, 2, base=False)
    p.boite('laque', 0x2a2622, .235, .07, .178, .10, .40, .014, .005, 2); [p.tour('laque', 0x8b857a, [(.020, 0), (.022, .003), (.019, .016), (0, .018)], 20, x=.235, y=y, z=.185, rx=math.pi / 2) for y in (.42, .355)]; [p.boite('laque', 0x8b857a, .235, .275 - i * .022, .187, .05, .010, .006, .002) for i in range(4)]; [p.boite('laque', 0x171512, .235, .085 + i * .011, .186, .075, .0045, .003, .001) for i in range(8)]
    [p.boite('laque', NOIR, x, 0, .06, .06, .018, .20, .006) for x in (-.22, .22)]; p.boule('laque', NOIR, .05, .515, .04, .045, 14, (1, .5, 1)); [p.tube('poli', 0xc9c9c4, [(.05, .53, .04), (.05 + s * .16, .93, .02)], [.0035, .0018], 6, 1) for s in (-1, 1)]


@piece
def ventilo(p):
    """ventilateur de plafond, corps fixe (les pales tournent a part) ; origine au plafond"""
    p.tour('poli', LAITON, [(0, -.075), (.03, -.07), (.065, -.03), (.07, 0), (0, 0)], 22); p.cyl('poli', LAITON, (0, -.07, 0), (0, -.36, 0), .012); p.tour('poli', LAITON, [(0, -.20), (.05, -.195), (.10, -.17), (.115, -.12), (.115, -.05), (.10, -.02), (.05, 0), (0, 0)], 28, y=-.33); p.tour('poli', CU, [(.116, 0), (.121, .004), (.121, .018), (.116, .022)], 28, y=-.44); p.tour('lueur', 0xffc987, [(0, -.10), (.035, -.095), (.065, -.065), (.07, -.02), (.06, 0)], 20, y=-.53)


@piece
def ventilo_pales(p):
    for k in range(5): p.va(ry=k * 1.2566); p.decoupe('poli', LAITON, arrondi([(-.022, 0), (.022, 0), (.035, .15), (-.035, .15)], .01), .006, .002, z=.10, rx=math.pi / 2); p.va(0, .004, .22, rz=.20); p.decoupe('verni', ACAJOU, arrondi([(-.055, 0), (.055, 0), (.078, .44), (-.078, .44)], [.02, .02, .05, .05]), .010, .004, rx=math.pi / 2); p.boite('rotin', BLANC, 0, -.0065, .24, .095, .013, .32, .004); p.rend(2)


@piece
def lavabo(p):
    """meuble de toilette, vasque de faience, robinets de laiton"""
    p.boite('verni', TECK, 0, .16, 0, .82, .60, .46, .008, 2); p.decoupe('pierre', 0xcfc7b4, rect(.90, .53, .025), .035, .010, y=.778, rx=math.pi / 2)
    for x in (-.36, .36):
        for z in (-.18, .18): pied(p, x, z, .16, .026)
    for s in (-1, 1): p.boite('verni', MIEL, s * .20, .20, .232, .375, .52, .018, .006, 2); p.boite('rotin', BLANC, s * .20, .25, .238, .27, .42, .012, .003); p.boule('poli', LAITON, s * .035, .48, .252, .013, 10)
    p.tour('faience', IVOIRE, [(0, .035), (.10, .04), (.16, .09), (.185, .135), (.20, .15), (.212, .148), (.205, .13), (.17, .06), (.12, .015), (.08, 0), (0, 0)][::-1], 36, y=.795, z=.03); p.tour('poli', LAITON, [(0, 0), (.022, 0), (.024, .004), (0, .006)], 16, y=.832, z=.03); p.tube('poli', LAITON, [(0, .795, -.20), (0, 1.00, -.205), (0, 1.045, -.15), (0, 1.02, -.09), (0, .985, -.08)], [.015, .012, .011, .011, .012], 12, 6); p.tour('poli', LAITON, [(.028, 0), (.028, .006), (.016, .02)], 18, y=.795, z=-.20)
    for s in (-1, 1): p.tour('poli', LAITON, [(.022, 0), (.022, .006), (.012, .02), (.012, .05), (.016, .055), (.010, .062), (0, .064)], 16, x=s * .12, y=.795, z=-.20); [p.cyl('poli', LAITON, (s * .12, .845, -.20), (s * .12 + math.cos(a) * .035, .848, -.20 + math.sin(a) * .035), .005) or p.boule('faience', IVOIRE, s * .12 + math.cos(a) * .037, .848, -.20 + math.sin(a) * .037, .007, 8) for a in (0.4, 1.97, 3.54, 5.11)]
    p.boite('laque', 0xe9c9b4, .32, .797, .05, .075, .024, .05, .010, 3); p.tour('verre', BLANC, [(0, .002), (.030, .002), (.034, .09), (.032, .09), (.028, .006), (0, .006)], 18, x=-.33, y=.795, z=.02)


@piece
def wc(p):
    p.tour('faience', IVOIRE, [(0, 0), (.115, 0), (.12, .01), (.10, .06), (.095, .16), (.13, .26), (.185, .36), (.195, .39), (.185, .40), (.15, .395), (.12, .30), (.05, .22), (0, .21)], 32, z=.08, cote=lambda a, h: 1 + (.20 * max(math.sin(a), 0) ** 2 if h > .2 else .10 * abs(math.sin(a)))); p.boite('faience', IVOIRE, 0, 0, -.14, .20, .395, .30, .05, 3); p.boite('faience', IVOIRE, 0, .33, -.17, .30, .075, .29, .03, 3); p.va(0, .402, .10); p.decoupe('verni', ACAJOU, [(math.sin(a) * .19, -math.cos(a) * (.235 if math.cos(a) < 0 else .18)) for a in np.linspace(0, 6.283, 41)[:-1]], .024, .009, y=.014, rx=math.pi / 2); p.rend()
    p.boite('faience', IVOIRE, 0, .40, -.235, .40, .36, .17, .030, 3); p.boite('faience', IVOIRE, 0, .755, -.235, .425, .035, .19, .012, 3); p.tube('poli', LAITON, [(-.13, .70, -.148), (-.13, .70, -.125), (-.075, .695, -.120)], .006, 8, 3); p.cyl('poli', LAITON, (.24, .62, -.30), (.24, .62, -.17), .007); p.tour('papier', IVOIRE, [(.018, 0), (.055, 0), (.055, .10), (.018, .10)], 22, x=.24, y=.62, z=-.27, rx=math.pi / 2)


@piece
def baignoire(p):
    """baignoire sur pieds"""
    N = 44; O = lambda u, k: (lambda a: (math.cos(a) * .74 * k + .05 * k * math.cos(a) * abs(math.cos(a)), math.sin(a) * .365 * k))(u * 6.2832); S = [(.62, .16), (.80, .19), (.90, .30), (.95, .48), (.985, .575), (1.02, .60), (1.035, .612), (1.02, .626), (.985, .62), (.93, .50), (.86, .32), (.76, .235), (.40, .215), (.02, .212)]
    def f(u, v): i = v * (len(S) - 1); a = min(int(i), len(S) - 2); t = i - a; k = S[a][0] * (1 - t) + S[a + 1][0] * t; y = S[a][1] * (1 - t) + S[a + 1][1] * t; x, z = O(u, k); return (x, y, z)
    p.toile('faience', IVOIRE, lambda u, v: f(1 - u, v), N, 26, 0, angle=50); p.toile('faience', IVOIRE, lambda u, v: (lambda q: (q[0] * v, .162, q[1] * v))(O(u, .62)), N, 2, 0)
    for x in (-.46, .46):
        for z in (-1, 1): p.tube('poli', LAITON, [(x, .22, z * .24), (x * 1.06, .14, z * .30), (x * 1.04, .06, z * .27), (x * 1.08, .016, z * .31)], [.030, .024, .017, .022], 10, 5); p.boule('poli', LAITON, x * 1.08, .020, z * .312, .026, 10, (1.2, .75, 1.2))
    p.tube('poli', LAITON, [(-.80, 0, 0), (-.80, .70, 0), (-.79, .775, 0), (-.72, .80, 0), (-.655, .765, 0), (-.65, .72, 0)], .013, 12, 5); [p.tube('poli', LAITON, [(-.80, .66, 0), (-.80, .66, s * .09)], .009, 10, 1) or p.boule('faience', IVOIRE, -.80, .66, s * .10, .018, 10) for s in (-1, 1)]; p.toile('tissu', CORAIL, lambda u, v: (.18 + (u - .5) * .36 + .012 * math.sin(v * 9), .640 + .006 * math.sin(u * 20) - (.42 * max(v - .22, 0)), .36 + .055 * min(v / .22, 1) - .0 + .010 * math.sin(u * 17) * v), 20, 16, .010)


# ================= bar, reception, objets
@piece
def tabouret(p):
    p.tour('verni', TECK, [(.15, 0), (.165, .01), (.165, .035), (.15, .045)], 26, y=.70); p.tour('cuir', 0x9a4f2c, [(.15, 0), (.172, .015), (.170, .045), (.12, .075), (0, .085)], 26, y=.735)
    for k in range(4): a = k * 1.5708 + .785; c, s = math.cos(a), math.sin(a); p.tube('verni', TECK, [(c * .21, 0, s * .21), (c * .165, .38, s * .165), (c * .125, .71, s * .125)], [.015, .020, .017], 10, 4)
    P = [(math.cos(a) * .19, .24, math.sin(a) * .19) for a in np.linspace(0, 6.2832, 33)[:-1]]; p.tube('poli', LAITON, P, .008, 8, 1, ferme=True)


@piece
def bouteilles(p):
    """rang de bouteilles et de verres pour etagere, un metre"""
    R = np.random.default_rng(21); x = -.47; F = [[(0, .002), (.036, 0), (.038, .01), (.038, .17), (.032, .20), (.014, .235), (.013, .29), (.016, .292), (.016, .302), (0, .304)], [(0, .002), (.044, 0), (.046, .01), (.046, .12), (.034, .165), (.013, .19), (.013, .235), (.017, .237), (.017, .25), (0, .252)], [(0, .002), (.030, 0), (.032, .01), (.034, .20), (.026, .235), (.012, .26), (.012, .325), (.015, .327), (.015, .34), (0, .342)]]; C = [0x2f5a34, 0x7a3d18, 0xb9832f, 0x35555c, 0x7f1f1a, 0x4a3a20]
    while x < .47:
        f = F[R.integers(3)]; w = max(r for r, _ in f); c = C[R.integers(6)]; h = f[-1][1]; z = R.normal(0, .01); p.tour('bouteille', c, f, 18, x=x + w, z=z); p.tour('papier', (IVOIRE, OCRE, CREME)[R.integers(3)], [(w + .0006, h * .16), (w + .0012, h * .17), (w + .0012, h * .42), (w + .0006, h * .43)], 18, x=x + w, z=z, arc=3.6, ry=1.57 + 1.8); p.tour('laque', (NOIR, 0x7f1f1a, LAITON)[R.integers(3)], [(.0165, 0), (.0172, .002), (.0172, .03), (.012, .034), (0, .034)], 12, x=x + w, y=h - .026, z=z); x += w * 2 + R.uniform(.008, .03)


@piece
def sonnette(p): p.tour('verni', ACAJOU, [(0, 0), (.05, 0), (.052, .004), (.050, .014), (0, .016)], 26); p.tour('poli', LAITON, [(.044, 0), (.046, .004), (.043, .018), (.030, .034), (.010, .042), (.006, .043), (.006, .052), (.009, .054), (.008, .060), (0, .062)], 36, y=.016, doux=3)


@piece
def casier_cles(p):
    """casier a cles de la reception, vingt-quatre cases"""
    p.boite('verni', ACAJOU, 0, 0, 0, 1.56, 1.06, .02, .004); [p.boite('verni', ACAJOU, -.78 + i * .26, 0, .075, .016, 1.06, .15, .003) for i in range(7)]; [p.boite('verni', ACAJOU, 0, j * .26, .075, 1.56, .016, .15, .003) for j in range(5)]; p.balaye('verni', ACAJOU, [(0, 0), (.012, .004), (.03, .05), (.035, .07), (0, .075)], [(-.785, 1.05, 0), (-.785, 1.05, .15), (.785, 1.05, .15), (.785, 1.05, 0)]); R = np.random.default_rng(8)
    for i in range(6):
        for j in range(4):
            x = -.65 + i * .26; y = .016 + j * .26; p.decoupe('poli', LAITON, rect(.034, .022, .006), .003, .001, x=x, y=y - .008, z=.1515); p.tube('poli', LAITON, [(x, y + .205, .012), (x, y + .205, .040), (x, y + .215, .046)], .0028, 6, 3)
            if R.random() < .72 and (i, j) != (0, 2): q = R.normal(0, .08); p.va(x, y + .20, .038, rz=q); p.decoupe('verni', MIEL, arrondi([(-.022, -.13), (.022, -.13), (.016, -.04), (-.016, -.04)], .010), .012, .004); p.tube('poli', LAITON, [(math.cos(a) * .012, -.022 + math.sin(a) * .016, 0) for a in np.linspace(0, 6.283, 13)[:-1]], .0016, 5, 1, ferme=True); p.boite('poli', 0xb9bcbc, .010, -.105, .009, .006, .06, .003, .001); p.rend()
            if R.random() < .30: p.boite('papier', IVOIRE, x + .03, y + .010, .07, .11, .004, .10, .001, ry=R.normal(0, .2))


@piece
def audioguide(p):
    """audioguide a cassette de Morne-Brume : coque sable, fenetre, touches, dragonne ; pose debout"""
    p.boite('laque', 0xd2b98a, 0, 0, 0, .092, .135, .032, .012, 4); p.boite('laque', BOUT, 0, .002, 0, .0935, .131, .012, .004, 2); p.boite('laque', 0x3a3428, -.004, .052, .0155, .066, .046, .0026, .001); p.boite('verre', 0x8fa08a, -.004, .053, .0168, .064, .044, .0014, .0005); [p.tour('laque', IVOIRE, [(.006, 0), (.0085, .001), (.0085, .0015), (0, .0016)], 14, x=x, y=.075, z=.0160, rx=math.pi / 2) for x in (-.018, .010)]
    for i, c in enumerate((GRIS, GRIS, CORAIL, GRIS)): p.boite('laque', c, -.030 + i * .020, .134, 0, .016, .007, .013, .002, 2)
    [p.boite('laque', 0x6a5c40, 0, .012 + i * .006, .0158, .060, .0026, .0014, .0005) for i in range(5)]; p.boule('lueur', 0xd8402a, .036, .112, .0158, .0024, 8); crosse(p, 'poli', CU, -.030, .112, .0168, .009, 1, ep=.0014, seg=16); p.tour('laque', NOIR, [(.011, 0), (.011, .010), (.008, .011)], 16, x=.046, y=.098, rz=-math.pi / 2)
    p.tube('cuir', 0x6e3f22, [(-.046, .118, 0), (-.075, .10, .004), (-.082, .05, .006), (-.070, .012, .004), (-.046, .016, 0)], .0036, 6, 6, plat=(1.7, .5))


@piece
def radio(p):
    """emetteur-recepteur portatif du personnel"""
    p.boite('laque', 0x3d4438, 0, 0, 0, .066, .175, .038, .008, 3); p.boite('laque', 0x2a2e27, 0, .10, .0195, .054, .060, .003, .001); [p.boite('laque', 0x12130f, 0, .106 + i * .0065, .0208, .046, .0028, .0018, .0006) for i in range(8)]; p.boite('laque', 0x20231d, 0, .070, .0195, .046, .020, .002, .0008); p.boite('lueur', 0x7fbf6a, 0, .073, .0204, .040, .014, .0006, .0002); [p.boite('laque', 0x8b8d78, -.016 + (i % 3) * .016, .022 + (i // 3) * .014, .0195, .011, .009, .003, .001) for i in range(9)]
    p.tour('laque', NOIR, [(.0085, 0), (.0085, .02), (.0065, .03), (.0055, .15), (.004, .155), (0, .157)], 12, x=-.021, y=.173); [p.tour('laque', NOIR, [(.0085, 0), (.0095, .002), (.0085, .014), (0, .015)], 14, x=x, y=.174, z=0) for x in (.004, .022)]; p.boite('laque', CORAIL, -.034, .11, 0, .004, .045, .020, .0018, 2); p.boite('poli', 0x9a9c98, 0, .09, -.022, .022, .075, .005, .0015)


@piece
def torche(p): p.va(0, .03, 0, rx=math.pi / 2); p.tour('laque', 0x2d3b30, [(0, -.10), (.018, -.10), (.020, -.095), (.020, -.082), (.0185, -.080), (.0185, .055), (.022, .062), (.030, .085), (.031, .110), (.029, .112), (.027, .104), (0, .080)], 24, cote=lambda a, h: 1 + (.02 * math.sin(a * 20) if -.07 < h < .04 else 0)); p.tour('verre', BLANC, [(.027, .1045), (0, .1045)], 20); p.boule('lueur', 0xfff0cc, 0, .088, 0, .008, 10); p.boite('laque', CORAIL, 0, .018, .0195, .010, .022, .006, .002, 2); p.rend()


@piece
def appareil(p):
    """reflex argentique de 1993, objectif, sangle"""
    p.boite('laque', 0x24231f, 0, 0, 0, .142, .086, .050, .014, 3); p.boite('cuir', 0x35332e, 0, .010, .001, .1432, .050, .0512, .010, 2); p.decoupe('laque', 0x24231f, arrondi([(-.030, 0), (.030, 0), (.019, .026), (-.019, .026)], .005), .048, .005, y=.084, z=.004); p.boite('laque', 0x24231f, -.056, -.001, .020, .034, .088, .030, .012, 3); p.va(.012, .040, .024, rx=math.pi / 2); p.tour('laque', NOIR, [(.034, 0), (.034, .012), (.031, .014), (.031, .034), (.033, .036), (.033, .060), (.031, .062), (.028, .056), (0, .050)], 32, cote=lambda a, h: 1 + (.012 * math.sin(a * 32) if .038 < h < .058 else 0)); p.tour('verre', 0x7a86b0, [(0, .058), (.015, .0565), (.028, .053)], 26); p.tour('poli', 0xb9bcbc, [(.0342, .002), (.0350, .003), (.0350, .006), (.0342, .007)], 30); p.rend()
    p.tour('poli', 0xb9bcbc, [(.0075, 0), (.008, .002), (.006, .006), (0, .007)], 14, x=-.054, y=.087, z=.018); p.tour('laque', NOIR, [(.012, 0), (.013, .002), (.012, .009), (0, .010)], 18, x=.046, y=.086); p.boite('verre', BLANC, 0, .092, -.0205, .018, .012, .002, .0006); p.tube('cuir', NOIR, [(-.071, .075, 0), (-.10, .05, .02), (-.09, .006, .06), (0, .003, .085), (.09, .006, .06), (.10, .05, .02), (.071, .075, 0)], .006, 6, 6, plat=(1, .25))


@piece
def magneto(p):
    """magnetophone a bandes de la tour : deux bobines, vumetres, clavier"""
    p.boite('verni', TECK, 0, 0, 0, .50, .46, .20, .010, 2); p.boite('metal', 0xb9b7ae, 0, .012, .006, .47, .435, .20, .004)
    for s in (-1, 1): p.va(s * .115, .325, .107, rx=math.pi / 2); p.tour('poli', 0xc9c9c4, [(.012, 0), (.105, 0), (.105, .002), (.012, .002)], 36); p.tour('laque', 0x4a2c1c, [(.03, .002), ((.088, .066)[s > 0], .002), ((.088, .066)[s > 0], .010), (.03, .010)], 32); p.tour('poli', 0xc9c9c4, [(0, .010), (.030, .010), (.030, .014), (.012, .020), (0, .020)], 20); [p.boite('poli', 0xc9c9c4, math.cos(k * 2.094) * .062, .0105, math.sin(k * 2.094) * .062, .070, .002, .020, .0008, ry=-k * 2.094) for k in range(3)]; p.rend(); p.boite('laque', 0xf0e6c4, s * .055, .115, .1075, .085, .052, .004, .001); p.boite('laque', NOIR, s * .055 + .008, .120, .1105, .0016, .038, .001, .0003, rz=.35 * s)
    p.boite('laque', NOIR, 0, .185, .118, .13, .045, .022, .006, 2); p.tube('laque', 0x4a2c1c, [(-.20, .30, .113), (-.085, .19, .125), (.085, .19, .125), (.18, .30, .113)], .0022, 4, 1, plat=(1, .3)); [p.boite('laque', (IVOIRE, IVOIRE, CORAIL, IVOIRE, IVOIRE)[i], -.10 + i * .05, .055, .110, .040, .026, .012, .003, 2) for i in range(5)]; [p.tour('laque', NOIR, [(.016, 0), (.017, .003), (.014, .018), (0, .019)], 18, x=s * .175, y=.10, z=.106, rx=math.pi / 2) for s in (-1, 1)]


@piece
def cloches(p):
    """jeu de tubes du carillon : douze tubes de cuivre pendus a un joug, mailloches"""
    p.boite('verni', ACAJOU, 0, 2.62, 0, 2.3, .20, .22, .02, 2); p.boite('metal', FER, 0, 2.58, 0, 2.36, .04, .26, .006)
    for i in range(12): x = -1.02 + i * .1855; L = 2.35 * 2 ** (-i / 24) - .35; p.tube('laque', 0xd8cba8, [(x, 2.60, -.05), (x, 2.44, 0), (x, 2.60, .05)], .004, 5, 3); p.va(x, 2.46, 0); p.tour('poli', 0xb87a45, [(.024, -L), (.031, -L), (.032, -L + .004), (.032, -.03), (.036, -.028), (.036, 0), (.030, .004), (0, .005)], 20); p.rend(); p.tube('verni', TECK, [(x, 2.56, .17), (x, 2.40, .13)], .008, 7, 1); p.cyl('cuir', 0xb98a5a, (x, 2.385, .075), (x, 2.385, .150), .019, seg=12); p.cyl('metal', FER, (x, 2.62, .10), (x, 2.55, .175), .012)


@piece
def porte(p):
    """vantail de chambre : cadre mouluré, lames persiennes, panneau bas ; axe de rotation a gauche (x = 0)"""
    W, H = .92, 2.10; [p.boite('verni', ACAJOU, x, 0, 0, .11, H, .042, .005, 2, fibre=1) for x in (.055, W - .055)]; [p.boite('verni', ACAJOU, W / 2, y, 0, W - .2, h, .042, .005, 2) for y, h in ((0, .20), (.86, .13), (H - .12, .12))]; [p.boite('verni', ACAJOU, W / 2, 1.003 + i * .0415, 0, W - .21, .049, .008, .002, rx=.52) for i in range(23)]; p.boite('verni', ACAJOU, W / 2, .21, 0, W - .21, .64, .018, .003)
    for s in (-1, 1): p.boite('verni', 0x9a5c38, W / 2, .27, s * .009, W - .34, .52, .018, .016, 2); p.balaye('verni', ACAJOU, [(0, 0), (.012, .002), (.012, .010), (0, .014)], [(.11, .20, s * .010), (W - .11, .20, s * .010)][::s]); p.decoupe('poli', LAITON, rect(.045, .20, .02), .005, .002, x=W - .06, y=.99, z=s * .023); p.tour('poli', LAITON, [(.011, 0), (.011, .030), (.018, .036), (.028, .046), (.028, .062), (.016, .070), (0, .072)], 20, x=W - .06, y=1.03, z=s * .023, rx=s * math.pi / 2); p.decoupe('laque', NOIR, [(-.003, -.014), (.003, -.014), (.002, .002), (.004, .008), (0, .012), (-.004, .008), (-.002, .002)], .0062, .0004, x=W - .06, y=.945, z=s * .023)
    [p.cyl('poli', LAITON, (0, y, .012), (0, y + .10, .012), .008) for y in (.22, 1.0, 1.78)]


@piece
def volet(p):
    """paire de persiennes repliees sur un chassis de 1,20 x 1,40 ; origine au centre de l'appui, face +z"""
    W, H = 1.20, 1.40; [p.boite('verni', TECK, s * (W / 2 + .035), -.02, .02, .09, H + .10, .14, .008, 2, fibre=1) for s in (-1, 1)]; p.boite('verni', TECK, 0, H - .01, .02, W + .22, .10, .16, .010, 2); p.boite('verni', TECK, 0, -.075, .05, W + .24, .06, .24, .010, 2); [p.boite('verni', TECK, 0, y, 0, W, .05, .04, .004) for y in (0, H - .05)]; p.boite('verni', TECK, 0, 0, 0, .055, H, .045, .004, fibre=1); [p.boite('verni', TECK, 0, H * k, 0, W, .025, .03, .003) for k in (.36, .68)]; p.boite('verre', 0xcfe0dc, 0, .02, -.004, W, H - .04, .004, .001)
    for s in (-1, 1):
        p.va(s * (W / 2 + .075), 0, .10, ry=s * -.20); q = s * .30; [p.boite('bardeau_peint', BOUT, q + d * .27, .01, 0, .058, H - .02, .032, .005, fibre=1) for d in (-1, 1)]; [p.boite('bardeau_peint', BOUT, q, y, 0, .50, .06, .032, .005) for y in (.01, H * .48, H - .07)]; [p.boite('bardeau_peint', BOUT, q, .070 + i * .0365, 0, .485, .044, .007, .002, rx=.52) for i in range(int((H - .17) / .0365))]; [p.boite('metal', FER, q - s * .18, y, .018, .24, .030, .005, .002) for y in (.16, H - .20)]; p.rend()


@piece
def poteau(p):
    """poteau sculpte de 3 m : base de lave, fut a frondes enroulees, chapiteau et jambes de force courbes"""
    p.boite('basalte', BLANC, 0, 0, 0, .46, .34, .46, .025, 2); p.boite('beton', 0xb9b09a, 0, .34, 0, .38, .045, .38, .010, 2); p.tour('verni', TECK, [(.135, 0), (.145, .02), (.145, .06), (.120, .09), (.128, .13), (.112, .17), (.108, 1.9), (.120, 1.94), (.108, 1.98), (.135, 2.04), (.14, 2.10)], 22, y=.385); p.boite('verni', TECK, 0, 2.48, 0, .32, .52, .32, .014, 2, fibre=1); p.tour('poli', CU, [(.112, 0), (.122, .008), (.122, .032), (.112, .04)], 22, y=.64)
    for k in range(4):
        p.va(ry=k * 1.5708); crosse(p, 'verni', MIEL, 0, 2.74, .162, .085, 1 if k % 2 else -1, ep=.013, seg=28); [p.tube('verni', MIEL, [(0, .72 + j * .22, .108), (s * .045, .80 + j * .22, .104), (s * .070, .92 + j * .22, .084)], [.012, .009, .003], 6, 4) for j in range(6) for s in (-1, 1)]; p.tube('verni', MIEL, [(0, .68, .107), (0, 2.18, .107)], .009, 6, 1); p.rend()
    for s in (-1, 1): p.tube('verni', TECK, [(s * .12, 2.02, 0), (s * .30, 2.30, 0), (s * .62, 2.70, 0), (s * .95, 2.94, 0)], [.050, .055, .055, .050], 10, 6, plat=(1.2, 1))


@piece
def hamac(p):
    """hamac entre deux points distants de 3 m, a 1,45 m"""
    c = lambda x: .55 + .90 * (abs(x) / 1.5) ** 1.8
    p.toile('tissu', OCRE, lambda u, v: (lambda x, w: (x, c(x) + .16 * w * w * (1 - .3 * abs(x)) + .008 * math.sin(v * 30 + x * 6), w * (.52 - .22 * (abs(x)) ** 2)))((u - .5) * 2.1, (v - .5) * 2), 34, 18, .008)
    for s in (-1, 1):
        for k in range(9): w = (k / 8 - .5) * 2; x = s * 1.05; p.tube('tissu', LIN, [(x, c(x) + .16 * w * w * .68, w * .277), (s * 1.38, c(1.32) + .02, 0)], .004, 5, 1)
        p.tube('tissu', LIN, [(s * 1.38, c(1.32) + .02, 0), (s * 1.52, 1.45, 0)], .010, 8, 1); p.tube('poli', LAITON, [(s * 1.38 + math.cos(a) * .028, c(1.32) + .02 + math.sin(a) * .028, 0) for a in np.linspace(0, 6.283, 17)[:-1]], .005, 7, 1, ferme=True)
    coussin(p, BOUT, -.62, .83, 0, .28, .10, .42, .035, rz=-.62, passe=OCRE)


@piece
def cadre(p):
    """cadre mouluré 0,80 x 0,60 (l'image est peinte par le jeu) ; accroche au mur, face +z"""
    p.balaye('verni', ACAJOU, [(0, 0), (.040, .0), (.040, .012), (.030, .026), (.012, .020), (0, .030)], [(0, 0, 0), (1, 0, 0)]) if 0 else None; W, H = .40, .30
    for a, b, l, h in ((0, H + .02, 2 * W + .08, .045), (0, -H - .02, 2 * W + .08, .045), (-W - .02, 0, .045, 2 * H), (W + .02, 0, .045, 2 * H)): p.boite('verni', ACAJOU, a, b, .014, l, h, .030, .010, 3, base=False); p.boite('poli', LAITON, a * (.965 if a else 1), b * (.955 if b else 1), .020, l - .05 if l > h else .007, h - .0 if h > l else .007, .024, .003, base=False)
    p.boite('papier', IVOIRE, 0, 0, .004, 2 * W, 2 * H, .006, .001, base=False)


@piece
def horloge(p):
    p.va(0, 0, 0, rx=math.pi / 2); p.tour('verni', ACAJOU, [(0, 0), (.165, 0), (.175, .010), (.175, .030), (.160, .044), (.145, .040)], 40); p.tour('laque', IVOIRE, [(.148, .030), (0, .030)], 36); p.tour('poli', LAITON, [(.142, .036), (.148, .044), (.152, .044)], 40); [p.boite('laque', NOIR, math.sin(k * .5236) * .122, .0302, -math.cos(k * .5236) * .122, .006 if k % 3 else .010, .0008, .020 if k % 3 else .028, .0003, ry=-k * .5236) for k in range(12)]; p.rend()


@piece
def extincteur(p): p.tour('laque', 0xa82a1c, [(0, 0), (.066, 0), (.072, .010), (.072, .36), (.069, .385), (.058, .41), (.040, .427), (.024, .435), (.022, .455)], 26); p.tour('laque', NOIR, [(.073, 0), (.074, .002), (.074, .018), (.073, .02)], 24, y=.004); p.boite('papier', IVOIRE, 0, .15, .0705, .075, .11, .004, .001); p.boite('poli', 0x9a9c98, 0, .452, 0, .035, .035, .035, .006, 2); p.tube('laque', NOIR, [(0, .485, -.01), (0, .515, .02), (0, .52, .095)], .008, 7, 3); p.tube('laque', NOIR, [(0, .475, .015), (0, .47, .09)], .007, 7, 1); p.tube('laque', NOIR, [(.02, .465, 0), (.09, .45, 0), (.105, .33, .01), (.095, .16, .02)], .011, 8, 6); p.tour('laque', NOIR, [(.012, 0), (.020, -.06), (.018, -.062)][::-1], 14, x=.095, y=.16, z=.02)


@piece
def glaciere(p): p.boite('laque', SARC, 0, 0, 0, .56, .34, .34, .030, 3); p.boite('laque', IVOIRE, 0, .335, 0, .585, .065, .365, .022, 3); p.tube('laque', IVOIRE, [(-.30, .30, 0), (-.305, .43, 0), (-.25, .47, 0), (.25, .47, 0), (.305, .43, 0), (.30, .30, 0)], .012, 8, 4); [p.boite('laque', OCRE, 0, .13, z, .49, .055, .004, .001) for z in (.1705, -.1705)]


@piece
def moniteur(p):
    """poste de travail de 1993 : ecran a tube (dalle peinte par le jeu), clavier"""
    p.boite('laque', BEIGE, 0, 0, -.16, .36, .06, .36, .012, 2); p.boite('laque', BEIGE, 0, .075, -.03, .38, .335, .07, .016, 3); p.boite('laque', 0xb8ae92, 0, .10, -.22, .33, .28, .34, .045, 3); [p.boite('laque', 0x8f8670, 0, .378, -.34 + i * .022, .22, .004, .008, .001) for i in range(9)]; [p.boite('laque', BEIGE, a, .245 + b, .008, l, h, .020, .006, 2, base=False) for a, b, l, h in ((0, .135, .37, .035), (0, -.135, .37, .035), (-.165, 0, .035, .26), (.165, 0, .035, .26))]; p.boite('laque', GRIS, .14, .025, .022, .035, .014, .006, .002); p.boite('lueur', 0x54e070, .10, .029, .021, .006, .006, .004, .001)
    p.va(0, 0, .19, rx=.07); p.boite('laque', BEIGE, 0, 0, 0, .46, .026, .17, .008, 2)
    for r in range(5): [p.boite('laque', 0x9a927c if (k > 11 or not r) else IVOIRE, -.196 + k * .0285, .024, -.062 + r * .0285, .024, .010, .024, .004, 1) for k in range(14 if r < 4 else 0)]
    p.boite('laque', IVOIRE, -.03, .024, .052, .17, .010, .022, .004); p.rend()


def fabrique(n, fin):
    FIN[0] = fin; p = Piece(); K[n](p); o = p.finit(rayons=36 if fin == 1 else 24, portee=.35); FIN[0] = 1.; return o


if __name__ == '__main__':
    A = sys.argv[1:]
    if A != ['assemble']:
        for n in A or K:
            t = time.time(); r = []
            for fin, s in ((1., ''), (.5, '_t')): o = fabrique(n, fin); np.savez(f'{CA}/{n}{s}.npz', **{f'{m}|{i}': a for m, q in o.items() for i, a in enumerate(q)}); r.append(sum(len(q[5]) for q in o.values()))
            print(n, r, round(time.time() - t, 1), flush=True)
    else:
        for s, f in (('', 'kit'), ('_t', 'kit_tel')):
            blob = bytearray(); J = {}
            for n in K:
                z = np.load(f'{CA}/{n}{s}.npz'); M = list(dict.fromkeys(k.split('|')[0] for k in z.files)); d = J[n] = dict(p=[]); mx = max(np.abs(z[m + '|0']).max() for m in M); d['e'] = float(mx / 32000); al = np.concatenate([z[m + '|0'] for m in M]); d['b'] = [round(float(v), 3) for v in (*al.min(0), *al.max(0))]
                for m in M:
                    P, N, U, C, Ao, I = [z[f'{m}|{i}'] for i in range(6)]; assert len(P) < 65536, (n, m, len(P)); L = [np.round(P / d['e']).astype(np.int16), np.round(np.clip(U, -32, 32) * 1000).astype(np.int16), I.astype(np.uint16).ravel(), np.round(N * 127).astype(np.int8), C.astype(np.uint8), np.round(Ao * 255).astype(np.uint8)]; of = []
                    for a in L: blob.extend(b'\0' * (-len(blob) % 2)); of.append(len(blob)); blob.extend(a.tobytes())
                    d['p'].append([m, len(P), int(I.size), of])
            h = json.dumps(J, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(f'../data/{f}.bin', 'wb').write(np.uint32(len(h)).tobytes() + h + bytes(blob)); print(f, len(J), 'pieces', round(len(blob) / 1e6, 2), 'Mo')
