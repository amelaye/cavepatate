#!/usr/bin/env python3
"""Génère le modèle animé de la Patatastrophe et sa texture.

Usage : python3 .claude/models_src/gen_patatastrophe.py
Écrit models/cavepatate_patatastrophe.b3d et textures/cavepatate_patatastrophe.png.

D'après la planche « La Patatastrophe, Mutated Cave Potato Monster » de l'utilisatrice,
à demi-taille (environ 1,5 nœud de large, 1 de haut, 1 de profondeur) :
- un corps de patate bosselé, irrégulier, brun clair semé de taches plus sombres ;
- six yeux dépareillés en cubes qui dépassent : un gros à pupille violette, un à pupille
  bleue, un petit rosé à pupille orange, un à iris vert-jaune et pupille verte, un rose
  sur le flanc gauche, un petit sur le flanc droit ; chaque pupille regarde ailleurs ;
- une grande bouche fendue de travers, creusée, bordeaux, deux dents crème et des fissures ;
- sur le dos, en désordre : trois pousses vertes à deux feuilles, une fleur lilas à cœur
  jaune, un champignon violet ;
- des racines roses qui sortent des flancs et retombent ; quatre pattes courtes et trapues.

Conventions, écriture B3D et texturage projeté : ceux de gen_fun_fry.py (10 unités =
1 nœud à visual_size 1, le modèle regarde +Z, origine aux pieds, x > 0 à sa droite).
1 texel = 0,5 unité. Aperçus : .claude/models_src/preview.py.
"""
import importlib.util
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("gen_fun_fry", os.path.join(HERE, "gen_fun_fry.py"))
fry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fry)

ROOT, pixelart = fry.ROOT, fry.pixelart
rgb, mix, turn, qmul = fry.rgb, fry.mix, fry.turn, fry.qmul
mottle, _hash = fry.mottle, fry._hash

PPU = 2
VOX = 1 / PPU
EPS = 0.04

# Couleurs de la planche
SKIN, SKIN_LIGHT, SKIN_DARK = rgb("b8844a"), rgb("cc9a5e"), rgb("9f6d3a")
SPOT, SPECK = rgb("72462a"), rgb("dcb27c")
GULLET, MOUTH, MOUTH_DARK = rgb("2c0b13"), rgb("5c1f2e"), rgb("3e1019")
CRACK = rgb("4a2a16")
TOOTH, TOOTH_SHADE = rgb("f1e6cc"), rgb("d8c8a6")
LEG, LEG_DARK, LEG_LIGHT = rgb("6c4226"), rgb("553219"), rgb("82532f")
STEM, STEM_DARK = rgb("5f9a2c"), rgb("487a20")
LEAF, LEAF_LIGHT, LEAF_DARK = rgb("8cc63a"), rgb("aedc58"), rgb("6aa02a")
PETAL, PETAL_LIGHT, PETAL_PALE = rgb("b8a2e6"), rgb("d2c4f2"), rgb("efe6f4")
HEART = rgb("f2c420")
CAP, CAP_LIGHT, CAP_DARK = rgb("b4479f"), rgb("d26cc2"), rgb("86307a")
MSTEM, MSTEM_SHADE = rgb("eadccb"), rgb("d0bea8")
ROOT_C, ROOT_LIGHT, ROOT_DARK = rgb("d8689a"), rgb("ec8db6"), rgb("b44a7c")

# --- Corps : patate bosselée voxelisée -----------------------------------------------

AX, AY, AZ = 6.0, 3.75, 4.75             # demi-axes : largeur, hauteur, profondeur
CX, CY, CZ = 0.0, 6.0, 0.0
ROUND = 2.4                              # un peu plus rond qu'une ellipse « carrée »
LUMP, LUMP_CELL = 0.24, 2.5              # bosses : amplitude (en distance normalisée), taille
GX0, GY0, GZ0 = -AX - 1, CY - AY - 1, -AZ - 1
NX, NY, NZ = round((2 * AX + 2) / VOX), round((2 * AY + 2) / VOX), round((2 * AZ + 2) / VOX)

