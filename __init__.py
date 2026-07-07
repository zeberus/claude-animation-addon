# -*- coding: utf-8 -*-
# ============================================================
#  ZEB ANİMASYON KÜTÜPHANESİ — Blender 5.0.1
#  main.blend içindeki "Mother_Rigify" (standart Rigify) rig'i
#  için özel üretilmiştir.
#
#  Özellikler:
#   - Hazır animasyonlar: her satırda ÖNİZLEME + KEYFRAME tuşu
#   - Şiddet (yoğunluk) çubuğu
#   - Döngü animasyonları: nefes, doğal baş hareketi, ağırlık aktarma
#     (Cycles modifier ile sonsuz döngü seçeneği)
#   - Göz kırpma + aralıklı otomatik göz kırpma fırınlama
#   - Direksiyon kavrama / sürüş döngüsü
#   - Hazır animasyon setleri (ör. Korkuyla Arkaya Bakma — 100 kare)
#   - IK/FK fark etmeksizin çalışır (IK hedefleri her karede eşitlenir)
#
#  Kurulum: Edit > Preferences > Add-ons > Install from Disk
#  Panel  : 3D Viewport > N paneli > "Zeb Anim" sekmesi
# ============================================================

bl_info = {
    "name": "Zeb Animasyon Kütüphanesi",
    "author": "Zeb + Claude",
    "version": (1, 5, 1),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Zeb Anim",
    "description": "Rigify karakter için hazır döngü ve set animasyonları, poz ve keyframe araçları",
    "category": "Animation",
}

import bpy
import math
import random
from mathutils import Euler, Vector, Matrix
from bpy.props import (StringProperty, FloatProperty, IntProperty,
                       BoolProperty, EnumProperty, PointerProperty)

# ------------------------------------------------------------
#  SABİTLER — main.blend'den çıkarılan referanslar
# ------------------------------------------------------------
REF_TORSO_Z  = 0.963    # torso rest yüksekliği (konum ölçeği)
REF_JAW_LEN  = 0.0918   # jaw_master uzunluğu (yüz birimi)
ARMATURE_NAME = "Mother_Rigify"

# Gövde kontrol kemikleri (sıfırlama kapsamı)
BODY_BONES = [
    "torso", "hips", "chest", "spine_fk", "spine_fk.001", "spine_fk.002",
    "spine_fk.003", "neck", "head", "shoulder.L", "shoulder.R",
    "breast.L", "breast.R",
    "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L",
    "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R",
    "hand_ik.L", "hand_ik.R",
    "upper_arm_ik_target.L", "upper_arm_ik_target.R",
    "thigh_fk.L", "shin_fk.L", "foot_fk.L", "toe_fk.L",
    "thigh_fk.R", "shin_fk.R", "foot_fk.R", "toe_fk.R",
    "foot_ik.L", "foot_ik.R", "toe_ik.L", "toe_ik.R",
    "foot_heel_ik.L", "foot_heel_ik.R", "foot_spin_ik.L", "foot_spin_ik.R",
    "thigh_ik_target.L", "thigh_ik_target.R",
]

FINGER_SEGS = []
for f in ("thumb", "f_index", "f_middle", "f_ring", "f_pinky"):
    for i in ("01", "02", "03"):
        for s in ("L", "R"):
            FINGER_SEGS.append("%s.%s.%s" % (f, i, s))
BODY_BONES += FINGER_SEGS

FACE_BONES = [
    "brow.T.L", "brow.T.L.001", "brow.T.L.002", "brow.T.L.003",
    "brow.T.R", "brow.T.R.001", "brow.T.R.002", "brow.T.R.003",
    "brow.B.L", "brow.B.L.001", "brow.B.L.002", "brow.B.L.003", "brow.B.L.004",
    "brow.B.R", "brow.B.R.001", "brow.B.R.002", "brow.B.R.003", "brow.B.R.004",
    "jaw_master", "jaw", "jaw.L", "jaw.R", "jaw.L.001", "jaw.R.001",
    "chin", "chin.001", "chin.002", "chin.L", "chin.R",
    "lips.L", "lips.R", "lip.T", "lip.B",
    "lip.T.L.001", "lip.T.R.001", "lip.B.L.001", "lip.B.R.001",
    "nose", "nose.L", "nose.R", "nose_master",
    "nose.001", "nose.002", "nose.003", "nose.004", "nose.005",
    "nose.L.001", "nose.R.001",
    "cheek.T.L.001", "cheek.T.R.001", "cheek.B.L.001", "cheek.B.R.001",
    "tongue_master", "tongue", "tongue.001", "tongue.002", "tongue.003",
    "teeth.T", "teeth.B",
]

LID_BONES = []
for tb in ("T", "B"):
    for s in ("L", "R"):
        LID_BONES.append("lid.%s.%s" % (tb, s))
        for i in ("001", "002", "003"):
            LID_BONES.append("lid.%s.%s.%s" % (tb, s, i))
FACE_BONES += LID_BONES

EYE_BONES = ["eyes", "eye.L", "eye.R"] + LID_BONES

# IK senkron: (FK uç, IK hedef, orta FK, kök FK, pole, geri-düşüş yönü)
IK_LIMBS = [
    ("hand_fk.L", "hand_ik.L", "forearm_fk.L", "upper_arm_fk.L",
     "upper_arm_ik_target.L", Vector((0.1, 0.5, -0.1))),
    ("hand_fk.R", "hand_ik.R", "forearm_fk.R", "upper_arm_fk.R",
     "upper_arm_ik_target.R", Vector((-0.1, 0.5, -0.1))),
    ("foot_fk.L", "foot_ik.L", "shin_fk.L", "thigh_fk.L",
     "thigh_ik_target.L", Vector((0.0, -0.6, 0.0))),
    ("foot_fk.R", "foot_ik.R", "shin_fk.R", "thigh_fk.R",
     "thigh_ik_target.R", Vector((0.0, -0.6, 0.0))),
]

IK_HELPER_BONES = ["hand_ik.L", "hand_ik.R", "foot_ik.L", "foot_ik.R",
                   "upper_arm_ik_target.L", "upper_arm_ik_target.R",
                   "thigh_ik_target.L", "thigh_ik_target.R"]

# ------------------------------------------------------------
#  POZ TANIM YARDIMCILARI
#  Rotasyonlar ARMATURE UZAYINDA, rest duruşa göre DERECE.
#  +X = karakterin solu, -Y = ileri, +Z = yukarı.
#  Genel işaretler: +X → öne eğilme, +Z → sola dönme, +Y → sola yatma
# ------------------------------------------------------------

def _merge(*dicts):
    out = {}
    for d in dicts:
        for bone, data in d.items():
            if bone not in out:
                out[bone] = {"r": [0.0, 0.0, 0.0], "l": [0.0, 0.0, 0.0]}
            if "r" in data:
                for i in range(3):
                    out[bone]["r"][i] += data["r"][i]
            if "l" in data:
                for i in range(3):
                    out[bone]["l"][i] += data["l"][i]
    return out

def _scaled(pose, k):
    """Poz sözlüğünü k katsayısıyla ölçekler."""
    out = {}
    for bone, data in pose.items():
        d = {}
        if "r" in data:
            d["r"] = [v * k for v in data["r"]]
        if "l" in data:
            d["l"] = [v * k for v in data["l"]]
        out[bone] = d
    return out

def B(name, rx=0.0, ry=0.0, rz=0.0, loc=None):
    d = {"r": [rx, ry, rz]}
    if loc:
        d["l"] = list(loc)
    return {name: d}

def S(side):
    return 1.0 if side == "L" else -1.0

# --- Gövde primitifleri (Rigify) ---------------------------------------

def torso_move(x=0.0, y=0.0, z=0.0, fwd=0.0, lean=0.0, turn=0.0):
    return B("torso", rx=fwd, ry=lean, rz=turn, loc=(x, y, z))

def pelvis(fwd=0.0, lean=0.0, turn=0.0):
    return B("hips", rx=fwd, ry=lean, rz=turn)

def chest(fwd=0.0, lean=0.0, turn=0.0, loc=None):
    return B("chest", rx=fwd, ry=lean, rz=turn, loc=loc)

def spine_bend(fwd=0.0, lean=0.0, twist=0.0):
    return _merge(
        B("hips",  rx=fwd*0.30, ry=lean*0.30, rz=twist*0.25),
        B("chest", rx=fwd*0.70, ry=lean*0.70, rz=twist*0.75),
    )

def head_move(nod=0.0, tilt=0.0, turn=0.0):
    return _merge(
        B("neck", rx=nod*0.40, ry=tilt*0.35, rz=turn*0.40),
        B("head", rx=nod*0.60, ry=tilt*0.65, rz=turn*0.60),
    )

def shoulder(side, up=0.0, fwd=0.0):
    s = S(side)
    return B("shoulder.%s" % side, ry=-up*s, rz=-fwd*s)

def arm(side, adduct=0.0, fwd=0.0, twist=0.0):
    """adduct + kol gövdeye iner (T-rest'ten), fwd + öne gelir."""
    s = S(side)
    return B("upper_arm_fk.%s" % side, rx=-fwd, ry=adduct*s, rz=twist*s)

def elbow(side, bend=0.0, inward=0.0):
    s = S(side)
    return B("forearm_fk.%s" % side, rx=-bend, ry=inward*s)

def wrist(side, bend=0.0, side_bend=0.0, twist=0.0):
    s = S(side)
    return B("hand_fk.%s" % side, rx=-bend, ry=side_bend*s, rz=twist*s)

def thigh(side, fwd=0.0, out=0.0, twist=0.0):
    s = S(side)
    return B("thigh_fk.%s" % side, rx=-fwd, ry=-out*s, rz=twist*s)

def knee(side, bend=0.0):
    return B("shin_fk.%s" % side, rx=bend)

def foot(side, point=0.0, out=0.0):
    s = S(side)
    return B("foot_fk.%s" % side, rx=point, ry=-out*s)

def finger_curl(side, f_name, c1, c2, c3, splay=0.0):
    """Rigify parmakları: T-pozunda +X yönünde, kıvrım = ±Y (sol +, sağ -)."""
    s = S(side)
    return _merge(
        B("%s.01.%s" % (f_name, side), ry=c1*s, rz=-splay*s),
        B("%s.02.%s" % (f_name, side), ry=c2*s),
        B("%s.03.%s" % (f_name, side), ry=c3*s),
    )

def thumb_curl(side, c1, c2, c3, out=0.0):
    s = S(side)
    return _merge(
        B("thumb.01.%s" % side, ry=c1*0.5*s, rx=c1*0.5, rz=out*s),
        B("thumb.02.%s" % side, ry=c2*0.5*s, rx=c2*0.5),
        B("thumb.03.%s" % side, ry=c3*0.5*s, rx=c3*0.5),
    )

def hand_shape(side, curl=0.0, spread=0.0, thumb=None):
    t = thumb if thumb is not None else curl
    out = {}
    splays = {"f_index": -1.0, "f_middle": 0.0, "f_ring": 1.0, "f_pinky": 2.0}
    for f in ("f_index", "f_middle", "f_ring", "f_pinky"):
        out = _merge(out, finger_curl(side, f, 65*curl, 90*curl, 55*curl,
                                      splay=spread*splays[f]*6))
    out = _merge(out, thumb_curl(side, 50*t, 55*t, 35*t, out=spread*6))
    return out

def arms_at_sides(adduct=58, elbow_bend=8):
    return _merge(
        arm("L", adduct=adduct), arm("R", adduct=adduct),
        elbow("L", bend=elbow_bend), elbow("R", bend=elbow_bend),
    )

def relaxed_hands():
    return _merge(hand_shape("L", 0.15), hand_shape("R", 0.15))

# --- Yüz primitifleri (Rigify yüzü) ------------------------------------

def FB(name, up=0.0, out_l=0.0, fwd=0.0, rx=0.0, ry=0.0, rz=0.0):
    d = {}
    if up or out_l or fwd:
        d["l"] = [out_l, -fwd, up]
    if rx or ry or rz:
        d["r"] = [rx, ry, rz]
    return {name: d} if d else {}

def brow_up(l=1.0, r=1.0, amt=0.10):
    p = {}
    for side, k in (("L", l), ("R", r)):
        if k == 0:
            continue
        a = amt * k
        p = _merge(p,
            FB("brow.T.%s" % side, up=a*0.70),
            FB("brow.T.%s.001" % side, up=a*0.95),
            FB("brow.T.%s.002" % side, up=a*1.00),
            FB("brow.T.%s.003" % side, up=a*0.80),
            FB("brow.B.%s.001" % side, up=a*0.55),
            FB("brow.B.%s.002" % side, up=a*0.60),
            FB("brow.B.%s.003" % side, up=a*0.50),
        )
    return p

def brow_furrow(amt=1.0):
    p = {}
    for side in ("L", "R"):
        s = 1.0 if side == "L" else -1.0
        p = _merge(p,
            FB("brow.T.%s.003" % side, up=-0.070*amt, out_l=-0.040*amt*s),
            FB("brow.T.%s.002" % side, up=-0.045*amt, out_l=-0.018*amt*s),
            FB("brow.B.%s.003" % side, up=-0.055*amt, out_l=-0.026*amt*s),
        )
    return p

def brow_sad(amt=1.0):
    p = {}
    for side in ("L", "R"):
        p = _merge(p,
            FB("brow.T.%s.003" % side, up=0.070*amt),
            FB("brow.T.%s.002" % side, up=0.028*amt),
            FB("brow.T.%s" % side, up=-0.035*amt),
        )
    return p

def lids_close(l=1.0, r=1.0):
    p = {}
    for side, k in (("L", l), ("R", r)):
        if k == 0:
            continue
        p = _merge(p,
            FB("lid.T.%s" % side,     up=-0.10*k),
            FB("lid.T.%s.001" % side, up=-0.19*k),
            FB("lid.T.%s.002" % side, up=-0.22*k),
            FB("lid.T.%s.003" % side, up=-0.16*k),
            FB("lid.B.%s" % side,     up=0.030*k),
            FB("lid.B.%s.001" % side, up=0.050*k),
            FB("lid.B.%s.002" % side, up=0.060*k),
            FB("lid.B.%s.003" % side, up=0.040*k),
        )
    return p

def lids_wide(amt=1.0):
    p = {}
    for side in ("L", "R"):
        p = _merge(p,
            FB("lid.T.%s.001" % side, up=0.040*amt),
            FB("lid.T.%s.002" % side, up=0.050*amt),
            FB("lid.T.%s.003" % side, up=0.034*amt),
            FB("lid.B.%s.001" % side, up=-0.024*amt),
            FB("lid.B.%s.002" % side, up=-0.030*amt),
            FB("lid.B.%s.003" % side, up=-0.020*amt),
        )
    return p

def squint(amt=1.0):
    p = {}
    for side in ("L", "R"):
        p = _merge(p,
            FB("lid.B.%s.001" % side, up=0.045*amt),
            FB("lid.B.%s.002" % side, up=0.055*amt),
            FB("lid.B.%s.003" % side, up=0.036*amt),
            FB("lid.T.%s.001" % side, up=-0.030*amt),
            FB("lid.T.%s.002" % side, up=-0.036*amt),
        )
    return p

def jaw_open(deg=14.0):
    return B("jaw_master", rx=deg)

def smile(amt=1.0, open_amt=0.0):
    p = _merge(
        FB("lips.L", up=0.060*amt, out_l=0.050*amt),
        FB("lips.R", up=0.060*amt, out_l=-0.050*amt),
        FB("lip.T.L.001", up=0.018*amt, out_l=0.013*amt),
        FB("lip.T.R.001", up=0.018*amt, out_l=-0.013*amt),
        FB("cheek.T.L.001", up=0.036*amt),
        FB("cheek.T.R.001", up=0.036*amt),
        squint(0.22*amt),
    )
    if open_amt:
        p = _merge(p, jaw_open(open_amt))
    return p

def frown(amt=1.0):
    return _merge(
        FB("lips.L", up=-0.050*amt, out_l=-0.010*amt),
        FB("lips.R", up=-0.050*amt, out_l=0.010*amt),
        FB("chin", up=0.018*amt),
    )

def mouth_wide(amt=1.0):
    return _merge(
        FB("lips.L", out_l=0.060*amt, up=-0.008*amt),
        FB("lips.R", out_l=-0.060*amt, up=-0.008*amt),
    )

def eyes_look(x=0.0, z=0.0):
    return FB("eyes", out_l=x, up=z)

def pucker(amt=1.0):
    return _merge(
        FB("lips.L", out_l=-0.050*amt, fwd=0.028*amt),
        FB("lips.R", out_l=0.050*amt, fwd=0.028*amt),
        FB("lip.T", fwd=0.038*amt),
        FB("lip.B", fwd=0.038*amt),
        FB("lip.T.L.001", out_l=-0.022*amt, fwd=0.018*amt),
        FB("lip.T.R.001", out_l=0.022*amt, fwd=0.018*amt),
        FB("lip.B.L.001", out_l=-0.022*amt, fwd=0.018*amt),
        FB("lip.B.R.001", out_l=0.022*amt, fwd=0.018*amt),
    )

def lip_press(amt=1.0):
    return _merge(
        FB("lip.T", up=-0.016*amt),
        FB("lip.B", up=0.016*amt),
        FB("lips.L", out_l=-0.009*amt),
        FB("lips.R", out_l=0.009*amt),
    )

def sneer(amt=1.0):
    return _merge(
        FB("nose.L", up=0.028*amt), FB("nose.R", up=0.028*amt),
        FB("lip.T.L.001", up=0.028*amt), FB("lip.T.R.001", up=0.028*amt),
        FB("lip.T", up=0.016*amt),
        FB("nose_master", up=0.013*amt),
    )

def nostril_flare(amt=1.0):
    return _merge(
        FB("nose.L", out_l=0.018*amt),
        FB("nose.R", out_l=-0.018*amt),
    )

def tongue_out(amt=1.0):
    return _merge(
        FB("tongue_master", fwd=0.09*amt, rx=-16*amt),
        jaw_open(10*amt),
    )

def head_face(nod=0.0, tilt=0.0, turn=0.0):
    """Yüz ifadelerine eşlik eden hafif baş hareketi."""
    return B("head", rx=nod, ry=tilt, rz=turn)

def toe(side, curl=0.0):
    return B("toe_fk.%s" % side, rx=curl)

FEAR_FACE = _merge(brow_up(amt=0.115), brow_sad(0.4), lids_wide(0.9),
                   mouth_wide(0.5), jaw_open(10))
CALM_FACE = {}

# ------------------------------------------------------------
#  HIZLI POZLAR (animasyonlara başlangıç noktası)
# ------------------------------------------------------------
POSE_SIT_BASE = _merge(
    torso_move(y=0.03, z=-0.29),
    thigh("L", fwd=80, out=5), thigh("R", fwd=80, out=5),
    knee("L", bend=78), knee("R", bend=78),
)

