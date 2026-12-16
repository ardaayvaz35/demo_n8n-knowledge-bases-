"""
ANTİK ROMA — İmparatorluk Forumları ve Kolezyum (MS ~315) — Blender 3D rekonstrüksiyonu
=========================================================================================

Referans fotoğraf: Vittoriano (Capitolium yamacı) terasından gün batımında
Caesar Forumu, Curia ve uzakta Kolezyum'a bakış.  Bu betik aynı bakış açısını
günümüzdeki harabeler yerine, yapıların sağlam olduğu MS 4. yüzyıl başındaki
hâliyle prosedürel olarak yeniden kurar:

  * Caesar Forumu + Venus Genetrix Tapınağı (fotoğraftaki 3 sütun)
  * Augustus Forumu + Mars Ultor Tapınağı ve büyük yangın duvarı
  * Traianus Forumu, Traianus Sütunu ve Traianus Çarşısı
  * Nerva Forumu, Barış Tapınağı (Templum Pacis) bahçesi
  * Curia Iulia (bugünkü kilisenin yanı), Septimius Severus Takı
  * Forum Romanum tapınakları, Maxentius Bazilikası, Titus Takı
  * Venus ve Roma Tapınağı, Neron Kolosu, Meta Sudans, Constantinus Takı
  * Kolezyum (tam hâliyle, velarium direkleriyle), Ludus Magnus
  * Palatinus sarayları, Aqua Claudia su kemerleri, insula mahalleleri
  * Gün batımı gökyüzü, atmosfer pusu, sığırcık sürüsü (animasyonlu)

Kullanım
--------
  Blender arayüzünde:  Scripting sekmesi → bu dosyayı aç → Run Script
  Komut satırından:
      blender -b -P antik_roma_forum.py -- --render roma.png --samples 64
      blender -b -P antik_roma_forum.py -- --save roma.blend
      blender -b -P antik_roma_forum.py -- --animation kare_ --samples 32
  (pip ile kurulmuş `bpy` modülüyle `python antik_roma_forum.py --render ...`
   şeklinde de çalışır.)

Blender 4.2+ / 5.x ile test edilmiştir.  Birim: metre.  +Y = Kolezyum yönü.
"""

import argparse
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector

RNG = random.Random(753)  # Ab Urbe Condita
HAZE_DIST = 6500.0        # atmosfer pusu mesafesi (m)


# ---------------------------------------------------------------------------
#  Malzemeler
# ---------------------------------------------------------------------------
def _haze_mix(nt, shader_socket, haze_color, dist=HAZE_DIST, max_fac=0.97):
    """Kameraya uzaklığa bağlı atmosfer pusu (ucuz, hacimsiz)."""
    n = nt.nodes
    cam = n.new("ShaderNodeCameraData")
    div = n.new("ShaderNodeMath"); div.operation = "DIVIDE"
    div.inputs[1].default_value = -dist
    nt.links.new(cam.outputs["View Distance"], div.inputs[0])
    ex = n.new("ShaderNodeMath"); ex.operation = "EXPONENT"
    nt.links.new(div.outputs[0], ex.inputs[0])
    fac = n.new("ShaderNodeMath"); fac.operation = "SUBTRACT"
    fac.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs[0], fac.inputs[1])
    clamp = n.new("ShaderNodeMath"); clamp.operation = "MINIMUM"
    clamp.inputs[1].default_value = max_fac
    nt.links.new(fac.outputs[0], clamp.inputs[0])
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*haze_color, 1)
    em.inputs["Strength"].default_value = 1.0
    mix = n.new("ShaderNodeMixShader")
    nt.links.new(clamp.outputs[0], mix.inputs[0])
    nt.links.new(shader_socket, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    return mix.outputs[0]


HAZE = (0.66, 0.58, 0.60)


def make_mat(name, color, rough=0.7, var=0.15, scale=0.6, metallic=0.0,
             haze=True, haze_color=HAZE, dist=HAZE_DIST, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if var > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        c0 = tuple(max(0, c * (1 - var)) for c in color)
        c1 = tuple(min(1, c * (1 + var)) for c in color)
        ramp.color_ramp.elements[0].color = (*c0, 1)
        ramp.color_ramp.elements[1].color = (*c1, 1)
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].position = 0.7
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    sock = bsdf.outputs[0]
    if haze:
        sock = _haze_mix(nt, sock, haze_color, dist)
    nt.links.new(sock, out.inputs[0])
    return m


def build_materials():
    M = {}
    M["marble"] = make_mat("Mermer", (0.86, 0.83, 0.76), rough=0.35, var=0.06, scale=2)
    M["trav"] = make_mat("Traverten", (0.80, 0.72, 0.58), rough=0.8, var=0.12, scale=1.5)
    M["peperino"] = make_mat("Peperino_Tuf", (0.42, 0.41, 0.39), rough=0.9, var=0.12)
    M["brick"] = make_mat("Tugla", (0.58, 0.30, 0.19), rough=0.9, var=0.18, scale=3)
    M["stucco"] = make_mat("Siva_Krem", (0.85, 0.77, 0.62), rough=0.85, var=0.08)
    M["roof"] = make_mat("Kiremit", (0.58, 0.24, 0.12), rough=0.75, var=0.25, scale=4)
    M["roof_bronze"] = make_mat("Bronz_Cati", (0.30, 0.36, 0.30), rough=0.5, var=0.1,
                                metallic=0.6)
    M["gold"] = make_mat("Yaldiz", (0.95, 0.70, 0.30), rough=0.25, var=0.0, metallic=1.0)
    M["bronze"] = make_mat("Bronz", (0.55, 0.38, 0.20), rough=0.35, var=0.05, metallic=1.0)
    M["pave"] = make_mat("Doseme", (0.74, 0.71, 0.64), rough=0.6, var=0.08, scale=0.3)
    M["dark"] = make_mat("Golge_Ic", (0.035, 0.03, 0.028), rough=1.0, var=0.0)
    M["grass"] = make_mat("Cimen", (0.20, 0.28, 0.10), rough=1.0, var=0.3, scale=0.05)
    M["tree"] = make_mat("Agac", (0.06, 0.13, 0.05), rough=1.0, var=0.25, scale=1)
    M["trunk"] = make_mat("Govde", (0.25, 0.17, 0.11), rough=1.0, var=0.1)
    M["water"] = make_mat("Su", (0.25, 0.35, 0.40), rough=0.05, var=0.0)
    M["sand"] = make_mat("Arena_Kum", (0.80, 0.68, 0.48), rough=1.0, var=0.1)
    M["ground"] = make_mat("Toprak", (0.44, 0.39, 0.30), rough=1.0, var=0.3, scale=0.01)
    M["far"] = make_mat("Uzak_Daglar", (0.22, 0.22, 0.28), rough=1.0, var=0.1,
                        scale=0.0005, haze_color=(0.58, 0.55, 0.70), dist=26000,
                        )
    M["bird"] = make_mat("Kus", (0.02, 0.02, 0.02), rough=1.0, var=0.0, haze=False)
    # insula cephe renkleri (Roma okrası, pembe, krem, tuğla)
    M["walls"] = [
        make_mat("Insula_Okra", (0.78, 0.55, 0.30), var=0.12),
        make_mat("Insula_Pembe", (0.78, 0.52, 0.42), var=0.12),
        make_mat("Insula_Krem", (0.84, 0.76, 0.60), var=0.10),
        make_mat("Insula_Tugla", (0.55, 0.31, 0.21), var=0.15, scale=2),
        make_mat("Insula_Sari", (0.82, 0.66, 0.38), var=0.12),
    ]
    M["cloth"] = [
        make_mat("Toga_Beyaz", (0.85, 0.83, 0.78), var=0.0),
        make_mat("Tunik_Kirmizi", (0.55, 0.12, 0.08), var=0.0),
        make_mat("Tunik_Mavi", (0.15, 0.25, 0.45), var=0.0),
        make_mat("Tunik_Kahve", (0.40, 0.30, 0.18), var=0.0),
    ]
    return M


# ---------------------------------------------------------------------------
#  Geometri toplayıcı: her (grup, malzeme) için tek mesh (düz listeler → hızlı)
# ---------------------------------------------------------------------------
BATCH = {}
GROUP = ["Roma"]


class _Verts:
    def __init__(self, g):
        self.g = g

    def new(self, co):
        self.g.co.append(tuple(co))
        return len(self.g.co) - 1


class _Faces:
    def __init__(self, g):
        self.g = g

    def new(self, idx, smooth=False):
        self.g.fc.append(tuple(idx))
        self.g.sm.append(smooth)


class Geo:
    """bmesh benzeri minimal API: geo.verts.new(co) -> indeks, geo.faces.new(...)"""

    def __init__(self):
        self.co, self.fc, self.sm = [], [], []
        self.verts, self.faces = _Verts(self), _Faces(self)


def bm_for(mat):
    key = (GROUP[0], mat.name)
    if key not in BATCH:
        BATCH[key] = (Geo(), mat)
    return BATCH[key][0]


def T(x, y, z, rz=0.0, sx=1.0, sy=1.0, sz=1.0):
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z")
            @ Matrix.Diagonal((sx, sy, sz, 1.0)))