# Bouche : pour chaque colonne de texels (x du centre), haut et bas de l'ouverture ; bord
# du haut cassé, bord du bas en sourire de travers. Creusée jusqu'à MOUTH_Z.
MOUTH_COLS = {-3.25: (5.25, 4.25), -2.75: (5.75, 3.75), -2.25: (6.25, 3.75), -1.75: (6.25, 3.25),
              -1.25: (5.75, 3.25), -0.75: (6.25, 3.25), -0.25: (6.75, 3.25), 0.25: (6.25, 3.25),
              0.75: (5.75, 3.25), 1.25: (6.25, 3.25), 1.75: (6.25, 3.75), 2.25: (5.75, 3.75),
              2.75: (5.25, 4.25)}
MOUTH_Z = 2.75


def lumps(x, y, z):
    """Bruit de valeur 3D lissé dans [-0.5, 0.5] : les bosses de la patate."""
    u, v, w = x / LUMP_CELL + 100, y / LUMP_CELL + 100, z / LUMP_CELL + 100
    i, j, k = math.floor(u), math.floor(v), math.floor(w)
    fu, fv, fw = u - i, v - j, w - k
    fu, fv, fw = (t * t * (3 - 2 * t) for t in (fu, fv, fw))

    def h(a, b, c):
        return _hash(a + 7 * c, b - 3 * c, 61)

    def lerp(a, b, t):
        return a + (b - a) * t
    x00 = lerp(h(i, j, k), h(i + 1, j, k), fu)
    x10 = lerp(h(i, j + 1, k), h(i + 1, j + 1, k), fu)
    x01 = lerp(h(i, j, k + 1), h(i + 1, j, k + 1), fu)
    x11 = lerp(h(i, j + 1, k + 1), h(i + 1, j + 1, k + 1), fu)
    return lerp(lerp(x00, x10, fv), lerp(x01, x11, fv), fw) - 0.5


def in_mouth(x, y):
    col = MOUTH_COLS.get(round((math.floor(x * PPU) + 0.5) / PPU, 2))
    return col is not None and col[1] <= y < col[0]


# Yeux : des cubes blancs à peine en relief, enchâssés dans la peau, comme sur la planche.
# (face, centre u, centre v, taille, saillie, blanc, pupille, taille de la pupille, iris)
# face « front » : u = x, v = y ; « left » / « right » : u = z, v = y.
EYES = [
    ("front", -2.5, 7.75, 3.0, 0.75, rgb("f3eee2"), rgb("4a1f50"), 1.5, None),
    ("front", 2.75, 8.25, 2.0, 0.5, rgb("f3eee2"), rgb("2346b8"), 1.0, None),
    ("front", 0.25, 7.75, 1.5, 0.5, rgb("f7dcd3"), rgb("e2481c"), 0.5, None),
    ("front", 4.25, 5.5, 2.0, 0.5, rgb("f1eedc"), rgb("1c3a1a"), 1.0, rgb("cfe03c")),
    ("left", 1.0, 5.0, 2.0, 0.5, rgb("f2d4dc"), rgb("5a1f4a"), 1.0, None),
    ("right", -1.5, 7.5, 1.5, 0.5, rgb("f3eee2"), rgb("a03a8a"), 0.5, None),
]
EYE_RIM = 0.5                            # peau aplanie autour de l'œil


def shell(a, b, c):
    """Distance normalisée au centre du corps, sans les bosses (1 : la surface lisse)."""
    return abs((a - CX) / AX) ** ROUND + abs((b - CY) / AY) ** ROUND + abs((c - CZ) / AZ) ** ROUND


def eye_plane(face, u, v):
    """Plan de la peau sous un œil : la surface lisse en son centre, au texel près."""
    if face == "front":
        rest = 1 - abs((u - CX) / AX) ** ROUND - abs((v - CY) / AY) ** ROUND
        return math.floor((CZ + AZ * max(0.0, rest) ** (1 / ROUND)) * PPU) / PPU
    sgn = 1 if face == "right" else -1
    rest = 1 - abs((v - CY) / AY) ** ROUND - abs((u - CZ) / AZ) ** ROUND
    return sgn * math.floor(AX * max(0.0, rest) ** (1 / ROUND) * PPU) / PPU


EYE_PLANES = [eye_plane(e[0], e[1], e[2]) for e in EYES]