POSE_DRIVING = _merge(
    torso_move(y=0.03, z=-0.29, fwd=-4),
    pelvis(fwd=-4), chest(fwd=6),
    thigh("L", fwd=76, out=7), thigh("R", fwd=74, out=7),
    knee("L", bend=68), knee("R", bend=62),
    foot("R", point=14),
    # eller direksiyonda (10 ve 2 konumu)
    arm("L", adduct=38, fwd=42, twist=8), arm("R", adduct=38, fwd=42, twist=8),
    elbow("L", bend=34, inward=10), elbow("R", bend=34, inward=10),
    wrist("L", twist=55, bend=6), wrist("R", twist=55, bend=6),
    hand_shape("L", 0.55, thumb=0.4), hand_shape("R", 0.55, thumb=0.4),
    head_move(nod=2),
)

QUICK_POSES = [
    ("p_direksiyon", "Direksiyon Pozu", POSE_DRIVING),
]

# ============================================================
#  ANİMASYON TANIMLARI
#  Her animasyon: keys = [(t, poz), ...]  t: 0.0–1.0 normalize zaman
#  dur: varsayılan süre (kare), loop: döngüye uygun mu,
#  preview_t: önizleme tuşunun gösterdiği an
# ============================================================

ANIMS = {}       # key -> dict
ANIM_ORDER = {}  # kategori -> [key, ...]

def anim(cat, key, label, dur, keys, loop=False, sync_ik=False,
         preview_t=None, icon='ARMATURE_DATA', desc=""):
    ANIMS[key] = {
        "label": label, "dur": dur, "keys": keys, "loop": loop,
        "sync_ik": sync_ik, "cat": cat, "icon": icon, "desc": desc,
        "preview_t": preview_t if preview_t is not None else
                     (0.5 if not loop else 0.35),
    }
    ANIM_ORDER.setdefault(cat, []).append(key)

def _lerp_pose(p1, p2, t):
    bones = set(p1) | set(p2)
    zero = {"r": [0, 0, 0], "l": [0, 0, 0]}
    out = {}
    for b in bones:
        a = p1.get(b, zero); c = p2.get(b, zero)
        out[b] = {
            "r": [a.get("r", [0,0,0])[i]*(1-t) + c.get("r", [0,0,0])[i]*t for i in range(3)],
            "l": [a.get("l", [0,0,0])[i]*(1-t) + c.get("l", [0,0,0])[i]*t for i in range(3)],
        }
    return out

def sample_anim(a, t):
    """Animasyonu t (0-1) anında örnekler (önizleme için)."""
    keys = a["keys"]
    if not keys:
        return {}
    if t <= keys[0][0]:
        return keys[0][1]
    for i in range(len(keys) - 1):
        t0, p0 = keys[i]
        t1, p1 = keys[i + 1]
        if t0 <= t <= t1:
            f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            return _lerp_pose(p0, p1, f)
    return keys[-1][1]

# ------------------------------------------------------------
#  DÖNGÜ ANİMASYONLARI
# ------------------------------------------------------------

# --- Nefes Alma (varsayılan 96 kare ≈ 4 sn) ---
_BREATH_IN = _merge(
    chest(fwd=-1.3, loc=(0, -0.0015, 0.003)),
    shoulder("L", up=1.1), shoulder("R", up=1.1),
    FB("breast.L", fwd=0.028, up=0.010),
    FB("breast.R", fwd=0.028, up=0.010),
    B("spine_fk.003", rx=-0.5),
)
anim("loops", "nefes", "Nefes Alma Döngüsü", 96, [
    (0.00, {}),
    (0.40, _BREATH_IN),
    (0.55, _scaled(_BREATH_IN, 0.85)),
    (1.00, {}),
], loop=True, icon='FORCE_WIND',
   desc="Göğüs, omuz ve sırtla doğal nefes alıp verme")

# --- Derin Nefes ---
_DEEP_IN = _merge(_scaled(_BREATH_IN, 2.6), head_move(nod=-2), spine_bend(fwd=-2))
anim("loops", "derin_nefes", "Derin Nefes Döngüsü", 140, [
    (0.00, {}),
    (0.42, _DEEP_IN),
    (0.55, _DEEP_IN),
    (1.00, {}),
], loop=True, icon='FORCE_WIND', desc="Daha belirgin, yavaş nefes")

# --- Doğal Baş Hareketleri (idle) ---
anim("loops", "bas_idle", "Doğal Baş Hareketleri", 240, [
    (0.00, {}),
    (0.13, head_move(nod=1.6, tilt=1.2, turn=2.4)),
    (0.27, head_move(nod=-0.8, tilt=2.0, turn=1.0)),
    (0.42, head_move(nod=0.6, tilt=-1.0, turn=-2.2)),
    (0.55, head_move(nod=2.0, tilt=-1.6, turn=-3.0)),
    (0.70, head_move(nod=-1.2, tilt=0.6, turn=-0.8)),
    (0.85, head_move(nod=0.8, tilt=1.4, turn=1.6)),
    (1.00, {}),
], loop=True, icon='CON_TRACKTO',
   desc="Küçük, düzensiz baş salınımları — canlılık hissi")

# --- Ağırlık Aktarma (ayakta idle) ---
anim("loops", "agirlik", "Ağırlık Aktarma Döngüsü", 320, [
    (0.00, {}),
    (0.22, _merge(torso_move(x=0.014, lean=1.6), pelvis(lean=1.2),
                  chest(lean=-1.4), head_move(tilt=-0.8))),
    (0.50, {}),
    (0.72, _merge(torso_move(x=-0.014, lean=-1.6), pelvis(lean=-1.2),
                  chest(lean=1.4), head_move(tilt=0.8))),
    (1.00, {}),
], loop=True, sync_ik=False, icon='MOD_ARMATURE',
   desc="Ayakta dururken bir bacaktan diğerine hafif ağırlık geçişi")

# --- Oturur Kıpırdanma ---
anim("loops", "kipirdanma", "Oturur Kıpırdanma", 280, [
    (0.00, {}),
    (0.20, _merge(pelvis(lean=1.4, turn=1.0), chest(lean=-1.2),
                  head_move(tilt=-0.8, turn=1.2))),
    (0.45, _merge(pelvis(fwd=1.2), chest(fwd=-1.0))),
    (0.68, _merge(pelvis(lean=-1.4, turn=-1.0), chest(lean=1.2),
                  head_move(tilt=0.8, turn=-1.2))),
    (1.00, {}),
], loop=True, icon='MOD_ARMATURE',
   desc="Otururken hafif yer değiştirme — mevcut oturuş pozunun üzerine biner")

# --- Direksiyon Sürüş Döngüsü ---
_STEER_L = _merge(
    B("hand_ik.L", loc=(-0.006, 0, 0.020)), B("hand_ik.R", loc=(-0.006, 0, -0.020)),
    chest(turn=0.8, lean=0.5), head_move(turn=1.0),
)
_STEER_R = _merge(
    B("hand_ik.L", loc=(0.006, 0, -0.020)), B("hand_ik.R", loc=(0.006, 0, 0.020)),
    chest(turn=-0.8, lean=-0.5), head_move(turn=-1.0),
)
_ROAD_SHAKE = _merge(torso_move(z=0.0016), chest(fwd=0.4), head_move(nod=0.5))
anim("loops", "surus", "Sürüş Döngüsü (Direksiyonda)", 200, [
    (0.00, {}),
    (0.12, _merge(_scaled(_STEER_L, 0.7), _ROAD_SHAKE)),
    (0.25, _scaled(_STEER_L, 0.3)),
    (0.38, _merge(_scaled(_STEER_R, 0.8), _scaled(_ROAD_SHAKE, 0.6))),
    (0.52, _scaled(_STEER_R, 0.25)),
    (0.66, _merge(_scaled(_STEER_L, 0.4), _ROAD_SHAKE)),
    (0.82, _scaled(_STEER_R, 0.5)),
    (1.00, {}),
], loop=True, icon='AUTO',
   desc="Direksiyon pozu üzerine: küçük direksiyon düzeltmeleri + yol sarsıntısı. "
        "Önce 'Direksiyon Kavrama'yı uygulayın")

# ------------------------------------------------------------
#  GÖZ KIRPMA
# ------------------------------------------------------------
_BLINK_CLOSED = lids_close(1.0, 1.0)
anim("blink", "kirpma", "Göz Kırpma", 9, [
    (0.00, {}),
    (0.33, _BLINK_CLOSED),
    (0.45, _BLINK_CLOSED),
    (1.00, {}),
], loop=False, icon='HIDE_ON', preview_t=0.35,
   desc="Tek hızlı göz kırpma (~9 kare)")

anim("blink", "yavas_kirpma", "Yavaş Göz Kırpma", 22, [
    (0.00, {}),
    (0.40, _BLINK_CLOSED),
    (0.55, _BLINK_CLOSED),
    (1.00, {}),
], loop=False, icon='HIDE_ON', preview_t=0.45,
   desc="Yorgun / sakin yavaş kırpma")

anim("blink", "cift_kirpma", "Çift Kırpma", 20, [
    (0.00, {}),
    (0.20, _BLINK_CLOSED),
    (0.32, _scaled(_BLINK_CLOSED, 0.1)),
    (0.52, _BLINK_CLOSED),
    (0.66, _scaled(_BLINK_CLOSED, 0.05)),
    (1.00, {}),
], loop=False, icon='HIDE_ON', preview_t=0.2,
   desc="Şaşkınlık anlarında art arda iki kırpma")

# ------------------------------------------------------------
#  DİREKSİYON ANİMASYONLARI
# ------------------------------------------------------------
_HANDS_ON_LAP = _merge(
    arm("L", adduct=50, fwd=14), arm("R", adduct=50, fwd=14),
    elbow("L", bend=48, inward=16), elbow("R", bend=48, inward=16),
    hand_shape("L", 0.2), hand_shape("R", 0.2),
)
_REACH_WHEEL = _merge(
    arm("L", adduct=38, fwd=44, twist=8), arm("R", adduct=38, fwd=44, twist=8),
    elbow("L", bend=30, inward=8), elbow("R", bend=30, inward=8),
    wrist("L", twist=55), wrist("R", twist=55),
    hand_shape("L", 0.1, spread=0.5), hand_shape("R", 0.1, spread=0.5),
    chest(fwd=4), head_move(nod=3),
)
_GRIP_WHEEL = _merge(
    arm("L", adduct=38, fwd=42, twist=8), arm("R", adduct=38, fwd=42, twist=8),
    elbow("L", bend=34, inward=10), elbow("R", bend=34, inward=10),
    wrist("L", twist=55, bend=6), wrist("R", twist=55, bend=6),
    hand_shape("L", 0.55, thumb=0.4), hand_shape("R", 0.55, thumb=0.4),
    chest(fwd=6), head_move(nod=2),
)

anim("wheel", "kavrama", "Direksiyon Kavrama", 50, [
    (0.00, _merge(POSE_SIT_BASE, _HANDS_ON_LAP, pelvis(fwd=-4), chest(fwd=6),
                  foot("R", point=14))),
    (0.45, _merge(POSE_SIT_BASE, _REACH_WHEEL, pelvis(fwd=-4),
                  foot("R", point=14))),
    (0.62, _merge(POSE_SIT_BASE, _REACH_WHEEL, pelvis(fwd=-4),
                  foot("R", point=14))),
    (0.85, _merge(POSE_SIT_BASE, _GRIP_WHEEL, pelvis(fwd=-4),
                  foot("R", point=14))),
    (1.00, _merge(POSE_SIT_BASE, _GRIP_WHEEL, pelvis(fwd=-4),
                  foot("R", point=14))),
], loop=False, sync_ik=True, icon='AUTO', preview_t=1.0,
   desc="Oturduğu yerden uzanıp direksiyonu kavrar (50 kare). "
        "Kucaktan uzanma → parmak açma → kavrama")

anim("wheel", "birakma", "Direksiyonu Bırakma", 40, [
    (0.00, _merge(POSE_SIT_BASE, _GRIP_WHEEL, pelvis(fwd=-4), foot("R", point=14))),
    (0.30, _merge(POSE_SIT_BASE, _REACH_WHEEL, pelvis(fwd=-4), foot("R", point=14))),
    (1.00, _merge(POSE_SIT_BASE, _HANDS_ON_LAP, pelvis(fwd=-4), chest(fwd=6),
                  foot("R", point=14))),
], loop=False, sync_ik=True, icon='AUTO', preview_t=1.0,
   desc="Direksiyondan elleri çekip kucağa indirir")

# ------------------------------------------------------------
#  HAZIR ANİMASYON SETLERİ
# ------------------------------------------------------------

# --- Korku ve Telaşla Arkaya Bakma (100 kare) ---
_IDLE0 = _merge(arms_at_sides(56, 10), relaxed_hands(), head_move(nod=1))
_STARTLE = _merge(
    arms_at_sides(40, 55),
    shoulder("L", up=11, fwd=5), shoulder("R", up=11, fwd=5),
    spine_bend(fwd=9), head_move(nod=7),
    torso_move(y=0.02, z=-0.02),
    hand_shape("L", 0.25, spread=0.6), hand_shape("R", 0.25, spread=0.6),
    chest(fwd=-3),
    _scaled(FEAR_FACE, 0.7), eyes_look(0, 0.01),
    knee("L", bend=8), knee("R", bend=8), thigh("L", fwd=4), thigh("R", fwd=4),
)
_TURNED_BACK = _merge(
    head_move(turn=58, nod=-3), B("neck", rz=6),
    spine_bend(twist=26, fwd=3), pelvis(turn=8),
    torso_move(y=0.015, z=-0.015, turn=4),
    shoulder("L", up=9, fwd=7), shoulder("R", up=8),
    arm("L", adduct=30, fwd=52), elbow("L", bend=86, inward=26),
    hand_shape("L", 0.3, spread=0.4),
    arm("R", adduct=44, fwd=20), elbow("R", bend=40),
    hand_shape("R", 0.25, spread=0.5),
    knee("L", bend=10), knee("R", bend=10),
    thigh("L", fwd=5), thigh("R", fwd=5),
    FEAR_FACE, eyes_look(0.05, 0.01),
)
_TB_TREMBLE1 = _merge(_TURNED_BACK, head_move(turn=3, tilt=1.5),
                      _scaled(_BREATH_IN, 1.8))
_TB_TREMBLE2 = _merge(_TURNED_BACK, head_move(turn=-2, tilt=-1),
                      eyes_look(-0.07, 0), _scaled(_BREATH_IN, 0.4))
_TB_TREMBLE3 = _merge(_TURNED_BACK, head_move(turn=4, nod=1),
                      eyes_look(0.06, 0.015), _scaled(_BREATH_IN, 1.6))
_RECOVER = _merge(
    head_move(turn=14, nod=3),
    spine_bend(twist=7, fwd=5),
    shoulder("L", up=5, fwd=4), shoulder("R", up=5, fwd=4),
    arms_at_sides(46, 30),
    hand_shape("L", 0.3), hand_shape("R", 0.3),
    _scaled(FEAR_FACE, 0.45), _scaled(_BREATH_IN, 1.5),
)
anim("sets", "korku_arkaya", "Korkuyla Arkaya Bakma (100k)", 100, [
    (0.00, _IDLE0),
    (0.10, _merge(_IDLE0, head_move(tilt=1))),
    (0.15, _IDLE0),
    (0.24, _STARTLE),                 # ~15-24: irkilme
    (0.30, _merge(_STARTLE, head_move(turn=18), spine_bend(twist=8))),
    (0.42, _TURNED_BACK),             # ~30-42: hızlı dönüş
    (0.52, _TB_TREMBLE1),
    (0.62, _TB_TREMBLE2),
    (0.72, _TB_TREMBLE3),
    (0.80, _TB_TREMBLE1),
    (0.90, _RECOVER),
    (1.00, _merge(_scaled(_IDLE0, 1.0), _scaled(FEAR_FACE, 0.25),
                  _scaled(_BREATH_IN, 1.2), head_move(turn=5))),
], loop=False, sync_ik=True, icon='ERROR', preview_t=0.55,
   desc="Sakin duruş → ani irkilme → telaşla arkaya dönüş → korkuyla "
        "titreyerek bakınma → tedirgin toparlanma (100 kare)")

# --- İrkilme ---
anim("sets", "irkilme", "İrkilme / Sıçrama (30k)", 30, [
    (0.00, {}),
    (0.20, _merge(_STARTLE, _scaled(FEAR_FACE, 0.9))),
    (0.45, _scaled(_STARTLE, 0.85)),
    (0.75, _scaled(_STARTLE, 0.35)),
    (1.00, _scaled(_STARTLE, 0.15)),
], loop=False, sync_ik=True, icon='ERROR', preview_t=0.2,
   desc="Ani ses duymuş gibi kısa sıçrama")

# --- Etrafına Bakınma ---
_LOOK_L = _merge(head_move(turn=34, nod=-1), spine_bend(twist=8),
                 eyes_look(0.06, 0))
_LOOK_R = _merge(head_move(turn=-34, nod=-1), spine_bend(twist=-8),
                 eyes_look(-0.06, 0))
anim("sets", "bakinma", "Etrafına Bakınma (90k)", 90, [
    (0.00, {}),
    (0.10, eyes_look(0.05, 0)),
    (0.22, _LOOK_L),
    (0.38, _LOOK_L),
    (0.46, eyes_look(-0.04, 0)),
    (0.60, _LOOK_R),
    (0.76, _LOOK_R),
    (1.00, {}),
], loop=False, icon='VIEW_CAMERA', preview_t=0.3,
   desc="Önce göz, sonra baş: sola bak, bekle, sağa bak, dön "
        "(gözler başı yönlendirir)")

# --- Derin İç Çekiş ---
anim("sets", "ic_cekis", "Derin İç Çekiş (80k)", 80, [
    (0.00, {}),
    (0.28, _merge(_scaled(_BREATH_IN, 3.0), head_move(nod=-5),
                  spine_bend(fwd=-4), shoulder("L", up=4), shoulder("R", up=4))),
    (0.40, _merge(_scaled(_BREATH_IN, 3.0), head_move(nod=-4), spine_bend(fwd=-4))),
    (0.75, _merge(_scaled(_BREATH_IN, -0.4), head_move(nod=7), spine_bend(fwd=6),
                  shoulder("L", fwd=5, up=-2), shoulder("R", fwd=5, up=-2),
                  _scaled(lids_close(1, 1), 0.4))),
    (1.00, _merge(head_move(nod=3), spine_bend(fwd=3),
                  shoulder("L", fwd=3), shoulder("R", fwd=3))),
], loop=False, icon='FORCE_WIND', preview_t=0.3,
   desc="Derin nefes al, tut, omuzlar çökerek uzun iç çekiş")

