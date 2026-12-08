#!/usr/bin/env python3
"""Génère les modèles animés du Tuberculon (tête et anneau) et leurs textures.

Usage :
  python3 .claude/models_src/gen_tuberculon.py
  python3 .claude/models_src/gen_tuberculon.py --preview PLANCHE.png [--rings 9] [--frame-head 0] [--frame-ring 0]

Écrit models/cavepatate_tuberculon_head.b3d, models/cavepatate_tuberculon_ring.b3d,
textures/cavepatate_tuberculon_head.png et textures/cavepatate_tuberculon_ring.png.
--preview rend en plus le ver assemblé (tête + anneaux qui rapetissent vers la queue) :
3/4, profil, face, dos, détail d'un anneau et de la tête (rendu de preview.py).

D'après la planche « Le Tuberculon, Giant Subterranean Tuber Beast » de l'utilisatrice, revue
avec elle (2026-12-08) : la version fidèle (gueule à crocs, palpes-mandibules, pattes de racine)
faisait trop peur, une version peluche était trop enfantine, des boules sur pattes faisaient
chenille. Retenu : un gentil géant, un vrai ver.
- Tête : un bloc aux arêtes arrondies en escalier, le devant plat, le dessus qui descend un peu
  vers le museau ; yeux ambrés enfoncés dans leurs orbites (paupières qui clignent) ; gueule
  large, gosier bordeaux, langue rouge, dents émoussées en haut et en bas ; trois racines du
  crâne vers l'arrière ; deux courtes racines qui pendent des joues.
- Anneaux : des tronçons de tube de 4 nœuds de diamètre, bout à bout, séparés par un fin sillon
  vert ; une racine s'enroule en biais autour de chacun (radicelles relevées, vrille au sommet) ;
  un cœur de terre olive comble le coin qui s'ouvre quand le ver se courbe. Pas de pattes.
- Couleurs : jaune et jaune-vert, en grandes plaques douces, très peu de taches.

Conventions : celles de gen_fun_fry.py (10 unités = 1 nœud à visual_size 1, le modèle
regarde +Z, x > 0 à sa droite), sauf l'origine, au **centre** du corps : le sol est à
y = GROUND, le ver pivote autour de son centre quand il plonge. Voxels de 1/4 de nœud
(V = 2,5 unités), texels de 1/8 de nœud (2 par voxel).
"""
import argparse
import importlib.util
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fry = _load("gen_fun_fry")
ROOT, pixelart = fry.ROOT, fry.pixelart
rgb, mix, turn, qmul, _hash, mottle = fry.rgb, fry.mix, fry.turn, fry.qmul, fry._hash, fry.mottle

V = 2.5                                  # voxel : 1/4 de nœud
PPU = 0.8                                # texels par unité : 1 texel = 1,25 unité = 1/8 de nœud
GROUND = -20.0                           # le sol, sous le centre du corps (le ver rampe à même le sol)
SPACING_HEAD = 35.0                      # centre de la tête -> centre du 1er anneau (repris dans le Lua)
SPACING = 30.0                           # entre deux anneaux : bout à bout

# Couleurs : jaune et verdâtre, peu de texture (demande de l'utilisatrice, plus enfantin que la planche)
SKIN, SKIN_LIGHT, SKIN_GREEN, SPOT = rgb("dcc244"), rgb("e9d462"), rgb("b4ba46"), rgb("949c38")
EARTH, EARTH_DARK, EARTH_LIGHT = rgb("7c8a32"), rgb("68762a"), rgb("8c9a3c")      # collier olive
ROOT_C, ROOT_LIGHT, ROOT_DARK = rgb("d8cc84"), rgb("e8dea8"), rgb("b4aa60")
SEAM, SEAM_DARK = rgb("a4ac40"), rgb("8c9436")             # sillon entre deux tronçons
GULLET, MAW, MAW_DARK = rgb("2e0a10"), rgb("6e1e2a"), rgb("4e141e")
TONGUE, TONGUE_DARK = rgb("b8404e"), rgb("94303e")
TOOTH, TOOTH_SHADE = rgb("f4ecd2"), rgb("d0c49c")
EYE, IRIS, IRIS_LIGHT, PUPIL = rgb("f2ecd0"), rgb("d88a1a"), rgb("f0b030"), rgb("20140a")
WHITE, SOCKET, LASH = rgb("ffffff"), rgb("6e7428"), rgb("4a4c18")