def under_eye(x, y, z):
    """None hors des yeux ; sinon, le voxel est-il plein (peau aplanie au plan de l'œil) ?"""
    for (face, u, v, size, *_), plane in zip(EYES, EYE_PLANES):
        r = size / 2 + EYE_RIM
        if face == "front":
            if abs(x - u) < r and abs(y - v) < r:
                return z <= plane and shell(x, y, z) <= 1.4
        elif abs(z - u) < r and abs(y - v) < r:
            inside = x <= plane if plane > 0 else x >= plane
            return inside and shell(x, y, z) <= 1.4
    return None


def solid(x, y, z):
    if z > MOUTH_Z and in_mouth(x, y):
        return False
    flat = under_eye(x, y, z)
    if flat is not None:
        return flat
    d = shell(x, y, z)
    return d <= 1.0 + LUMP * lumps(x, y, z)


def center(i, j, k):
    return GX0 + (i + 0.5) * VOX, GY0 + (j + 0.5) * VOX, GZ0 + (k + 0.5) * VOX


FILLED = [[[solid(*center(i, j, k)) for k in range(NZ)] for j in range(NY)] for i in range(NX)]


def cavity(i, j, k):
    """Voxel creusé par la bouche (dans le volume de la patate)."""
    x, y, z = center(i, j, k)
    if not (z > MOUTH_Z and in_mouth(x, y)):
        return False
    d = (abs((x - CX) / AX) ** ROUND + abs((y - CY) / AY) ** ROUND + abs((z - CZ) / AZ) ** ROUND)
    return d <= 1.0 + LUMP * lumps(x, y, z)


def lip(i, j, k):
    """Voxel plein qui borde la bouche : ses faces intérieures sont bordeaux."""
    for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        a, b, c = i + di, j + dj, k + dk
        if 0 <= a < NX and 0 <= b < NY and 0 <= c < NZ and cavity(a, b, c):
            return dk == 0 or dk == -1            # pas le fond (son devant est le gosier)
    return False


def merge(pick):
    """Voxels retenus par pick(i, j, k) fusionnés en boîtes disjointes."""
    used = [[[False] * NZ for _ in range(NY)] for _ in range(NX)]

    def free(i, j, k):
        return not used[i][j][k] and pick(i, j, k)

    out = []
    for j in range(NY):
        for k in range(NZ):
            for i in range(NX):
                if not free(i, j, k):
                    continue
                i1 = i
                while i1 + 1 < NX and free(i1 + 1, j, k):
                    i1 += 1
                k1 = k
                while k1 + 1 < NZ and all(free(a, j, k1 + 1) for a in range(i, i1 + 1)):
                    k1 += 1
                j1 = j
                while j1 + 1 < NY and all(free(a, j1 + 1, c) for a in range(i, i1 + 1) for c in range(k, k1 + 1)):
                    j1 += 1
                for a in range(i, i1 + 1):
                    for b in range(j, j1 + 1):
                        for c in range(k, k1 + 1):
                            used[a][b][c] = True
                out.append((GX0 + i * VOX, GY0 + j * VOX, GZ0 + k * VOX,
                            GX0 + (i1 + 1) * VOX, GY0 + (j1 + 1) * VOX, GZ0 + (k1 + 1) * VOX))
    return out


LIPS = [[[FILLED[i][j][k] and lip(i, j, k) for k in range(NZ)] for j in range(NY)] for i in range(NX)]


def column(i, k):
    return [j for j in range(NY) if FILLED[i][j][k]]


def top_at(x, z):
    """Dessus du corps en (x, z)."""
    i, k = int((x - GX0) / VOX), int((z - GZ0) / VOX)
    js = column(i, k)
    return GY0 + (max(js) + 1) * VOX if js else CY


def front_at(x, y):
    """Devant du corps en (x, y) (hors bouche)."""
    i, j = int((x - GX0) / VOX), int((y - GY0) / VOX)
    ks = [k for k in range(NZ) if FILLED[i][j][k]]
    return GZ0 + (max(ks) + 1) * VOX if ks else CZ


def side_at(sgn, y, z):
    """Flanc du corps (sgn = +1 droite, -1 gauche) en (y, z)."""
    j, k = int((y - GY0) / VOX), int((z - GZ0) / VOX)
    xs = [i for i in range(NX) if FILLED[i][j][k]]
    if not xs:
        return sgn * AX
    return GX0 + (max(xs) + 1) * VOX if sgn > 0 else GX0 + min(xs) * VOX