# --- Onaylama (Baş Sallama) ---
anim("sets", "evet", "Onaylama — Evet (36k)", 36, [
    (0.00, {}),
    (0.18, head_move(nod=11)),
    (0.36, head_move(nod=-3)),
    (0.55, head_move(nod=9)),
    (0.75, head_move(nod=-2)),
    (1.00, {}),
], loop=False, icon='CHECKMARK', preview_t=0.18,
   desc="İki kez baş sallayarak onaylama")

# --- Reddetme (Baş Sallama) ---
anim("sets", "hayir", "Reddetme — Hayır (40k)", 40, [
    (0.00, {}),
    (0.15, head_move(turn=16)),
    (0.35, head_move(turn=-16)),
    (0.55, head_move(turn=13)),
    (0.75, head_move(turn=-10)),
    (1.00, {}),
], loop=False, icon='X', preview_t=0.15,
   desc="Başı iki yana sallayarak reddetme")

# --- Gülme ---
_LAUGH_FACE = _merge(smile(1.1, open_amt=18), lids_close(0.5, 0.5),
                     brow_up(amt=0.04))
anim("sets", "gulme", "Gülme (70k)", 70, [
    (0.00, _scaled(smile(0.4), 1.0)),
    (0.15, _merge(_LAUGH_FACE, head_move(nod=-8), spine_bend(fwd=-4),
                  shoulder("L", up=3), shoulder("R", up=3))),
    (0.30, _merge(_LAUGH_FACE, head_move(nod=-2), spine_bend(fwd=2),
                  shoulder("L", up=1), shoulder("R", up=1),
                  _scaled(_BREATH_IN, 1.5))),
    (0.45, _merge(_LAUGH_FACE, head_move(nod=-7), spine_bend(fwd=-3),
                  shoulder("L", up=3), shoulder("R", up=3))),
    (0.60, _merge(_LAUGH_FACE, head_move(nod=-1), spine_bend(fwd=3),
                  shoulder("L", up=1), shoulder("R", up=1),
                  _scaled(_BREATH_IN, 1.3))),
    (0.78, _merge(_scaled(_LAUGH_FACE, 0.7), head_move(nod=2), spine_bend(fwd=1))),
    (1.00, _merge(smile(0.5), head_move(nod=0))),
], loop=False, icon='FUND', preview_t=0.15,
   desc="Baş geriye atılıp omuzlar zıplayarak kahkaha")

ANIM_CATEGORIES = [
    ("loops", "Döngü Animasyonları", 'FILE_REFRESH'),
    ("blink", "Göz Kırpma", 'HIDE_ON'),
    ("wheel", "Direksiyon", 'AUTO'),
    ("objeler", "Obje Etkileşimi", 'OBJECT_DATA'),
    ("sets", "Animasyon Setleri", 'SEQUENCE'),
]

# ============================================================
#  POZ KÜTÜPHANESİ
#  Not: Bu rig T-pozunda rest aldığı için kol "adduct" açıları,
#  A-pozlu rig'e göre +25° kaydırılmıştır.
# ============================================================

STATIC_BODY = {}
STATIC_FACE = {}

def sbp(cat, key, label, pose):
    STATIC_BODY.setdefault(cat, []).append((key, label, pose))

def sfp(cat, key, label, pose):
    STATIC_FACE.setdefault(cat, []).append((key, label, pose))

def SIT(drop=0.29, back=0.03, thigh_fwd=80, shin=78, out=5):
    return _merge(
        torso_move(y=back, z=-drop),
        thigh("L", fwd=thigh_fwd, out=out), thigh("R", fwd=thigh_fwd, out=out),
        knee("L", bend=shin), knee("R", bend=shin),
    )

def fists():
    return _merge(hand_shape("L", 1.0), hand_shape("R", 1.0))

# ---- Nötr Pozlar -------------------------------------------------------
sbp("notr", "t_pose", "T Pozu", _merge(
    arm("L", adduct=-28), arm("R", adduct=-28),
))
sbp("notr", "a_pose", "A Pozu", _merge(
    arm("L", adduct=25), arm("R", adduct=25),
    elbow("L", bend=4), elbow("R", bend=4),
))
sbp("notr", "notr_ayakta", "Nötr Ayakta", _merge(
    arms_at_sides(50, 6), relaxed_hands(),
))
sbp("notr", "rahat_ayakta", "Rahat Ayakta", _merge(
    arms_at_sides(51, 12), relaxed_hands(),
    chest(fwd=2), head_move(nod=1),
    torso_move(x=0.012, z=-0.006, lean=2),
    knee("R", bend=5), thigh("R", fwd=2),
))
sbp("notr", "notr_oturma", "Nötr Oturma", _merge(
    SIT(), chest(fwd=4),
    arms_at_sides(51, 22), relaxed_hands(),
))

# ---- Ayakta Duruşlar ---------------------------------------------------
sbp("ayakta", "rahat_durus", "Rahat Duruş", _merge(
    arms_at_sides(51, 10), relaxed_hands(),
    chest(fwd=3), head_move(tilt=3),
    torso_move(x=0.018, z=-0.008, lean=3),
    knee("R", bend=8), thigh("R", fwd=3),
))
sbp("ayakta", "kendinden_emin", "Kendinden Emin Duruş", _merge(
    chest(fwd=-6), head_move(nod=-4),
    shoulder("L", fwd=-7), shoulder("R", fwd=-7),
    arms_at_sides(47, 6), relaxed_hands(),
    thigh("L", out=6), thigh("R", out=6),
))
sbp("ayakta", "eller_cepte", "Eller Cepte", _merge(
    arms_at_sides(54, 26),
    elbow("L", inward=14), elbow("R", inward=14),
    wrist("L", bend=-14, twist=10), wrist("R", bend=-14, twist=10),
    hand_shape("L", 0.45), hand_shape("R", 0.45),
    chest(fwd=3), head_move(nod=2),
    shoulder("L", up=3), shoulder("R", up=3),
))
sbp("ayakta", "kollar_bagli", "Kollar Bağlı", _merge(
    arm("L", adduct=41, fwd=26, twist=-28),
    arm("R", adduct=45, fwd=20, twist=-28),
    elbow("L", bend=96, inward=34),
    elbow("R", bend=102, inward=38),
    wrist("L", bend=8, side_bend=14), wrist("R", bend=8, side_bend=14),
    hand_shape("L", 0.35), hand_shape("R", 0.35),
    shoulder("L", fwd=5), shoulder("R", fwd=5),
    chest(fwd=2), head_move(nod=1),
))
sbp("ayakta", "hazir_ol", "Hazır Ol Duruşu", _merge(
    arms_at_sides(56, 3), hand_shape("L", 0.25), hand_shape("R", 0.25),
    chest(fwd=-4), head_move(nod=-1),
    shoulder("L", fwd=-5), shoulder("R", fwd=-5),
    thigh("L", out=-3), thigh("R", out=-3),
))
sbp("ayakta", "bekleme", "Bekleme Duruşu", _merge(
    torso_move(x=0.03, z=-0.012, lean=5), pelvis(lean=2),
    thigh("R", fwd=6, out=4), knee("R", bend=14),
    chest(fwd=2, lean=-3), head_move(tilt=5, nod=2),
    arms_at_sides(52, 14), relaxed_hands(),
))
sbp("ayakta", "kahraman", "Kahraman Pozu", _merge(
    thigh("L", out=12), thigh("R", out=12),
    chest(fwd=-8), head_move(nod=-6),
    shoulder("L", fwd=-6), shoulder("R", fwd=-6),
    arm("L", adduct=43, fwd=6), arm("R", adduct=43, fwd=6),
    elbow("L", bend=70, inward=58), elbow("R", bend=70, inward=58),
    wrist("L", bend=-20, side_bend=-18), wrist("R", bend=-20, side_bend=-18),
    hand_shape("L", 0.35, thumb=0.1), hand_shape("R", 0.35, thumb=0.1),
))
sbp("ayakta", "yaslanmis", "Bir Yere Yaslanmış", _merge(
    torso_move(x=0.05, z=-0.02, lean=-6),
    chest(fwd=2, lean=9), head_move(tilt=-6, nod=2),
    arm("L", adduct=-37, fwd=8), elbow("L", bend=16),
    wrist("L", bend=-24),
    arm("R", adduct=52), elbow("R", bend=12),
    thigh("R", fwd=4, out=5), knee("R", bend=12),
    foot("R", point=6),
    relaxed_hands(),
))

# ---- Oturma Pozları ----------------------------------------------------
sbp("oturma", "rahat_oturus", "Rahat Oturuş", _merge(
    SIT(drop=0.28),
    chest(fwd=-9), head_move(nod=3),
    thigh("L", out=9), thigh("R", out=9),
    arms_at_sides(47, 32), relaxed_hands(),
))
sbp("oturma", "resmi_oturus", "Resmî Oturuş", _merge(
    SIT(out=-2),
    chest(fwd=-2),
    arm("L", adduct=53, fwd=8), arm("R", adduct=53, fwd=8),
    elbow("L", bend=48, inward=10), elbow("R", bend=48, inward=10),
    relaxed_hands(),
))
sbp("oturma", "dusunerek_oturma", "Düşünerek Oturma", _merge(
    SIT(),
    chest(fwd=17), head_move(nod=6, tilt=4),
    arm("R", adduct=39, fwd=38), elbow("R", bend=112, inward=16),
    wrist("R", bend=10), hand_shape("R", 0.5, thumb=0.15),
    arm("L", adduct=47, fwd=22), elbow("L", bend=34, inward=8),
    hand_shape("L", 0.2),
))
sbp("oturma", "yayilmis_oturma", "Yayılmış Oturma", _merge(
    SIT(drop=0.26, back=0.06, thigh_fwd=68, shin=56, out=18),
    chest(fwd=-18), head_move(nod=4),
    arm("L", adduct=-7, fwd=-8), elbow("L", bend=18),
    arm("R", adduct=-7, fwd=-8), elbow("R", bend=18),
    relaxed_hands(),
))
sbp("oturma", "one_egilmis_oturma", "Öne Eğilmiş Oturma", _merge(
    SIT(),
    chest(fwd=26), head_move(nod=-7),
    arm("L", adduct=37, fwd=42), arm("R", adduct=37, fwd=42),
    elbow("L", bend=64, inward=6), elbow("R", bend=64, inward=6),
    relaxed_hands(),
))
sbp("oturma", "bacak_bacak", "Bacak Bacak Üstüne Atmış", _merge(
    SIT(),
    thigh("R", fwd=14, out=-22, twist=-14),
    knee("R", bend=32),
    foot("R", point=18),
    pelvis(lean=-2),
    chest(fwd=-4), head_move(nod=2),
    arm("L", adduct=49, fwd=14), elbow("L", bend=42, inward=8),
    arm("R", adduct=45, fwd=10), elbow("R", bend=36, inward=6),
    relaxed_hands(),
))
sbp("oturma", "sandalye_ucu", "Sandalyenin Ucunda Oturma", _merge(
    SIT(drop=0.26, back=-0.03, thigh_fwd=66, shin=92),
    chest(fwd=13), head_move(nod=-2),
    arm("L", adduct=41, fwd=30), arm("R", adduct=41, fwd=30),
    elbow("L", bend=40), elbow("R", bend=40),
    hand_shape("L", 0.3), hand_shape("R", 0.3),
))

# ---- Hareket Pozları ---------------------------------------------------
def _walk(l_thigh, l_knee, l_foot, r_thigh, r_knee, r_foot, l_arm, r_arm, lean=3):
    return _merge(
        thigh("L", fwd=l_thigh), knee("L", bend=l_knee), foot("L", point=l_foot),
        thigh("R", fwd=r_thigh), knee("R", bend=r_knee), foot("R", point=r_foot),
        arm("L", adduct=49, fwd=l_arm), elbow("L", bend=18+abs(l_arm)*0.4),
        arm("R", adduct=49, fwd=r_arm), elbow("R", bend=18+abs(r_arm)*0.4),
        chest(fwd=lean), relaxed_hands(),
    )

sbp("hareket", "yuruyus_bas", "Yürüyüş Başlangıcı",
    _merge(_walk(26, 12, -12, -12, 22, 16, -16, 20), torso_move(z=-0.01)))
sbp("hareket", "yuruyus_orta", "Yürüyüş Orta Adım",
    _merge(_walk(-4, 6, 4, 22, 48, 14, 6, -6), torso_move(z=-0.005)))
sbp("hareket", "yuruyus_son", "Yürüyüş Sonu",
    _merge(_walk(-12, 22, 16, 26, 12, -12, 20, -16), torso_move(z=-0.01)))
sbp("hareket", "kosu_bas", "Koşu Başlangıcı", _merge(
    thigh("L", fwd=46), knee("L", bend=32), foot("L", point=-14),
    thigh("R", fwd=-22), knee("R", bend=58), foot("R", point=28), toe("R", curl=-10),
    arm("L", adduct=45, fwd=-28), elbow("L", bend=85),
    arm("R", adduct=45, fwd=42), elbow("R", bend=95),
    chest(fwd=9), head_move(nod=-3), fists(),
    torso_move(z=-0.02),
))
sbp("hareket", "kosu_orta", "Koşu Orta Adım", _merge(
    thigh("L", fwd=56), knee("L", bend=92), foot("L", point=8),
    thigh("R", fwd=-16), knee("R", bend=72), foot("R", point=24),
    arm("L", adduct=45, fwd=-34), elbow("L", bend=95),
    arm("R", adduct=45, fwd=48), elbow("R", bend=100),
    chest(fwd=11), head_move(nod=-3), fists(),
    torso_move(z=0.015),
))
sbp("hareket", "kosu_son", "Koşu Sonu", _merge(
    thigh("R", fwd=46), knee("R", bend=32), foot("R", point=-14),
    thigh("L", fwd=-22), knee("L", bend=58), foot("L", point=28), toe("L", curl=-10),
    arm("R", adduct=45, fwd=-28), elbow("R", bend=85),
    arm("L", adduct=45, fwd=42), elbow("L", bend=95),
    chest(fwd=9), head_move(nod=-3), fists(),
    torso_move(z=-0.02),
))
sbp("hareket", "sessiz_ilerleme", "Sessiz İlerleme", _merge(
    torso_move(y=0.02, z=-0.13),
    thigh("L", fwd=44), knee("L", bend=52), foot("L", point=-8),
    thigh("R", fwd=20), knee("R", bend=58), foot("R", point=22),
    chest(fwd=22), head_move(nod=-14),
    arm("L", adduct=43, fwd=24), elbow("L", bend=62),
    arm("R", adduct=43, fwd=12), elbow("R", bend=58),
    hand_shape("L", 0.15, spread=0.5), hand_shape("R", 0.15, spread=0.5),
))
sbp("hareket", "sprint", "Sprint", _merge(
    thigh("L", fwd=66), knee("L", bend=104), foot("L", point=10),
    thigh("R", fwd=-26), knee("R", bend=52), foot("R", point=34), toe("R", curl=-12),
    arm("L", adduct=43, fwd=-42), elbow("L", bend=105),
    arm("R", adduct=43, fwd=55), elbow("R", bend=110),
    chest(fwd=19), head_move(nod=-6), fists(),
    torso_move(z=0.01),
))

# ---- Duygusal Pozlar ---------------------------------------------------
sbp("duygusal", "mutlu", "Mutlu", _merge(
    chest(fwd=-4), head_move(nod=-3, tilt=2),
    arm("L", adduct=42), arm("R", adduct=42),
    elbow("L", bend=14), elbow("R", bend=14),
    hand_shape("L", 0.1, spread=0.3), hand_shape("R", 0.1, spread=0.3),
    shoulder("L", up=2), shoulder("R", up=2),
))
sbp("duygusal", "heyecanli", "Heyecanlı", _merge(
    arm("L", adduct=-93, fwd=10), arm("R", adduct=-93, fwd=10),
    elbow("L", bend=24), elbow("R", bend=24),
    hand_shape("L", 0.0, spread=0.8), hand_shape("R", 0.0, spread=0.8),
    chest(fwd=-6), head_move(nod=-8),
    torso_move(z=0.005),
))
sbp("duygusal", "endiseli", "Endişeli", _merge(
    shoulder("L", up=9, fwd=5), shoulder("R", up=9, fwd=5),
    chest(fwd=8), head_move(nod=7),
    arm("L", adduct=51, fwd=24), arm("R", adduct=51, fwd=24),
    elbow("L", bend=68, inward=32), elbow("R", bend=68, inward=32),
    hand_shape("L", 0.4), hand_shape("R", 0.4),
))
sbp("duygusal", "korkmus", "Korkmuş", _merge(
    torso_move(y=0.05, z=-0.04),
    chest(fwd=14), head_move(nod=10),
    shoulder("L", up=12, fwd=6), shoulder("R", up=12, fwd=6),
    arm("L", adduct=39, fwd=64), arm("R", adduct=39, fwd=64),
    elbow("L", bend=108, inward=20), elbow("R", bend=108, inward=20),
    hand_shape("L", 0.15, spread=0.7), hand_shape("R", 0.15, spread=0.7),
    knee("L", bend=14), knee("R", bend=14),
    thigh("L", fwd=7), thigh("R", fwd=7),
))
sbp("duygusal", "ofkeli", "Öfkeli", _merge(
    chest(fwd=10), head_move(nod=6),
    shoulder("L", fwd=6), shoulder("R", fwd=6),
    arm("L", adduct=42), arm("R", adduct=42),
    elbow("L", bend=38), elbow("R", bend=38),
    fists(),
    thigh("L", out=9), thigh("R", out=9),
))
sbp("duygusal", "uzgun", "Üzgün", _merge(
    chest(fwd=16), head_move(nod=17),
    shoulder("L", fwd=8, up=-3), shoulder("R", fwd=8, up=-3),
    arms_at_sides(53, 8), relaxed_hands(),
    torso_move(z=-0.012),
))
sbp("duygusal", "saskin", "Şaşkın", _merge(
    torso_move(y=0.035),
    chest(fwd=-8), head_move(nod=-5),
    arm("L", adduct=3, fwd=14), arm("R", adduct=3, fwd=14),
    elbow("L", bend=44, inward=-10), elbow("R", bend=44, inward=-10),
    wrist("L", twist=-45), wrist("R", twist=-45),
    hand_shape("L", 0.05, spread=0.6), hand_shape("R", 0.05, spread=0.6),
))
sbp("duygusal", "gururlu", "Gururlu", _merge(
    chest(fwd=-10), head_move(nod=-8),
    shoulder("L", fwd=-8), shoulder("R", fwd=-8),
    arm("L", adduct=43, fwd=6), arm("R", adduct=43, fwd=6),
    elbow("L", bend=70, inward=58), elbow("R", bend=70, inward=58),
    wrist("L", bend=-20, side_bend=-18), wrist("R", bend=-20, side_bend=-18),
    hand_shape("L", 0.35), hand_shape("R", 0.35),
))
sbp("duygusal", "utangac", "Utangaç", _merge(
    chest(fwd=9), head_move(nod=13, tilt=8),
    shoulder("L", up=6, fwd=4), shoulder("R", up=6, fwd=4),
    arm("L", adduct=55), elbow("L", bend=10),
    arm("R", adduct=51, fwd=16), elbow("R", bend=64, inward=42),
    hand_shape("R", 0.3), hand_shape("L", 0.2),
    thigh("L", twist=8), thigh("R", twist=-8),
))
sbp("duygusal", "yorgun", "Yorgun", _merge(
    chest(fwd=21), head_move(nod=19),
    shoulder("L", fwd=9, up=-4), shoulder("R", fwd=9, up=-4),
    arms_at_sides(52, 5), relaxed_hands(),
    knee("L", bend=9), knee("R", bend=9),
    thigh("L", fwd=4), thigh("R", fwd=4),
    torso_move(z=-0.03),
))
sbp("duygusal", "kararli", "Kararlı", _merge(
    thigh("L", out=10), thigh("R", out=10),
    chest(fwd=5), head_move(nod=1),
    shoulder("L", fwd=4), shoulder("R", fwd=4),
    arm("L", adduct=44), arm("R", adduct=44),
    elbow("L", bend=22), elbow("R", bend=22),
    fists(),
))