_CUBE_V = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5),
           (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]
_CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(mat, x, y, z0, sx, sy, sz, rz=0.0):
    """z0 = taban yüksekliği."""
    g = bm_for(mat)
    c, s = math.cos(rz), math.sin(rz)
    base = len(g.co)
    zc = z0 + sz / 2
    for vx, vy, vz in _CUBE_V:
        lx, ly = vx * sx, vy * sy
        g.co.append((x + c * lx - s * ly, y + s * lx + c * ly, zc + vz * sz))
    for f in _CUBE_F:
        g.fc.append(tuple(base + i for i in f))
        g.sm.append(False)


def cyl(mat, x, y, z0, r1, r2, h, seg=16, smooth=True, sy=1.0, rz=0.0):
    g = bm_for(mat)
    c, s = math.cos(rz), math.sin(rz)
    base = len(g.co)
    for z, r in ((z0, r1), (z0 + h, r2)):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            lx, ly = r * math.cos(a), r * math.sin(a) * sy
            g.co.append((x + c * lx - s * ly, y + s * lx + c * ly, z))
    for k in range(seg):
        j = (k + 1) % seg
        g.fc.append((base + k, base + j, base + seg + j, base + seg + k))
        g.sm.append(smooth)
    g.fc.append(tuple(base + k for k in reversed(range(seg))))
    g.sm.append(False)
    if r2 > 1e-4:
        g.fc.append(tuple(base + seg + k for k in range(seg)))
        g.sm.append(False)


def sphere(mat, x, y, z, rx, ry, rz, seg=10):
    g = bm_for(mat)
    rings = max(4, seg // 2)
    base = len(g.co)
    g.co.append((x, y, z - rz))
    for i in range(1, rings):
        th = math.pi * i / rings
        for k in range(seg):
            a = 2 * math.pi * k / seg
            g.co.append((x + rx * math.sin(th) * math.cos(a),
                         y + ry * math.sin(th) * math.sin(a), z - rz * math.cos(th)))
    top = len(g.co)
    g.co.append((x, y, z + rz))

    def V(i, k):
        return base + 1 + (i - 1) * seg + (k % seg)
    for k in range(seg):
        g.fc.append((base, V(1, k + 1), V(1, k)))
        g.fc.append((top, V(rings - 1, k), V(rings - 1, k + 1)))
        g.sm += [True, True]
        for i in range(1, rings - 1):
            g.fc.append((V(i, k), V(i, k + 1), V(i + 1, k + 1), V(i + 1, k)))
            g.sm.append(True)


def prism(mat, profile, length, M):
    """(x,z) profilini yerel Y ekseni boyunca uzatır (çatılar, alınlıklar)."""
    bm = bm_for(mat)
    a = [bm.verts.new(M @ Vector((px, -length / 2, pz))) for px, pz in profile]
    b = [bm.verts.new(M @ Vector((px, length / 2, pz))) for px, pz in profile]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))


def gable(mat, x, y, z0, w, l, h, rz=0.0):
    prism(mat, [(-w / 2, 0), (w / 2, 0), (0, h)], l, T(x, y, z0, rz))


def finalize():
    objs = {}
    for (group, _), (g, mat) in BATCH.items():
        coll = bpy.data.collections.get(group)
        if coll is None:
            coll = bpy.data.collections.new(group)
            bpy.context.scene.collection.children.link(coll)
        me = bpy.data.meshes.new(f"{group}_{mat.name}")
        me.from_pydata(g.co, [], g.fc)
        me.polygons.foreach_set("use_smooth", g.sm)
        me.update()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        coll.objects.link(ob)
        objs.setdefault(group, []).append(ob)
    BATCH.clear()
    return objs


# ---------------------------------------------------------------------------
#  Arazi: Roma'nın tepeleri
# ---------------------------------------------------------------------------
HILLS = [  # (cx, cy, yükseklik, sx, sy)  — süper-Gauss, düz tepeli
    (-40, -90, 28, 130, 75),     # Capitolium (kamera)
    (-430, -60, 40, 200, 160),   # Quirinalis
    (-680, 450, 45, 260, 260),   # Viminalis
    (-340, 760, 36, 170, 150),   # Oppius (Esquilinus)
    (20, 660, 9, 80, 60),        # Velia
    (265, 610, 40, 120, 190),    # Palatinus
    (190, 1270, 38, 260, 180),   # Caelius
    (690, 760, 45, 170, 230),    # Aventinus
    (-150, 1900, 30, 400, 300),
    (500, 2300, 35, 450, 350),
    (-900, 2600, 45, 500, 400),
]


