#!/usr/bin/env python3
"""Génère le modèle animé de la Fun frite et sa texture.

Usage : python3 .claude/models_src/gen_fun_fry.py
Écrit models/cavepatate_fun_fry.b3d et textures/cavepatate_fun_fry.png.

D'après la fiche « La Frite sauvage » de l'utilisatrice : un bâtonnet de frite haut,
au sommet en gradin, deux petits bras cubiques sur les côtés, deux jambes courtes ;
de grands yeux blancs à pupille noire sous des sourcils en biais (air malicieux), une
bouche brune grande ouverte, la langue rose qui dépasse. Jaune moucheté, bouts roussis.

Écriture B3D et texturage projeté repris du générateur de modèles de Friandises (même
autrice) : unités du modèle, 10 = 1 nœud à visual_size 1 ; le modèle regarde +Z, origine
aux pieds ; x > 0 est la droite de la frite. Chaque face de boîte prend la couleur d'une
image de l'ensemble vu de ce côté (côté, face, dos, dessus, dessous), peinte en unités.
"""
import importlib.util
import math
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
_spec = importlib.util.spec_from_file_location(
    "pixelart", os.path.join(ROOT, ".claude", "skills", "luanti-textures", "scripts", "pixelart.py"))
pixelart = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pixelart)

CLEAR = (0, 0, 0, 0)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (c[3],)


# --- Boîtes et B3D ----------------------------------------------------------------

NORMALS = {
    "front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0),
    "left": (-1, 0, 0), "top": (0, 1, 0), "bottom": (0, -1, 0),
}