# ---- Sosyal Pozlar -----------------------------------------------------
sbp("sosyal", "selam_verme", "Selam Verme", _merge(
    chest(fwd=16), head_move(nod=10),
    arm("R", adduct=45, fwd=22), elbow("R", bend=88, inward=44),
    wrist("R", bend=6),
    hand_shape("R", 0.12),
    arm("L", adduct=52), elbow("L", bend=8), hand_shape("L", 0.15),
))
sbp("sosyal", "el_sallama", "El Sallama", _merge(
    arm("R", adduct=-83, fwd=12), elbow("R", bend=58),
    wrist("R", bend=-8),
    hand_shape("R", 0.0, spread=0.7),
    arm("L", adduct=51), elbow("L", bend=10), hand_shape("L", 0.15),
    head_move(tilt=-3, nod=-2), chest(fwd=-2),
))
sbp("sosyal", "tokalasma", "Tokalaşma", _merge(
    arm("R", adduct=37, fwd=44), elbow("R", bend=28),
    wrist("R", twist=42),
    hand_shape("R", 0.35, thumb=0.1),
    arm("L", adduct=52), elbow("L", bend=8), hand_shape("L", 0.15),
    chest(fwd=5), head_move(nod=2),
))
sbp("sosyal", "dinleme", "Dinleme", _merge(
    head_move(tilt=9, nod=3), chest(fwd=3),
    arm("L", adduct=50), elbow("L", bend=12),
    arm("R", adduct=50), elbow("R", bend=12),
    relaxed_hands(),
))
sbp("sosyal", "anlatma", "Bir Şey Anlatma", _merge(
    arm("R", adduct=35, fwd=42), elbow("R", bend=56, inward=-6),
    wrist("R", twist=-58),
    hand_shape("R", 0.1, spread=0.5),
    arm("L", adduct=41, fwd=26), elbow("L", bend=44, inward=6),
    hand_shape("L", 0.15, spread=0.3),
    head_move(nod=-2), chest(fwd=2),
))
sbp("sosyal", "sunum", "Sunum Yapma", _merge(
    arm("R", adduct=-13, fwd=52), elbow("R", bend=18),
    wrist("R", twist=-62),
    hand_shape("R", 0.05, spread=0.4),
    arm("L", adduct=50), elbow("L", bend=10), hand_shape("L", 0.12),
    chest(fwd=-4), head_move(nod=-2, turn=9),
))
sbp("sosyal", "alkislama", "Alkışlama", _merge(
    arm("L", adduct=37, fwd=48), arm("R", adduct=37, fwd=48),
    elbow("L", bend=72, inward=44), elbow("R", bend=72, inward=44),
    wrist("L", twist=30), wrist("R", twist=30),
    hand_shape("L", 0.08), hand_shape("R", 0.08),
    head_move(nod=-2), chest(fwd=-2),
))
sbp("sosyal", "kutlama", "Kutlama", _merge(
    arm("L", adduct=-113, fwd=14), arm("R", adduct=-113, fwd=14),
    elbow("L", bend=16), elbow("R", bend=16),
    fists(),
    chest(fwd=-9), head_move(nod=-11),
    thigh("R", fwd=36), knee("R", bend=58),
    torso_move(z=0.01),
))
sbp("sosyal", "sarilma", "Sarılma", _merge(
    arm("L", adduct=31, fwd=66), arm("R", adduct=27, fwd=72),
    elbow("L", bend=52, inward=30), elbow("R", bend=58, inward=34),
    hand_shape("L", 0.15, spread=0.3), hand_shape("R", 0.15, spread=0.3),
    chest(fwd=6), head_move(nod=4, tilt=6),
))

# ---- Sinematik Pozlar --------------------------------------------------
sbp("sinematik", "yukari_bakma", "Yukarı Bakma", _merge(
    head_move(nod=-24), chest(fwd=-5),
    arms_at_sides(50, 8), relaxed_hands(),
))
sbp("sinematik", "asagi_bakma", "Aşağı Bakma", _merge(
    head_move(nod=24), chest(fwd=4),
    arms_at_sides(51, 8), relaxed_hands(),
))
sbp("sinematik", "arkaya_bakma", "Arkaya Bakma", _merge(
    head_move(turn=52, nod=-2), chest(turn=16, fwd=1),
    shoulder("L", fwd=-4), shoulder("R", fwd=6),
    arms_at_sides(50, 10), relaxed_hands(),
))
sbp("sinematik", "etraf_inceleme", "Etrafı İnceleme", _merge(
    head_move(turn=26, tilt=-4), chest(turn=7),
    arm("R", adduct=21, fwd=88), elbow("R", bend=118, inward=20),
    wrist("R", bend=14),
    hand_shape("R", 0.15),
    arm("L", adduct=51), elbow("L", bend=8), hand_shape("L", 0.15),
))
sbp("sinematik", "supheli_durus", "Şüpheli Duruş", _merge(
    chest(fwd=-4), head_move(nod=-4, turn=13, tilt=-5),
    torso_move(x=0.015, y=0.01, lean=3),
    arm("L", adduct=41, fwd=26, twist=-28),
    arm("R", adduct=45, fwd=20, twist=-28),
    elbow("L", bend=96, inward=34),
    elbow("R", bend=102, inward=38),
    hand_shape("L", 0.35), hand_shape("R", 0.35),
))
sbp("sinematik", "arastirma", "Araştırma Pozu", _merge(
    torso_move(y=0.01, z=-0.06),
    chest(fwd=17), head_move(nod=11),
    knee("L", bend=16), knee("R", bend=16),
    thigh("L", fwd=9), thigh("R", fwd=9),
    arm("R", adduct=35, fwd=44), elbow("R", bend=48),
    hand_shape("R", 0.2, spread=0.4),
    arm("L", adduct=43, fwd=22), elbow("L", bend=40, inward=6),
    hand_shape("L", 0.25),
))
sbp("sinematik", "dramatik", "Dramatik Duruş", _merge(
    torso_move(lean=6, turn=-6),
    chest(fwd=-7, turn=9), head_move(nod=-9, turn=-14),
    arm("L", adduct=-31, fwd=10), elbow("L", bend=14),
    arm("R", adduct=47, fwd=-18), elbow("R", bend=10),
    hand_shape("L", 0.05, spread=0.5), hand_shape("R", 0.2),
    thigh("L", out=10), thigh("R", out=10),
))
sbp("sinematik", "zafer", "Zafer Pozu", _merge(
    arm("L", adduct=-117, fwd=6), arm("R", adduct=-117, fwd=6),
    elbow("L", bend=10), elbow("R", bend=10),
    fists(),
    chest(fwd=-10), head_move(nod=-14),
    thigh("L", out=12), thigh("R", out=12),
))

# ---- Aksiyon Pozları ---------------------------------------------------
def _point_hand(side):
    return _merge(finger_curl(side, "f_index", 2, 2, 2),
                  finger_curl(side, "f_middle", 68, 92, 58),
                  finger_curl(side, "f_ring", 70, 94, 60),
                  finger_curl(side, "f_pinky", 72, 96, 62),
                  thumb_curl(side, 48, 52, 36))

sbp("aksiyon", "isaret_etme", "İşaret Etme", _merge(
    arm("R", adduct=31, fwd=72), elbow("R", bend=6),
    _point_hand("R"),
    arm("L", adduct=51), elbow("L", bend=8), hand_shape("L", 0.2),
    head_move(nod=-1, turn=-4), chest(fwd=2),
))
sbp("aksiyon", "uzanma", "Bir Şeye Uzanma", _merge(
    arm("R", adduct=27, fwd=92), elbow("R", bend=4),
    shoulder("R", fwd=8, up=4),
    hand_shape("R", 0.05, spread=0.5),
    arm("L", adduct=49, fwd=-8), elbow("L", bend=12),
    chest(fwd=9, turn=-6), head_move(nod=-3),
    torso_move(y=-0.03),
))
sbp("aksiyon", "nesne_tutma", "Nesne Tutma", _merge(
    arm("L", adduct=39, fwd=42), arm("R", adduct=39, fwd=42),
    elbow("L", bend=52, inward=26), elbow("R", bend=52, inward=26),
    wrist("L", twist=30), wrist("R", twist=30),
    hand_shape("L", 0.45, thumb=0.3), hand_shape("R", 0.45, thumb=0.3),
    chest(fwd=3), head_move(nod=6),
))
sbp("aksiyon", "itme", "İtme", _merge(
    thigh("L", fwd=32), knee("L", bend=28),
    thigh("R", fwd=-24), foot("R", point=18),
    chest(fwd=16), head_move(nod=-4),
    arm("L", adduct=35, fwd=64), arm("R", adduct=35, fwd=64),
    elbow("L", bend=22), elbow("R", bend=22),
    wrist("L", bend=-52), wrist("R", bend=-52),
    hand_shape("L", 0.05, spread=0.4), hand_shape("R", 0.05, spread=0.4),
    torso_move(y=-0.04, z=-0.03),
))
sbp("aksiyon", "cekme", "Çekme", _merge(
    thigh("L", fwd=22), knee("L", bend=24),
    thigh("R", fwd=-14), knee("R", bend=12),
    chest(fwd=-13), head_move(nod=2),
    arm("L", adduct=35, fwd=48), arm("R", adduct=35, fwd=48),
    elbow("L", bend=64), elbow("R", bend=64),
    fists(),
    torso_move(y=0.06, z=-0.04),
))
sbp("aksiyon", "firlatma", "Fırlatma", _merge(
    arm("R", adduct=1, fwd=-38, twist=20), elbow("R", bend=86),
    wrist("R", bend=-16),
    hand_shape("R", 0.5, thumb=0.3),
    arm("L", adduct=29, fwd=48), elbow("L", bend=14),
    hand_shape("L", 0.1, spread=0.3),
    chest(fwd=-6, turn=-14), head_move(nod=-2, turn=-6),
    thigh("L", fwd=22), knee("L", bend=16),
    thigh("R", fwd=-12), foot("R", point=12),
    torso_move(turn=-8),
))
sbp("aksiyon", "dovus", "Dövüş Pozu", _merge(
    thigh("L", fwd=16, out=8), thigh("R", fwd=-4, out=8),
    knee("L", bend=20), knee("R", bend=22),
    torso_move(y=0.01, z=-0.05, turn=10),
    chest(fwd=7, turn=8), head_move(nod=5),
    arm("L", adduct=41, fwd=52), arm("R", adduct=43, fwd=44),
    elbow("L", bend=112, inward=14), elbow("R", bend=118, inward=18),
    fists(),
))
sbp("aksiyon", "savunma", "Savunma Pozu", _merge(
    torso_move(y=0.04, z=-0.07),
    thigh("L", fwd=14), thigh("R", fwd=14),
    knee("L", bend=24), knee("R", bend=24),
    chest(fwd=12), head_move(nod=9),
    shoulder("L", up=8, fwd=6), shoulder("R", up=8, fwd=6),
    arm("L", adduct=37, fwd=58), arm("R", adduct=37, fwd=58),
    elbow("L", bend=96, inward=32), elbow("R", bend=96, inward=32),
    hand_shape("L", 0.3), hand_shape("R", 0.3),
))

BODY_CATEGORIES = [
    ("notr", "Nötr Pozlar"),
    ("ayakta", "Ayakta Duruşlar"),
    ("oturma", "Oturma Pozları"),
    ("hareket", "Hareket Pozları"),
    ("duygusal", "Duygusal Pozlar"),
    ("sosyal", "Sosyal Pozlar"),
    ("sinematik", "Sinematik Pozlar"),
    ("aksiyon", "Aksiyon Pozları"),
]
# ---- Yüz İfadeleri -----------------------------------------------------
sfp("temel", "f_notr", "Nötr", {})
sfp("temel", "f_mutlu", "Mutlu", _merge(smile(0.8), brow_up(amt=0.03)))
sfp("temel", "f_uzgun", "Üzgün", _merge(brow_sad(0.9), frown(0.7), lids_close(0.2, 0.2)))
sfp("temel", "f_ofkeli", "Öfkeli", _merge(brow_furrow(1.0), frown(0.5), lip_press(0.5),
                                          nostril_flare(0.6), squint(0.4)))
sfp("temel", "f_korkmus", "Korkmuş", _merge(brow_up(amt=0.11), brow_sad(0.3),
                                            lids_wide(0.9), mouth_wide(0.5), jaw_open(8)))
sfp("temel", "f_saskin", "Şaşkın", _merge(brow_up(amt=0.12), lids_wide(0.8), jaw_open(14)))
sfp("temel", "f_igrenmis", "İğrenmiş", _merge(sneer(1.0), brow_furrow(0.5),
                                              squint(0.6), frown(0.4)))
sfp("temel", "f_kararsiz", "Kararsız", _merge(brow_up(l=1.0, r=0.0, amt=0.08),
                                              brow_furrow(0.25),
                                              FB("lips.L", out_l=-0.02, up=-0.015),
                                              FB("lips.R", out_l=-0.03),
                                              head_face(tilt=4)))

sfp("mutluluk", "hafif_gulumseme", "Hafif Gülümseme", smile(0.35))
sfp("mutluluk", "gulumseme", "Gülümseme", smile(0.7))
sfp("mutluluk", "genis_gulumseme", "Geniş Gülümseme", _merge(smile(1.0, open_amt=8),
                                                            brow_up(amt=0.03)))
sfp("mutluluk", "kahkaha", "Kahkaha", _merge(smile(1.1, open_amt=20), lids_close(0.55, 0.55),
                                             brow_up(amt=0.04), head_face(nod=-6)))
sfp("mutluluk", "cok_mutlu", "Çok Mutlu", _merge(smile(1.1, open_amt=12), brow_up(amt=0.07),
                                                 lids_wide(0.2)))
sfp("mutluluk", "f_heyecanli", "Heyecanlı", _merge(smile(0.9, open_amt=14), brow_up(amt=0.11),
                                                   lids_wide(0.7)))

sfp("uzuntu", "hafif_uzgun", "Hafif Üzgün", _merge(brow_sad(0.5), frown(0.35)))
sfp("uzuntu", "u_uzgun", "Üzgün", _merge(brow_sad(0.9), frown(0.7), lids_close(0.25, 0.25),
                                         head_face(nod=4)))
sfp("uzuntu", "cok_uzgun", "Çok Üzgün", _merge(brow_sad(1.1), frown(0.95), lids_close(0.4, 0.4),
                                               head_face(nod=8), FB("lip.B", up=0.02, fwd=0.015)))
sfp("uzuntu", "aglamakli", "Ağlamaklı", _merge(brow_sad(1.2), frown(0.8), squint(0.7),
                                               FB("lip.B", fwd=0.03, up=0.025),
                                               FB("chin", up=0.03), head_face(nod=6)))
sfp("uzuntu", "agliyor", "Ağlıyor", _merge(brow_sad(1.3), frown(1.0), lids_close(0.85, 0.85),
                                           mouth_wide(0.5), jaw_open(10),
                                           FB("chin", up=0.03), head_face(nod=10)))

sfp("ofke", "rahatsiz", "Rahatsız", _merge(brow_furrow(0.4), lip_press(0.4), squint(0.25)))
sfp("ofke", "sinirli", "Sinirli", _merge(brow_furrow(0.7), frown(0.4), lip_press(0.6),
                                         squint(0.4), nostril_flare(0.4)))
sfp("ofke", "kizgin", "Kızgın", _merge(brow_furrow(1.0), frown(0.6), squint(0.5),
                                       nostril_flare(0.7), lip_press(0.5), head_face(nod=3)))
sfp("ofke", "cok_ofkeli", "Çok Öfkeli", _merge(brow_furrow(1.2), sneer(0.5),
                                               nostril_flare(1.0), mouth_wide(0.4),
                                               jaw_open(8), squint(0.5), head_face(nod=4)))
sfp("ofke", "kontrol_kayip", "Kontrolünü Kaybetmiş", _merge(brow_furrow(1.3), sneer(0.7),
                                                            nostril_flare(1.2), mouth_wide(0.7),
                                                            jaw_open(22), lids_wide(0.5),
                                                            head_face(nod=-4)))

sfp("korku", "k_endiseli", "Endişeli", _merge(brow_sad(0.5), brow_up(amt=0.05),
                                              lip_press(0.4), FB("lips.L", out_l=-0.015),
                                              FB("lips.R", out_l=0.015)))
sfp("korku", "tedirgin", "Tedirgin", _merge(brow_up(amt=0.07), brow_sad(0.4), lids_wide(0.3),
                                            lip_press(0.5), head_face(nod=2)))
sfp("korku", "k_korkmus", "Korkmuş", _merge(brow_up(amt=0.11), brow_sad(0.4), lids_wide(0.8),
                                            mouth_wide(0.5), jaw_open(8)))
sfp("korku", "dehsete_dusmus", "Dehşete Düşmüş", _merge(brow_up(amt=0.13), brow_sad(0.5),
                                                        lids_wide(1.0), mouth_wide(0.8),
                                                        jaw_open(20), head_face(nod=-3)))
sfp("korku", "panik", "Panik Halinde", _merge(brow_up(amt=0.13), brow_sad(0.6), lids_wide(1.0),
                                              mouth_wide(0.6), jaw_open(16),
                                              nostril_flare(0.8), head_face(nod=-2, tilt=3)))

sfp("saskinlik", "merakli", "Meraklı", _merge(brow_up(l=1.0, r=0.35, amt=0.08), lids_wide(0.2),
                                              head_face(tilt=6), smile(0.15)))