def c(i):
    """Centre du voxel d'indice i, en unités."""
    return (i + 0.5) * V


def cell(p):
    return tuple(math.floor(v / V) for v in p)


def grid(pred, lo, hi):
    """Voxels (i, j, k) de lo à hi (exclu) dont le centre vérifie pred(x, y, z)."""
    return {(i, j, k) for i in range(lo[0], hi[0]) for j in range(lo[1], hi[1]) for k in range(lo[2], hi[2])
            if pred(c(i), c(j), c(k))}


def merge(cells):
    """Voxels fusionnés en boîtes disjointes (en unités)."""
    left = set(cells)
    out = []
    for i, j, k in sorted(cells, key=lambda t: (t[1], t[2], t[0])):
        if (i, j, k) not in left:
            continue
        i1 = i
        while (i1 + 1, j, k) in left:
            i1 += 1
        k1 = k
        while all((a, j, k1 + 1) in left for a in range(i, i1 + 1)):
            k1 += 1
        j1 = j
        while all((a, j1 + 1, q) in left for a in range(i, i1 + 1) for q in range(k, k1 + 1)):
            j1 += 1
        for a in range(i, i1 + 1):
            for b in range(j, j1 + 1):
                for q in range(k, k1 + 1):
                    left.discard((a, b, q))
        out.append((i * V, j * V, k * V, (i1 + 1) * V, (j1 + 1) * V, (k1 + 1) * V))
    return out


def lumps(x, y, z, cell_size, salt):
    """Bruit de valeur 3D lissé dans [-0.5, 0.5] : les bosses de la patate."""
    u, v, w = x / cell_size + 100, y / cell_size + 100, z / cell_size + 100
    i, j, k = math.floor(u), math.floor(v), math.floor(w)
    fu, fv, fw = (t * t * (3 - 2 * t) for t in (u - i, v - j, w - k))

    def h(a, b, q):
        return _hash(a + 7 * q, b - 3 * q, salt)

    def lerp(a, b, t):
        return a + (b - a) * t
    x00 = lerp(h(i, j, k), h(i + 1, j, k), fu)
    x10 = lerp(h(i, j + 1, k), h(i + 1, j + 1, k), fu)
    x01 = lerp(h(i, j, k + 1), h(i + 1, j, k + 1), fu)
    x11 = lerp(h(i, j + 1, k + 1), h(i + 1, j + 1, k + 1), fu)
    return lerp(lerp(x00, x10, fv), lerp(x01, x11, fv), fw) - 0.5


# --- Racines : courbes voxelisées en escalier d'un voxel d'épaisseur ---------------

def catmull(pts, per=12):
    """Courbe lisse qui passe par les points de contrôle."""
    if len(pts) < 3:
        return pts
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for n in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[n - 1], ext[n], ext[n + 1], ext[n + 2]
        for s in range(per):
            t = s / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[q] + (-p0[q] + p2[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t2
                                    + (-p0[q] + 3 * p1[q] - 3 * p2[q] + p3[q]) * t3) for q in range(3)))
    out.append(pts[-1])
    return out


def path_cells(pts, smooth=True):
    """Voxels traversés par la courbe, reliés par les faces (escalier de pixel art)."""
    pts = catmull(pts) if smooth else pts
    cells, prev = [], None
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(d / 0.3))
        dirv = [(b[q] - a[q]) / (d or 1) for q in range(3)]
        for s in range(n + 1):
            p = tuple(a[q] + (b[q] - a[q]) * s / n for q in range(3))
            cc = cell(p)
            if prev is None:
                cells.append(cc)
                prev = cc
                continue
            while prev != cc:
                axes = [q for q in range(3) if cc[q] != prev[q]]
                q = max(axes, key=lambda t: abs(dirv[t]))
                prev = tuple(prev[t] + ((1 if cc[t] > prev[t] else -1) if t == q else 0) for t in range(3))
                cells.append(prev)
    return cells