def ground(x, y):
    h = 0.0
    for cx, cy, H, sx, sy in HILLS:
        r2 = ((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2
        if r2 < 9:
            h += H * math.exp(-r2 * r2)
    return h


def build_terrain(M):
    bm = bm_for(M["ground"])
    nu, nv = 170, 170
    grid = []
    for j in range(nv):
        v = j / (nv - 1)
        y = -400 + 7400 * v ** 2.2
        row = []
        for i in range(nu):
            u = i / (nu - 1) * 2 - 1
            x = 5000 * math.copysign(abs(u) ** 2.2, u)
            row.append(bm.verts.new((x, y, ground(x, y) - 0.3)))
        grid.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    # uzak ova
    box(M["ground"], 0, 20000, -1, 80000, 26000, 0.7)
    # Alban Tepeleri (Colli Albani) ve Sabina dağları
    bmf = bm_for(M["far"])
    rng = random.Random(4)
    for (y0, x0, x1, hmax) in [(24000, -30000, 30000, 900), (30000, -45000, -6000, 1200)]:
        n = 140
        prof = []
        ph = [rng.uniform(0, 6.28) for _ in range(4)]
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            env = math.sin(math.pi * t) ** 0.8
            hh = hmax * env * (0.65 + 0.2 * math.sin(7 * t + ph[0])
                               + 0.1 * math.sin(19 * t + ph[1])
                               + 0.05 * math.sin(41 * t + ph[2]))
            prof.append((x, hh))
        bot = [bmf.verts.new((x, y0, -2)) for x, _ in prof]
        top = [bmf.verts.new((x, y0 + 3000, h)) for x, h in prof]
        for i in range(n):
            bmf.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))


# ---------------------------------------------------------------------------
#  Mimari yapı taşları
# ---------------------------------------------------------------------------
def column(mat, x, y, z0, H, D):
    box(mat, x, y, z0, 1.35 * D, 1.35 * D, 0.035 * H)
    cyl(mat, x, y, z0 + 0.035 * H, 0.62 * D, 0.55 * D, 0.04 * H, seg=12)
    cyl(mat, x, y, z0 + 0.075 * H, 0.50 * D, 0.43 * D, 0.82 * H, seg=14)
    cyl(mat, x, y, z0 + 0.895 * H, 0.43 * D, 0.66 * D, 0.075 * H, seg=12, smooth=False)
    box(mat, x, y, z0 + 0.97 * H, 1.4 * D, 1.4 * D, 0.03 * H)


def statue(mat, x, y, z0, h, cloth=False):
    cyl(mat, x, y, z0, 0.16 * h, 0.12 * h, 0.82 * h, seg=8)
    sphere(mat, x, y, z0 + 0.9 * h, 0.08 * h, 0.08 * h, 0.1 * h, seg=8)


def W(cx, cy, rot, lx, ly):
    c, s = math.cos(rot), math.sin(rot)
    return cx + c * lx - s * ly, cy + s * lx + c * ly


def temple(M, cx, cy, w, l, H, nfront, rot=0.0, kind="peripteral", podium=3.5,
           col="marble", cella="marble", roof="roof", z0=None, statues=True,
           steps=True):
    """Yerel +Y = cephe yönü.  kind: peripteral | sine_postico | prostyle."""
    if z0 is None:
        z0 = ground(cx, cy)
    cm, clm, rm = M[col], M[cella], M[roof]
    box(clm if cella != "marble" else M["trav"], cx, cy, z0, w, l, podium, rot)
    zt = z0 + podium
    D = min(H / 9.5, (w - 2) / (nfront * 1.9))
    sp = (w - 2 * D) / (nfront - 1)
    xs = [-w / 2 + D + i * sp for i in range(nfront)]
    yf = l / 2 - D
    pos = [(x, yf) for x in xs] + [(x, yf - sp) for x in xs[:1] + xs[-1:]]
    if kind in ("peripteral", "sine_postico"):
        y = yf - 2 * sp
        while y > -l / 2 + D * 0.9:
            pos += [(xs[0], y), (xs[-1], y)]
            y -= sp
        if kind == "peripteral":
            pos += [(x, -l / 2 + D) for x in xs[1:-1]]
        cw = w - 2 * sp
        cy0, cy1 = (-l / 2 + sp if kind == "peripteral" else -l / 2), yf - 2 * sp
    else:
        cw = w - 0.5
        cy0, cy1 = -l / 2, yf - 2 * sp
    for lx, ly in pos:
        px, py = W(cx, cy, rot, lx, ly)
        column(cm, px, py, zt, H, D)
    mx, my = W(cx, cy, rot, 0, (cy0 + cy1) / 2)
    box(clm, mx, my, zt, cw, cy1 - cy0, H, rot)
    # arşitrav/friz/korniş
    ent = 0.22 * H
    box(cm, cx, cy, zt + H, w, l, ent * 0.7, rot)
    box(cm, cx, cy, zt + H + ent * 0.7, w + 0.6, l + 0.6, ent * 0.3, rot)
    zr = zt + H + ent
    rh = w * 0.2
    gable(rm, cx, cy, zr, w + 1.0, l + 1.0, rh, rot)
    for side in (1, -1):
        px, py = W(cx, cy, rot, 0, side * (l / 2 - 0.15))
        prism(cm, [(-w / 2, 0), (w / 2, 0), (0, rh - 0.25)], 0.5, T(px, py, zr, rot))
    if statues:
        gm = M["gold"]
        for side in (1, -1):
            px, py = W(cx, cy, rot, 0, side * (l / 2 + 0.2))
            statue(gm, px, py, zr + rh, H * 0.16)
            for sx in (-1, 1):
                px, py = W(cx, cy, rot, sx * w / 2, side * (l / 2 + 0.2))
                statue(gm, px, py, zr, H * 0.13)
    if steps:
        n = max(3, int(podium / 0.35))
        for k in range(n):
            px, py = W(cx, cy, rot, 0, l / 2 + 0.38 * (k + 0.5))
            box(M["marble"], px, py, z0, w * 0.75, 0.4, podium * (1 - k / n), rot)


def portico(M, x0, y0, x1, y1, H, depth, side=1, z0=None, double=False,
            col="marble", wall="stucco", wall_h=None):
    """Sütunlu galeri; arkada duvar, eğimli kiremit çatı."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    rot = math.atan2(dy, dx) - math.pi / 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if z0 is None:
        z0 = ground(cx, cy)
    D = H / 9.5
    n = max(2, int(L / (D * 4.2)))
    rows = [0.0] + ([depth * 0.5 * side] if double else [])
    for lxr in rows:
        for i in range(n + 1):
            ly = -L / 2 + L * i / n
            px, py = W(cx, cy, rot, lxr, ly)
            column(M[col], px, py, z0, H, D)
    # stilobat
    px, py = W(cx, cy, rot, side * depth / 2, 0)
    box(M["marble"], px, py, z0 - 0.6, depth + 2 * D, L + 2 * D, 0.6, rot)
    # arşitrav
    for lxr in rows:
        px, py = W(cx, cy, rot, lxr, 0)
        box(M[col], px, py, z0 + H, D * 1.4, L + D * 1.4, H * 0.18, rot)
    wh = wall_h or H * 1.35
    px, py = W(cx, cy, rot, side * depth, 0)
    box(M[wall], px, py, z0, 1.2, L + D * 1.4, wh, rot)
    # tek eğimli çatı
    zt = z0 + H * 1.18
    prism(M["roof"], [(-side * D, 0), (side * (depth + 0.6), 0),
                      (side * (depth + 0.6), wh - H * 1.18 + 0.4)],
          L + D * 2, T(cx, cy, zt, rot))


def arch_wall(M, x0, y0, x1, y1, z0, tiers, bay=6.0, mat="brick", thick=3.0,
              attic=0.0):
    """Kemerli cephe: payeler + kemer üstü bantlar + karanlık iç."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    n = max(1, int(round(L / bay)))
    b = L / n
    nx, ny = -dy / L, dx / L
    m = M[mat]
    z = z0
    for th in tiers:
        for i in range(n + 1):
            t = i / n
            box(m, x0 + dx * t, y0 + dy * t, z, b * 0.36, thick, th, ang)
        for i in range(n):
            t = (i + 0.5) / n
            box(m, x0 + dx * t, y0 + dy * t, z + th * 0.70, b, thick, th * 0.30, ang)
        box(m, x0 + dx * 0.5, y0 + dy * 0.5, z + th - 0.5, L + 1, thick + 0.6, 0.5, ang)
        z += th
    cx, cy = x0 + dx * 0.5 - nx * thick, y0 + dy * 0.5 - ny * thick
    box(M["dark"], cx, cy, z0, L, 1.0, z - z0, ang)
    if attic:
        box(m, x0 + dx * 0.5, y0 + dy * 0.5, z, L + 1, thick, attic, ang)
        z += attic
    return z