sfp("saskinlik", "ilgili", "İlgili", _merge(brow_up(amt=0.06), lids_wide(0.25), smile(0.25),
                                            head_face(nod=-2)))
sfp("saskinlik", "sasirmis", "Şaşırmış", _merge(brow_up(amt=0.11), lids_wide(0.7), jaw_open(12)))
sfp("saskinlik", "sok_olmus", "Şok Olmuş", _merge(brow_up(amt=0.13), lids_wide(1.0),
                                                  jaw_open(24), mouth_wide(0.3),
                                                  head_face(nod=-3)))
sfp("saskinlik", "hayret", "Hayrete Düşmüş", _merge(brow_up(amt=0.12), lids_wide(0.8),
                                                    jaw_open(16), smile(0.2),
                                                    head_face(nod=-4)))

sfp("dusunme", "dusunceli", "Düşünceli", _merge(brow_furrow(0.3), lids_close(0.15, 0.15),
                                                lip_press(0.4), eyes_look(0.04, 0.03),
                                                head_face(tilt=4, nod=2)))
sfp("dusunme", "d_supheli", "Şüpheli", _merge(brow_up(l=0.0, r=1.0, amt=0.09),
                                              brow_furrow(0.35), squint(0.45),
                                              lip_press(0.5), FB("lips.L", out_l=-0.02),
                                              head_face(tilt=-4, turn=5)))
sfp("dusunme", "d_kararsiz", "Kararsız", _merge(brow_sad(0.35), brow_furrow(0.2),
                                                FB("lips.L", up=-0.02, out_l=-0.02),
                                                FB("lips.R", up=-0.02, out_l=0.02),
                                                pucker(0.25), eyes_look(-0.03, 0.03),
                                                head_face(tilt=5)))
sfp("dusunme", "odaklanmis", "Odaklanmış", _merge(brow_furrow(0.55), squint(0.5),
                                                  lip_press(0.55), head_face(nod=3)))
sfp("dusunme", "fark_etmis", "Bir Şey Fark Etmiş", _merge(brow_up(amt=0.10), lids_wide(0.6),
                                                          jaw_open(6), eyes_look(0.03, 0.01),
                                                          head_face(nod=-3, turn=4)))

sfp("f_sosyal", "samimi", "Samimi", _merge(smile(0.55), brow_up(amt=0.04), lids_close(0.1, 0.1)))
sfp("f_sosyal", "kibar_gulumseme", "Kibar Gülümseme", _merge(smile(0.4), lip_press(0.25)))
sfp("f_sosyal", "s_emin", "Kendinden Emin", _merge(smile(0.3), squint(0.3),
                                                   brow_up(l=0.6, r=0.0, amt=0.05),
                                                   head_face(nod=-3)))
sfp("f_sosyal", "s_utangac", "Utangaç", _merge(smile(0.4), lids_close(0.3, 0.3), brow_sad(0.25),
                                               head_face(nod=6, tilt=5), eyes_look(0.03, -0.03)))
sfp("f_sosyal", "mahcup", "Mahcup", _merge(smile(0.3), brow_sad(0.5), lids_close(0.35, 0.35),
                                           lip_press(0.3), head_face(nod=8),
                                           eyes_look(-0.03, -0.03)))
sfp("f_sosyal", "flortoz", "Flörtöz", _merge(smile(0.5), lids_close(0.45, 0.15),
                                             brow_up(l=1.0, r=0.2, amt=0.07),
                                             head_face(tilt=7, nod=3),
                                             eyes_look(0.02, 0.01)))

sfp("fiziksel", "uykulu", "Uykulu", _merge(lids_close(0.7, 0.7), brow_sad(0.2),
                                           jaw_open(6), head_face(nod=6, tilt=3)))
sfp("fiziksel", "bitkin", "Bitkin", _merge(lids_close(0.55, 0.55), brow_sad(0.5), frown(0.3),
                                           jaw_open(8), head_face(nod=10)))
sfp("fiziksel", "hasta", "Hasta", _merge(lids_close(0.45, 0.45), brow_sad(0.6), frown(0.4),
                                         sneer(0.25), head_face(nod=6, tilt=4)))
sfp("fiziksel", "bas_donmesi", "Baş Dönmesi", _merge(lids_close(0.4, 0.6), brow_sad(0.5),
                                                     jaw_open(8), eyes_look(0.04, 0.05),
                                                     head_face(tilt=9, nod=-4)))
sfp("fiziksel", "aci_cekiyor", "Acı Çekiyor", _merge(brow_furrow(0.8), brow_sad(0.6),
                                                     lids_close(0.8, 0.8), mouth_wide(0.5),
                                                     lip_press(0.3), jaw_open(6),
                                                     head_face(nod=5, tilt=3)))

FACE_CATEGORIES = [
    ("temel", "Temel İfadeler"),
    ("mutluluk", "Mutluluk"),
    ("uzuntu", "Üzüntü"),
    ("ofke", "Öfke"),
    ("korku", "Korku"),
    ("saskinlik", "Şaşkınlık"),
    ("dusunme", "Düşünme"),
    ("f_sosyal", "Sosyal İfadeler"),
    ("fiziksel", "Fiziksel Durumlar"),
]

# ---- Göz İfadeleri -----------------------------------------------------
STATIC_EYES = [
    ("g_normal", "Normal Bakış", {}),
    ("g_sola", "Sola Bakış", eyes_look(x=0.55)),
    ("g_saga", "Sağa Bakış", eyes_look(x=-0.55)),
    ("g_yukari", "Yukarı Bakış", _merge(eyes_look(z=0.35), lids_wide(0.15))),
    ("g_asagi", "Aşağı Bakış", _merge(eyes_look(z=-0.35), lids_close(0.25, 0.25))),
    ("g_kirpma", "Göz Kırpma (Poz)", lids_close(1.0, 1.0)),
    ("g_yavas_kirpma", "Yarı Kapalı Gözler", _merge(lids_close(0.6, 0.6), brow_sad(0.1))),
    ("g_kisik", "Kısık Gözler", squint(1.0)),
    ("g_faltasi", "Fal Taşı Gibi Açılmış", _merge(lids_wide(1.0), brow_up(amt=0.09))),
    ("g_tek_kas", "Tek Kaş Kaldırma", _merge(brow_up(l=1.0, r=0.0, amt=0.11),
                                             brow_furrow(0.15))),
]

# ---- El Pozları --------------------------------------------------------
def _hand_pose(side, kind):
    if kind == "rahat":
        return hand_shape(side, 0.18)
    if kind == "acik":
        return hand_shape(side, 0.0, spread=1.0)
    if kind == "yari_kapali":
        return hand_shape(side, 0.5, thumb=0.35)
    if kind == "yumruk":
        return hand_shape(side, 1.0)
    if kind == "tam_kapali":
        # sıkıca kapalı: boğumlar sonuna kadar, başparmak parmakların üzerine kilitli
        return _merge(
            finger_curl(side, "f_index", 78, 102, 68),
            finger_curl(side, "f_middle", 80, 104, 70),
            finger_curl(side, "f_ring", 82, 106, 72),
            finger_curl(side, "f_pinky", 84, 108, 74),
            thumb_curl(side, 62, 68, 48),
        )
    if kind == "kavrama":
        return hand_shape(side, 0.55, thumb=0.4)
    if kind == "siki_kavrama":
        return hand_shape(side, 0.75, thumb=0.55)
    if kind == "isaret":
        return _point_hand(side)
    if kind == "tutma":
        return hand_shape(side, 0.42, spread=0.2, thumb=0.3)
    if kind == "telefon":
        return _merge(finger_curl(side, "f_index", 45, 55, 35),
                      finger_curl(side, "f_middle", 55, 65, 45),
                      finger_curl(side, "f_ring", 60, 70, 50),
                      finger_curl(side, "f_pinky", 40, 45, 30),
                      thumb_curl(side, 20, 25, 15, out=6))
    if kind == "bardak":
        return hand_shape(side, 0.38, spread=0.25, thumb=0.25)
    if kind == "basparmak":
        return _merge(finger_curl(side, "f_index", 70, 95, 60),
                      finger_curl(side, "f_middle", 72, 97, 62),
                      finger_curl(side, "f_ring", 74, 99, 64),
                      finger_curl(side, "f_pinky", 76, 101, 66),
                      thumb_curl(side, -12, -6, -4, out=14))
    if kind == "baris":
        return _merge(finger_curl(side, "f_index", 0, 0, 0, splay=-8),
                      finger_curl(side, "f_middle", 0, 0, 0, splay=8),
                      finger_curl(side, "f_ring", 74, 98, 64),
                      finger_curl(side, "f_pinky", 76, 100, 66),
                      thumb_curl(side, 50, 55, 40))
    if kind == "tabanca":
        return _merge(finger_curl(side, "f_index", 2, 2, 2),
                      finger_curl(side, "f_middle", 40, 70, 50),
                      finger_curl(side, "f_ring", 74, 98, 64),
                      finger_curl(side, "f_pinky", 76, 100, 66),
                      thumb_curl(side, -10, -5, 0, out=10))
    return {}

STATIC_HANDS = [
    ("rahat", "Rahat El"),
    ("acik", "Açık El"),
    ("yari_kapali", "Yarı Kapalı"),
    ("yumruk", "Yumruk"),
    ("tam_kapali", "Tam Kapalı (Sıkı)"),
    ("kavrama", "Kavrama"),
    ("siki_kavrama", "Sıkı Kavrama"),
    ("isaret", "İşaret Etme"),
    ("tutma", "Tutma"),
    ("telefon", "Telefon Tutma"),
    ("bardak", "Bardak Tutma"),
    ("basparmak", "Başparmak Yukarı"),
    ("baris", "Barış İşareti"),
    ("tabanca", "Parmak Tabancası"),
]


# ---- Ekstra: Sahne Pozları (görsel referanslardan) ---------------------
# Gövde + yüz ifadesi TEK pozda; uygulanınca her ikisi de ayarlanır.

def WORRY_FACE(k=1.0):
    """Karakterin imza endişe ifadesi: üzgün-kalkık kaşlar, iri gözler,
    hafif aralık ağız, aşağı dönük köşeler."""
    return _merge(
        brow_sad(1.1*k), brow_up(amt=0.06*k),
        lids_wide(0.8*k),
        jaw_open(8*k), frown(0.4*k), mouth_wide(0.2*k),
    )

STATIC_EXTRA = []

def sep(key, label, pose):
    STATIC_EXTRA.append((key, label, pose))

# Görsel 1: Direksiyonda, korkuyla yan camdan bakış (oturarak)
sep("e_direksiyon_bakis", "Direksiyonda Korkuyla Bakış", _merge(
    POSE_DRIVING,
    head_move(turn=32, tilt=-4, nod=1),
    shoulder("L", up=5), shoulder("R", up=5),
    WORRY_FACE(1.0),
    eyes_look(0.45, 0.02),
))

# Görsel 2: İrkilerek geri çekilme (ayakta, eller açık yanlarda)
sep("e_irkilme_geri", "İrkilerek Geri Çekilme", _merge(
    torso_move(y=0.05, z=-0.02),
    chest(fwd=10), head_move(nod=6, turn=-6),
    shoulder("L", up=9, fwd=6), shoulder("R", up=9, fwd=6),
    arm("L", adduct=24, fwd=-18), arm("R", adduct=24, fwd=-18),
    elbow("L", bend=24), elbow("R", bend=24),
    wrist("L", bend=-26), wrist("R", bend=-26),
    hand_shape("L", 0.08, spread=1.0), hand_shape("R", 0.08, spread=1.0),
    knee("L", bend=14), knee("R", bend=14),
    thigh("L", fwd=7), thigh("R", fwd=7),
    WORRY_FACE(0.95),
    eyes_look(-0.25, 0.0),
))

# Görsel 3: Pompaya iki elle sarılma (ayakta, sağa dönük)
sep("e_pompa_sarilma", "Pompaya İki Elle Sarılma", _merge(
    torso_move(x=-0.02, z=-0.01),
    chest(fwd=12, turn=-18, lean=-7),
    head_move(turn=-28, nod=2, tilt=-5),
    shoulder("R", fwd=7, up=5), shoulder("L", fwd=9),
    arm("R", adduct=14, fwd=66), elbow("R", bend=88, inward=12),
    wrist("R", twist=30),
    hand_shape("R", 0.6, thumb=0.45),
    arm("L", adduct=2, fwd=70), elbow("L", bend=70, inward=34),
    wrist("L", twist=26),
    hand_shape("L", 0.55, thumb=0.4),
    knee("L", bend=6), knee("R", bend=6),
    WORRY_FACE(1.0),
    eyes_look(-0.3, -0.05),
))

# Görsel 4: Pompaya tedirgin uzanma (ayakta, sağ el uzanmış)
sep("e_pompa_uzanma", "Pompaya Tedirgin Uzanma", _merge(
    torso_move(y=0.015, z=-0.02),
    pelvis(fwd=4), chest(fwd=13, turn=-10),
    head_move(turn=-18, nod=8),
    arm("R", adduct=24, fwd=50), elbow("R", bend=16),
    hand_shape("R", 0.15, spread=0.3),
    arm("L", adduct=48, fwd=8), elbow("L", bend=30),
    hand_shape("L", 0.15, spread=0.2),
    knee("L", bend=8), knee("R", bend=8),
    WORRY_FACE(0.85),
    eyes_look(-0.3, -0.08),
))

# Görsel 5: Kasada tedirgin bekleyiş (eller göğüste kavuşmuş, başı yana)
sep("e_kasa_bekleyis", "Kasada Tedirgin Bekleyiş", _merge(
    chest(fwd=7), head_move(turn=22, tilt=4, nod=2),
    shoulder("L", up=8, fwd=6), shoulder("R", up=8, fwd=6),
    arm("L", adduct=40, fwd=28), arm("R", adduct=40, fwd=28),
    elbow("L", bend=96, inward=46), elbow("R", bend=96, inward=46),
    wrist("L", twist=22), wrist("R", twist=22),
    hand_shape("L", 0.45, thumb=0.3), hand_shape("R", 0.45, thumb=0.3),
    WORRY_FACE(0.9),
    eyes_look(0.4, 0.0),
))

# Görsel 6: Çekinerek uzanma (iki el önde, parmaklar yarı kıvrık)
sep("e_cekinerek_uzanma", "Çekinerek Uzanma", _merge(
    chest(fwd=14), head_move(nod=-8),
    shoulder("L", fwd=5), shoulder("R", fwd=5),
    arm("L", adduct=24, fwd=56), arm("R", adduct=24, fwd=56),
    elbow("L", bend=84, inward=10), elbow("R", bend=84, inward=10),
    wrist("L", bend=-12), wrist("R", bend=-12),
    hand_shape("L", 0.35, spread=0.6), hand_shape("R", 0.35, spread=0.6),
    WORRY_FACE(0.85),
    eyes_look(0.0, 0.12),
))

# Görsel 7: Koridorda donakalma (eller belde kavuşmuş, donuk korku)
sep("e_donakalma", "Koridorda Donakalma", _merge(
    chest(fwd=4), head_move(nod=1),
    shoulder("L", up=3, fwd=6), shoulder("R", up=3, fwd=6),
    arm("L", adduct=46, fwd=16), arm("R", adduct=46, fwd=16),
    elbow("L", bend=84, inward=40), elbow("R", bend=84, inward=40),
    hand_shape("L", 0.4, thumb=0.3), hand_shape("R", 0.4, thumb=0.3),
    brow_sad(1.2), brow_up(amt=0.07),
    lids_wide(1.0),
    jaw_open(8), frown(0.35),
    eyes_look(0.0, 0.02),
))

# Poz kayıt defteri
POSE_REGISTRY = {}
for cat, items in STATIC_BODY.items():
    for key, label, pose in items:
        POSE_REGISTRY["body." + key] = (label, 'BODY', pose)
for cat, items in STATIC_FACE.items():
    for key, label, pose in items:
        POSE_REGISTRY["face." + key] = (label, 'FACE', pose)
for key, label, pose in STATIC_EYES:
    POSE_REGISTRY["eyes." + key] = (label, 'EYES', pose)
for key, label in STATIC_HANDS:
    POSE_REGISTRY["hand." + key] = (label, 'HAND', key)
for key, label, pose in QUICK_POSES:
    POSE_REGISTRY["body." + key] = (label, 'BODY', pose)
for key, label, pose in STATIC_EXTRA:
    POSE_REGISTRY["extra." + key] = (label, 'FULL', pose)


# ============================================================
#  EK ANİMASYONLAR (v1.3)
# ============================================================

# ---- Göz Kırpma Döngüsü (aralıklı, sonsuz tekrarlanabilir) ----
anim("loops", "kirpma_dongu", "Göz Kırpma Döngüsü", 110, [
    (0.00, {}),
    (0.52, {}),
    (0.55, _BLINK_CLOSED),
    (0.575, _BLINK_CLOSED),
    (0.62, {}),
    (1.00, {}),
], loop=True, icon='HIDE_ON',
   desc="~4.5 saniyede bir doğal göz kırpan sonsuz döngü")

# ---- Yürüme Döngüsü (yerinde, Mixamo tarzı) ----
def _walk_contact(fwd):
    """Temas anı: fwd bacak önde topuk yerde, diğeri arkada parmak ucunda."""
    b = fwd
    o = "R" if fwd == "L" else "L"
    s = 1.0 if fwd == "L" else -1.0
    return _merge(
        thigh(b, fwd=24), knee(b, bend=6), foot(b, point=-12),
        thigh(o, fwd=-16), knee(o, bend=10), foot(o, point=22), toe(o, curl=-8),
        arm(o, adduct=49, fwd=20), elbow(o, bend=28),
        arm(b, adduct=49, fwd=-16), elbow(b, bend=36),
        pelvis(turn=-5*s), chest(turn=4*s, fwd=3),
        torso_move(z=-0.012),
        head_move(nod=1),
        relaxed_hands(),
    )

def _walk_passing(sup):
    """Geçiş anı: sup bacak dik taşıyıcı, diğeri dizden bükülü ileri sallanıyor."""
    o = "R" if sup == "L" else "L"
    s = 1.0 if sup == "L" else -1.0
    return _merge(
        thigh(sup, fwd=-2), knee(sup, bend=3),
        thigh(o, fwd=14), knee(o, bend=58), foot(o, point=14),
        arm(sup, adduct=49, fwd=2), elbow(sup, bend=22),
        arm(o, adduct=49, fwd=2), elbow(o, bend=22),
        pelvis(lean=3*s), chest(lean=-2*s, fwd=3),
        torso_move(z=0.008, x=0.008*s),
        head_move(nod=1),
        relaxed_hands(),
    )