def surface_point(solid, theta, z, out=1.0):
    """Point juste à l'extérieur du corps, dans le plan z, dans la direction theta (x-y)."""
    dx, dy = math.cos(theta), math.sin(theta)
    r = 0.0
    while solid(r * dx, r * dy, z) and r < 60:
        r += 0.25
    r += out * V * 0.5
    return (r * dx, r * dy, z)


# --- Ensembles, os, faces cachées --------------------------------------------------

class Model:
    def __init__(self):
        self.sets, self.bone_of, self.cells_of_bone, self.bones = {}, {}, {}, []

    def add_cells(self, set_name, cells, bone):
        for b in merge(cells):
            self.add_box(set_name, b, bone)
        self.cells_of_bone.setdefault(bone, set()).update(cells)

    def add_box(self, set_name, b, bone):
        self.sets.setdefault(set_name, []).append(b)
        self.bone_of[(set_name, b)] = bone

    def hidden(self, b, face):
        """Face entièrement recouverte par des voxels du même os."""
        if any(abs(v / V - round(v / V)) > 1e-6 for v in b):
            return False
        i0, j0, k0, i1, j1, k1 = (round(v / V) for v in b)
        occ = self.cells_of_bone.get(self.bone_of_box, set())
        if face == "front":
            cover = [(i, j, k1) for i in range(i0, i1) for j in range(j0, j1)]
        elif face == "back":
            cover = [(i, j, k0 - 1) for i in range(i0, i1) for j in range(j0, j1)]
        elif face == "right":
            cover = [(i1, j, k) for j in range(j0, j1) for k in range(k0, k1)]
        elif face == "left":
            cover = [(i0 - 1, j, k) for j in range(j0, j1) for k in range(k0, k1)]
        elif face == "top":
            cover = [(i, j1, k) for i in range(i0, i1) for k in range(k0, k1)]
        else:
            cover = [(i, j0 - 1, k) for i in range(i0, i1) for k in range(k0, k1)]
        return all(q in occ for q in cover)

    def projected(self):
        self.pat = fry.Projected(self.sets, ppu=PPU)
        return self.pat

    def quads(self):
        out = []
        for name, boxes in self.sets.items():
            for b in boxes:
                bone = self.bone_of[(name, b)]
                self.bone_of_box = bone
                for face, corners in fry.box_faces(*b).items():
                    if not self.hidden(b, face):
                        out.append((bone, face, [q + self.pat._uv(name, face, *q) for q in corners]))
        return out


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def texel(a, b):
    return math.floor(a * PPU + 1000), math.floor(b * PPU + 1000)


def skin_color(a, b, salt, lift=0.0):
    """Peau lisse : grandes plaques douces de jaune et de jaune-vert, rares taches olive."""
    ta, tb = texel(a, b)
    n = mottle(a, b, salt, 10.0) + lift
    if _hash(ta, tb, salt + 5) > 0.988:
        return SPOT
    return SKIN_LIGHT if n > 0.68 else SKIN_GREEN if n < 0.36 else SKIN


def noisy(cols, salt, top=None):
    """Presque uni : la teinte principale, un peu d'ombre, le dessus plus clair."""
    def shader(pic, a, b):
        ta, tb = texel(a, b)
        if pic == "top" and top:
            return top
        r = _hash(ta, tb, salt)
        return cols[0] if r < 0.82 else cols[1] if r < 0.94 else cols[2]
    return shader


ROOT_SHADER = noisy((ROOT_C, ROOT_DARK, ROOT_LIGHT), 47, top=ROOT_LIGHT)
EARTH_SHADER = noisy((EARTH, EARTH_DARK, EARTH_LIGHT), 53)



# =================================================================================
# Anneau
# =================================================================================

RING_R = 20.0                            # rayon du tube (4 nœuds de diamètre, comme la planche)
RING_LEN = 15.0                          # demi-longueur d'un tronçon
RING_ZH = 17.0                           # les bouts s'arrondissent à peine : un fin sillon entre deux tronçons


def ring_body(x, y, z):
    if abs(z) > RING_LEN:
        return False
    d = abs(x / RING_R) ** 2.2 + abs(y / RING_R) ** 2.2 + abs(z / RING_ZH) ** 8
    return d <= 1.0 + 0.10 * lumps(x, y, z, 7.5, 61)