def box_faces(x0, y0, z0, x1, y1, z1):
    # Sens trigonométrique vu de l'extérieur ; coin bas-gauche en premier.
    return {
        "front": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        "back": [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
        "right": [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
        "left": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
        "top": [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
        "bottom": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
    }


def b3d_chunk(tag, payload):
    return tag.encode() + struct.pack("<i", len(payload)) + payload


def turn(angle, axis="x"):
    """Quaternion (w, x, y, z). Irrlicht l'applique transposé : turn(a) avec a > 0
    lève +Z vers +Y (une jambe pendante part vers l'avant, le corps bascule en arrière)."""
    h = math.radians(angle) / 2
    c, s = math.cos(h), math.sin(h)
    return {"x": (c, s, 0, 0), "y": (c, 0, s, 0), "z": (c, 0, 0, s)}[axis]


def write_b3d(path, quads, bones, frames, pose, fps=30):
    """quads : [(os, face, [(x, y, z, u, v)] * 4)], v vers le haut (comme OBJ).
    bones : [(nom, parent ou None, pivot)], parents d'abord. pose(os, image) -> (décalage, quaternion)."""
    verts, tris, owned = [], [], {}
    for bone, face, corners in quads:
        i = len(verts)
        for x, y, z, u, v in corners:
            owned.setdefault(bone, []).append(len(verts))
            verts.append(struct.pack("<8f", x, y, z, *NORMALS[face], u, 1 - v))
        tris += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    mesh = b3d_chunk("MESH", struct.pack("<i", -1)
                     + b3d_chunk("VRTS", struct.pack("<3i", 1, 1, 2) + b"".join(verts))
                     + b3d_chunk("TRIS", struct.pack("<i", 0) + b"".join(struct.pack("<3i", *t) for t in tris)))
    pivots = {name: pivot for name, _, pivot in bones}

    def node(name, parent):
        rel = [pivots[name][k] - (pivots[parent][k] if parent else 0) for k in range(3)]
        keys = b""
        for f in range(frames):
            off, q = pose(name, f)
            keys += struct.pack("<i10f", f + 1, *(rel[k] + off[k] for k in range(3)), 1, 1, 1, *q)
        payload = (name.encode() + b"\0" + struct.pack("<10f", *rel, 1, 1, 1, 1, 0, 0, 0)
                   + b3d_chunk("BONE", b"".join(struct.pack("<if", v, 1.0) for v in owned.get(name, [])))
                   + b3d_chunk("KEYS", struct.pack("<i", 7) + keys))
        for child, p, _ in bones:
            if p == name:
                payload += node(child, name)
        return b3d_chunk("NODE", payload)

    root = (b"root\0" + struct.pack("<10f", 0, 0, 0, 1, 1, 1, 1, 0, 0, 0) + mesh
            + b3d_chunk("ANIM", struct.pack("<iif", 0, frames, fps)))
    for name, parent, _ in bones:
        if parent is None:
            root += node(name, None)
    brush = b3d_chunk("BRUS", struct.pack("<i", 1) + b"skin\0" + struct.pack("<5f3i", 1, 1, 1, 1, 0, 1, 0, -1))
    with open(path, "wb") as f:
        f.write(b3d_chunk("BB3D", struct.pack("<i", 1) + brush + b3d_chunk("NODE", root)))


def mirror(boxes):
    """Ajoute le symétrique de chaque boîte située du côté +X."""
    out = []
    for b in boxes:
        out.append(b)
        if b[0] > 0:
            out.append((-b[3], b[1], b[2], -b[0], b[4], b[5]))
    return out


# --- Texturage projeté ------------------------------------------------------------

PICTURE_OF = {"front": "front", "back": "back", "right": "side", "left": "side",
              "top": "top", "bottom": "bottom"}


class Projected:
    def __init__(self, sets, ppu, pad=2):
        self.sets, self.ppu, self.pad = sets, ppu, pad
        self.ext, rects = {}, []
        for name, boxes in sets.items():
            xs = [v for b in boxes for v in (b[0], b[3])]
            ys = [v for b in boxes for v in (b[1], b[4])]
            zs = [v for b in boxes for v in (b[2], b[5])]
            e = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
            self.ext[name] = e
            w_x = math.ceil((e[1] - e[0]) * ppu)
            h_y = math.ceil((e[3] - e[2]) * ppu)
            l_z = math.ceil((e[5] - e[4]) * ppu)
            rects += [((name, "side"), l_z, h_y), ((name, "front"), w_x, h_y), ((name, "back"), w_x, h_y),
                      ((name, "top"), w_x, l_z), ((name, "bottom"), w_x, l_z)]
        self.tw = 64 if max(w for _, w, _ in rects) + 2 * pad <= 64 else 128
        self.rects, x, y, row_h = {}, 0, 0, 0
        for key, w, h in sorted(rects, key=lambda r: -r[2]):
            if x + w + 2 * pad > self.tw:
                x, y, row_h = 0, y + row_h, 0
            self.rects[key] = (x + pad, y + pad, w, h)
            x += w + 2 * pad
            row_h = max(row_h, h + 2 * pad)
        self.th = 1
        while self.th < y + row_h:
            self.th *= 2

    def _uv(self, name, face, x, y, z):
        x0, _, _, y1, z0, z1 = self.ext[name]
        pic = PICTURE_OF[face]
        ox, oy, _, _ = self.rects[(name, pic)]
        p = self.ppu
        if pic == "side":
            px, py = ox + (z - z0) * p, oy + (y1 - y) * p
        elif pic in ("front", "back"):
            px, py = ox + (x - x0) * p, oy + (y1 - y) * p
        else:
            px, py = ox + (x - x0) * p, oy + (z1 - z) * p
        return px / self.tw, 1 - py / self.th

    def quads(self, bone_of):
        out = []
        for name, boxes in self.sets.items():
            for b in boxes:
                for face, corners in box_faces(*b).items():
                    out.append((bone_of(name, b), face, [c + self._uv(name, face, *c) for c in corners]))
        return out

    def paint(self, shaders):
        """shaders[ensemble](image, a, b) -> couleur, en unités du modèle :
        côté (z, y), face et dos (x, y), dessus et dessous (x, z)."""
        px = [[CLEAR for _ in range(self.tw)] for _ in range(self.th)]
        p, pad = self.ppu, self.pad
        for (name, pic), (ox, oy, w, h) in self.rects.items():
            x0, _, _, y1, z0, z1 = self.ext[name]
            for py in range(oy - pad, oy + h + pad):
                for pxx in range(ox - pad, ox + w + pad):
                    u, v = (pxx - ox + 0.5) / p, (py - oy + 0.5) / p
                    if pic == "side":
                        a, b = z0 + u, y1 - v
                    elif pic in ("front", "back"):
                        a, b = x0 + u, y1 - v
                    else:
                        a, b = x0 + u, z1 - v
                    col = shaders[name](pic, a, b)
                    if col:
                        px[py][pxx] = col
        return px


# --- La Fun frite -----------------------------------------------------------------
# D'après la fiche : un bâtonnet haut au sommet en gradin ; de grands yeux blancs en
# saillie, sans sourcils, aux hautes pupilles noires tournées vers l'intérieur (elle louche
# un peu : « un peu dérangée ») ; une grande bouche ouverte d'où sort une langue rose en
# relief ; de petits bras cubiques ; des jambes courtes avec un pied. Corps en mosaïque de
# voxels jaunes, arêtes ombrées. 11,5 unités de haut (1,15 nœud). 1 texel = 0,25 unité.
#
# Le regard est vivant : les pupilles (os pupil_r, pupil_l) sont des pièces à part que
# src/mobs.lua déplace en jeu (set_bone_override) pour suivre le joueur, jeter des coups
# d'œil ou loucher. Les paupières (os lids) épousent les blancs : rentrées dans le corps au
# repos, elles en sortent pour un clignement, pour les yeux rieurs (^ ^) d'un saut, et à
# la mort. La langue (os tongue) gigote en marchant.

YELLOW, PALE, DEEP, RUSSET = rgb("f2c12e"), rgb("fbe29a"), rgb("e0a623"), rgb("c8743a")
WHITE, PUPIL, LASH = rgb("fbfaf2"), rgb("1c140c"), rgb("5a3412")
MOUTH, MOUTH_DARK = rgb("5a2a10"), rgb("3e1c0a")
TONGUE, TONGUE_DARK = rgb("f07a7a"), rgb("d85c64")


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


LIGHT = mix(YELLOW, PALE, 0.4)       # tons de la mosaïque, proches les uns des autres
SOFT = mix(YELLOW, DEEP, 0.45)
PALE_TILE = mix(YELLOW, PALE, 0.75)
LID = mix(YELLOW, DEEP, 0.35)

HIP, TOP = 2.0, 10.5
FACE_Z = 1.25
EYE_IN, EYE_OUT, EYE_BOTTOM = 0.25, 1.25, 6.75   # blancs des yeux : |x| de 0,25 à 1,25
EYE_FRONT = FACE_Z + 0.25                        # les blancs dépassent d'un texel
WHITE_ROWS = (3, 4, 4, 5)                        # hauteur des colonnes, de l'intérieur vers l'extérieur
PUPIL_X = 0.75                                   # centre des blancs (|x|) ; pupilles de 0,5 × 0,75
PUPIL_TRAVEL = 0.25                              # débattement, repris dans mobs.lua
LID_HIDE = 0.55                                  # recul des paupières au repos, repris dans mobs.lua


def white_top(ax):
    """Haut du blanc de l'œil dans la colonne qui contient |x| = ax : le bord du haut descend
    vers l'intérieur, comme sur la fiche (sans sourcils, pour un air espiègle et non fâché)."""
    c = min(3, max(0, math.floor((ax - EYE_IN) / 0.25)))
    return EYE_BOTTOM + 0.25 * WHITE_ROWS[c]


def eye_blocks(z0, z1):
    """Boîtes d'un œil (côté +x) qui épousent le blanc : une par suite de colonnes de même hauteur."""
    boxes, c = [], 0
    while c < 4:
        k = c
        while k + 1 < 4 and WHITE_ROWS[k + 1] == WHITE_ROWS[c]:
            k += 1
        boxes.append((EYE_IN + 0.25 * c, EYE_BOTTOM, z0, EYE_IN + 0.25 * (k + 1),
                      EYE_BOTTOM + 0.25 * WHITE_ROWS[c], z1))
        c = k + 1
    return boxes


FRY = Projected({
    "body": [
        (-1.5, HIP, -1.25, 1.5, TOP, FACE_Z),         # bâtonnet
        (-1.5, TOP, -1.25, 0.0, TOP + 1, FACE_Z),     # gradin du sommet (côté gauche)
    ],
    "eyes": mirror(eye_blocks(FACE_Z, EYE_FRONT)),
    "limbs": mirror([
        (1.5, 5.0, -0.75, 3.0, 6.5, 0.75),            # bras, cube sur le côté
        (0.25, 0.5, -0.5, 1.25, HIP, 0.5),            # jambe
        (0.25, 0.0, -0.5, 1.25, 0.5, 1.0),            # pied, vers l'avant
    ]),
    "pupils": mirror([
        (PUPIL_X - 0.25, EYE_BOTTOM, EYE_FRONT, PUPIL_X + 0.25, EYE_BOTTOM + 0.75, EYE_FRONT + 0.08),
    ]),
    "lids": mirror(eye_blocks(EYE_FRONT, EYE_FRONT + 0.12)),
    "tongue": [(0.0, 4.25, FACE_Z, 0.75, 5.25, FACE_Z + 0.5)],
}, ppu=4)

# Tout pend du corps (pivot aux hanches), pour qu'il emporte la frite quand elle saute.
FRY_BONES = [
    ("body", None, (0, HIP, 0)),
    ("arm_r", "body", (1.5, 5.75, 0)),
    ("arm_l", "body", (-1.5, 5.75, 0)),
    ("leg_r", "body", (0.75, HIP, 0)),
    ("leg_l", "body", (-0.75, HIP, 0)),
    ("pupil_r", "body", (PUPIL_X, EYE_BOTTOM + 0.375, EYE_FRONT)),
    ("pupil_l", "body", (-PUPIL_X, EYE_BOTTOM + 0.375, EYE_FRONT)),
    ("lids", "body", (0, EYE_BOTTOM + 0.625, EYE_FRONT)),
    ("tongue", "body", (0.375, 5.25, FACE_Z)),
]

# Plages d'images, reprises dans src/mobs.lua : chaque boucle finit sur sa première pose.
FRY_ANIMS = {"stand": (0, 40), "walk": (50, 70), "run": (80, 92), "jump": (100, 116), "die": (120, 140)}
FRY_FRAMES = 141


def fry_bone(name, box):
    if name == "eyes":
        return "body"
    if name in ("body", "lids", "tongue"):
        return name
    if name == "pupils":
        return "pupil_r" if box[0] > 0 else "pupil_l"
    if box[4] <= HIP:
        return "leg_r" if box[0] > 0 else "leg_l"
    return "arm_r" if box[0] > 0 else "arm_l"


def raise_arm(bone, angle):
    """Lève un bras écarté de `angle` degrés (le baisse si négatif)."""
    return turn(-angle if bone == "arm_r" else angle, "z")


def fry_pose(bone, frame):
    """Balancement et bras qui ondulent debout ; pas sautillants à la marche, course
    penchée ; accroupie puis détente bras levés au saut ; tombe sur le dos en fermant les
    yeux en mourant. Pupilles tournées vers l'intérieur, comme sur la fiche ; paupières
    rentrées dans le corps ; la langue gigote."""
    anim, t = None, 0.0
    for name, (start, end) in FRY_ANIMS.items():
        if start <= frame <= end:
            anim, t = name, (frame - start) / (end - start)
            break
    rest = ((0, 0, 0), turn(0))
    e = min(1.0, t * 1.3) ** 2 if anim == "die" else 0.0
    if bone == "lids":
        return (0, 0, -LID_HIDE * (1 - e)), turn(0)
    up = math.sin(math.pi * min(1.0, max(0.0, (t - 0.2) / 0.8))) if anim == "jump" else 0.0
    if bone.startswith("pupil"):
        # tournées vers l'intérieur ; pas de regard vers le haut ici : la colonne intérieure
        # du blanc est trop basse pour une pupille levée
        return (-PUPIL_TRAVEL if bone == "pupil_r" else PUPIL_TRAVEL, 0, 0), turn(0)
    if anim is None:
        return rest
    ph = 2 * math.pi * t
    if bone == "tongue":
        if anim == "stand":
            return (0, 0, 0), turn(6 * math.sin(ph))
        if anim == "walk":
            return (0, 0, 0), turn(18 * math.sin(2 * ph), "y")
        if anim == "run":
            return (0, 0, 0), qmul(turn(12), turn(25 * math.sin(2 * ph), "y"))
        if anim == "jump":
            return (0, 0, 0), turn(30 * up)
        return rest
    if anim == "stand":
        if bone == "body":
            return (0, 0.1 * (1 - math.cos(ph)) / 2, 0), turn(4 * math.sin(ph), "z")
        if bone.startswith("arm"):
            return (0, 0, 0), raise_arm(bone, 12 * math.sin(ph + (0 if bone == "arm_r" else math.pi)))
        return rest
    if anim in ("walk", "run"):
        bob, swing, flap, lean = (0.35, 30, 25, 4) if anim == "walk" else (0.6, 45, 45, 12)
        s = abs(math.sin(ph))                                   # deux rebonds par boucle
        if bone == "body":
            return (0, bob * s, 0), turn(-lean)
        if bone.startswith("arm"):
            side = 1 if bone == "arm_r" else -1
            return (0, 0, 0), raise_arm(bone, 10 + flap * math.sin(ph) * side)
        a = swing * math.sin(ph) * (1 if bone == "leg_r" else -1)
        return (0, 0, 0), turn(a)
    if anim == "jump":
        crouch = max(0.0, 1 - t / 0.3)                          # s'accroupit, puis se détend
        if bone == "body":
            return (0, -0.6 * crouch + 0.8 * up, 0), turn(0)
        if bone.startswith("arm"):
            return (0, 0, 0), raise_arm(bone, 75 * up - 10 * crouch)
        return (0, 0, 0), turn(25 * up)
    # die : bascule en arrière autour des talons et finit sur le dos
    if bone == "body":
        return (0, -0.75 * e, 0), turn(90 * e)
    if bone.startswith("arm"):
        return (0, 0, 0), raise_arm(bone, 40 * e)
    return rest


def _hash(i, j, salt):
    return ((i * 73856093) ^ (j * 19349663) ^ (salt * 83492791)) % 1000 / 999


def mottle(a, b, salt, cell):
    """Bruit de valeur lissé dans [0, 1], en cellules de `cell` unités."""
    u, v = a / cell + 1000, b / cell + 1000
    i, j = math.floor(u), math.floor(v)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    top = _hash(i, j + 1, salt) * (1 - fu) + _hash(i + 1, j + 1, salt) * fu
    bottom = _hash(i, j, salt) * (1 - fu) + _hash(i + 1, j, salt) * fu
    return bottom * (1 - fv) + top * fv


def voxel(a, b, salt, lift=0.0):
    """Mosaïque de voxels : une teinte par tuile de 2 × 2 texels, en plaques douces
    (tuiles voisines corrélées), avec çà et là une tuile pâle."""
    ta, tb = math.floor(a / 0.5), math.floor(b / 0.5)
    if _hash(ta, tb, salt + 9) > 0.94:
        return PALE_TILE
    n = 0.75 * mottle((ta + 0.5) * 0.5, (tb + 0.5) * 0.5, salt, 1.5) + 0.25 * _hash(ta, tb, salt + 3) + lift
    return LIGHT if n > 0.56 else SOFT if n < 0.34 else YELLOW


def edge_distance(boxes, pic, a, b):
    """Distance au bord de la face la plus proche qui contient le point (union des boîtes)."""
    best = 0.0
    for x0, y0, z0, x1, y1, z1 in boxes:
        if pic in ("front", "back"):
            r = (x0, x1, y0, y1)
        elif pic == "side":
            r = (z0, z1, y0, y1)
        else:
            r = (x0, x1, z0, z1)
        if r[0] <= a <= r[1] and r[2] <= b <= r[3]:
            best = max(best, min(a - r[0], r[1] - a, b - r[2], r[3] - b))
    return best


def bevel(col, d, shadow=RUSSET, k=0.26):
    """Arête ombrée (un texel) : donne du volume aux blocs."""
    return mix(col, shadow, k) if d < 0.25 else col


def mouth(x, y):
    """Grande bouche ouverte en D, ombrée sous la lèvre du haut ; base de la langue."""
    if 4.75 <= y < 6.25 and abs(x) <= 1.0 - (6.25 - y) * 0.3:
        if y >= 6.0:
            return MOUTH_DARK
        if 0.0 <= x <= 0.75 and y < 5.25:
            return TONGUE
        return MOUTH
    return None


def fry_shaders():
    sets = FRY.sets

    def body(pic, a, b):
        if pic == "front":
            m = mouth(a, b)
            if m:
                return m
        col = voxel(a, b, {"front": 4, "back": 5, "side": 3, "top": 1}.get(pic, 2), 0.1 if pic == "top" else 0.0)
        return bevel(col, edge_distance(sets["body"], pic, a, b))

    def limbs(pic, a, b):
        col = voxel(a, b, 6)
        return bevel(col, edge_distance(sets["limbs"], pic, a, b))

    def eyes(pic, a, b):
        # blanc pur de face (ombre légère sur la rangée du bas), côtés du bloc un peu gris
        if pic == "front":
            return mix(WHITE, rgb("c8c0b0"), 0.25) if b < EYE_BOTTOM + 0.25 else WHITE
        return mix(WHITE, rgb("c8c0b0"), 0.35)

    def pupils(pic, a, b):
        return PUPIL

    def lids(pic, a, b):
        # paupières fermées : un arc (yeux rieurs ^ ^)
        if pic == "front":
            c = min(3, max(0, math.floor((abs(a) - EYE_IN) / 0.25)))
            r = math.floor((b - EYE_BOTTOM) / 0.25)
            if r == (1, 2, 2, 1)[c]:
                return LASH
        return LID

    def tongue(pic, a, b):
        col = TONGUE_DARK if pic in ("front", "top") and 0.25 <= a < 0.5 else TONGUE  # sillon
        return bevel(col, edge_distance(sets["tongue"], pic, a, b), rgb("b04050"), 0.3)

    return {"body": body, "eyes": eyes, "limbs": limbs, "pupils": pupils, "lids": lids, "tongue": tongue}


def main():
    models = os.path.join(ROOT, "models")
    os.makedirs(models, exist_ok=True)
    write_b3d(os.path.join(models, "cavepatate_fun_fry.b3d"), FRY.quads(fry_bone), FRY_BONES,
              FRY_FRAMES, fry_pose)
    px = FRY.paint(fry_shaders())
    pixelart.png_write(os.path.join(ROOT, "textures", "cavepatate_fun_fry.png"), FRY.tw, FRY.th, px)
    print("models/cavepatate_fun_fry.b3d, textures/cavepatate_fun_fry.png (%d×%d)" % (FRY.tw, FRY.th))


if __name__ == "__main__":
    main()
