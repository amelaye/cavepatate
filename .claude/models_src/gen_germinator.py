#!/usr/bin/env python3
"""Génère le modèle animé du Germinator et ses textures.

Usage : python3 .claude/models_src/gen_germinator.py
Écrit models/cavepatate_germinator.b3d et, dans textures/, trois images de même taille
que src/mobs.lua superpose (« ^ ») :
  cavepatate_germinator.png           corps, pattes, yeux allumés (sans les germes) ;
  cavepatate_germinator_sprouts.png   les germes seuls (retirée quand il est tondu) ;
  cavepatate_germinator_eyes_off.png  les yeux éteints (ajoutée quand il fait le mort).

D'après la planche « Le Germinator, Cave Mob Concept » de l'utilisatrice (vues de face, de
profil, de dos et 3/4) :
- un gros pavé de patate qui domine la créature, plus long que large (1,5 fois), un peu
  plus large que haut, aux arêtes arrondies en escalier ; peau brune semée de petites
  taches sombres ;
- à l'avant, une plaque de visage : arcade en saillie, fente sombre où brillent deux yeux
  vert fluo, museau en saillie à la bouche sombre et aux dents carrées ;
- quatre pattes-racines trapues : la cuisse sort du bas du flanc et monte vers l'extérieur
  jusqu'à un genou à hauteur des yeux, le tibia redescend presque droit, bout brun foncé ;
  pattes avant tournées vers l'avant, arrière vers l'arrière ;
- cinq germes à tige épaisse crème et grosses feuilles carrées vert-jaune, le plus haut au
  milieu.

Conventions, écriture B3D et texturage projeté : ceux de gen_fun_fry.py (10 unités =
1 nœud à visual_size 1, le modèle regarde +Z, origine aux pieds, x > 0 à sa droite).
1 texel = 0,5 unité : des pixels francs, comme sur la planche. src/mobs.lua l'affiche à
visual_size 0,8. Aperçus : .claude/models_src/preview.py.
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
mottle, _hash, edge_distance, bevel = fry.mottle, fry._hash, fry.edge_distance, fry.bevel

PPU = 2
EPS = 0.04                              # décalage des faces qui seraient confondues (scintillement)

# Couleurs de la planche : brun patate chaud, racines beige, germes crème, feuilles vert-jaune
SKIN, SKIN_LIGHT, SKIN_DARK = rgb("a9652d"), rgb("bf7b3c"), rgb("905326")
SPOT, SPECK, EDGE = rgb("5a2f15"), rgb("d29a58"), rgb("6a3817")
SLOT, MOUTH, TOOTH = rgb("2a160a"), rgb("2c1509"), rgb("c88a4c")
LIME, LIME_HI, LIME_EDGE = rgb("a6f21e"), rgb("eaff9a"), rgb("78d012")
EYE_OFF, EYE_OFF_EDGE = rgb("3c4622"), rgb("2c3318")
ROOT_C, ROOT_LIGHT, ROOT_DARK, ROOT_SPOT, ROOT_EDGE = (rgb("d5a96c"), rgb("e4c08a"), rgb("bf9156"),
                                                       rgb("a87a46"), rgb("8f663a"))
TIP, TIP_DARK, TIP_LIGHT = rgb("6f4426"), rgb("553219"), rgb("885936")
STALK, STALK_SHADE, STALK_DARK = rgb("f4e5c0"), rgb("e4cfa0"), rgb("cbb27e")
LEAF, LEAF_LIGHT, LEAF_DARK = rgb("b6d244"), rgb("d6ea72"), rgb("8aac2c")

# --- Formes -----------------------------------------------------------------------

# Corps : un pavé aux faces plates et aux arêtes arrondies (rayon ROUND), voxelisé au texel
# près pour des arrondis en escalier, comme sur la planche (vues de dos et de profil).
ROUND = 2.0
AX, AY, AZ = 4.0, 3.5, 6.0              # demi-axes : largeur, hauteur, longueur
CX, CY, CZ = 0.0, 6.0, -0.5             # centre
X1 = AX                                 # demi-largeur
Y0, Y1 = CY - AY, CY + AY               # dessous et dessus
Z0, NOSE_Z = CZ - AZ, CZ + AZ           # dos, bout du nez
Z1 = 4.5                                # fond de la fente des yeux (on y pose les yeux)
FACE_X = 3.0                            # demi-largeur du visage (fente, bouche)
BROW_Y0 = 7.5                           # dessous de l'arcade
SLOT_Y0 = 6.0                           # dessus du museau, bas de la fente des yeux
EYE_X0, EYE_X1, EYE_Y0, EYE_Y1 = 1.0, 2.5, 6.5, 7.5
BODY_CENTER = (CX, CY, CZ)
VOX = 1 / PPU

# Pattes : (suffixe, +1 droite / -1 gauche, +1 avant / -1 arrière, z de la hanche)
LEGS = [("fr", 1, 1, 3.0), ("fl", -1, 1, 3.0), ("br", 1, -1, -4.0), ("bl", -1, -1, -4.0)]
HIP_X, HIP_Y = 3.5, 5.25                # pivot de la hanche, dans le flanc (là où le corps est plein)
SPLAY = 30                              # pattes avant tournées vers l'avant, arrière vers l'arrière
# Segments d'une patte, de la hanche au bout : (os, longueur, épaisseur, pli en degrés par
# rapport au segment précédent). Pliés peu à peu, ils dessinent une arche arrondie, comme
# une racine : la patte sort du flanc, monte un peu, s'arrondit et redescend vers le sol.
# Épaisse près du corps, plus fine au bout.
SEGMENTS = [("leg1", 2.0, 2.5, 35), ("leg2", 1.0, 2.5, -35), ("leg3", 1.5, 2.0, -40),
            ("leg4", 5.3, 2.0, -38)]
FOOT = 1.5                              # bout brun foncé du dernier segment
OVERLAP = 0.5                           # chaque segment déborde de ses articulations : pas de trou au pli
ROOT_IN = 1.0                           # la patte s'enfonce dans le corps derrière la hanche
HIDE_BENDS = (-95, -50, -50, -50)       # pattes repliées sous le corps (il fait le mort)
DIE_BENDS = (-10, -60, -55, -50)        # pattes recroquevillées (sur le dos)

# Germes : de jeunes pousses, comme sur la planche. Une tige crème et, au bout, deux
# petites feuilles vert-jaune levées en V de part et d'autre (la grande plus haut).
# (x, z, hauteur de tige, épaisseur, sens de la grande feuille, penché vers (dx, dz) de
#  tant de degrés au repos). La petite feuille part à l'opposé de la grande.
SPROUTS = [
    (0.25, -1.25, 5.5, 1.5, "+x", (-0.3, -1.0), 6),
    (-2.0, 2.0, 3.0, 1.0, "-x", (-1.0, 1.0), 14),
    (2.5, 1.5, 3.5, 1.0, "+z", (1.0, 0.6), 11),
    (-2.5, -4.0, 4.0, 1.0, "-z", (-1.0, -0.8), 10),
    (2.0, -5.0, 2.5, 1.0, "+x", (0.8, -1.0), 13),
]
OPPOSITE = {"+x": "-x", "-x": "+x", "+z": "-z", "-z": "+z"}
# Feuilles : (longueur, levée au repos en degrés) ; 1 × 1 de section
LEAF_BIG, LEAF_SMALL = (2.0, 35), (1.5, 50)


def box(x0, y0, z0, x1, y1, z1):
    return (min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))


def grow(b, e):
    return (b[0] - e, b[1] - e, b[2] - e, b[3] + e, b[4] + e, b[5] + e)


def in_body(x, y, z):
    """Le voxel de centre (x, y, z) est-il dans le corps ? La fente des yeux est creusée
    dans l'avant arrondi : au-dessus, l'arcade ; au-dessous, le museau."""
    if z > Z1 and SLOT_Y0 <= y < BROW_Y0:
        return False
    dx = max(0.0, abs(x - CX) - (AX - ROUND))
    dy = max(0.0, abs(y - CY) - (AY - ROUND))
    dz = max(0.0, abs(z - CZ) - (AZ - ROUND))
    return dx * dx + dy * dy + dz * dz <= ROUND * ROUND


NX, NY, NZ = round(2 * AX / VOX), round(2 * AY / VOX), round(2 * AZ / VOX)
FILLED = [[[in_body(-AX + (i + 0.5) * VOX, Y0 + (j + 0.5) * VOX, Z0 + (k + 0.5) * VOX)
            for k in range(NZ)] for j in range(NY)] for i in range(NX)]


def body_boxes():
    """Voxels du corps fusionnés en boîtes disjointes (en x, puis z, puis y)."""
    used = [[[False] * NZ for _ in range(NY)] for _ in range(NX)]

    def free(i, j, k):
        return FILLED[i][j][k] and not used[i][j][k]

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
                while j1 + 1 < NY and all(free(a, j1 + 1, c) for a in range(i, i1 + 1)
                                          for c in range(k, k1 + 1)):
                    j1 += 1
                for a in range(i, i1 + 1):
                    for b in range(j, j1 + 1):
                        for c in range(k, k1 + 1):
                            used[a][b][c] = True
                out.append(box(-AX + i * VOX, Y0 + j * VOX, Z0 + k * VOX,
                               -AX + (i1 + 1) * VOX, Y0 + (j1 + 1) * VOX, Z0 + (k1 + 1) * VOX))
    return out


def surface(x0, x1, z0, z1):
    """Hauteur du dessus du corps sous l'empreinte [x0, x1] × [z0, z1] (la plus basse)."""
    low = Y1
    for i in range(NX):
        cx = -AX + (i + 0.5) * VOX
        if not x0 < cx < x1:
            continue
        for k in range(NZ):
            cz = Z0 + (k + 0.5) * VOX
            if not z0 < cz < z1:
                continue
            top = max((j for j in range(NY) if FILLED[i][j][k]), default=-1)
            low = min(low, Y0 + (top + 1) * VOX)
    return low