def build_ring():
    m = Model()
    m.bones.append(("body", None, (0, 0, 0)))
    body = grid(ring_body, (-9, -9, -6), (9, 9, 6))
    seam = {q for q in body if q[2] in (-6, 5)}                              # bords du tronçon
    m.add_cells("skin", body - seam, "body")
    m.add_cells("seam", seam, "body")

    # cœur de terre : comble le coin qui s'ouvre entre deux tronçons quand le ver se courbe
    def core(x, y, z):
        return 12.5 <= z <= 17.5 and abs(x / 16.25) ** 2.2 + abs(y / 16.25) ** 2.2 <= 1.0
    m.add_cells("collar", grid(core, (-7, -7, 5), (7, 7, 7)) - body, "body")

    # une racine s'enroule en biais autour du tube ; radicelles aux bouts, vrille au sommet
    pts = []
    for n, a in enumerate(range(215, -36, -5)):
        z = 8.75 - 17.5 * n / 50
        pts.append(surface_point(ring_body, math.radians(a), z))
    roots = set(path_cells(pts, smooth=False))
    for (x, y, z), sgn in ((pts[0], -1), (pts[-1], 1)):
        roots |= set(path_cells([(x, y, z), (x + sgn * 3.0, y - 1.0, z), (x + sgn * 5.0, y + 1.5, z),
                                 (x + sgn * 4.0, y + 4.0, z)]))                # radicelle relevée
    x, y, z = surface_point(ring_body, math.radians(92), 0.0)
    roots |= set(path_cells([(x, y, z), (x, y + 4, z - 1), (x - 2, y + 7, z - 3), (x - 4.5, y + 6, z - 4)]))
    m.add_cells("roots", roots - body, "body")
    return m


RING = build_ring()
RING_PAT = RING.projected()

RING_ANIMS = {"stand": (0, 40), "walk0": (50, 70), "walk1": (80, 100), "walk2": (110, 130), "walk3": (140, 160),
              "die": (170, 190)}
RING_FRAMES = 191


def which(anims, frame):
    for name, (start, end) in anims.items():
        if start <= frame <= end:
            return name, (frame - start) / (end - start)
    return None, 0.0


def ring_pose(bone, frame):
    anim, t = which(RING_ANIMS, frame)
    ph = 2 * math.pi * t
    if anim and anim.startswith("walk"):                    # ondulation qui court le long du corps
        ph += 2 * math.pi * int(anim[4]) / 4
        return (0, 1.2 * math.sin(ph), 0), turn(2.0 * math.cos(ph))
    if anim == "stand":
        return (0, 0.4 * math.sin(ph), 0), turn(0)
    if anim == "die":                                       # roule sur le flanc
        return (0, -1.0 * smooth(t / 0.7), 0), turn(-80 * smooth(t / 0.7), "z")
    return (0, 0, 0), turn(0)


def ring_shaders():
    def skin(pic, a, b):
        salt = {"front": 4, "back": 5, "side": 3, "top": 1, "bottom": 2}[pic]
        return skin_color(a, b, salt, 0.08 if pic == "top" else -0.2 if pic == "bottom" else 0.0)
    def seam(pic, a, b):
        ta, tb = texel(a, b)
        return SEAM_DARK if _hash(ta, tb, 71) > 0.75 else SEAM
    return {"skin": skin, "seam": seam, "collar": EARTH_SHADER, "roots": ROOT_SHADER}


# =================================================================================
# Tête : une grosse patate ronde au visage d'enfant
# =================================================================================

HEAD_A = (22.5, 20.0, 20.0)              # demi-axes : un peu plus large que le tube
HEAD_CY = 0.0                            # dessous au sol (-20), dessus à 20
HEAD_N = (6.0, 5.0, 8.0)                 # un bloc aux arêtes arrondies en escalier, le devant plat
EYE_COLS = (4, 5, 6)                     # œil droit : x de 10 à 17,5 (le gauche en miroir)
EYE_ROWS = (2, 3, 4)                     # y de 5 à 12,5
EYE_K = 6                                # enfoncé d'un voxel dans son orbite
EYE_CX, EYE_CY, EYE_Z = 13.75, 8.75, 17.5
# Gueule large, coins du bas arrondis : rangée j -> colonnes i (incluses)
MOUTH = {-2: (-5, 4), -3: (-5, 4), -4: (-5, 4), -5: (-4, 3)}
MOUTH_K0 = 5                             # creusée à partir de z = 12,5
HINGE = (0.0, -10.0, 7.5)                # charnière de la mâchoire