def triumphal_arch(M, cx, cy, rot, w, d, h, triple=True, mat="marble"):
    z0 = ground(cx, cy)
    m = M[mat]
    if triple:
        piers = [(-w / 2 + w * 0.09, w * 0.18), (-w * 0.17, w * 0.1),
                 (w * 0.17, w * 0.1), (w / 2 - w * 0.09, w * 0.18)]
        oh = h * 0.58
    else:
        piers = [(-w / 2 + w * 0.17, w * 0.34), (w / 2 - w * 0.17, w * 0.34)]
        oh = h * 0.62
    for lx, pw in piers:
        px, py = W(cx, cy, rot, lx, 0)
        box(m, px, py, z0, pw, d, oh, rot)
        for s in (-1, 1):
            qx, qy = W(cx, cy, rot, lx, s * (d / 2 + 0.6))
            column(m, qx, qy, z0 + 3, oh - 3, 1.1)
    box(m, cx, cy, z0 + oh, w, d, h * 0.14, rot)
    box(m, cx, cy, z0 + oh + h * 0.14, w + 0.8, d + 0.8, h * 0.04, rot)
    box(m, cx, cy, z0 + oh + h * 0.18, w * 0.98, d, h - oh - h * 0.18, rot)
    if triple:
        for lx in (-w / 2 + w * 0.09 + w * 0.16, w / 2 - w * 0.09 - w * 0.16):
            px, py = W(cx, cy, rot, lx, 0)
            box(m, px, py, z0 + h * 0.36, w * 0.06, d, oh - h * 0.36, rot)
    # quadriga (dört atlı araba heykeli)
    g = M["bronze"]
    zt = z0 + h
    for k in range(4):
        px, py = W(cx, cy, rot, (k - 1.5) * 1.2, 0.5)
        box(g, px, py, zt + 1.0, 0.5, 2.4, 1.2, rot)
        box(g, px, py, zt, 0.4, 0.4, 1.0, rot)
    px, py = W(cx, cy, rot, 0, -1.5)
    box(g, px, py, zt, 3.0, 1.6, 1.4, rot)
    statue(M["gold"], px, py, zt + 1.3, 2.6)


def pine(M, x, y, h=None):
    z0 = ground(x, y)
    h = h or RNG.uniform(11, 17)
    cyl(M["trunk"], x, y, z0, 0.35, 0.25, h, seg=6)
    r = h * RNG.uniform(0.38, 0.5)
    sphere(M["tree"], x, y, z0 + h, r, r * RNG.uniform(0.85, 1.0), h * 0.16, seg=10)


def cypress(M, x, y, h=None):
    z0 = ground(x, y)
    h = h or RNG.uniform(9, 16)
    sphere(M["tree"], x, y, z0 + h * 0.48, h * 0.1, h * 0.1, h * 0.52, seg=8)


def people(M, x0, x1, y0, y1, n):
    for _ in range(n):
        x, y = RNG.uniform(x0, x1), RNG.uniform(y0, y1)
        z = ground(x, y)
        m = RNG.choice(M["cloth"])
        cyl(m, x, y, z, 0.28, 0.18, 1.45, seg=6, smooth=False)
        sphere(M["cloth"][0] if m is not M["cloth"][0] else M["cloth"][3],
               x, y, z + 1.6, 0.13, 0.13, 0.15, seg=6)


# ---------------------------------------------------------------------------
#  Anıtlar
# ---------------------------------------------------------------------------
def forum_of_caesar(M):
    # meydan: x -50..5, y 35..200 (uzun eksen kamera yönünde)
    box(M["pave"], -22, 118, -0.2, 58, 170, 0.25)
    temple(M, -22, 50, 30, 46, 15.0, 8, rot=0.0, kind="sine_postico", podium=5.0)
    portico(M, -48, 78, -48, 200, 10, 12, side=-1, double=True)
    portico(M, 3, 78, 3, 200, 10, 12, side=1, double=True)
    # dükkânlar (tabernae) — fotoğraftaki tuğla kalıntıları
    arch_wall(M, 17, 80, 17, 200, -5, [5, 6], bay=5.5, thick=2.0)
    box(M["roof"], 22, 140, 6, 10, 120, 0.6)
    # Caesar'ın atlı heykeli
    box(M["marble"], -22, 120, 0, 4, 7, 3.0)
    statue(M["gold"], -22, 120, 3.0, 4.0)
    box(M["bronze"], -22, 120, 3.0, 1.2, 3.0, 2.0)
    people(M, -40, 0, 85, 195, 160)


def forum_of_augustus(M):
    box(M["pave"], -110, 105, -0.2, 90, 150, 0.25)
    temple(M, -112, 150, 38, 50, 17.7, 8, rot=math.pi, kind="sine_postico", podium=3.5)
    portico(M, -152, 40, -152, 140, 11, 14, side=-1, double=True)
    portico(M, -66, 40, -66, 140, 11, 14, side=1, double=True)
    # büyük yangın duvarı (peperino)
    box(M["peperino"], -172, 100, 0, 3.5, 200, 33)
    box(M["peperino"], -110, 196, 0, 128, 3.5, 33)
    # exedralar
    for sx in (-1, 1):  # yarım daire eksedralar (heykel nişli)
        ex = -110 + sx * 46
        for i in range(14):
            a = (i + 0.5) / 14 * math.pi - math.pi / 2
            px, py = ex + sx * 20 * math.cos(a), 110 + 20 * math.sin(a)
            box(M["peperino"], px, py, 0, 4.6, 2.0, 15, a + math.pi / 2)
            box(M["roof"], ex + sx * 16 * math.cos(a), 110 + 16 * math.sin(a), 13, 3.8, 8,
                0.6, a + math.pi / 2)
            if i % 2:
                statue(M["marble"], ex + sx * 18.6 * math.cos(a), 110 + 18.6 * math.sin(a),
                       3, 2.6)
    statue(M["gold"], -110, 80, 3, 5)
    box(M["marble"], -110, 80, 0, 4, 6, 3)
    people(M, -145, -75, 45, 135, 90)