def leg_boxes(side, hz):
    """Au repos, la patte est droite, à l'horizontale vers l'extérieur ; les os la plient.
    Renvoie [(ensemble, boîte, n° du segment)]. Un segment sur deux est un rien plus
    épais : deux segments voisins ne partagent aucun plan (pas de scintillement)."""
    s, x, out = side, HIP_X, []
    last = len(SEGMENTS) - 1
    for i, (name, length, thick, _) in enumerate(SEGMENTS):
        w, e = thick / 2, EPS * (i % 2)
        x0 = x - (ROOT_IN if i == 0 else OVERLAP)
        x1 = x + length + (OVERLAP if i < last else -FOOT)
        out.append((name, grow(box(s * x0, HIP_Y - w, hz - w, s * x1, HIP_Y + w, hz + w), e), i))
        if i == last:
            out.append(("feet", grow(box(s * x1, HIP_Y - w, hz - w, s * (x + length), HIP_Y + w, hz + w),
                                     e + EPS), i))
        x += length
    return out


def sprout_base(x, z, t):
    return surface(x - t / 2, x + t / 2, z - t / 2, z + t / 2)


def leaf_box(x, top, z, way, length):
    """Feuille à plat au repos, du milieu du sommet de la tige vers `way` ; son os la lève."""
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