def mouth_cell(i, j):
    r = MOUTH.get(j)
    return bool(r) and r[0] <= i <= r[1]


def head_shell(x, y, z):
    return sum(abs(v / a) ** n for v, a, n in zip((x, y - HEAD_CY, z), HEAD_A, HEAD_N))


def cranium(x, y, z):
    if y > 20.0 - max(0.0, z - 5.0) * 0.3:
        return False                                        # le dessus descend vers le museau
    return head_shell(x, y, z) <= 1.0 + 0.06 * lumps(x, y, z, 7.5, 67)


def build_head():
    m = Model()
    m.bones += [("head", None, (0, 0, 0)), ("jaw", "head", HINGE), ("lids", "head", (0, EYE_CY, EYE_Z))]
    skull = grid(cranium, (-10, -8, -9), (10, 8, 9))

    # yeux enfoncés : on creuse l'orbite, l'œil en est le fond
    cols = EYE_COLS + tuple(-1 - i for i in EYE_COLS)
    eyes = {(i, j, EYE_K) for i in cols for j in EYE_ROWS}
    skull -= {(i, j, k) for i in cols for j in EYE_ROWS for k in range(EYE_K, 9)}
    skull |= {(i, j, k) for i in cols for j in EYE_ROWS for k in range(0, EYE_K)}

    cavity = {(i, j, k) for j in MOUTH for i in range(-6, 6) for k in range(MOUTH_K0, 9) if mouth_cell(i, j)}
    skull -= cavity
    upper = {(i, -2, 7) for i in (-4, -2, 1, 3)}                              # dents émoussées
    lower = {(i, -5, 7) for i in (-3, 2)}
    jaw_zone = {q for q in skull if -6 <= q[0] <= 5 and q[1] <= -5 and q[2] >= 3}
    lips = {q for q in skull if any((q[0] + d[0], q[1] + d[1], q[2] + d[2]) in cavity
                                    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)))}
    m.add_cells("skin", skull - lips - jaw_zone, "head")
    m.add_cells("lips", lips - jaw_zone, "head")
    m.add_cells("skin", jaw_zone - lips, "jaw")
    m.add_cells("lips", jaw_zone & lips, "jaw")
    m.add_cells("eyes", eyes, "head")
    m.add_cells("teeth", upper, "head")
    m.add_cells("teeth", lower, "jaw")

    # paupières : cachées dans les yeux, elles en sortent pour cligner
    for sgn in (1, -1):
        x0, x1 = sorted((sgn * (EYE_CX - 3.75), sgn * (EYE_CX + 3.75)))
        m.add_box("lids", (x0, EYE_CY - 3.75, EYE_Z - 1.4, x1, EYE_CY + 3.75, EYE_Z - 0.1), "lids")

    # racines du crâne vers l'arrière, comme sur la planche, une brindille chacune
    def top_y(x, z):
        js = [b for (a, b, q) in skull if a == math.floor(x / V) and q == math.floor(z / V)]
        return c(max(js)) if js else 21.25
    crest = set()
    for x0, z0, pts, twig in ((0.0, 2.5, [(0, 6, 0), (0, 9, -7.5), (0, 8, -15), (0, 4.5, -20)], (0, 9, -7.5)),
                              (8.75, 5.0, [(11.25, 5, 2.5), (15, 7.5, -5), (17.5, 5, -11), (18.75, 2, -14)],
                               (15, 7.5, -5)),
                              (-8.75, 5.0, [(-11.25, 5, 2.5), (-15, 7.5, -5), (-17.5, 5, -11), (-18.75, 2, -14)],
                               (-15, 7.5, -5))):
        y0 = top_y(x0, z0)
        crest |= set(path_cells([(x0, y0 - 1, z0)] + [(x, y0 + y, z) for x, y, z in pts]))
        tx, ty, tz = twig
        t = cell((tx, y0 + ty, tz))
        crest |= {(t[0], t[1] + 1, t[2]), (t[0], t[1] + 2, t[2]), (t[0], t[1] + 2, t[2] + 1)}
    m.add_cells("roots", crest - skull, "head")

    # une courte racine pend de chaque joue, comme une moustache
    for side in ("l", "r"):
        sgn = -1 if side == "l" else 1
        pts = [(sgn * 20, -2.5, 12.5), (sgn * 24, -4.5, 15), (sgn * 25.5, -9.5, 17.5), (sgn * 24.5, -13.5, 19)]
        m.add_cells("roots", set(path_cells(pts)) - skull, "whisker_" + side)
        m.bones.append(("whisker_" + side, "head", pts[0]))
    return m