def forum_of_trajan(M):
    box(M["pave"], -260, -60, -0.2, 160, 220, 0.25)
    # Basilica Ulpia
    box(M["marble"], -260, 30, 0, 160, 50, 22)
    gable(M["roof_bronze"], -260, 30, 22, 55, 160, 9, rz=math.pi / 2)
    for i in range(18):
        column(M["marble"], -335 + i * 8.8, 3, 0, 12, 1.3)
    # Traianus Sütunu
    zc = 0
    box(M["marble"], -260, 75, zc, 6, 6, 6)
    for k in range(18):
        cyl(M["marble"], -260, 75, zc + 6 + k * 1.65, 1.85 - k * 0.012,
            1.83 - k * 0.012, 1.66, seg=16)
    cyl(M["marble"], -260, 75, zc + 35.7, 2.4, 2.4, 1.0, seg=16)
    statue(M["gold"], -260, 75, zc + 36.7, 5)
    # Traianus Çarşısı (yarım daire, katmanlı)
    for k, (r, z, h) in enumerate([(70, 0, 12), (85, 10, 12), (100, 20, 10)]):
        n = 18
        for i in range(n):
            a0 = math.pi * (0.55 + 0.9 * i / n)
            x = -230 + r * math.cos(a0) * -1
            y = 130 + r * math.sin(a0) * 0.6
            box(M["brick"], x, y, z, 2 * math.pi * r / n / 2 * 0.95, 9, h, a0 + math.pi / 2)
            box(M["roof"], x, y, z + h, 2 * math.pi * r / n / 2, 10, 0.6, a0 + math.pi / 2)


def forum_of_nerva(M):
    box(M["pave"], -40, 265, -0.2, 40, 130, 0.25)
    temple(M, -40, 318, 22, 30, 15, 6, rot=math.pi, kind="prostyle", podium=4)
    for sx in (-1, 1):
        box(M["peperino"], -40 + sx * 21, 260, 0, 2.5, 120, 16)
        for i in range(12):
            column(M["marble"], -40 + sx * 18.5, 210 + i * 9, 0, 12, 1.2)
    people(M, -52, -28, 205, 300, 30)


def templum_pacis(M):
    box(M["pave"], -90, 390, -0.2, 120, 150, 0.25)
    box(M["grass"], -90, 380, 0.05, 80, 100, 0.2)
    for i in range(6):  # su kanalları ve gül tarhları
        box(M["water"], -122 + i * 13, 380, 0.25, 2.0, 90, 0.1)
        for j in range(9):
            cypress(M, -115 + i * 13, 340 + j * 10, 6)
    for x in (-150, -30):
        portico(M, x, 318, x, 452, 12, 10, side=-1 if x < -90 else 1)
    portico(M, -150, 318, -30, 318, 12, 10, side=-1)
    box(M["stucco"], -90, 462, 0, 120, 20, 20)
    gable(M["roof"], -90, 462, 20, 22, 120, 5, rz=math.pi / 2)
    temple(M, -90, 450, 34, 12, 16, 6, rot=math.pi, kind="prostyle", podium=1.5,
           steps=False)


def roman_forum(M):
    # Curia Iulia (bugünkü Santi Luca e Martina kilisesinin hemen yanı)
    z = ground(48, 175)
    rot = 0.35
    box(M["brick"], 48, 175, z, 27, 18, 21, rot)
    box(M["stucco"], 48, 175, z, 27.3, 17.6, 15, rot)
    box(M["marble"], 48, 175, z + 21, 28, 19, 1.2, rot)
    gable(M["roof_bronze"], 48, 175, z + 22.2, 28, 19, 6, rot + math.pi / 2)
    px, py = W(48, 175, rot, 0, -9.3)
    for i in range(4):
        box(M["dark"], *W(48, 175, rot, -8 + i * 5.3, -9.05), z + 14, 1.6, 0.4, 3, rot)
    box(M["bronze"], px, py, z, 3.2, 0.5, 6.5, rot)
    # Secretarium Senatus (kilisenin yeri)
    box(M["brick"], 80, 165, z, 30, 26, 14, 0.35)
    gable(M["roof"], 80, 165, z + 14, 26, 30, 6, 0.35)
    # Septimius Severus Takı
    triumphal_arch(M, 92, 135, 0.35 + math.pi / 2, 23, 11, 21)
    # Forum meydanı
    box(M["pave"], 125, 270, -0.25, 160, 330, 0.25, rz=0.15)
    box(M["marble"], 105, 205, 0, 24, 12, 3.5, 0.15)  # Rostra
    for i in range(7):  # onur sütunları
        x, y = 140 + i * 3, 215 + i * 18
        cyl(M["marble"], x, y, 0, 0.9, 0.8, 12, seg=10)
        statue(M["gold"], x, y, 12, 3)
    # Basilica Aemilia (sol uzun kenar)
    box(M["marble"], 75, 270, 0, 30, 100, 20, 0.15)
    arch_wall(M, 92, 222, 77, 318, 0, [10, 8], bay=6, mat="marble", thick=2)
    gable(M["roof"], 75, 270, 20, 31, 101, 8, 0.15)
    # Basilica Iulia (sağ uzun kenar)
    box(M["marble"], 180, 275, 0, 45, 100, 18, 0.15)
    arch_wall(M, 157, 231, 142, 328, 0, [10, 8], bay=6, mat="marble", thick=2)
    gable(M["roof"], 180, 275, 18, 46, 101, 8, 0.15)
    # tapınaklar
    temple(M, 122, 360, 26, 30, 13, 6, rot=math.pi + 0.15, kind="prostyle", podium=3.5)  # Divus Iulius
    temple(M, 175, 385, 28, 42, 14.8, 8, rot=math.pi + 0.15, kind="peripteral", podium=7)  # Castor
    temple(M, 92, 380, 20, 34, 17, 6, rot=-math.pi / 2 + 0.15, kind="prostyle",
           podium=5)  # Antoninus ve Faustina
    temple(M, 165, 168, 22, 40, 13, 6, rot=math.pi / 2 + 0.6, kind="prostyle", podium=8)  # Saturnus
    # Vesta (yuvarlak)
    z = ground(140, 420)
    cyl(M["marble"], 140, 420, z, 8, 8, 3, seg=24, smooth=False)
    for i in range(20):
        a = 2 * math.pi * i / 20
        column(M["marble"], 140 + 7 * math.cos(a), 420 + 7 * math.sin(a), z + 3, 9, 0.7)
    cyl(M["stucco"], 140, 420, z + 3, 5.5, 5.5, 9, seg=24)
    cyl(M["marble"], 140, 420, z + 12, 7.6, 7.6, 1.5, seg=24, smooth=False)
    cyl(M["roof_bronze"], 140, 420, z + 13.5, 7.8, 0.8, 4.5, seg=24)
    # Via Sacra
    box(M["pave"], 85, 455, 0, 9, 160, 0.3, 0.1)
    # Titus Takı
    triumphal_arch(M, 95, 545, 0.1, 13.5, 4.8, 15.4, triple=False)
    people(M, 100, 150, 190, 330, 220)
    people(M, 78, 92, 390, 530, 60)