def sprout_boxes(x, z, h, t, big):
    """Tige crème plantée dans le dos bombé, deux petites feuilles au sommet."""
    base = sprout_base(x, z, t)
    top = base + h
    half = t / 2
    stalk = box(x - half, base - 0.5, z - half, x + half, top, z + half)
    return stalk, top, [leaf_box(x, top, z, big, LEAF_BIG[0]), leaf_box(x, top, z, OPPOSITE[big], LEAF_SMALL[0])]


BONE_OF = {}
SETS = {"body": [], "eyes": [], "leg1": [], "leg2": [], "leg3": [], "leg4": [], "feet": [],
        "stalks": [], "leaves": []}


def add(set_name, b, bone):
    SETS[set_name].append(b)
    BONE_OF[(set_name, b)] = bone


for b in body_boxes():
    add("body", b, "body")
for sgn in (1, -1):
    add("eyes", box(sgn * EYE_X0, EYE_Y0, Z1, sgn * EYE_X1, EYE_Y1, Z1 + 0.25), "body")
for suffix, side, _, hz in LEGS:
    for set_name, b, i in leg_boxes(side, hz):
        add(set_name, b, "%s_%s" % (SEGMENTS[i][0], suffix))
SPROUT_TOPS = []
for i, (x, z, h, t, big, _, _) in enumerate(SPROUTS):
    stalk, top, (big_leaf, small_leaf) = sprout_boxes(x, z, h, t, big)
    SPROUT_TOPS.append(top)
    add("stalks", stalk, "sprout%d" % (i + 1))
    add("leaves", big_leaf, "leaf%da" % (i + 1))
    add("leaves", small_leaf, "leaf%db" % (i + 1))