HEAD = build_head()
HEAD_PAT = HEAD.projected()

HEAD_ANIMS = {"stand": (0, 40), "walk": (50, 70), "bite": (80, 96), "angry": (100, 140), "die": (150, 180)}
HEAD_FRAMES = 181
BLINK = (30, 33)                         # images du clignement dans « stand »


def head_pose(bone, frame):
    anim, t = which(HEAD_ANIMS, frame)
    ph = 2 * math.pi * t
    rest = ((0, 0, 0), turn(0))
    if bone == "head":
        if anim == "stand":
            return (0, 0.5 * math.sin(ph), 0), turn(1.5 * math.sin(ph))
        if anim == "walk":
            return (0, 0.9 * max(0.0, math.sin(ph)), 0), turn(3 * math.sin(ph), "z")
        if anim == "bite":                                  # se jette en avant
            e = math.sin(math.pi * min(1.0, t / 0.7))
            return (0, 0, 4.0 * e), turn(-6 * e)
        if anim == "angry":                                 # se cabre et secoue la tête
            e = smooth(t / 0.2) * (1 - smooth((t - 0.8) / 0.2))
            return (0, 1.5 * e, 0), qmul(turn(10 * e), turn(6 * e * math.sin(6 * ph), "z"))
        if anim == "die":
            e = smooth(t / 0.7)
            return (0, -3.0 * e, 0), turn(-70 * e, "z")
        return rest
    if bone == "jaw":
        if anim == "stand":
            return (0, 0, 0), turn(-2 - 2 * math.sin(ph))
        if anim == "walk":
            return (0, 0, 0), turn(-3 - 2 * math.sin(2 * ph))
        if anim == "bite":                                  # grande ouverte, puis croque
            a = -26 * smooth(t / 0.45) if t < 0.55 else -26 * (1 - smooth((t - 0.55) / 0.12))
            return (0, 0, 0), turn(a)
        if anim == "angry":
            e = smooth(t / 0.2) * (1 - smooth((t - 0.8) / 0.2))
            return (0, 0, 0), turn(-3 - 18 * e)
        if anim == "die":
            return (0, 0, 0), turn(-15 * smooth(t))
        return rest
    if bone.startswith("whisker"):
        sgn = -1 if bone[-1] == "l" else 1
        amp = {"stand": 5, "walk": 9, "angry": 14}.get(anim, 0)
        a = amp * math.sin((2 if anim == "walk" else 1) * ph + (0 if sgn > 0 else 1.3))
        if anim == "bite":
            a = -10 * math.sin(math.pi * min(1.0, t / 0.7))
        return (0, 0, 0), turn(sgn * a, "z")
    if bone == "lids":
        frame0 = HEAD_ANIMS["stand"][0]
        closed = (anim == "stand" and BLINK[0] <= frame - frame0 <= BLINK[1]) or (anim == "die" and t > 0.3)
        return ((0, 0, 1.5) if closed else (0, 0, 0)), turn(0)
    return rest