_WC_L = _walk_contact("L")
anim("loops", "yurume", "Yürüme Döngüsü", 32, [
    (0.00, _WC_L),
    (0.25, _walk_passing("L")),
    (0.50, _walk_contact("R")),
    (0.75, _walk_passing("R")),
    (1.00, _WC_L),
], loop=True, sync_ik=True, icon='MOD_ARMATURE', preview_t=0.0,
   desc="Yerinde yürüme döngüsü (32 kare = 1 tam adım çifti). "
        "Hız çarpanıyla tempo ayarlanır")

# ---- Koşu Döngüsü ----
def _run_contact(fwd):
    o = "R" if fwd == "L" else "L"
    s = 1.0 if fwd == "L" else -1.0
    return _merge(
        thigh(fwd, fwd=38), knee(fwd, bend=28), foot(fwd, point=-10),
        thigh(o, fwd=-24), knee(o, bend=48), foot(o, point=30), toe(o, curl=-10),
        arm(o, adduct=45, fwd=34), elbow(o, bend=92),
        arm(fwd, adduct=45, fwd=-26), elbow(fwd, bend=88),
        pelvis(turn=-7*s), chest(turn=6*s, fwd=12),
        torso_move(z=-0.025), head_move(nod=-2),
        fists(),
    )

def _run_flight(next_fwd):
    o = "R" if next_fwd == "L" else "L"
    return _merge(
        thigh(next_fwd, fwd=44), knee(next_fwd, bend=78), foot(next_fwd, point=10),
        thigh(o, fwd=-8), knee(o, bend=88), foot(o, point=26),
        arm(o, adduct=45, fwd=18), elbow(o, bend=90),
        arm(next_fwd, adduct=45, fwd=-10), elbow(next_fwd, bend=88),
        chest(fwd=12), torso_move(z=0.022), head_move(nod=-2),
        fists(),
    )

_RC_L = _run_contact("L")
anim("loops", "kosu", "Koşu Döngüsü", 20, [
    (0.00, _RC_L),
    (0.25, _run_flight("R")),
    (0.50, _run_contact("R")),
    (0.75, _run_flight("L")),
    (1.00, _RC_L),
], loop=True, sync_ik=True, icon='MOD_ARMATURE', preview_t=0.0,
   desc="Yerinde koşu döngüsü (20 kare), havada kalış anlarıyla")

# ---- Obje Etkileşimi ----
_REACH_R = _merge(
    arm("R", adduct=27, fwd=56), elbow("R", bend=14),
    hand_shape("R", 0.05, spread=0.5),
    chest(fwd=5, turn=-4), head_move(nod=6),
    arm("L", adduct=52), elbow("L", bend=10), hand_shape("L", 0.15),
)
_HOLD_R = _merge(
    arm("R", adduct=40, fwd=38), elbow("R", bend=68, inward=16),
    wrist("R", twist=24),
    hand_shape("R", 0.55, thumb=0.4),
    chest(fwd=2), head_move(nod=9),
    eyes_look(0, -0.12),
    arm("L", adduct=52), elbow("L", bend=10), hand_shape("L", 0.15),
)
anim("objeler", "tek_el_tutma", "Tek Elle Obje Tutma", 45, [
    (0.00, _merge(arms_at_sides(51, 10), relaxed_hands())),
    (0.35, _REACH_R),
    (0.52, _merge(_REACH_R, hand_shape("R", 0.55, thumb=0.4))),
    (0.80, _HOLD_R),
    (1.00, _HOLD_R),
], loop=False, sync_ik=True, icon='OBJECT_DATA', preview_t=1.0,
   desc="Sağ elle uzanır, kavrar ve göğüs hizasında bakarak tutar")

_REACH_2 = _merge(
    arm("L", adduct=29, fwd=52), arm("R", adduct=29, fwd=52),
    elbow("L", bend=16, inward=12), elbow("R", bend=16, inward=12),
    wrist("L", twist=30), wrist("R", twist=30),
    hand_shape("L", 0.05, spread=0.4), hand_shape("R", 0.05, spread=0.4),
    chest(fwd=6), head_move(nod=7),
)
_HOLD_2 = _merge(
    arm("L", adduct=37, fwd=40), arm("R", adduct=37, fwd=40),
    elbow("L", bend=58, inward=24), elbow("R", bend=58, inward=24),
    wrist("L", twist=32), wrist("R", twist=32),
    hand_shape("L", 0.45, thumb=0.3), hand_shape("R", 0.45, thumb=0.3),
    chest(fwd=2), head_move(nod=10),
    eyes_look(0, -0.12),
)
anim("objeler", "iki_el_tutma", "İki Elle Obje Tutma", 50, [
    (0.00, _merge(arms_at_sides(51, 10), relaxed_hands())),
    (0.35, _REACH_2),
    (0.55, _merge(_REACH_2, hand_shape("L", 0.45, thumb=0.3),
                  hand_shape("R", 0.45, thumb=0.3))),
    (0.80, _HOLD_2),
    (1.00, _HOLD_2),
], loop=False, sync_ik=True, icon='OBJECT_DATA', preview_t=1.0,
   desc="İki elle önden uzanır, kavrar ve göğüs önünde tutar")

_SQUAT_REACH = _merge(
    torso_move(z=-0.33, y=0.01),
    thigh("L", fwd=68, out=10), thigh("R", fwd=68, out=10),
    knee("L", bend=96), knee("R", bend=96),
    chest(fwd=24), head_move(nod=10),
    arm("L", adduct=33, fwd=62), arm("R", adduct=33, fwd=62),
    elbow("L", bend=10, inward=10), elbow("R", bend=10, inward=10),
    wrist("L", twist=30), wrist("R", twist=30),
    hand_shape("L", 0.1, spread=0.4), hand_shape("R", 0.1, spread=0.4),
)
_SQUAT_GRIP = _merge(_SQUAT_REACH,
                     hand_shape("L", 0.4, thumb=0.3), hand_shape("R", 0.4, thumb=0.3))
_LIFT_HOLD = _merge(
    _HOLD_2, chest(fwd=-3),
)
anim("objeler", "yerden_kaldirma", "Yerden Obje Kaldırma (İki El)", 85, [
    (0.00, _merge(arms_at_sides(51, 10), relaxed_hands())),
    (0.25, _SQUAT_REACH),
    (0.42, _SQUAT_GRIP),
    (0.72, _merge(_LIFT_HOLD, torso_move(z=-0.05), knee("L", bend=14),
                  knee("R", bend=14), thigh("L", fwd=7), thigh("R", fwd=7))),
    (0.88, _LIFT_HOLD),
    (1.00, _LIFT_HOLD),
], loop=False, sync_ik=True, icon='OBJECT_DATA', preview_t=0.35,
   desc="Çömelir, iki elle kavrar, bacaklarla kalkarak objeyi taşır")

# ---- Mixamo Tarzı Geçiş Setleri ----
_STAND_N = _merge(arms_at_sides(51, 10), relaxed_hands())
_SIT_DRIVE = _merge(POSE_SIT_BASE, _HANDS_ON_LAP, pelvis(fwd=-4),
                    chest(fwd=6), foot("R", point=14))
_DUCK_IN = _merge(
    torso_move(z=-0.12, y=0.0),
    chest(fwd=20), head_move(nod=14),
    knee("L", bend=30), knee("R", bend=30),
    thigh("L", fwd=18), thigh("R", fwd=18),
    arm("R", adduct=13, fwd=54), elbow("R", bend=24),
    hand_shape("R", 0.3),
    arm("L", adduct=48, fwd=10), elbow("L", bend=30), hand_shape("L", 0.2),
    head_move(turn=-6),
)
_HALF_SIT = _merge(
    torso_move(z=-0.24, y=0.02),
    pelvis(fwd=-2), chest(fwd=12), head_move(nod=8),
    thigh("L", fwd=58, out=6), thigh("R", fwd=52, out=6),
    knee("L", bend=64), knee("R", bend=58),
    arm("R", adduct=25, fwd=40), elbow("R", bend=30), hand_shape("R", 0.3),
    arm("L", adduct=44, fwd=16), elbow("L", bend=40), hand_shape("L", 0.2),
)
anim("sets", "araca_binme", "Araca Binme (110k)", 110, [
    (0.00, _STAND_N),
    (0.10, _merge(_STAND_N, head_move(turn=-10, nod=4), chest(turn=-6))),
    (0.28, _DUCK_IN),
    (0.48, _HALF_SIT),
    (0.64, _merge(POSE_SIT_BASE, _REACH_WHEEL, pelvis(fwd=-4),
                  foot("R", point=14), head_move(nod=4))),
    (0.82, _SIT_DRIVE),
    (1.00, _SIT_DRIVE),
], loop=False, sync_ik=True, icon='AUTO', preview_t=0.48,
   desc="Ayakta → eğilip araca girme → koltuğa yerleşme → eller kucakta. "
        "Ardından 'Direksiyon Kavrama' ekleyin")

anim("sets", "aractan_inme", "Araçtan İnme (100k)", 100, [
    (0.00, _SIT_DRIVE),
    (0.16, _merge(POSE_SIT_BASE, pelvis(fwd=-2), chest(fwd=14, turn=8),
                  head_move(turn=12, nod=6),
                  arm("L", adduct=17, fwd=44), elbow("L", bend=18),
                  hand_shape("L", 0.3),
                  arm("R", adduct=44, fwd=20), elbow("R", bend=44),
                  hand_shape("R", 0.2), foot("R", point=14))),
    (0.38, _merge(_HALF_SIT, chest(turn=6), head_move(turn=8))),
    (0.58, _DUCK_IN),
    (0.78, _merge(_STAND_N, torso_move(z=-0.02), knee("L", bend=8),
                  knee("R", bend=8), chest(fwd=4), head_move(nod=2))),
    (1.00, _STAND_N),
], loop=False, sync_ik=True, icon='AUTO', preview_t=0.38,
   desc="Koltuktan → kapıya dönüş → eğilerek çıkış → ayakta toparlanma")

_DOOR_REACH = _merge(
    arm("R", adduct=25, fwd=50), elbow("R", bend=10),
    hand_shape("R", 0.08, spread=0.4),
    chest(fwd=6, turn=-3), head_move(nod=4),
    arm("L", adduct=52), elbow("L", bend=10), hand_shape("L", 0.15),
)
_DOOR_GRIP = _merge(_DOOR_REACH,
                    hand_shape("R", 0.55, thumb=0.4), wrist("R", twist=38))
_DOOR_PULL = _merge(
    arm("R", adduct=33, fwd=26), elbow("R", bend=52),
    wrist("R", twist=38),
    hand_shape("R", 0.55, thumb=0.4),
    chest(fwd=-6, turn=-6), head_move(nod=2),
    torso_move(y=0.05, z=-0.015),
    thigh("R", fwd=-8), knee("L", bend=10),
    arm("L", adduct=48, fwd=-6), elbow("L", bend=18), hand_shape("L", 0.2),
)
anim("sets", "kapi_acma", "Kapıyı Açma (80k)", 80, [
    (0.00, _STAND_N),
    (0.22, _DOOR_REACH),
    (0.38, _DOOR_GRIP),
    (0.62, _DOOR_PULL),
    (0.78, _merge(_DOOR_PULL, hand_shape("R", 0.1, spread=0.3),
                  arm("R", adduct=8, fwd=-14))),
    (1.00, _merge(_STAND_N, head_move(nod=-2))),
], loop=False, sync_ik=True, icon='AUTO', preview_t=0.62,
   desc="Kola uzanır, kavrar, geri adımla kapıyı çekip açar, bırakır")


# ---- Yavaş Yürüme Döngüsü (küçük adımlar, sakin tempo) ----
_SWC_L = _scaled(_walk_contact("L"), 0.62)
anim("loops", "yavas_yurume", "Yavaş Yürüme Döngüsü", 52, [
    (0.00, _SWC_L),
    (0.25, _scaled(_walk_passing("L"), 0.62)),
    (0.50, _scaled(_walk_contact("R"), 0.62)),
    (0.75, _scaled(_walk_passing("R"), 0.62)),
    (1.00, _SWC_L),
], loop=True, sync_ik=True, icon='MOD_ARMATURE', preview_t=0.0,
   desc="Küçük adımlı, sakin tempolu yürüyüş (52 karede bir adım çifti)")

# ---- Yerinde Adımlama ----
def _march_lift(lift):
    sup = "R" if lift == "L" else "L"
    s = 1.0 if lift == "L" else -1.0
    return _merge(
        thigh(lift, fwd=36), knee(lift, bend=70), foot(lift, point=14),
        thigh(sup, fwd=-1), knee(sup, bend=2),
        arm(sup, adduct=49, fwd=12), elbow(sup, bend=30),
        arm(lift, adduct=49, fwd=-8), elbow(lift, bend=26),
        pelvis(lean=-3*s), chest(lean=2*s, fwd=2),
        torso_move(z=0.004, x=-0.006*s),
        relaxed_hands(),
    )

_MARCH_DOWN = _merge(
    arms_at_sides(49, 22), relaxed_hands(),
    chest(fwd=2), torso_move(z=-0.006),
)
anim("loops", "adimlama", "Yerinde Adımlama", 30, [
    (0.00, _MARCH_DOWN),
    (0.25, _march_lift("L")),
    (0.50, _MARCH_DOWN),
    (0.75, _march_lift("R")),
    (1.00, _MARCH_DOWN),
], loop=True, sync_ik=True, icon='MOD_ARMATURE', preview_t=0.25,
   desc="Yerinde sayarak adımlama: dizler sırayla kalkar")

# ============================================================
#  UYGULAMA MOTORU
# ============================================================

def get_armature(context):
    props = context.scene.zebanim
    ob = props.target
    if ob and ob.type == 'ARMATURE':
        return ob
    ob = context.active_object
    if ob and ob.type == 'ARMATURE':
        return ob
    ob = bpy.data.objects.get(ARMATURE_NAME)
    if ob and ob.type == 'ARMATURE':
        return ob
    for o in context.scene.objects:
        if o.type == 'ARMATURE' and "torso" in o.pose.bones:
            return o
    return None

def _face_unit(arm_ob):
    jb = arm_ob.data.bones.get("jaw_master")
    return jb.length if jb else REF_JAW_LEN

def _body_scale(arm_ob):
    tb = arm_ob.data.bones.get("torso")
    return (tb.head_local.z / REF_TORSO_Z) if tb and REF_TORSO_Z else 1.0

_FACE_SET = set(FACE_BONES) | {"eyes", "eye.L", "eye.R"}

def _is_face_bone(name):
    return name in _FACE_SET

def anim_bone_names(a):
    bones = set()
    for _t, pose in a["keys"]:
        bones |= set(pose)
    return bones

def apply_pose(arm_ob, pose, influence=1.0, full_bone_set=None):
    """Pozu rest matrisleri üzerinden uygular. Şiddet (influence) hem
    rotasyonları hem konumları doğrusal ölçekler; 0 = rest, 1 = tam poz."""
    fu = _face_unit(arm_ob)
    ls = _body_scale(arm_ob)
    touched = []
    names = full_bone_set if full_bone_set is not None else set(pose)
    for name in names:
        pb = arm_ob.pose.bones.get(name)
        if pb is None:
            continue
        data = pose.get(name, {})
        rest3 = pb.bone.matrix_local.to_3x3()
        rot = data.get("r", (0.0, 0.0, 0.0))
        pb.rotation_mode = 'QUATERNION'
        if any(rot):
            e = Euler((math.radians(rot[0] * influence),
                       math.radians(rot[1] * influence),
                       math.radians(rot[2] * influence)), 'XYZ')
            m = rest3.inverted() @ e.to_matrix() @ rest3
            pb.rotation_quaternion = m.to_quaternion()
        else:
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        loc = data.get("l", (0.0, 0.0, 0.0))
        if any(loc):
            scale = fu if _is_face_bone(name) else ls
            v = Vector(loc) * scale * influence
            pb.location = rest3.inverted() @ v
        else:
            pb.location = (0.0, 0.0, 0.0)
        touched.append(pb)
    return touched

def reset_bones(arm_ob, names):
    for n in names:
        pb = arm_ob.pose.bones.get(n)
        if pb is None:
            continue
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)

# ------------------------------------------------------------
#  POZ HAFIZASI (anlık görüntü sistemi)
#  Her uygulamadan önce mevcut duruş otomatik saklanır;
#  "Önceki Poza Dön" ile adım adım geri gidilir.
# ------------------------------------------------------------
_HISTORY = {}        # armature adı -> [snapshot, ...] (en fazla 15)
_SAVED = {}          # armature adı -> elle kaydedilen snapshot
_HISTORY_MAX = 15

def snapshot_pose(arm_ob):
    """Tüm poz kemiklerinin anlık durumunu alır."""
    snap = {}
    for pb in arm_ob.pose.bones:
        snap[pb.name] = (
            tuple(pb.location),
            pb.rotation_mode,
            tuple(pb.rotation_quaternion) if pb.rotation_mode == 'QUATERNION'
            else tuple(pb.rotation_euler),
            tuple(pb.scale),
        )
    return snap

def restore_pose(arm_ob, snap):
    for name, (loc, rmode, rot, scale) in snap.items():
        pb = arm_ob.pose.bones.get(name)
        if pb is None:
            continue
        pb.location = loc
        pb.rotation_mode = rmode
        if rmode == 'QUATERNION':
            pb.rotation_quaternion = rot
        else:
            pb.rotation_euler = rot
        pb.scale = scale

def push_history(arm_ob):
    stack = _HISTORY.setdefault(arm_ob.name, [])
    stack.append(snapshot_pose(arm_ob))
    if len(stack) > _HISTORY_MAX:
        stack.pop(0)

def pop_history(arm_ob):
    stack = _HISTORY.get(arm_ob.name)
    if stack:
        return stack.pop()
    return None

def history_depth(arm_ob):
    return len(_HISTORY.get(arm_ob.name, []))

def hand_bones(side):
    out = []
    for f in ("thumb", "f_index", "f_middle", "f_ring", "f_pinky"):
        for i in ("01", "02", "03"):
            out.append("%s.%s.%s" % (f, i, side))
        out.append("%s.01_master.%s" % (f, side))
    return out

def sync_ik_targets(context, arm_ob, keyed=None):
    context.view_layer.update()
    pbs = arm_ob.pose.bones
    bs = _body_scale(arm_ob)
    for fk_n, ik_n, mid_n, root_n, pole_n, fallback in IK_LIMBS:
        fk, ik = pbs.get(fk_n), pbs.get(ik_n)
        if fk and ik:
            ik.matrix = fk.matrix.copy()
            context.view_layer.update()
        pole = pbs.get(pole_n)
        mid, root = pbs.get(mid_n), pbs.get(root_n)
        if pole and mid and root and fk:
            s = root.matrix.translation
            e = mid.matrix.translation
            h = fk.matrix.translation
            chord = h - s
            if chord.length > 1e-5:
                proj = s + chord * ((e - s).dot(chord) / chord.length_squared)
                d = e - proj
                if d.length > 1e-4:
                    target = e + d.normalized() * 0.5 * bs
                else:
                    target = e + fallback * bs
            else:
                target = e + fallback * bs
            m = pole.matrix.copy()
            m.translation = target
            pole.matrix = m
            context.view_layer.update()
        if keyed is not None:
            for n in (ik_n, pole_n):
                pb = pbs.get(n)
                if pb:
                    keyed.append(pb)