GERM = fry.Projected(SETS, ppu=PPU)

BONES = [("body", None, BODY_CENTER)]
for suffix, side, _, hz in LEGS:
    BONES.append(("hip_" + suffix, "body", (side * HIP_X, HIP_Y, hz)))
    parent, x = "hip_" + suffix, HIP_X
    for name, length, _, _ in SEGMENTS:
        BONES.append(("%s_%s" % (name, suffix), parent, (side * x, HIP_Y, hz)))
        parent, x = "%s_%s" % (name, suffix), x + length
for i, (x, z, _, t, _, _, _) in enumerate(SPROUTS):
    BONES.append(("sprout%d" % (i + 1), "body", (x, sprout_base(x, z, t), z)))
    BONES.append(("leaf%da" % (i + 1), "sprout%d" % (i + 1), (x, SPROUT_TOPS[i], z)))
    BONES.append(("leaf%db" % (i + 1), "sprout%d" % (i + 1), (x, SPROUT_TOPS[i], z)))

# Plages d'images, reprises dans src/mobs.lua : chaque boucle finit sur sa première pose ;
# hide et rise (sans boucle) finissent chacune sur la pose où l'autre commence.
ANIMS = {"stand": (0, 40), "walk": (50, 70), "run": (80, 92), "hide": (100, 112),
         "rise": (120, 132), "die": (140, 160)}
FRAMES = 161


# --- Poses ------------------------------------------------------------------------

def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def lift(side, angle):
    """Lève une cuisse (ou ouvre un tibia) de `angle` degrés, dans le plan de la patte."""
    return turn(-side * angle, "z")


def forward(side, angle):
    """Tourne une patte vers l'avant (vers +Z) de `angle` degrés autour de sa hanche."""
    return turn(side * angle, "y")


def leaf_lift(way, angle):
    """Lève une feuille couchée vers `way` de `angle` degrés (l'abaisse si négatif)."""
    if way in ("+x", "-x"):
        return turn(-angle if way == "+x" else angle, "z")
    return turn(angle if way == "+z" else -angle, "x")


def tilt(dx, dz, angle):
    """Penche un germe vers (dx, dz) de `angle` degrés (convention transposée d'Irrlicht)."""
    n = math.hypot(dx, dz) or 1.0
    h = math.radians(angle) / 2
    s = math.sin(h)
    return (math.cos(h), -s * dz / n, 0.0, s * dx / n)


HALF_W, HALF_H = X1, (Y1 - Y0) / 2


def lowest(phi):
    """Point le plus bas du corps roulé de phi autour de son centre (par rapport au centre)."""
    return -(HALF_W * abs(math.sin(phi)) + HALF_H * abs(math.cos(phi)))


def which(frame):
    for name, (start, end) in ANIMS.items():
        if start <= frame <= end:
            return name, (frame - start) / (end - start)
    return None, 0.0