def head_shaders():
    def skin(pic, a, b):
        salt = {"front": 14, "back": 15, "side": 13, "top": 11, "bottom": 12}[pic]
        if pic == "front" and mouth_cell(math.floor(a / V), math.floor(b / V)):
            return GULLET
        return skin_color(a, b, salt, 0.08 if pic == "top" else -0.2 if pic == "bottom" else 0.0)

    def lips(pic, a, b):
        if pic == "front":
            return skin(pic, a, b)
        ta, tb = texel(a, b)
        if pic == "top":                                    # langue
            return TONGUE_DARK if abs(a) < 0.7 or _hash(ta, tb, 29) > 0.85 else TONGUE
        if pic == "bottom":
            return MAW_DARK
        return MAW_DARK if _hash(ta, tb, 23) > 0.7 else MAW

    def teeth(pic, a, b):
        return TOOTH if pic in ("front", "top") else TOOTH_SHADE

    def eye_texel(a, b):
        """Texel (tu, tv) dans l'œil, de -3 à 2, tu compté vers l'extérieur du visage."""
        return math.floor((abs(a) - EYE_CX) / 1.25), math.floor((b - EYE_CY) / 1.25)

    def eyes(pic, a, b):
        if pic != "front":
            return SOCKET
        tu, tv = eye_texel(a, b)
        if tu in (-3, 2) and tv in (-3, 2):
            return SOCKET                                   # coins arrondis
        if (tu, tv) == (-1, 0):
            return WHITE                                    # reflet
        if -1 <= tu <= 0 and -1 <= tv <= 0:
            return PUPIL
        if -2 <= tu <= 1 and -2 <= tv <= 1:
            return IRIS_LIGHT if tv == 1 else IRIS          # iris ambré
        return EYE

    def lids(pic, a, b):
        tu, tv = eye_texel(a, b)
        if tu in (-3, 2) and tv in (-3, 2):
            return SOCKET
        if tv == -1 and -2 <= tu <= 1:
            return LASH                                     # œil fermé
        return SKIN_GREEN

    return {"skin": skin, "lips": lips, "teeth": teeth, "eyes": eyes, "lids": lids, "roots": ROOT_SHADER}


# =================================================================================
# Écriture et aperçu
# =================================================================================

def write_all():
    models = os.path.join(ROOT, "models")
    out = []
    for name, model, pat, bones_frames, pose, shaders in (
            ("head", HEAD, HEAD_PAT, HEAD_FRAMES, head_pose, head_shaders()),
            ("ring", RING, RING_PAT, RING_FRAMES, ring_pose, ring_shaders())):
        quads = model.quads()
        fry.write_b3d(os.path.join(models, "cavepatate_tuberculon_%s.b3d" % name), quads, model.bones,
                      bones_frames, pose)
        pixelart.png_write(os.path.join(ROOT, "textures", "cavepatate_tuberculon_%s.png" % name),
                           pat.tw, pat.th, pat.paint(shaders))
        out.append("%s : %d quads, texture %d×%d" % (name, len(quads), pat.tw, pat.th))
    print("models/cavepatate_tuberculon_{head,ring}.b3d, textures/cavepatate_tuberculon_{head,ring}.png")
    print("\n".join(out))


def ring_scale(n, total):
    """Taille des anneaux : les quatre derniers s'affinent vers la queue (repris dans le Lua)."""
    return (0.45, 0.6, 0.75, 0.88)[total - n] if total - n < 4 else 1.0


def chain(rings, curve):
    """Positions (x, z, cap) de la tête et des anneaux le long d'une courbe de courbure `curve`."""
    out = [(0.0, 0.0, 0.0, 1.0)]
    x = z = 0.0
    heading = 0.0
    dist, step = 0.0, 0.5
    marks = []
    acc = SPACING_HEAD
    for n in range(1, rings + 1):
        s = ring_scale(n, rings)
        prev = marks[-1][1] if marks else 1.0
        gap = SPACING_HEAD if n == 1 else SPACING * (prev + s) / 2
        marks.append((acc if n == 1 else marks[-1][0] + gap, s))
        acc = marks[-1][0]
    target = 0
    while target < len(marks):
        x -= math.sin(heading) * step
        z -= math.cos(heading) * step
        heading += curve * step
        dist += step
        if dist >= marks[target][0]:
            out.append((x, z, heading, marks[target][1]))
            target += 1
    return out