def box(x0, y0, z0, x1, y1, z1):
    return (min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))


def grow(b, e):
    return (b[0] - e, b[1] - e, b[2] - e, b[3] + e, b[4] + e, b[5] + e)


BONE_OF, SETS, BONES = {}, {}, [("body", None, (CX, CY, CZ))]


def add(set_name, b, bone):
    SETS.setdefault(set_name, []).append(b)
    BONE_OF[(set_name, b)] = bone


for b in merge(lambda i, j, k: FILLED[i][j][k] and not LIPS[i][j][k]):
    add("body", b, "body")
for b in merge(lambda i, j, k: LIPS[i][j][k]):
    add("lips", b, "body")

# Dents : une pend de la lèvre du haut, l'autre se dresse sur la lèvre du bas
add("teeth", grow(box(-2.0, 5.0, MOUTH_Z + 0.5, -1.0, 6.5, front_at(-1.5, 6.75) - 0.25), EPS), "body")
add("teeth", grow(box(0.5, 3.0, MOUTH_Z + 0.5, 1.5, 4.25, front_at(1.0, 3.0) - 0.25), EPS), "body")

# --- Yeux (pupilles et blancs) ------------------------------------------------------
PUPIL_REST = {}


def eye_boxes(n, face, u, v, size, depth, psize):
    """Le blanc dépasse de `depth` du plan aplani de la peau ; la pupille est collée devant."""
    h = size / 2
    plane = EYE_PLANES[n - 1]
    if face == "front":
        white = box(u - h, v - h, plane - 0.5, u + h, v + h, plane + depth)
        pz = plane + depth
        pupil = box(u - psize / 2, v - psize / 2, pz, u + psize / 2, v + psize / 2, pz + 0.15)
        rest = (u, v, pz)
    else:
        sgn = 1 if face == "right" else -1
        white = box(plane - sgn * 0.5, v - h, u - h, plane + sgn * depth, v + h, u + h)
        px = plane + sgn * depth
        pupil = box(px, v - psize / 2, u - psize / 2, px + sgn * 0.15, v + psize / 2, u + psize / 2)
        rest = (px, v, u)
    return white, pupil, rest


for n, (face, u, v, size, depth, _, _, psize, _) in enumerate(EYES, 1):
    white, pupil, rest = eye_boxes(n, face, u, v, size, depth, psize)
    add("eye%d" % n, white, "body")
    add("pupil%d" % n, pupil, "pupil%d" % n)
    PUPIL_REST[n] = rest
    if face == "front":
        BONES.append(("pupil%d" % n, "body", (rest[0], rest[1], rest[2])))
    else:
        BONES.append(("pupil%d" % n, "body", (rest[0], rest[1], rest[2])))

# --- Dos : pousses, fleur, champignon ----------------------------------------------
# Pousses : (x, z, hauteur de tige, sens de la grande feuille)
SPROUTS = [(-1.5, -0.5, 3.5, "+x"), (3.5, 1.5, 2.5, "+z"), (-4.0, -2.0, 2.0, "-x")]
OPPOSITE = {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}
LEAF_BIG, LEAF_SMALL = (2.0, 35), (1.5, 50)


def leaf_box(x, top, z, way, length):
    u0, u1, w = -0.25, length, 0.5
    if way == "+x":
        b = box(x + u0, top - 0.5, z - w, x + u1, top + 0.5, z + w)
    elif way == "-x":
        b = box(x - u1, top - 0.5, z - w, x - u0, top + 0.5, z + w)
    elif way == "+z":
        b = box(x - w, top - 0.5, z + u0, x + w, top + 0.5, z + u1)
    else:
        b = box(x - w, top - 0.5, z - u1, x + w, top + 0.5, z - u0)
    return grow(b, EPS)