def basilica_maxentius(M):
    cx, cy, rot = 60, 515, 0.12
    z = ground(cx, cy)
    box(M["brick"], cx, cy, z, 100, 65, 25, rot)
    box(M["brick"], cx, cy, z + 25, 80, 30, 14, rot)  # orta nef (clerestory)
    gable(M["roof_bronze"], cx, cy, z + 39, 32, 82, 6, rot + math.pi / 2)
    gable(M["roof_bronze"], cx, cy, z + 25, 66, 101, 4, rot + math.pi / 2)
    # Forum'a bakan devasa kemerli cephe (3 apsis)
    p0 = W(cx, cy, rot, -50, -33)
    p1 = W(cx, cy, rot, 50, -33)
    arch_wall(M, *p0, *p1, z, [24], bay=33, mat="brick", thick=4)
    for i in range(8):  # pencereler
        px, py = W(cx, cy, rot, -35 + i * 10, -15.2)
        box(M["dark"], px, py, z + 29, 4, 0.4, 7, rot)


def venus_and_roma(M):
    cx, cy = 85, 690
    z = ground(cx, cy) - 0.5
    box(M["trav"], cx, cy, z - 4, 110, 160, 4.5)
    box(M["pave"], cx, cy, z + 0.4, 108, 158, 0.2)
    for sx in (-1, 1):
        portico(M, cx + sx * 52, cy - 75, cx + sx * 52, cy + 75, 11, 8, side=sx,
                z0=z + 0.5, col="peperino", wall="peperino")
    temple(M, cx, cy, 52, 110, 20, 10, rot=0, kind="peripteral", podium=2.5,
           z0=z + 0.5, roof="roof_bronze")
    people(M, cx - 45, cx + 45, cy - 75, cy - 58, 40)


def colosseum(M, cx=25, cy=865, a=94.0, b=78.0):
    z0 = ground(cx, cy)
    tr, dk = M["trav"], M["dark"]
    box(M["trav"], cx, cy, z0 - 0.2, 2 * a + 40, 2 * b + 40, 0.3)
    N = 80
    tiers = [10.5, 11.6, 11.6]
    ztier = [z0, z0 + 10.5, z0 + 22.1]
    zat = z0 + 33.7

    def P(t, da=0.0):
        return cx + (a + da) * math.cos(t), cy + (b + da) * math.sin(t)

    def ang(t):
        return math.atan2(b * math.cos(t), -a * math.sin(t))

    def normal(t):
        nx, ny = b * math.cos(t), a * math.sin(t)
        L = math.hypot(nx, ny)
        return nx / L, ny / L

    dt = 2 * math.pi / N
    for i in range(N):
        t = i * dt
        tm = t + dt / 2
        x0, y0 = P(t)
        x1, y1 = P(t + dt)
        bay = math.hypot(x1 - x0, y1 - y0)
        px, py = P(t)
        mx, my = P(tm)
        nx, ny = normal(t)
        for k, th in enumerate(tiers):
            zb = ztier[k]
            box(tr, px, py, zb, bay * 0.36, 2.4, th, ang(t))
            # yarım sütun (Dor / İyon / Korint)
            cyl(tr, px + nx * 1.2, py + ny * 1.2, zb + 0.6, 0.55, 0.5, th - 1.6, seg=8)
            box(tr, mx, my, zb + th * 0.66, bay + 0.05, 2.4, th * 0.34, ang(tm))
            box(tr, mx + normal(tm)[0] * 0.3, my + normal(tm)[1] * 0.3,
                zb + th - 0.7, bay + 0.1, 3.0, 0.7, ang(tm))
            if k > 0:  # kemer içi heykeller
                statue(M["marble"], mx, my, zb + 0.3, 2.6)
        # attika
        box(tr, mx, my, zat, bay + 0.06, 2.4, 12.3, ang(tm))
        nmx, nmy = normal(tm)
        if i % 2 == 0:
            box(dk, mx + nmx * 1.15, my + nmy * 1.15, zat + 4.5, 1.6, 0.2, 2.2, ang(tm))
        else:
            box(M["bronze"], mx + nmx * 1.2, my + nmy * 1.2, zat + 3.5, 2.6, 0.2, 3.5, ang(tm))
        cyl(tr, px + nx * 1.2, py + ny * 1.2, zat + 0.5, 0.5, 0.45, 11, seg=6)
        # velarium direkleri
        cyl(M["trunk"], px + nx * 1.6, py + ny * 1.6, zat + 9, 0.2, 0.15, 10, seg=5,
            smooth=False)
        # iç karanlık galeri duvarı
        ix, iy = P(tm, -5.0)
        box(dk, ix, iy, z0, bay * 0.93, 1.0, 33.7, ang(tm))
    # oturma basamakları (cavea) — halka yüzeyler
    rings = [(-3, 46), (-8, 41), (-12, 39), (-30, 28), (-32, 25), (-46, 13),
             (-50, 8), (-52.5, 4.2), (-52.5, 0.5)]
    mats = [M["trav"], M["stucco"], M["marble"], M["marble"], M["marble"],
            M["marble"], M["marble"], M["marble"]]
    Nr = 120
    for r in range(len(rings) - 1):
        bm = bm_for(mats[r])
        (da0, z_0), (da1, z_1) = rings[r], rings[r + 1]
        v0 = [bm.verts.new((cx + (a + da0) * math.cos(2 * math.pi * k / Nr),
                            cy + (b + da0) * math.sin(2 * math.pi * k / Nr), z0 + z_0))
              for k in range(Nr)]
        v1 = [bm.verts.new((cx + (a + da1) * math.cos(2 * math.pi * k / Nr),
                            cy + (b + da1) * math.sin(2 * math.pi * k / Nr), z0 + z_1))
              for k in range(Nr)]
        for k in range(Nr):
            j = (k + 1) % Nr
            bm.faces.new((v0[k], v0[j], v1[j], v1[k]))
    # arena
    bm = bm_for(M["sand"])
    ctr = bm.verts.new((cx, cy, z0 + 0.5))
    ring = [bm.verts.new((cx + 41.5 * math.cos(2 * math.pi * k / Nr),
                          cy + 24 * math.sin(2 * math.pi * k / Nr), z0 + 0.5))
            for k in range(Nr)]
    for k in range(Nr):
        bm.faces.new((ctr, ring[k], ring[(k + 1) % Nr]))
    # seyirciler: üst kademelerde renkli noktalar
    for _ in range(900):
        t = RNG.uniform(0, 2 * math.pi)
        d = RNG.uniform(-44, -10)
        zz = 46 + (d + 3) * (46 - 4.2) / 49.5
        x, y = P(t, d)
        box(RNG.choice(M["cloth"]), x, y, z0 + zz, 0.9, 0.9, 1.2)