def insert_keys(pbs, frame):
    for pb in pbs:
        try:
            pb.keyframe_insert("location", frame=frame, group=pb.name)
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
        except RuntimeError:
            pass

def _fcurve_container(arm_ob):
    """Blender 5 slotted action uyumlu f-curve koleksiyonu (remove destekli)."""
    ad = arm_ob.animation_data
    if not ad or not ad.action:
        return None
    act = ad.action
    try:
        slot = ad.action_slot
        if slot is not None and act.layers:
            for layer in act.layers:
                for strip in layer.strips:
                    cb = strip.channelbag(slot)
                    if cb:
                        return cb.fcurves
    except AttributeError:
        pass
    try:
        return act.fcurves
    except AttributeError:
        return None

def _iter_fcurves(arm_ob):
    cont = _fcurve_container(arm_ob)
    return list(cont) if cont else []

def _bone_prefixes(bone_names):
    return tuple('pose.bones["%s"]' % n for n in bone_names)

def strip_cycle_modifiers(arm_ob, bone_names):
    """Verilen kemiklerin f-curve'lerindeki CYCLES modifier'ları kaldırır.
    Yeni fırınlamalar öncekilerin sonsuz döngüsü tarafından bozulmasın diye."""
    prefixes = _bone_prefixes(bone_names)
    n = 0
    for fc in _iter_fcurves(arm_ob):
        if fc.data_path.startswith(prefixes):
            for m in [m for m in fc.modifiers if m.type == 'CYCLES']:
                fc.modifiers.remove(m)
                n += 1
    return n

def add_cycle_modifiers(arm_ob, bone_names):
    """Sadece İLERİ yönde tekrar eden döngü modifier'ı ekler
    (geriye tekrar, animasyondan önceki kareleri bozuyordu)."""
    count = 0
    prefixes = _bone_prefixes(bone_names)
    for fc in _iter_fcurves(arm_ob):
        if fc.data_path.startswith(prefixes):
            if not any(m.type == 'CYCLES' for m in fc.modifiers):
                m = fc.modifiers.new('CYCLES')
                try:
                    m.mode_before = 'NONE'
                    m.mode_after = 'REPEAT'
                except AttributeError:
                    pass
                count += 1
    return count

def clear_key_range(arm_ob, bone_names, f0, f1):
    """Kemiklerin f-curve'lerinden [f0, f1] aralığındaki keyframe'leri siler."""
    cont = _fcurve_container(arm_ob)
    if cont is None:
        return 0
    prefixes = _bone_prefixes(bone_names)
    removed = 0
    for fc in list(cont):
        if not fc.data_path.startswith(prefixes):
            continue
        pts = [kp for kp in fc.keyframe_points
               if f0 - 0.5 <= kp.co.x <= f1 + 0.5]
        for kp in reversed(pts):
            try:
                fc.keyframe_points.remove(kp)
                removed += 1
            except RuntimeError:
                pass
        if len(fc.keyframe_points) == 0:
            try:
                cont.remove(fc)
            except RuntimeError:
                pass
    return removed

def clear_all_keys(arm_ob, bone_names):
    """Kemiklerin tüm f-curve'lerini kaldırır."""
    cont = _fcurve_container(arm_ob)
    if cont is None:
        return 0
    prefixes = _bone_prefixes(bone_names)
    n = 0
    for fc in list(cont):
        if fc.data_path.startswith(prefixes):
            try:
                cont.remove(fc)
                n += 1
            except RuntimeError:
                pass
    return n

# Fırınlama kayıtları: (armature adı, anim_id) -> [(f0, f1), ...]
_BAKES = {}

def record_bake(arm_ob, anim_id, f0, f1):
    _BAKES.setdefault((arm_ob.name, anim_id), []).append((f0, f1))

def anim_full_bones(a):
    bones = anim_bone_names(a)
    if a.get("sync_ik"):
        bones |= set(IK_HELPER_BONES)
    return bones

def bake_anim(context, arm_ob, a, start_frame, influence, dur_override=None,
              cycles=1, anim_id=None):
    """Animasyonu keyframe'lere döker.
    DOĞRU SIRALAMA (mevcut f-curve'lerin depsgraph değerlendirmesinde
    elle atanan pozu ezmemesi için):
      kareye git → FK pozunu uygula → FK'yı keyframe'le →
      depsgraph güncelle → IK'yı FK sonucuna senkronla → IK'yı keyframe'le
    """
    scn = context.scene
    dur = dur_override if dur_override else a["dur"]
    bones = anim_full_bones(a)
    total_cycles = max(1, cycles)
    f_end_est = start_frame + int(round(total_cycles * dur)) + 1

    # Eski fırınlamaların kalıntılarını temizle: sonsuz döngü modifier'ları
    # ve aynı aralıktaki eski keyframe'ler yeni animasyonu bozmasın
    strip_cycle_modifiers(arm_ob, bones)
    clear_key_range(arm_ob, bones, start_frame, f_end_est)

    saved_frame = scn.frame_current
    last_frame = start_frame
    anim_bones_only = anim_bone_names(a)
    for c in range(total_cycles):
        keys = a["keys"]
        for i, (t, pose) in enumerate(keys):
            if c > 0 and i == 0 and a["loop"]:
                continue
            frame = start_frame + int(round((c + t) * dur))
            scn.frame_set(frame)
            touched = apply_pose(arm_ob, pose, influence,
                                 full_bone_set=anim_bones_only)
            insert_keys(touched, frame)
            if a.get("sync_ik"):
                ik_touched = []
                sync_ik_targets(context, arm_ob, keyed=ik_touched)
                insert_keys(ik_touched, frame)
            last_frame = max(last_frame, frame)
    scn.frame_set(saved_frame)
    context.view_layer.update()
    if anim_id:
        record_bake(arm_ob, anim_id, start_frame, last_frame)
    return start_frame, last_frame

# ------------------------------------------------------------
#  Poz / önizleme uygulayıcıları (operatör + canlı şiddet ortak yolu)
# ------------------------------------------------------------

def _sync_ik_clean(context, arm_ob, keyed=None):
    """IK senkronu. NOT: Kare değişmediği sürece elle atanan poz değerleri
    depsgraph güncellemelerinde korunur; aksiyonu söküp takmak ise animasyonu
    yeniden değerlendirtip pozu EZİYORDU (v1.4 hatası). Doğrudan senkron yeterli."""
    sync_ik_targets(context, arm_ob, keyed=keyed)


def do_apply_static(context, arm_ob, pose_id, influence, key_it=False,
                    reset=True):
    entry = POSE_REGISTRY.get(pose_id)
    if entry is None:
        return None
    label, kind, data = entry
    props = context.scene.zebanim
    touched = []
    if kind == 'FULL':
        if reset:
            reset_bones(arm_ob, BODY_BONES)
            reset_bones(arm_ob, FACE_BONES)
            reset_bones(arm_ob, EYE_BONES)
        touched = apply_pose(arm_ob, data, influence)
        _sync_ik_clean(context, arm_ob, keyed=touched)
    elif kind == 'BODY':
        if reset:
            reset_bones(arm_ob, BODY_BONES)
        touched = apply_pose(arm_ob, data, influence)
        _sync_ik_clean(context, arm_ob, keyed=touched)
    elif kind == 'FACE':
        if reset:
            reset_bones(arm_ob, FACE_BONES)
        touched = apply_pose(arm_ob, data, influence)
    elif kind == 'EYES':
        if reset:
            reset_bones(arm_ob, EYE_BONES)
        touched = apply_pose(arm_ob, data, influence)
    elif kind == 'HAND':
        sides = {'LEFT': ["L"], 'RIGHT': ["R"],
                 'BOTH': ["L", "R"]}[props.hand_side]
        for side in sides:
            if reset:
                reset_bones(arm_ob, hand_bones(side))
            touched += apply_pose(arm_ob, _hand_pose(side, data), influence)
    if key_it and touched:
        insert_keys(touched, context.scene.frame_current)
    return label

def do_preview_anim(context, arm_ob, anim_id, influence):
    a = ANIMS.get(anim_id)
    if a is None:
        return None
    pose = sample_anim(a, a["preview_t"])
    bones = anim_bone_names(a)
    apply_pose(arm_ob, pose, influence, full_bone_set=bones)
    if a.get("sync_ik"):
        _sync_ik_clean(context, arm_ob)
    return a["label"]

# --- ŞİDDET DÜZELTMESİ: kaydırıcı sürüklenirken canlı yeniden uygulama ---
_updating = False

def _influence_update(self, context):
    """Şiddet çubuğu her değiştiğinde son seçilen poz/animasyonu
    yeni şiddetle anında yeniden uygular."""
    global _updating
    if _updating:
        return
    props = context.scene.zebanim
    sel = props.last_sel
    if not sel:
        return
    arm_ob = get_armature(context)
    if arm_ob is None:
        return
    _updating = True
    try:
        kind, _, ident = sel.partition(":")
        if kind == "anim":
            do_preview_anim(context, arm_ob, ident, props.influence)
        elif kind == "pose":
            do_apply_static(context, arm_ob, ident, props.influence,
                            key_it=False, reset=True)
    except Exception:
        pass
    finally:
        _updating = False

# ============================================================
#  ÖZELLİKLER
# ============================================================
class ZEBANIM_Props(bpy.types.PropertyGroup):
    target: PointerProperty(
        name="Rig", type=bpy.types.Object,
        poll=lambda self, ob: ob.type == 'ARMATURE',
        description="Hedef armature (boşsa otomatik bulunur)")
    influence: FloatProperty(
        name="Şiddet", default=1.0, min=0.0, max=2.0, subtype='FACTOR',
        update=_influence_update,
        description="Seçili poz/animasyonun yoğunluğu — çubuğu sürüklerken "
                    "sonuç CANLI güncellenir (1.0 tam, altı yumuşak, üstü abartılı)")
    speed: FloatProperty(
        name="Hız", default=1.0, min=0.25, max=3.0, subtype='FACTOR',
        description="Animasyon hızı çarpanı — 2.0 iki kat hızlı (yarı süre)")
    cycles: IntProperty(
        name="Tekrar", default=1, min=1, max=50,
        description="Döngü animasyonunun kaç kez fırınlanacağı")
    use_cycle_mod: BoolProperty(
        name="Sonsuz Döngü (Cycles Modifier)", default=True,
        description="Döngü animasyonlarını f-curve modifier ile sonsuza dek tekrarlatır")
    auto_play: BoolProperty(
        name="Fırınlayınca Oynat", default=True,
        description="Animasyon keyframe'lendikten sonra zaman çizelgesini başa alıp "
                    "otomatik oynatır")
    hand_side: EnumProperty(
        name="El", items=[('LEFT', "Sol", ""), ('RIGHT', "Sağ", ""),
                          ('BOTH', "Her İkisi", "")],
        default='BOTH', description="El pozlarının uygulanacağı taraf")
    last_sel: StringProperty(default="", options={'HIDDEN'})
    # Otomatik göz kırpma
    blink_start: IntProperty(name="Başlangıç", default=1, min=0)
    blink_end: IntProperty(name="Bitiş", default=250, min=1)
    blink_min_gap: IntProperty(name="En Az Aralık", default=60, min=10)
    blink_max_gap: IntProperty(name="En Çok Aralık", default=140, min=12)
    blink_seed: IntProperty(name="Tohum", default=1, min=0)

# ============================================================
#  OPERATÖRLER
# ============================================================
class ZEBANIM_OT_pose(bpy.types.Operator):
    bl_idname = "zebanim.pose"
    bl_label = "Poz Uygula"
    bl_description = ("Pozu uygular. Şiddet çubuğunu sürükleyerek yoğunluğu "
                      "canlı ayarlayabilirsiniz")
    bl_options = {'REGISTER', 'UNDO'}

    pose_id: StringProperty()
    key_it: BoolProperty(default=False)

    def execute(self, context):
        props = context.scene.zebanim
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        push_history(arm_ob)
        label = do_apply_static(context, arm_ob, self.pose_id,
                                props.influence, key_it=self.key_it)
        if label is None:
            return {'CANCELLED'}
        props.last_sel = "pose:" + self.pose_id
        if self.key_it:
            self.report({'INFO'}, "%s → %d. kareye keyframe'lendi"
                        % (label, context.scene.frame_current))
        else:
            ad = arm_ob.animation_data
            if ad and ad.action:
                self.report({'INFO'}, "Uygulandı: %s — sahnede animasyon var; "
                            "kalıcı olması için anahtar ikonuyla keyframe'leyin"
                            % label)
            else:
                self.report({'INFO'}, "Uygulandı: %s (şiddetle oynayabilirsiniz)"
                            % label)
        return {'FINISHED'}


class ZEBANIM_OT_preview(bpy.types.Operator):
    bl_idname = "zebanim.preview"
    bl_label = "Önizle"
    bl_description = ("Animasyonun temsilî anını poz olarak gösterir "
                      "(keyframe eklemez). Şiddet çubuğu canlı çalışır")
    bl_options = {'REGISTER', 'UNDO'}

    anim_id: StringProperty()

    def execute(self, context):
        props = context.scene.zebanim
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        push_history(arm_ob)
        label = do_preview_anim(context, arm_ob, self.anim_id, props.influence)
        if label is None:
            return {'CANCELLED'}
        props.last_sel = "anim:" + self.anim_id
        self.report({'INFO'}, "Önizleme: %s" % label)
        return {'FINISHED'}


class ZEBANIM_OT_bake(bpy.types.Operator):
    bl_idname = "zebanim.bake"
    bl_label = "Keyframe'le"
    bl_description = ("Animasyonu geçerli kareden başlayarak keyframe'lere döker. "
                      "Şiddet ve Hız ayarları uygulanır")
    bl_options = {'REGISTER', 'UNDO'}

    anim_id: StringProperty()

    def execute(self, context):
        props = context.scene.zebanim
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        a = ANIMS.get(self.anim_id)
        if a is None:
            return {'CANCELLED'}
        props.last_sel = "anim:" + self.anim_id
        push_history(arm_ob)
        try:
            if context.screen.is_animation_playing:
                bpy.ops.screen.animation_cancel(restore_frame=False)
        except Exception:
            pass
        dur = max(4, int(round(a["dur"] / props.speed)))
        cycles = props.cycles if a["loop"] else 1
        f0, f1 = bake_anim(context, arm_ob, a,
                           context.scene.frame_current,
                           props.influence, dur_override=dur, cycles=cycles,
                           anim_id=self.anim_id)
        msg = "%s → %d-%d karelerine ANİMASYON yazıldı" % (a["label"], f0, f1)
        if a["loop"] and props.use_cycle_mod:
            n = add_cycle_modifiers(arm_ob, anim_bone_names(a))
            msg += " • sonsuz döngüde"
        scn = context.scene
        if scn.frame_end < f1:
            scn.frame_end = f1 + (dur if a["loop"] else 10)
        if props.auto_play:
            scn.frame_current = f0
            try:
                if not context.screen.is_animation_playing:
                    bpy.ops.screen.animation_play()
            except Exception:
                pass
        self.report({'INFO'}, msg)
        return {'FINISHED'}


class ZEBANIM_OT_auto_blink(bpy.types.Operator):
    bl_idname = "zebanim.auto_blink"
    bl_label = "Otomatik Kırpma Fırınla"
    bl_description = ("Belirtilen kare aralığına rastgele aralıklarla "
                      "göz kırpma keyframe'leri döker")
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.zebanim
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        a = ANIMS["kirpma"]
        push_history(arm_ob)
        rng = random.Random(props.blink_seed)
        f = props.blink_start + rng.randint(10, 40)
        count = 0
        lo = min(props.blink_min_gap, props.blink_max_gap)
        hi = max(props.blink_min_gap, props.blink_max_gap)
        while f < props.blink_end - a["dur"]:
            saved = context.scene.frame_current
            bake_anim(context, arm_ob, a, f, props.influence,
                      anim_id="kirpma")
            context.scene.frame_current = saved
            count += 1
            f += rng.randint(lo, hi)
        self.report({'INFO'}, "%d göz kırpma yerleştirildi (%d-%d)"
                    % (count, props.blink_start, props.blink_end))
        return {'FINISHED'}


class ZEBANIM_OT_delete_anim(bpy.types.Operator):
    bl_idname = "zebanim.delete_anim"
    bl_label = "Animasyonu Sil"
    bl_description = ("Bu animasyonun fırınlanmış keyframe'lerini ve döngü "
                      "modifier'larını siler. Fırınlama kaydı yoksa animasyonun "
                      "kemiklerindeki TÜM keyframe'leri temizler")
    bl_options = {'REGISTER', 'UNDO'}

    anim_id: StringProperty()

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        a = ANIMS.get(self.anim_id)
        if a is None:
            return {'CANCELLED'}
        try:
            if context.screen.is_animation_playing:
                bpy.ops.screen.animation_cancel(restore_frame=False)
        except Exception:
            pass
        bones = anim_full_bones(a)
        strip_cycle_modifiers(arm_ob, bones)
        ranges = _BAKES.pop((arm_ob.name, self.anim_id), None)
        removed = 0
        if ranges:
            for f0, f1 in ranges:
                removed += clear_key_range(arm_ob, bones, f0, f1)
            msg = "%s: %d aralıktan %d keyframe silindi" % (
                a["label"], len(ranges), removed)
        else:
            removed = clear_all_keys(arm_ob, bones)
            msg = "%s: kayıt bulunamadı, kemiklerinin tüm eğrileri silindi (%d)" % (
                a["label"], removed)
        reset_bones(arm_ob, bones)
        context.view_layer.update()
        self.report({'INFO'}, msg)
        return {'FINISHED'}


class ZEBANIM_OT_delete_all_keys(bpy.types.Operator):
    bl_idname = "zebanim.delete_all_keys"
    bl_label = "Tüm Animasyonları Sil"
    bl_description = ("Bu eklentinin kullandığı tüm kemiklerdeki keyframe'leri, "
                      "eğrileri ve döngü modifier'larını siler; karakteri rest "
                      "pozuna döndürür")
    bl_options = {'REGISTER', 'UNDO'}

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        try:
            if context.screen.is_animation_playing:
                bpy.ops.screen.animation_cancel(restore_frame=False)
        except Exception:
            pass
        all_bones = (set(BODY_BONES) | set(FACE_BONES) | set(EYE_BONES)
                     | set(hand_bones("L")) | set(hand_bones("R"))
                     | set(IK_HELPER_BONES))
        n = clear_all_keys(arm_ob, all_bones)
        for key in [k for k in _BAKES if k[0] == arm_ob.name]:
            _BAKES.pop(key, None)
        reset_bones(arm_ob, all_bones)
        context.view_layer.update()
        self.report({'INFO'}, "%d f-curve silindi, karakter sıfırlandı" % n)
        return {'FINISHED'}


