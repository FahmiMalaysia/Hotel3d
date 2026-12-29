"""Meja Kaunter Resepsi — reception counter (`public/assets/models/kaunter.glb`).

Dibina seperti perabot sebenar, bukan satu kotak bertekstur:

* **Papan atas (counter top)** ialah 5 papan kayu oak berasingan, setiap satu kotak
  berchamfer dengan sendi 2.5 mm. Grain setiap papan diambil dari imej oak sebenar
  (`textures/room/kayu_kaunter.png`) dan dianjak supaya lima papan tidak memaparkan
  corak yang sama — bukan garisan yang dilukis oleh kod.
* **Hadapan** ialah 27 papan walnut menegak (grain menegak dari imej), 4 mm celah,
  di atas papan bayang gelap. Celah 4 mm itu nampak sebagai garis nipis; dulu celahnya
  180 mm sehingga nampak seperti tali tebal.
* **Lip acuan** 14 mm di bawah papan atas, menonjol 3 mm keliling (kaunter sebenar
  memang ada lip untuk menahan tumpahan).
* **Tendangan kaki** (toe kick) masuk 90 mm — jadi kabinet tidak berdiri macam blok
  atas lantai, ada bayang di bawahnya.
* Jalur **loyang** pada tendangan dan satu inlay loyang di bawah papan atas.
* **Panel hujung** walnut pada kedua-dua sisi + **panel belakang** supaya kaunter
  nampak siap dari arah laluan.
* **Permukaan kerja staf** pada 0.886 m di belakang (lebih rendah daripada kaunter
  pelanggan 1.05 m).

Saiz diselaraskan dengan kotak perlanggaran sedia ada (`STATIC_OBSTACLES` id `kaunter`:
4.10 × 0.90 m tinggi 1.05) supaya tiada apa-apa yang bergerak dalam permainan.

Bina:  python3 tools/asset-foundry/foundry.py model tools/asset-foundry/models/kaunter_resepsi.py
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, planar_uv

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- dimensi (meter), asal di tengah lantai ------------------------------------------
W, D, H = 4.10, 0.90, 1.05
CARCASS_W, CARCASS_D = 4.06, 0.82
CARCASS_Z = -0.02  # badan berundur supaya papan atas menjurai 30 mm di hadapan
CARCASS_TOP = 0.885
TOE_H, TOE_INSET = 0.10, 0.09

PLANK_W, PLANK_GAP, PLANK_T = 0.145, 0.004, 0.018
PLANK_BOTTOM, PLANK_TOP = 0.100, 0.925
OVERHANG = 0.030  # papan atas menjurai 30 mm melepasi papan hadapan
PLANK_Z = D / 2 - OVERHANG - PLANK_T / 2  # hadapan papan

BOARD_N, BOARD_T, BOARD_GAP = 5, 0.042, 0.0025
BOARD_W = (D - BOARD_GAP * (BOARD_N - 1)) / BOARD_N
TOP_Y = H - BOARD_T / 2  # pusat ketebalan papan atas
END_TOP = H - BOARD_T - 0.004  # hujung panel naik ke bawah papan atas


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_oak = registry.register(
        "kaunter_oak", preset="wood", albedo_path=TEX_DIR / "kayu_kaunter.png",
        max_dim=512, jpeg_quality=86, base_color=(214, 190, 168, 255),
        roughness=0.34, metallic=0.0,
    )
    m_walnut = registry.register(
        "kaunter_walnut", preset="wood", albedo_path=TEX_DIR / "kayu_kaunter_panel.png",
        max_dim=512, jpeg_quality=84, base_color=(226, 206, 196, 255),
        roughness=0.40, metallic=0.0,
    )
    m_brass = registry.register(
        "kaunter_brass", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.26, metallic=0.94,
    )
    m_shadow = registry.register(
        "kaunter_reveal", preset="paint", base_color=(26, 20, 16, 255),
        roughness=0.78, metallic=0.0,
    )

    # Kumpul mengikut bahan: satu mesh setiap bahan = 4 draw call, bukan 45.
    groups: dict[str, list[trimesh.Trimesh]] = {"oak": [], "walnut": [], "brass": [], "shadow": []}

    def put(group: str, mesh: trimesh.Trimesh, position) -> None:
        groups[group].append(apply_transform(mesh, position=position))

    # --- kabinet + tendangan kaki ----------------------------------------------------
    toe = beveled_box([CARCASS_W - 0.06, TOE_H, CARCASS_D - TOE_INSET - 0.02], bevel=0.004, segments=1, uv_scale=1.0)
    put("shadow", toe, (0.0, TOE_H / 2, CARCASS_Z - (CARCASS_D / 2) + (CARCASS_D - TOE_INSET - 0.02) / 2))

    carcass = beveled_box([CARCASS_W, CARCASS_TOP - TOE_H, CARCASS_D], bevel=0.004, segments=1, uv_scale=1.0)
    put("walnut", carcass, (0.0, TOE_H + (CARCASS_TOP - TOE_H) / 2, CARCASS_Z))

    # --- papan bayang + 27 papan hadapan (celah 4 mm) --------------------------------
    reveal_back = beveled_box([CARCASS_W - 0.01, PLANK_TOP - PLANK_BOTTOM + 0.02, 0.006],
                              bevel=0.001, segments=1, uv_scale=1.0)
    put("shadow", reveal_back, (0.0, (PLANK_BOTTOM + PLANK_TOP) / 2, PLANK_Z - PLANK_T / 2 - 0.004))

    plank_h = PLANK_TOP - PLANK_BOTTOM
    n_planks = int((CARCASS_W - 0.004 + PLANK_GAP) // (PLANK_W + PLANK_GAP))
    span = n_planks * PLANK_W + (n_planks - 1) * PLANK_GAP
    x0 = -span / 2 + PLANK_W / 2
    for i in range(n_planks):
        plank = beveled_box([PLANK_W, plank_h, PLANK_T], bevel=0.0018, segments=1, uv_scale=1.0)
        planar_uv(plank, axis="z", scale=1.0)  # grain menegak (v = y)
        _shift_uv(plank, u=i * 0.023)          # setiap papan sedikit berbeza
        # Selang-seli 0.8 mm lebih dalam: kesan papan dipasang tangan, bukan satu satah.
        depth = PLANK_Z - (0.0008 if i % 3 == 1 else 0.0)
        put("walnut", plank, (x0 + i * (PLANK_W + PLANK_GAP), (PLANK_BOTTOM + PLANK_TOP) / 2, depth))

    # --- panel hujung ---------------------------------------------------------------
    # Panel hujung mesti tutup sampai bawah papan atas; kalau berhenti di CARCASS_TOP,
    # permukaan kerja staf kelihatan "terjulur" keluar di hujung kaunter.
    for sx in (-1.0, 1.0):
        panel = beveled_box([0.022, END_TOP - 0.008, CARCASS_D - 0.02], bevel=0.003, segments=1, uv_scale=1.0)
        planar_uv(panel, axis="x", scale=1.0)
        put("walnut", panel, (sx * (CARCASS_W / 2 + 0.011), (END_TOP - 0.008) / 2 + 0.008, CARCASS_Z))

    # --- papan atas: 5 papan oak sebenar, sendi 2.5 mm -------------------------------
    for i in range(BOARD_N):
        z = -D / 2 + BOARD_W / 2 + i * (BOARD_W + BOARD_GAP)
        bevel = 0.008 if i == BOARD_N - 1 else 0.0035  # tepi hadapan dibulat (bullnose)
        board = beveled_box([W, BOARD_T, BOARD_W], bevel=bevel, segments=3, uv_scale=1.0)
        planar_uv(board, axis="y", scale=1.0)  # u = x, v = z: grain ikut panjang kaunter
        _shift_uv(board, u=i * 0.17, v=i * 0.05)
        put("oak", board, (0.0, TOP_Y, z))

    # --- alas gelap di bawah sendi papan --------------------------------------------
    # Sendi 2.5 mm mendedahkan alas gelap 42 mm di bawah permukaan: garis gelap nipis
    # dan dalam (bukan celah terang yang nampak macam papan terapung).
    bed = beveled_box([W - 0.002, 0.006, D - 0.002], bevel=0.001, segments=1, uv_scale=1.0)
    put("shadow", bed, (0.0, H - BOARD_T - 0.003, 0.0))

    # --- lip acuan: di bawah papan atas dan masuk 12 mm ------------------------------
    # Kalau lip lebih lebar daripada papan atas, ia nampak seperti papan kedua yang
    # terapung bila dilihat dari atas. Masuk 12 mm = hanya bayang nipis di tepi.
    lip = beveled_box([W - 0.024, 0.014, D - 0.012], bevel=0.0035, segments=2, uv_scale=1.0)
    planar_uv(lip, axis="y", scale=1.0)
    put("walnut", lip, (0.0, H - BOARD_T - 0.012, 0.0))

    # --- loyang: jalur tendangan + inlay bawah papan atas ---------------------------
    kick = beveled_box([CARCASS_W - 0.02, 0.050, 0.010], bevel=0.002, segments=2, uv_scale=2.0)
    put("brass", kick, (0.0, PLANK_BOTTOM + 0.027, PLANK_Z + PLANK_T / 2 + 0.003))

    inlay = beveled_box([CARCASS_W - 0.02, 0.018, 0.012], bevel=0.002, segments=2, uv_scale=2.0)
    put("brass", inlay, (0.0, PLANK_TOP + 0.015, PLANK_Z + PLANK_T / 2 + 0.002))

    # --- permukaan kerja staf + panel belakang --------------------------------------
    work = beveled_box([CARCASS_W - 0.01, 0.028, 0.300], bevel=0.004, segments=2, uv_scale=1.0)
    planar_uv(work, axis="y", scale=1.0)
    put("oak", work, (0.0, CARCASS_TOP + 0.014, CARCASS_Z - (CARCASS_D / 2) + 0.150))

    back = beveled_box([CARCASS_W - 0.004, CARCASS_TOP - 0.03, 0.014], bevel=0.003, segments=1, uv_scale=1.0)
    planar_uv(back, axis="z", scale=1.0)
    put("walnut", back, (0.0, (CARCASS_TOP - 0.03) / 2 + 0.014, CARCASS_Z - CARCASS_D / 2 - 0.008))

    # --- gabung: satu mesh setiap bahan ---------------------------------------------
    scene = trimesh.Scene()
    materials = {"oak": m_oak, "walnut": m_walnut, "brass": m_brass, "shadow": m_shadow}
    for key, meshes in groups.items():
        if not meshes:
            continue
        joined = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
        apply_material(joined, materials[key])
        scene.add_geometry(joined, node_name=f"kaunter_{key}", geom_name=f"kaunter_{key}")
    return scene


def _shift_uv(mesh: trimesh.Trimesh, u: float = 0.0, v: float = 0.0) -> None:
    """Anjak UV supaya papan bersebelahan tidak memaparkan corak yang sama."""
    uv = getattr(mesh.visual, "uv", None)
    if uv is None:
        return
    uv = uv.copy()
    uv[:, 0] += u
    uv[:, 1] += v
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=getattr(mesh.visual, "material", None))