def pose(bone, frame):
    """Debout : il respire, les germes ondulent, les pattes frémissent. Marche et course :
    pattes en diagonale (avant droite et arrière gauche ensemble), levées en avançant.
    hide : il se pose au sol et replie ses pattes sous lui, germes affaissés ; rise :
    l'inverse. die : il roule sur le dos, pattes recroquevillées en l'air."""
    anim, t = which(frame)
    ph = 2 * math.pi * t
    hide = smooth(t / 0.85) if anim == "hide" else 1 - smooth(t / 0.85) if anim == "rise" else 0.0
    dead = smooth(t / 0.7) if anim == "die" else 0.0
    gait = {"walk": (14, 18, 0.3), "run": (22, 26, 0.5)}.get(anim)

    if bone == "body":
        if anim == "stand":
            return (0, 0.2 * (1 - math.cos(ph)) / 2, 0), turn(0)
        if gait:
            return (0, gait[2] * (1 - math.cos(2 * ph)) / 2, 0), turn(-3 if anim == "run" else 0)
        if anim == "die":
            phi = math.pi * dead
            hop = 1.2 * math.sin(math.pi * min(1.0, t / 0.7))
            ground = -BODY_CENTER[1] - lowest(phi)        # décalage qui pose le corps au sol
            return (0, max(ground, -Y0 * dead) + hop, 0), turn(math.degrees(phi), "z")
        return (0, -Y0 * hide, 0), turn(0)

    if bone.startswith("sprout"):
        i = int(bone[6:]) - 1
        _, _, _, _, _, (dx, dz), lean = SPROUTS[i]
        amp = {"stand": 4, "walk": 7, "run": 11}.get(anim, 0)
        sway = amp * math.sin((2 if gait else 1) * ph + 1.7 * i)
        q = turn(sway, "x" if i % 2 else "z")
        droop = 45 * hide + 55 * dead
        return (0, 0, 0), qmul(tilt(dx, dz, lean + droop), q)

    if bone.startswith("leaf"):
        i, which_leaf = int(bone[4:-1]) - 1, bone[-1]
        big = SPROUTS[i][4]
        way, (_, up) = (big, LEAF_BIG) if which_leaf == "a" else (OPPOSITE[big], LEAF_SMALL)
        flutter = {"stand": 4, "walk": 8, "run": 12}.get(anim, 0) * math.sin(
            (2 if gait else 1) * ph + 2.3 * i + (0 if which_leaf == "a" else 1.6))
        droop = (up + 30) * hide + (up + 40) * dead        # feuilles rabattues
        return (0, 0, 0), leaf_lift(way, up + flutter - droop)

    part, suffix = bone.split("_")
    side, front = {"fr": (1, 1), "fl": (-1, 1), "br": (1, -1), "bl": (-1, -1)}[suffix]
    swing, raise_by, bend = 0.0, 0.0, 0.0
    if gait:
        p = ph + (0 if suffix in ("fr", "bl") else math.pi)
        swing = gait[0] * math.sin(p)
        raise_by = gait[1] * max(0.0, math.cos(p))
        bend = -0.5 * raise_by
    elif anim == "stand":
        raise_by = 1.5 * math.sin(ph + (0 if front > 0 else math.pi))
    if part == "hip":
        return (0, 0, 0), forward(side, front * SPLAY + swing)
    k = int(part[3:]) - 1
    a = SEGMENTS[k][3] + (raise_by if k == 0 else bend if k == len(SEGMENTS) - 1 else 0.0)
    a = lerp(a, HIDE_BENDS[k], hide)
    a = lerp(a, DIE_BENDS[k], dead)
    return (0, 0, 0), lift(side, a)


# --- Textures ---------------------------------------------------------------------

def texel(a, b):
    return math.floor(a * PPU + 1000), math.floor(b * PPU + 1000)


def skin(a, b, salt, lift_=0.0):
    """Peau de patate : plaques douces de trois tons, petites taches sombres d'un ou deux
    texels (les « yeux » de la patate), quelques points clairs."""
    ta, tb = texel(a, b)
    n = 0.7 * mottle(a, b, salt, 3.0) + 0.3 * _hash(ta, tb, salt + 1) + lift_
    col = SKIN_LIGHT if n > 0.62 else SKIN_DARK if n < 0.34 else SKIN
    if _hash(ta, tb, salt + 5) > 0.93 or _hash(ta - 1, tb, salt + 5) > 0.975:
        return SPOT
    if _hash(ta, tb, salt + 8) > 0.97:
        return SPECK
    return col


def body_shader(pic, a, b):
    if pic == "front" and abs(a) < FACE_X:
        if SLOT_Y0 <= b < BROW_Y0:
            return SLOT                                     # fente des yeux, dans l'ombre
        r = math.floor((SLOT_Y0 - b) * PPU)                 # rangées du museau, du haut
        ax = abs(a)
        if 1 <= r <= 3 and ax < 2.0:                        # bouche : 8 texels de large
            tooth = r <= 2 and 0.5 <= ax < 1.5
            return TOOTH if tooth else MOUTH
        if r == 4 and ax < 1.5:
            return MOUTH
    if pic == "bottom":
        if b > Z1:
            return SLOT                                     # dessous de l'arcade et du museau
        return mix(SKIN_DARK, EDGE, 0.35)
    # pas d'arête ombrée : les marches de l'arrondi suffisent, et le corps est fait de
    # tranches fines (chaque tranche aurait son liseré sombre)
    salt = {"front": 4, "back": 5, "side": 3, "top": 1}[pic]
    return skin(a, b, salt, 0.06 if pic == "top" else 0.0)