SPROUT_TOPS = []
for n, (x, z, h, way) in enumerate(SPROUTS, 1):
    base = min(top_at(x + dx, z + dz) for dx in (-0.25, 0.25) for dz in (-0.25, 0.25))
    top = base + h
    SPROUT_TOPS.append((base, top))
    add("stems", box(x - 0.5, base - 0.75, z - 0.5, x + 0.5, top, z + 0.5), "sprout%d" % n)
    add("leaves", leaf_box(x, top, z, way, LEAF_BIG[0]), "leaf%da" % n)
    add("leaves", leaf_box(x, top, z, OPPOSITE[way], LEAF_SMALL[0]), "leaf%db" % n)
    BONES += [("sprout%d" % n, "body", (x, base, z)), ("leaf%da" % n, "sprout%d" % n, (x, top, z)),
              ("leaf%db" % n, "sprout%d" % n, (x, top, z))]

# Fleur lilas : tige verte, cœur jaune, quatre pétales en croix et quatre pâles en biais
FX, FZ, FH = 2.0, -1.5, 5.0
F_BASE = min(top_at(FX + dx, FZ + dz) for dx in (-0.25, 0.25) for dz in (-0.25, 0.25))
F_TOP = F_BASE + FH
add("stems", grow(box(FX - 0.5, F_BASE - 0.75, FZ - 0.5, FX + 0.5, F_TOP, FZ + 0.5), EPS), "flower")
add("heart", box(FX - 0.5, F_TOP, FZ - 0.5, FX + 0.5, F_TOP + 1.0, FZ + 0.5), "flower")
for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    add("petals", grow(box(FX + dx - 0.5, F_TOP + 0.25, FZ + dz - 0.5, FX + dx + 0.5, F_TOP + 1.0, FZ + dz + 0.5),
                       EPS), "flower")
for dx, dz in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
    add("petals_pale", grow(box(FX + dx - 0.5, F_TOP + 0.5, FZ + dz - 0.5, FX + dx + 0.5, F_TOP + 1.0, FZ + dz + 0.5),
                            2 * EPS), "flower")
BONES.append(("flower", "body", (FX, F_BASE, FZ)))

# Champignon violet : pied crème, chapeau large
MX, MZ = -3.5, 1.0
M_BASE = min(top_at(MX + dx, MZ + dz) for dx in (-0.5, 0.5) for dz in (-0.5, 0.5))
add("mush_stem", box(MX - 0.75, M_BASE - 0.75, MZ - 0.75, MX + 0.75, M_BASE + 2.5, MZ + 0.75), "mushroom")
add("cap", box(MX - 1.75, M_BASE + 2.5, MZ - 1.75, MX + 1.75, M_BASE + 3.5, MZ + 1.75), "mushroom")
add("cap", grow(box(MX - 1.25, M_BASE + 3.5, MZ - 1.25, MX + 1.25, M_BASE + 4.0, MZ + 1.25), EPS), "mushroom")
BONES.append(("mushroom", "body", (MX, M_BASE, MZ)))

# --- Racines roses : sortent du flanc, retombent et se recourbent -------------------
# (côté, z, y de sortie)
ROOTS = [(-1, 2.0, 6.0), (-1, -1.5, 4.5), (1, 1.0, 5.0), (1, -2.5, 6.5)]
for n, (sgn, z, y) in enumerate(ROOTS, 1):
    x = side_at(sgn, y, z) - sgn * 0.5
    out = x + sgn * 1.5
    add("roots", box(x, y - 0.5, z - 0.5, out, y + 0.5, z + 0.5), "root%d" % n)
    add("roots", grow(box(out - sgn * 1.0, y - 3.0, z - 0.5, out, y - 0.5, z + 0.5), EPS), "root%d" % n)
    add("roots", box(out, y - 3.0, z - 0.5, out + sgn * 1.0, y - 2.0, z + 0.5), "root%d" % n)
    BONES.append(("root%d" % n, "body", (x, y, z)))

# --- Pattes trapues ------------------------------------------------------------------
LEGS = [("fr", 3.5, 2.5), ("fl", -3.5, 2.5), ("br", 3.5, -2.5), ("bl", -3.5, -2.5)]
LEG_TOP = 2.75
for suffix, x, z in LEGS:
    add("legs", box(x - 1.5, 0.0, z - 1.5, x + 1.5, LEG_TOP, z + 1.5), "leg_" + suffix)
    BONES.append(("leg_" + suffix, "body", (x, LEG_TOP, z)))

PAT = fry.Projected(SETS, ppu=PPU)