class ZEBANIM_OT_key_current(bpy.types.Operator):
    bl_idname = "zebanim.key_current"
    bl_label = "Mevcut Şiddeti Keyframe'le"
    bl_description = ("Seçili poz/animasyonun ŞU ANKİ şiddetle uygulanmış hâlini "
                      "geçerli kareye keyframe'ler. Şiddet çubuğuyla ayarla, "
                      "bu tuşla sabitle")
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.zebanim
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        sel = props.last_sel
        kind, _, ident = sel.partition(":")
        names = set()
        if kind == "anim" and ident in ANIMS:
            a = ANIMS[ident]
            names = anim_bone_names(a)
            if a.get("sync_ik"):
                names |= set(IK_HELPER_BONES)
        elif kind == "pose" and ident in POSE_REGISTRY:
            _label, pkind, data = POSE_REGISTRY[ident]
            if pkind in ('BODY', 'FULL'):
                names = set(data) | set(IK_HELPER_BONES)
            elif pkind == 'HAND':
                sides = {'LEFT': ["L"], 'RIGHT': ["R"],
                         'BOTH': ["L", "R"]}[props.hand_side]
                for s in sides:
                    names |= set(_hand_pose(s, data))
            else:
                names = set(data)
        else:
            names = set(BODY_BONES) | set(FACE_BONES) | set(EYE_BONES)
        pbs = [arm_ob.pose.bones.get(n) for n in names]
        pbs = [pb for pb in pbs if pb]
        insert_keys(pbs, context.scene.frame_current)
        self.report({'INFO'}, "%d kemik %d. kareye keyframe'lendi (şiddet %.2f)"
                    % (len(pbs), context.scene.frame_current, props.influence))
        return {'FINISHED'}


class ZEBANIM_OT_undo_pose(bpy.types.Operator):
    bl_idname = "zebanim.undo_pose"
    bl_label = "Önceki Poza Dön"
    bl_description = ("Karakteri son uygulamadan önceki duruşuna geri getirir. "
                      "Art arda basarak 15 adıma kadar geriye gidilebilir")
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        snap = pop_history(arm_ob)
        if snap is None:
            self.report({'WARNING'}, "Geri dönülecek önceki poz yok")
            return {'CANCELLED'}
        restore_pose(arm_ob, snap)
        context.scene.zebanim.last_sel = ""
        context.view_layer.update()
        self.report({'INFO'}, "Önceki poza dönüldü (%d adım kaldı)"
                    % history_depth(arm_ob))
        return {'FINISHED'}


class ZEBANIM_OT_save_snapshot(bpy.types.Operator):
    bl_idname = "zebanim.save_snapshot"
    bl_label = "Konumu Kaydet"
    bl_description = ("Karakterin şu anki duruşunu hafızaya alır. "
                      "'Kayıtlı Konuma Dön' ile istediğiniz an geri çağırırsınız")
    bl_options = {'REGISTER'}

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        _SAVED[arm_ob.name] = snapshot_pose(arm_ob)
        self.report({'INFO'}, "Konum kaydedildi: %s" % arm_ob.name)
        return {'FINISHED'}


class ZEBANIM_OT_restore_snapshot(bpy.types.Operator):
    bl_idname = "zebanim.restore_snapshot"
    bl_label = "Kayıtlı Konuma Dön"
    bl_description = "Karakteri 'Konumu Kaydet' ile saklanan duruşa geri getirir"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            self.report({'ERROR'}, "Sahnede uygun rig bulunamadı")
            return {'CANCELLED'}
        snap = _SAVED.get(arm_ob.name)
        if snap is None:
            self.report({'WARNING'},
                        "Kayıtlı konum yok — önce 'Konumu Kaydet' kullanın")
            return {'CANCELLED'}
        push_history(arm_ob)
        restore_pose(arm_ob, snap)
        context.scene.zebanim.last_sel = ""
        context.view_layer.update()
        self.report({'INFO'}, "Kayıtlı konuma dönüldü")
        return {'FINISHED'}


class ZEBANIM_OT_reset(bpy.types.Operator):
    bl_idname = "zebanim.reset"
    bl_label = "Sıfırla"
    bl_description = "Seçili bölgeyi rest pozuna döndürür (keyframe silmez)"
    bl_options = {'REGISTER', 'UNDO'}

    region: EnumProperty(items=[
        ('BODY', "Gövde", ""), ('FACE', "Yüz", ""),
        ('EYES', "Gözler", ""), ('HANDS', "Eller", ""), ('ALL', "Tümü", "")])

    def execute(self, context):
        arm_ob = get_armature(context)
        if arm_ob is None:
            return {'CANCELLED'}
        push_history(arm_ob)
        if self.region in ('BODY', 'ALL'):
            reset_bones(arm_ob, BODY_BONES)
        if self.region in ('FACE', 'ALL'):
            reset_bones(arm_ob, FACE_BONES)
        if self.region in ('EYES', 'ALL'):
            reset_bones(arm_ob, EYE_BONES)
        if self.region in ('HANDS', 'ALL'):
            reset_bones(arm_ob, hand_bones("L") + hand_bones("R"))
        context.scene.zebanim.last_sel = ""
        context.view_layer.update()
        return {'FINISHED'}

# ============================================================
#  ARAYÜZ
# ============================================================
def _anim_rows(layout, cat_id):
    col = layout.column(align=True)
    for key in ANIM_ORDER.get(cat_id, []):
        a = ANIMS[key]
        row = col.row(align=True)
        row.scale_y = 1.15
        # Ana tuş: animasyonu keyframe'lere döker ve oynatır (Mixamo tarzı)
        op = row.operator("zebanim.bake", text=a["label"], icon='PLAY')
        op.anim_id = key
        sub = row.row(align=True)
        sub.scale_x = 0.9
        # Göz: tek karelik poz önizlemesi (keyframe eklemez)
        op = sub.operator("zebanim.preview", text="", icon='HIDE_OFF')
        op.anim_id = key
        # Çöp: bu animasyonun keyframe'lerini sil
        op = sub.operator("zebanim.delete_anim", text="", icon='TRASH')
        op.anim_id = key


_PREFIX_REGION = {"body.": 'BODY', "face.": 'FACE',
                  "eyes.": 'EYES', "hand.": 'HANDS', "extra.": 'ALL'}

def _pose_rows(layout, items, prefix):
    region = _PREFIX_REGION.get(prefix, 'ALL')
    col = layout.column(align=True)
    for key, label, _pose in items:
        row = col.row(align=True)
        row.scale_y = 1.1
        op = row.operator("zebanim.pose", text=label)
        op.pose_id = prefix + key
        op.key_it = False
        sub = row.row(align=True)
        sub.scale_x = 0.9
        op = sub.operator("zebanim.pose", text="", icon='KEYFRAME_HLT')
        op.pose_id = prefix + key
        op.key_it = True
        op = sub.operator("zebanim.reset", text="", icon='LOOP_BACK')
        op.region = region


class ZEBANIM_PT_main(bpy.types.Panel):
    bl_label = "Zeb Animasyon Kütüphanesi"
    bl_idname = "ZEBANIM_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Zeb Anim"

    def draw(self, context):
        layout = self.layout
        props = context.scene.zebanim
        arm_ob = get_armature(context)

        box = layout.box()
        row = box.row(align=True)
        row.prop(props, "target", text="")
        if arm_ob is None:
            box.label(text="Rig bulunamadı!", icon='ERROR')
            return
        row.label(text="", icon='CHECKMARK')

        # En üstte: tümünü sıfırla + tüm animasyonları sil
        row = layout.row(align=True)
        row.scale_y = 1.35
        row.operator("zebanim.reset", text="Tümünü Sıfırla",
                     icon='FILE_REFRESH').region = 'ALL'
        row.operator("zebanim.delete_all_keys", text="Animasyonları Sil",
                     icon='TRASH')

        box = layout.box()
        box.label(text="Animasyon Ayarları", icon='SETTINGS')
        row = box.row(align=True)
        row.scale_y = 1.25
        row.prop(props, "influence", slider=True)
        sub = row.row(align=True)
        sub.scale_x = 1.0
        sub.operator("zebanim.key_current", text="", icon='KEYFRAME_HLT')
        if props.last_sel:
            _k, _, ident = props.last_sel.partition(":")
            name = ""
            if _k == "anim" and ident in ANIMS:
                name = ANIMS[ident]["label"]
            elif _k == "pose" and ident in POSE_REGISTRY:
                name = POSE_REGISTRY[ident][0]
            if name:
                box.label(text="Seçili: %s" % name, icon='RADIOBUT_ON')
        col = box.column(align=True)
        col.prop(props, "speed", slider=True)
        row = box.row(align=True)
        row.prop(props, "cycles")
        row.prop(props, "use_cycle_mod", text="Sonsuz", toggle=True,
                 icon='FILE_REFRESH')
        box.prop(props, "auto_play", icon='PLAY')
        col = box.column(align=True)
        col.label(text="Animasyon adı = keyframe'le + oynat", icon='PLAY')
        col.label(text="Göz = poz önizleme • Anahtar = poz keyframe'le",
                  icon='INFO')

        # Hızlı geri alma
        row = layout.row(align=True)
        row.scale_y = 1.3
        depth = history_depth(arm_ob)
        sub = row.row(align=True)
        sub.enabled = depth > 0
        sub.operator("zebanim.undo_pose",
                     text="Önceki Poza Dön (%d)" % depth, icon='LOOP_BACK')


class _SubPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Zeb Anim"
    bl_parent_id = "ZEBANIM_PT_main"
    bl_options = {'DEFAULT_CLOSED'}


class ZEBANIM_PT_loops(_SubPanel, bpy.types.Panel):
    bl_label = "Döngü Animasyonları"
    bl_idname = "ZEBANIM_PT_loops"

    def draw(self, context):
        _anim_rows(self.layout, "loops")


class ZEBANIM_PT_blink(_SubPanel, bpy.types.Panel):
    bl_label = "Göz Kırpma"
    bl_idname = "ZEBANIM_PT_blink"

    def draw(self, context):
        layout = self.layout
        props = context.scene.zebanim
        _anim_rows(layout, "blink")
        box = layout.box()
        box.label(text="Otomatik Göz Kırpma", icon='TIME')
        row = box.row(align=True)
        row.prop(props, "blink_start")
        row.prop(props, "blink_end")
        row = box.row(align=True)
        row.prop(props, "blink_min_gap")
        row.prop(props, "blink_max_gap")
        box.prop(props, "blink_seed")
        r = box.row()
        r.scale_y = 1.3
        r.operator("zebanim.auto_blink", icon='KEYFRAME_HLT')


class ZEBANIM_PT_wheel(_SubPanel, bpy.types.Panel):
    bl_label = "Direksiyon"
    bl_idname = "ZEBANIM_PT_wheel"

    def draw(self, context):
        layout = self.layout
        _pose_rows(layout, [("p_direksiyon", "Direksiyon Pozu", None)], "body.")
        _anim_rows(layout, "wheel")


class ZEBANIM_PT_objects(_SubPanel, bpy.types.Panel):
    bl_label = "Obje Etkileşimi"
    bl_idname = "ZEBANIM_PT_objects"

    def draw(self, context):
        _anim_rows(self.layout, "objeler")


class ZEBANIM_PT_sets(_SubPanel, bpy.types.Panel):
    bl_label = "Animasyon Setleri"
    bl_idname = "ZEBANIM_PT_sets"

    def draw(self, context):
        _anim_rows(self.layout, "sets")


class ZEBANIM_PT_extra(_SubPanel, bpy.types.Panel):
    bl_label = "Ekstra — Sahne Pozları"
    bl_idname = "ZEBANIM_PT_extra"

    def draw(self, context):
        self.layout.label(text="Gövde + yüz ifadesi birlikte uygulanır",
                          icon='INFO')
        _pose_rows(self.layout, STATIC_EXTRA, "extra.")


class ZEBANIM_PT_poselib(_SubPanel, bpy.types.Panel):
    bl_label = "Poz Kütüphanesi — Gövde"
    bl_idname = "ZEBANIM_PT_poselib"

    def draw(self, context):
        pass


class ZEBANIM_PT_facelib(_SubPanel, bpy.types.Panel):
    bl_label = "Yüz İfadeleri"
    bl_idname = "ZEBANIM_PT_facelib"

    def draw(self, context):
        pass


def _make_body_panel(cat_id, title):
    class Panel(_SubPanel, bpy.types.Panel):
        bl_label = title
        bl_idname = "ZEBANIM_PT_body_" + cat_id
        bl_parent_id = "ZEBANIM_PT_poselib"

        def draw(self, context):
            _pose_rows(self.layout, STATIC_BODY.get(cat_id, []), "body.")
    Panel.__name__ = "ZEBANIM_PT_body_" + cat_id
    return Panel


def _make_face_panel(cat_id, title):
    class Panel(_SubPanel, bpy.types.Panel):
        bl_label = title
        bl_idname = "ZEBANIM_PT_face_" + cat_id
        bl_parent_id = "ZEBANIM_PT_facelib"

        def draw(self, context):
            _pose_rows(self.layout, STATIC_FACE.get(cat_id, []), "face.")
    Panel.__name__ = "ZEBANIM_PT_face_" + cat_id
    return Panel


_body_panels = [_make_body_panel(cid, t) for cid, t in BODY_CATEGORIES]
_face_panels = [_make_face_panel(cid, t) for cid, t in FACE_CATEGORIES]


class ZEBANIM_PT_eyes(_SubPanel, bpy.types.Panel):
    bl_label = "Göz İfadeleri"
    bl_idname = "ZEBANIM_PT_eyes"

    def draw(self, context):
        _pose_rows(self.layout, STATIC_EYES, "eyes.")


class ZEBANIM_PT_hands(_SubPanel, bpy.types.Panel):
    bl_label = "El Pozları"
    bl_idname = "ZEBANIM_PT_hands"

    def draw(self, context):
        layout = self.layout
        props = context.scene.zebanim
        row = layout.row(align=True)
        row.prop(props, "hand_side", expand=True)
        _pose_rows(layout, [(k, l, None) for k, l in STATIC_HANDS], "hand.")


class ZEBANIM_PT_reset(_SubPanel, bpy.types.Panel):
    bl_label = "Sıfırlama ve Geri Alma"
    bl_idname = "ZEBANIM_PT_reset"

    def draw(self, context):
        layout = self.layout
        arm_ob = get_armature(context)

        box = layout.box()
        box.label(text="Poz Hafızası", icon='RECOVER_LAST')
        r = box.row()
        r.scale_y = 1.2
        depth = history_depth(arm_ob) if arm_ob else 0
        sub = r.row()
        sub.enabled = depth > 0
        sub.operator("zebanim.undo_pose",
                     text="Önceki Poza Dön (%d)" % depth, icon='LOOP_BACK')
        row = box.row(align=True)
        row.operator("zebanim.save_snapshot", icon='EXPORT')
        sub = row.row(align=True)
        sub.enabled = bool(arm_ob and _SAVED.get(arm_ob.name))
        sub.operator("zebanim.restore_snapshot", icon='IMPORT')

        box = layout.box()
        box.label(text="Animasyon Temizliği", icon='TRASH')
        r = box.row()
        r.scale_y = 1.2
        r.operator("zebanim.delete_all_keys", icon='TRASH')

        box = layout.box()
        box.label(text="Rest Pozuna Sıfırla", icon='FILE_REFRESH')
        row = box.row(align=True)
        row.operator("zebanim.reset", text="Gövde").region = 'BODY'
        row.operator("zebanim.reset", text="Yüz").region = 'FACE'
        row = box.row(align=True)
        row.operator("zebanim.reset", text="Gözler").region = 'EYES'
        row.operator("zebanim.reset", text="Eller").region = 'HANDS'
        r = box.row()
        r.scale_y = 1.2
        r.operator("zebanim.reset", text="Tümünü Sıfırla",
                   icon='FILE_REFRESH').region = 'ALL'


class ZEBANIM_PT_rig(_SubPanel, bpy.types.Panel):
    bl_label = "Rig Ayarları"
    bl_idname = "ZEBANIM_PT_rig"

    def draw(self, context):
        layout = self.layout
        arm_ob = get_armature(context)
        if arm_ob is None:
            return
        pbs = arm_ob.pose.bones
        for bone_n, prop_n, label in (
                ("upper_arm_parent.L", "IK_FK", "Sol Kol IK↔FK"),
                ("upper_arm_parent.R", "IK_FK", "Sağ Kol IK↔FK"),
                ("thigh_parent.L", "IK_FK", "Sol Bacak IK↔FK"),
                ("thigh_parent.R", "IK_FK", "Sağ Bacak IK↔FK"),
                ("torso", "neck_follow", "Boyun Takibi"),
                ("torso", "head_follow", "Baş Takibi"),
                ("jaw_master", "mouth_lock", "Ağız Kilidi"),
                ("eyes", "eyes_follow", "Gözler Başı Takip")):
            pb = pbs.get(bone_n)
            if pb and prop_n in pb.keys():
                layout.prop(pb, '["%s"]' % prop_n, text=label, slider=True)

# ============================================================
#  KAYIT
# ============================================================
_classes = [
    ZEBANIM_Props,
    ZEBANIM_OT_pose,
    ZEBANIM_OT_preview,
    ZEBANIM_OT_bake,
    ZEBANIM_OT_auto_blink,
    ZEBANIM_OT_delete_anim,
    ZEBANIM_OT_delete_all_keys,
    ZEBANIM_OT_key_current,
    ZEBANIM_OT_undo_pose,
    ZEBANIM_OT_save_snapshot,
    ZEBANIM_OT_restore_snapshot,
    ZEBANIM_OT_reset,
    ZEBANIM_PT_main,
    ZEBANIM_PT_loops,
    ZEBANIM_PT_blink,
    ZEBANIM_PT_wheel,
    ZEBANIM_PT_objects,
    ZEBANIM_PT_sets,
    ZEBANIM_PT_extra,
    ZEBANIM_PT_poselib,
    *_body_panels,
    ZEBANIM_PT_facelib,
    *_face_panels,
    ZEBANIM_PT_eyes,
    ZEBANIM_PT_hands,
    ZEBANIM_PT_reset,
    ZEBANIM_PT_rig,
]


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.zebanim = PointerProperty(type=ZEBANIM_Props)


def unregister():
    del bpy.types.Scene.zebanim
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