def eye_shader(pic, a, b):
    if pic != "front":
        return LIME_EDGE
    ax = abs(a)
    if b >= EYE_Y1 - 0.5 and EYE_X0 + 0.5 <= ax < EYE_X1 - 0.5:
        return LIME_HI                                      # reflet au milieu, en haut
    return LIME


def eye_off_shader(pic, a, b):
    return EYE_OFF if pic == "front" else EYE_OFF_EDGE


def root(fiber, ta, tb, salt):
    n = 0.55 * fiber + 0.45 * _hash(ta, tb, salt)
    if _hash(ta, tb, salt + 2) > 0.95:
        return ROOT_SPOT
    return ROOT_LIGHT if n > 0.7 else ROOT_DARK if n < 0.3 else ROOT_C


LEG_END = HIP_X + sum(seg[1] for seg in SEGMENTS)


def leg_shader(set_name, salt):
    """Racine : au repos la patte suit x, ses fibres font des rangées ; arêtes ombrées ; le
    dernier segment brunit à l'approche du bout."""
    def shader(pic, a, b):
        ta, tb = texel(a, b)
        col = root(_hash(tb, salt, 13), ta, tb, salt + 4)
        if set_name == "leg4" and pic != "side" and abs(a) > LEG_END - FOOT - 1.0:
            col = mix(col, TIP, 0.35)
        return bevel(col, edge_distance(GERM.sets[set_name], pic, a, b) * 0.5, ROOT_EDGE, 0.3)
    return shader


def feet_shader(pic, a, b):
    ta, tb = texel(a, b)
    if pic == "top":
        return TIP_LIGHT
    if pic == "bottom":
        return TIP_DARK
    return TIP_DARK if _hash(ta, tb, 29) > 0.7 else TIP_LIGHT if _hash(ta, tb, 31) > 0.85 else TIP


def stalk_shader(pic, a, b):
    ta, tb = texel(a, b)
    if pic in ("top", "bottom"):
        return STALK_SHADE
    if pic == "side":
        return STALK_DARK if _hash(ta, tb, 37) > 0.75 else STALK_SHADE
    return STALK_SHADE if _hash(ta, tb, 41) > 0.7 else STALK


def leaf_shader(pic, a, b):
    ta, tb = texel(a, b)
    if pic == "top":
        return LEAF if _hash(ta, tb, 43) > 0.7 else LEAF_LIGHT
    if pic == "bottom":
        return LEAF_DARK
    return LEAF_DARK if _hash(ta, tb, 47) > 0.75 else LEAF


def none(pic, a, b):
    return None


def shaders(layer):
    base = {"body": body_shader, "eyes": eye_shader, "feet": feet_shader, "stalks": none, "leaves": none}
    for k, (name, _, _, _) in enumerate(SEGMENTS):
        base[name] = leg_shader(name, 3 + 10 * k)
    if layer == "sprouts":
        return {k: none for k in base} | {"stalks": stalk_shader, "leaves": leaf_shader}
    if layer == "eyes_off":
        return {k: none for k in base} | {"eyes": eye_off_shader}
    return base


def main():
    models = os.path.join(ROOT, "models")
    os.makedirs(models, exist_ok=True)
    quads = GERM.quads(lambda name, b: BONE_OF[(name, b)])
    fry.write_b3d(os.path.join(models, "cavepatate_germinator.b3d"), quads, BONES, FRAMES, pose)
    for layer, suffix in (("base", ""), ("sprouts", "_sprouts"), ("eyes_off", "_eyes_off")):
        px = GERM.paint(shaders(layer))
        pixelart.png_write(os.path.join(ROOT, "textures", "cavepatate_germinator%s.png" % suffix),
                           GERM.tw, GERM.th, px)
    print("models/cavepatate_germinator.b3d, textures/cavepatate_germinator{,_sprouts,_eyes_off}.png"
          " (%d×%d)" % (GERM.tw, GERM.th))


if __name__ == "__main__":
    main()