# Plages d'images, reprises dans src/patatastrophe.lua
ANIMS = {"stand": (0, 40), "walk": (50, 70), "run": (80, 92), "alert": (100, 116),
         "charge": (120, 136), "burst": (140, 156), "confused": (160, 200), "die": (210, 230)}
FRAMES = 231


# --- Poses ------------------------------------------------------------------------

def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def leaf_lift(way, angle):
    if way in ("+x", "-x"):
        return turn(-angle if way == "+x" else angle, "z")
    return turn(angle if way == "+z" else -angle, "x")


def which(frame):
    for name, (start, end) in ANIMS.items():
        if start <= frame <= end:
            return name, (frame - start) / (end - start), frame - start
    return None, 0.0, 0


def quant(v, step=0.25):
    return round(v / step) * step


def gaze(n, anim, t, f):
    """Décalage (du, dv) de la pupille n dans le plan de son œil : chacune regarde ailleurs
    au repos (par sauts francs), toutes droit devant en alerte, en rond quand elle est
    confuse, tremblantes quand elle se charge, révulsées à la mort."""
    face, _, _, size, _, _, _, psize, _ = EYES[n - 1]
    room = max(0.0, (size - psize) / 2 - 0.25)
    if anim == "stand":
        k = (f + 7 * n) // 9                                # change de cible toutes les 9 images
        return quant(room * (2 * _hash(k, n, 71) - 1)), quant(room * (2 * _hash(k, n, 73) - 1))
    if anim in ("walk", "run"):
        k = (f + 5 * n) // 6
        return quant(room * (2 * _hash(k, n, 79) - 1)), quant(room * (2 * _hash(k, n, 83) - 1))
    if anim == "confused":
        a = 2 * math.pi * t * 2 + n
        return quant(room * math.cos(a)), quant(room * math.sin(a))
    if anim == "charge":
        return quant(room * (2 * _hash(f, n, 89) - 1)), quant(room * (2 * _hash(f, n, 97) - 1))
    if anim == "die":
        return 0.0, quant(room * smooth(t * 2))
    return 0.0, 0.0