def colosseum_valley(M):
    # Neron Kolosu (Sol Invictus olarak)
    x, y = -55, 760
    z = ground(x, y)
    box(M["marble"], x, y, z, 15, 10, 7)
    g = M["bronze"]
    cyl(g, x, y, z + 7, 2.2, 1.9, 22, seg=12)
    cyl(g, x, y, z + 29, 1.9, 2.6, 5, seg=12)
    sphere(g, x, y, z + 36, 1.7, 1.7, 2.0)
    for k in range(7):
        a = -0.9 + k * 0.3
        cyl(M["gold"], x + 1.8 * math.sin(a), y, z + 37 + 1.8 * math.cos(a), 0.25, 0.02,
            2.2, seg=4, smooth=False)
    cyl(g, x + 3, y, z + 30, 0.4, 0.4, 9, seg=6)
    cyl(g, x - 3.4, y, z + 10, 0.3, 0.3, 24, seg=6)
    # Meta Sudans çeşmesi
    x, y = 0, 790
    z = ground(x, y)
    cyl(M["water"], x, y, z, 12, 12, 0.8, seg=24, smooth=False)
    cyl(M["brick"], x, y, z + 0.8, 7, 1.6, 17, seg=16)
    sphere(M["bronze"], x, y, z + 18, 1.3, 1.3, 1.3)
    # Constantinus Takı
    triumphal_arch(M, 125, 800, math.pi / 2 - 0.2, 25.9, 7.4, 21)
    # Ludus Magnus (gladyatör okulu)
    x, y = -165, 890
    z = ground(x, y)
    for i in range(32):
        t = 2 * math.pi * i / 32
        box(M["trav"], x + 32 * math.cos(t), y + 22 * math.sin(t), z, 6.5, 2, 6,
            math.atan2(22 * math.cos(t), -32 * math.sin(t)))
    box(M["brick"], x, y - 38, z, 90, 12, 12)
    box(M["brick"], x, y + 38, z, 90, 12, 12)
    box(M["sand"], x, y, z, 56, 36, 0.4)
    people(M, -60, 110, 770, 790, 80)


def palatine(M):
    top = 40
    # Forum'a bakan alt yapı kemerleri (Domus Tiberiana)
    arch_wall(M, 170, 430, 158, 560, 0, [10, 10, 10, 10], bay=7, mat="brick", thick=4)
    arch_wall(M, 158, 560, 175, 640, 0, [10, 10, 10, 10], bay=7, mat="brick", thick=4)
    box(M["brick"], 205, 500, 30, 60, 140, 18)
    gable(M["roof"], 205, 500, 48, 60, 140, 8)
    # Domus Flavia / Augustana
    for (x, y, sx, sy, h) in [(250, 560, 70, 110, 26), (300, 650, 90, 80, 22),
                              (230, 690, 50, 60, 18), (330, 520, 60, 70, 30)]:
        z = ground(x, y)
        box(M["brick"], x, y, z, sx, sy, h)
        box(M["stucco"], x - sx / 2 - 0.3, y, z, 0.6, sy, h * 0.8)
        gable(M["roof"], x, y, z + h, sx, sy + 1, 7)
        for i in range(int(sy / 6)):
            column(M["marble"], x - sx / 2 - 4, y - sy / 2 + 3 + i * 6, z, 9, 0.9)
        box(M["marble"], x - sx / 2 - 4, y, z + 9, 2, sy, 1.5)
    # Septizodium cephesi gibi kolonlu cephe
    temple(M, 215, 610, 24, 28, 12, 6, rot=math.pi / 2, kind="prostyle", podium=3)
    for _ in range(40):
        pine(M, RNG.uniform(190, 370), RNG.uniform(420, 780))
    for _ in range(30):
        cypress(M, RNG.uniform(190, 370), RNG.uniform(420, 780))


def oppian_and_caelian(M):
    # Traianus Hamamları (Oppius tepesi)
    x, y = -300, 740
    z = ground(x, y)
    box(M["brick"], x, y, z, 190, 150, 18)
    box(M["brick"], x, y, z + 18, 80, 60, 18)
    gable(M["roof"], x, y, z + 36, 60, 80, 8)
    cyl(M["roof_bronze"], x + 60, y - 40, z + 18, 18, 18, 6, seg=24, smooth=False)
    sphere(M["roof_bronze"], x + 60, y - 40, z + 24, 18, 18, 9, seg=20)
    arch_wall(M, x - 95, y - 76, x + 95, y - 76, z, [9, 9], bay=7, thick=2)
    # Divus Claudius Tapınağı (Caelius)
    temple(M, 140, 1080, 30, 45, 16, 6, rot=math.pi, podium=4)
    # Aqua Claudia kemerleri (Arcus Neroniani)
    pts = [(900, 1900), (600, 1500), (380, 1250), (260, 1050), (230, 900)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L / 9)
        for i in range(n):
            t = (i + 0.5) / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = ground(x, y)
            top = max(z + 14, 52)
            box(M["brick"], x, y, z, 2.6, 2.6, top - z, math.atan2(y1 - y0, x1 - x0))
        z = max(ground((x0 + x1) / 2, (y0 + y1) / 2) + 14, 52)
        box(M["brick"], (x0 + x1) / 2, (y0 + y1) / 2, 52, L, 2.6, 3.5,
            math.atan2(y1 - y0, x1 - x0))


# ---------------------------------------------------------------------------
#  Şehir dokusu: insulae (apartmanlar) ve domus'lar
# ---------------------------------------------------------------------------
RESERVED = [  # (xmin, xmax, ymin, ymax)
    (-160, 140, -260, 28), (-60, 30, 25, 205), (-180, -60, 20, 205),
    (-345, -175, -180, 165), (-70, -12, 195, 335), (-160, -25, 310, 475),
    (40, 215, 100, 445), (5, 120, 445, 585), (25, 150, 590, 785),
    (-110, 145, 760, 985), (-220, -100, 830, 960), (140, 420, 380, 820),
    (-400, -195, 650, 830), (100, 180, 1040, 1120), (330, 900, 500, 900),
    (-90, 20, 740, 800),
]


def city(M):
    roof = M["roof"]
    walls = M["walls"]
    cell = 24.0
    for gy in range(-12, 170):
        y = gy * cell
        for gx in range(-80, 81):
            x = gx * cell
            # mahalleler arası sokak boşlukları
            if gx % 5 == 0 or gy % 6 == 0:
                continue
            if abs(x) > 260 + 0.9 * (y + 100) or y > 4000:
                continue
            cxx = x + RNG.uniform(-3, 3)
            cyy = y + RNG.uniform(-3, 3)
            if any(a <= cxx <= b and c <= cyy <= d for a, b, c, d in RESERVED):
                continue
            far = y > 1600
            if far and RNG.random() < 0.35:
                continue
            sx = RNG.uniform(14, 22)
            sy = RNG.uniform(14, 22)
            h = RNG.uniform(9, 21) if not far else RNG.uniform(6, 14)
            if RNG.random() < 0.08:
                h *= 1.4
            z = ground(cxx, cyy) - 1
            rz = RNG.uniform(-0.05, 0.05)
            box(RNG.choice(walls), cxx, cyy, z, sx, sy, h, rz)
            if RNG.random() < 0.75:
                if sx > sy:
                    gable(roof, cxx, cyy, z + h, sy + 0.8, sx + 0.8, sy * 0.22, rz + math.pi / 2)
                else:
                    gable(roof, cxx, cyy, z + h, sx + 0.8, sy + 0.8, sx * 0.22, rz)
            else:  # çatı terası + avlu ağacı
                box(roof, cxx, cyy, z + h, sx + 0.4, sy + 0.4, 0.5, rz)
                if RNG.random() < 0.3:
                    pine(M, cxx, cyy, 9)
            if y < 1500 and RNG.random() < 0.05:
                cypress(M, cxx + sx / 2 + 2, cyy)