def preview(path, rings, frame_head, frame_ring):
    prev = _load("preview")
    head_nodes = prev.read_b3d(os.path.join(ROOT, "models", "cavepatate_tuberculon_head.b3d"))
    ring_nodes = prev.read_b3d(os.path.join(ROOT, "models", "cavepatate_tuberculon_ring.b3d"))
    texs = [prev.load_texture("cavepatate_tuberculon_head.png"), prev.load_texture("cavepatate_tuberculon_ring.png")]
    aw = max(t[0] for t in texs)
    ah = sum(t[1] for t in texs)
    atlas = [[(0, 0, 0, 0)] * aw for _ in range(ah)]
    offs, y = [], 0
    for tw, th, px in texs:
        for r in range(th):
            atlas[y + r][:tw] = px[r]
        offs.append((y, tw, th))
        y += th

    def ring_frame(n):
        if RING_ANIMS["walk0"][0] <= frame_ring <= RING_ANIMS["walk0"][1]:
            return frame_ring + 30 * (n % 4)                # même décalage de phase qu'en jeu
        return frame_ring

    def instances(rings_, curve, center=True):
        """La tête et les anneaux posés au sol le long de la courbe, recentrés sur l'origine."""
        links = chain(rings_, curve)
        mx = (min(p[0] for p in links) + max(p[0] for p in links)) / 2 if center else 0.0
        mz = (min(p[1] for p in links) + max(p[1] for p in links)) / 2 if center else 0.0
        items = []
        for n, (x, z, hd, s) in enumerate(links):
            nodes, ti, fr = (head_nodes, 0, frame_head) if n == 0 else (ring_nodes, 1, ring_frame(n))
            items.append((nodes, ti, fr, s, hd, (x - mx, -GROUND * s, z - mz)))
        return items

    ring_alone = [(ring_nodes, 1, ring_frame(1), 1.0, 0.0, (0.0, -GROUND, 0.0))]
    head_alone = [(head_nodes, 0, frame_head, 1.0, 0.0, (0.0, -GROUND, 0.0))]

    def build(items):
        verts, tris = [], []
        for nodes, ti, fr, s, hd, (tx, ty, tz) in items:
            pos = prev.skin(nodes, fr)
            src = nodes[0]["mesh"]["verts"]
            base = len(verts)
            oy, tw, th = offs[ti]
            ch, sh = math.cos(hd), math.sin(hd)
            for (px_, py_, pz_), (_, _, _, u, v) in zip(pos, src):
                px_, py_, pz_ = px_ * s, py_ * s, pz_ * s
                rx, rz = px_ * ch + pz_ * sh, -px_ * sh + pz_ * ch
                verts.append((rx + tx, py_ + ty, rz + tz, u * tw / aw, (oy + v * th) / ah))
            tris += [(a + base, b + base, q + base) for a, b, q in nodes[0]["mesh"]["tris"]]
        return [{"name": "root", "parent": None, "pos": (0, 0, 0), "weights": [], "keys": {},
                 "mesh": {"verts": verts, "tris": tris}}]

    tex = (aw, ah, atlas)
    prev.VIEWS.update({"34l": (-38, 24), "detail": (35, 18), "back0": (180, 4)})

    def shot(items, view, size, scale, crop=None):
        img = prev.render(build(items), tex, 0, view, size, scale)
        if crop:
            img = img[crop[0]:crop[1]]
        return img

    whole = instances(rings, 0.010)
    straight = instances(rings, 0.0)
    rows = [
        [shot(whole, "34l", 1000, 2.3, (330, 860))],
        [shot(straight, "side", 1100, 3.2, (640, 920))],
        [shot(instances(2, 0.0, center=False), "front", 340, 4.5, (0, 300)),
         shot(instances(4, 0.0), "back0", 340, 4.5, (0, 300)),
         shot(ring_alone, "detail", 340, 5.5, (0, 300)),
         shot(head_alone, "34", 340, 5.0, (0, 300))],
    ]
    width = max(sum(len(img[0]) for img in row) for row in rows)
    sheet = []
    for row in rows:
        h = len(row[0])
        for y in range(h):
            line = []
            for img in row:
                line += img[y]
            line += [prev.BG] * (width - len(line))
            sheet.append(line)
    pixelart.png_write(path, width, len(sheet), sheet)
    print(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview")
    ap.add_argument("--rings", type=int, default=9)
    ap.add_argument("--frame-head", type=int, default=0)
    ap.add_argument("--frame-ring", type=int, default=0)
    args = ap.parse_args()
    write_all()
    if args.preview:
        preview(args.preview, args.rings, args.frame_head, args.frame_ring)


if __name__ == "__main__":
    main()