def pose(bone, frame):
    anim, t, f = which(frame)
    ph = 2 * math.pi * t
    rest = ((0, 0, 0), turn(0))

    if bone == "body":
        if anim == "stand":
            return (0, 0.15 * (1 - math.cos(ph)) / 2, 0), turn(3 * math.sin(ph), "z")
        if anim in ("walk", "run"):
            roll, bob = (6, 0.3) if anim == "walk" else (9, 0.5)
            return (0, bob * abs(math.sin(ph)), 0), turn(roll * math.sin(ph), "z")
        if anim == "alert":                                 # sursaut
            hop = math.sin(math.pi * min(1.0, t / 0.6))
            return (0, 2.0 * hop, 0), turn(-6 * hop)
        if anim == "charge":                                # tremble de partout
            return ((quant(0.35 * (2 * _hash(f, 1, 5) - 1), 0.05), 0, quant(0.35 * (2 * _hash(f, 2, 5) - 1), 0.05)),
                    turn(4 * (2 * _hash(f, 3, 5) - 1), "z"))
        if anim == "burst":                                 # pop !
            hop = math.sin(math.pi * min(1.0, t / 0.5))
            return (0, 1.5 * hop, 0), turn(8 * math.sin(4 * math.pi * t) * (1 - t), "z")
        if anim == "confused":
            return (0, 0, 0), turn(10 * math.sin(ph), "z")
        if anim == "die":                                   # tombe sur le flanc, sans entrer dans le sol
            phi = math.radians(90) * smooth(t / 0.6)
            lift = max(0.0, AX * abs(math.sin(phi)) + AY * abs(math.cos(phi)) - CY)
            return (0, lift, 0), turn(-math.degrees(phi), "z")
        return rest

    if bone.startswith("pupil"):
        n = int(bone[5:])
        du, dv = gaze(n, anim, t, f)
        face = EYES[n - 1][0]
        if face == "front":
            return (du, dv, 0), turn(0)
        return (0, dv, du), turn(0)

    if bone.startswith("leg_"):
        suffix = bone[4:]
        pair = 0 if suffix in ("fr", "bl") else math.pi
        if anim in ("walk", "run"):
            amp = 25 if anim == "walk" else 35
            return (0, 0, 0), turn(amp * math.sin(ph + pair))
        if anim == "alert":
            return (0, 0, 0), turn((20 if suffix[0] == "f" else -20) * math.sin(math.pi * min(1.0, t / 0.6)))
        if anim == "die":
            e = smooth(t / 0.6)
            return (0, 0, 0), turn((25 if suffix[0] == "f" else -25) * e)
        return rest

    if bone.startswith("leaf"):
        n, which_leaf = int(bone[4:-1]), bone[-1]
        way = SPROUTS[n - 1][3]
        way, up = (way, LEAF_BIG[1]) if which_leaf == "a" else (OPPOSITE[way], LEAF_SMALL[1])
        amp = {"stand": 5, "walk": 9, "run": 12, "charge": 14, "confused": 4}.get(anim, 0)
        flutter = amp * math.sin((2 if anim in ("walk", "run") else 1) * ph + 2.1 * n + (0 if which_leaf == "a" else 1.4))
        if anim == "charge":
            flutter = amp * (2 * _hash(f, n, 7 if which_leaf == "a" else 11) - 1)
        if anim == "burst":                                 # les feuilles jaillissent
            flutter = 30 * math.sin(math.pi * min(1.0, t / 0.6))
        if anim == "die":
            flutter = -(up + 30) * smooth(t)
        return (0, 0, 0), leaf_lift(way, up + flutter)

    # tiges, fleur, champignon, racines : ondulent, tremblent, jaillissent
    i = {"sprout1": 1, "sprout2": 2, "sprout3": 3, "flower": 4, "mushroom": 5}.get(bone)
    if i:
        amp = {"stand": 4, "walk": 7, "run": 10, "confused": 6}.get(anim, 0)
        a = amp * math.sin((2 if anim in ("walk", "run") else 1) * ph + 1.9 * i)
        if anim == "charge":
            a = 6 * (2 * _hash(f, i, 13) - 1)
        if anim == "burst":
            return (0, 0.8 * math.sin(math.pi * min(1.0, t / 0.5)), 0), turn(a)
        return (0, 0, 0), turn(a, "x" if i % 2 else "z")
    if bone.startswith("root"):
        n = int(bone[4:])
        sgn = ROOTS[n - 1][0]
        amp = {"stand": 8, "walk": 14, "run": 20, "charge": 0, "confused": 10, "alert": 25}.get(anim, 0)
        a = amp * math.sin((2 if anim in ("walk", "run") else 1) * ph + 1.3 * n)
        if anim == "charge":
            a = 12 * (2 * _hash(f, n, 17) - 1)
        if anim == "burst":
            a = 35 * math.sin(math.pi * min(1.0, t / 0.6))
        if anim == "die":
            a = -20 * smooth(t)
        return (0, 0, 0), turn(-sgn * a, "z")
    return rest


# --- Textures ---------------------------------------------------------------------

def texel(a, b):
    return math.floor(a * PPU + 1000), math.floor(b * PPU + 1000)


def skin(a, b, salt, lift_=0.0):
    """Peau de patate claire : plaques de trois tons, taches brunes d'un à deux texels."""
    ta, tb = texel(a, b)
    n = 0.7 * mottle(a, b, salt, 3.0) + 0.3 * _hash(ta, tb, salt + 1) + lift_
    col = SKIN_LIGHT if n > 0.62 else SKIN_DARK if n < 0.34 else SKIN
    if _hash(ta, tb, salt + 5) > 0.92 or _hash(ta - 1, tb, salt + 5) > 0.97 or _hash(ta, tb - 1, salt + 5) > 0.975:
        return SPOT
    if _hash(ta, tb, salt + 8) > 0.97:
        return SPECK
    return col


# Fissures autour de la bouche (texels de l'image de face, en unités : x, y)
CRACKS = {(-3.75, 5.75), (-4.25, 6.25), (-4.75, 6.25), (-5.25, 6.75), (-3.75, 4.75), (-4.25, 4.25),
          (3.25, 5.75), (3.75, 6.25), (3.75, 6.75), (4.25, 7.25), (-0.25, 2.75), (0.25, 2.25)}