# ---------------------------------------------------------------------------
#  Sığırcık sürüsü (murmuration)
# ---------------------------------------------------------------------------
def birds(M):
    GROUP[0] = "Siğircik_Suru"
    m = M["bird"]
    bm = bm_for(m)
    rng = random.Random(9)

    def bird(x, y, z, s):
        a = bm.verts.new((x - s, y, z))
        b = bm.verts.new((x + s, y, z + s * 0.2))
        c = bm.verts.new((x, y + s * 0.4, z - s * 0.3))
        bm.faces.new((a, b, c))

    # ana sürü: bükülmüş, yassı bir bulut
    for _ in range(3500):
        u = rng.gauss(0, 1)
        v = rng.gauss(0, 1)
        w = rng.gauss(0, 1)
        x = 210 * u
        z = 22 * v + 18 * math.sin(u * 1.7)
        y = 40 * w
        bird(x, y, z, 0.9)
    # dağınık kuşlar
    for _ in range(700):
        bird(rng.uniform(-300, 300), rng.uniform(-200, 200), rng.uniform(-80, 260), 0.6)
    GROUP[0] = "Roma"


# ---------------------------------------------------------------------------
#  Dünya, ışık, kamera, render
# ---------------------------------------------------------------------------
def build_world():
    world = bpy.data.worlds.new("Gun_Batimi")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "B_SPLINE"
    stops = [(0.0, (1.00, 0.45, 0.22)), (0.03, (1.00, 0.60, 0.36)),
             (0.08, (0.92, 0.74, 0.62)), (0.18, (0.62, 0.68, 0.84)),
             (0.42, (0.36, 0.50, 0.86)), (1.0, (0.20, 0.33, 0.75))]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = cr.elements.new(p)
        e.color = (*c, 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs["Strength"].default_value = 0.45
    nt.links.new(ramp.outputs["Color"], bg2.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg2.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])


def build_lights():
    sun = bpy.data.lights.new("Gunes", "SUN")
    sun.energy = 4.5
    sun.color = (1.0, 0.68, 0.45)
    sun.angle = math.radians(1.5)
    ob = bpy.data.objects.new("Gunes", sun)
    bpy.context.scene.collection.objects.link(ob)
    # güneş kameranın arkasında-solunda (batı), ufkun 6° üstünde
    ob.rotation_euler = (math.radians(82), 0, math.radians(-58))
    sky = bpy.data.lights.new("Gok_Dolgu", "SUN")
    sky.energy = 0.35
    sky.color = (0.6, 0.7, 1.0)
    ob2 = bpy.data.objects.new("Gok_Dolgu", sky)
    bpy.context.scene.collection.objects.link(ob2)
    ob2.rotation_euler = (math.radians(20), 0, math.radians(150))


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def build_camera(bird_objs):
    scn = bpy.context.scene
    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 28
    cam.sensor_width = 36
    cam.clip_end = 60000
    ob = bpy.data.objects.new("Kamera_Vittoriano", cam)
    scn.collection.objects.link(ob)
    scn.camera = ob
    target = bpy.data.objects.new("Kamera_Hedef", None)
    scn.collection.objects.link(target)
    # animasyon: terastan yavaşça Forum'a doğru süzülme
    scn.frame_start, scn.frame_end = 1, 240
    keys = [(1, (-5, -70, 85), (20, 865, -18)),
            (240, (5, 30, 70), (22, 865, -10))]
    for f, loc, tgt in keys:
        ob.location = loc
        target.location = tgt
        look_at(ob, tgt)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
    scn.frame_set(1)
    # sürü animasyonu: dönen, kıvrılan bulut
    for bo in bird_objs:
        bo.location = (-150, 480, 130)
        tw = bo.modifiers.new("Kivrilma", "SIMPLE_DEFORM")
        tw.deform_method = "TWIST"
        tw.deform_axis = "X"
        bend = bo.modifiers.new("Bukulme", "SIMPLE_DEFORM")
        bend.deform_method = "BEND"
        bend.deform_axis = "Z"
        for f, loc, rz, ang, bang in [(1, (-150, 480, 130), 0.0, 0.6, 0.5),
                                      (80, (-90, 430, 150), 0.5, -0.8, -0.4),
                                      (160, (-190, 400, 115), 1.1, 1.0, 0.7),
                                      (240, (-120, 460, 140), 1.6, -0.5, -0.2)]:
            bo.location = loc
            bo.rotation_euler = (0.15, 0, rz)
            tw.angle = ang
            bend.angle = bang
            bo.keyframe_insert("location", frame=f)
            bo.keyframe_insert("rotation_euler", frame=f)
            tw.keyframe_insert("angle", frame=f)
            bend.keyframe_insert("angle", frame=f)
    scn.frame_set(1)


def setup_render(samples=64, res=100, w=1500, h=2000):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 4
    scn.cycles.diffuse_bounces = 2
    scn.cycles.glossy_bounces = 2
    scn.cycles.transmission_bounces = 2
    scn.render.resolution_x = w
    scn.render.resolution_y = h
    scn.render.resolution_percentage = res
    scn.render.fps = 24
    scn.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            scn.view_settings.look = look
            break
        except TypeError:
            pass
    scn.view_settings.exposure = 0.0


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    BATCH.clear()
    M = build_materials()
    build_world()
    build_lights()
    build_terrain(M)
    forum_of_caesar(M)
    forum_of_augustus(M)
    forum_of_trajan(M)
    forum_of_nerva(M)
    templum_pacis(M)
    roman_forum(M)
    basilica_maxentius(M)
    venus_and_roma(M)
    colosseum(M)
    colosseum_valley(M)
    palatine(M)
    oppian_and_caelian(M)
    city(M)
    for x, y in [(5, 240), (-10, 455), (-20, 520),
                 (-35, 560), (130, 600), (150, 640), (-120, 600), (-150, 640),
                 (-200, 560), (-230, 600), (-260, 520), (35, 600), (-90, 520)]:
        pine(M, x + RNG.uniform(-6, 6), y + RNG.uniform(-6, 6))
    birds(M)
    objs = finalize()
    build_camera(objs.get("Siğircik_Suru", []))
    return objs


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--render", help="tek kare PNG çıktısı")
    p.add_argument("--animation", help="animasyon kare öneki (ör. kare_)")
    p.add_argument("--save", help=".blend olarak kaydet")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", type=int, default=100, help="çözünürlük yüzdesi")
    p.add_argument("--frame", type=int, default=1)
    args, _ = p.parse_known_args(argv)

    build_scene()
    setup_render(args.samples, args.res)
    scn = bpy.context.scene
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=args.save)
    if args.render:
        scn.frame_set(args.frame)
        scn.render.filepath = args.render
        bpy.ops.render.render(write_still=True)
    if args.animation:
        scn.render.filepath = args.animation
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