def body_shader(pic, a, b):
    if pic == "front":
        if in_mouth(a, b):
            return GULLET                                   # fond de la bouche
        if (round((math.floor(a * PPU) + 0.5) / PPU, 2), round((math.floor(b * PPU) + 0.5) / PPU, 2)) in CRACKS:
            return CRACK
    salt = {"front": 4, "back": 5, "side": 3, "top": 1, "bottom": 2}[pic]
    return skin(a, b, salt, 0.06 if pic == "top" else -0.06 if pic == "bottom" else 0.0)


def lips_shader(pic, a, b):
    """Lèvres : la peau devant, le bordeaux dedans (plus sombre en haut)."""
    if pic == "front":
        return body_shader(pic, a, b)
    ta, tb = texel(a, b)
    if pic == "bottom":
        return MOUTH_DARK                                   # palais
    return MOUTH_DARK if _hash(ta, tb, 19) > 0.7 else MOUTH


def teeth_shader(pic, a, b):
    return TOOTH if pic in ("front", "top") else TOOTH_SHADE


def eye_shader(n):
    face, u, v, size, _, white, _, psize, iris = EYES[n - 1]
    shade = mix(white, rgb("b8b0a0"), 0.3)

    def shader(pic, a, b):
        outer = (pic == "front") if face == "front" else (pic == "side")
        if not outer:
            return shade
        if iris:
            d = max(abs(a - u), abs(b - v))
            if d < psize / 2 + 0.5:
                return iris                                 # anneau vert-jaune autour de la pupille
        return white
    return shader


def pupil_shader(n):
    col = EYES[n - 1][6]
    return lambda pic, a, b: col


def solid_shader(main, side=None, top=None, bottom=None):
    def shader(pic, a, b):
        if pic == "top" and top:
            return top
        if pic == "bottom" and bottom:
            return bottom
        if pic == "side" and side:
            return side
        return main
    return shader


def noisy(cols, salt):
    def shader(pic, a, b):
        ta, tb = texel(a, b)
        r = _hash(ta, tb, salt)
        return cols[0] if r < 0.6 else cols[1] if r < 0.85 else cols[2]
    return shader


def leaf_shader(pic, a, b):
    ta, tb = texel(a, b)
    if pic == "top":
        return LEAF if _hash(ta, tb, 43) > 0.7 else LEAF_LIGHT
    if pic == "bottom":
        return LEAF_DARK
    return LEAF_DARK if _hash(ta, tb, 47) > 0.75 else LEAF


def cap_shader(pic, a, b):
    ta, tb = texel(a, b)
    if pic == "bottom":
        return CAP_DARK
    if pic == "top" and _hash(ta, tb, 53) > 0.78:
        return CAP_LIGHT                                    # taches claires du chapeau
    return CAP_LIGHT if pic == "top" and _hash(ta, tb, 59) > 0.6 else CAP


def shaders():
    s = {"body": body_shader, "lips": lips_shader, "teeth": teeth_shader,
         "legs": noisy((LEG, LEG_DARK, LEG_LIGHT), 31),
         "stems": noisy((STEM, STEM_DARK, STEM), 37), "leaves": leaf_shader,
         "petals": noisy((PETAL, PETAL_LIGHT, PETAL), 41), "petals_pale": solid_shader(PETAL_PALE),
         "heart": solid_shader(HEART), "mush_stem": noisy((MSTEM, MSTEM_SHADE, MSTEM), 43),
         "cap": cap_shader, "roots": noisy((ROOT_C, ROOT_DARK, ROOT_LIGHT), 47)}
    for n in range(1, len(EYES) + 1):
        s["eye%d" % n] = eye_shader(n)
        s["pupil%d" % n] = pupil_shader(n)
    return s


def main():
    models = os.path.join(ROOT, "models")
    os.makedirs(models, exist_ok=True)
    quads = PAT.quads(lambda name, b: BONE_OF[(name, b)])
    fry.write_b3d(os.path.join(models, "cavepatate_patatastrophe.b3d"), quads, BONES, FRAMES, pose)
    pixelart.png_write(os.path.join(ROOT, "textures", "cavepatate_patatastrophe.png"), PAT.tw, PAT.th,
                       PAT.paint(shaders()))
    print("models/cavepatate_patatastrophe.b3d, textures/cavepatate_patatastrophe.png (%d×%d) ; %d quads"
          % (PAT.tw, PAT.th, len(quads)))


if __name__ == "__main__":
    main()
