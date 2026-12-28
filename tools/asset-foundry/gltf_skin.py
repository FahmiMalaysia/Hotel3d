"""Minimal, dependency-free glTF 2.0 (.glb) writer with skinning + animations.

Built because trimesh cannot export skinned meshes or animation clips, and the
Hotel3D NPC needs both a skeleton and baked animation clips inside one GLB.

Only the subset of glTF that three.js' GLTFLoader needs is emitted:

    one skinned mesh (POSITION / NORMAL / COLOR_0 / JOINTS_0 / WEIGHTS_0)
    one skeleton (joint nodes + inverse bind matrices)
    N animation clips (rotation / translation channels, LINEAR sampling)

Everything is numpy in, bytes out. No external dependencies.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np

COMPONENT_FLOAT = 5126
COMPONENT_UBYTE = 5121
COMPONENT_USHORT = 5123
COMPONENT_UINT = 5125

TARGET_ARRAY_BUFFER = 34962
TARGET_ELEMENT_ARRAY_BUFFER = 34963


@dataclass
class Bone:
    """A joint in the rest pose (world-space head position, parent index)."""

    name: str
    head: Tuple[float, float, float]
    parent: int | None = None


@dataclass
class Clip:
    """A baked animation clip.

    times:  (F,) seconds
    rots:   (F, nbones, 4) quaternions (x, y, z, w) local to each bone
    trans:  (F, nbones, 3) local bone translations (None -> rest translations)
    """

    name: str
    times: np.ndarray
    rots: np.ndarray
    trans: np.ndarray | None = None


def _pad4(buf: bytearray) -> None:
    while len(buf) % 4:
        buf.append(0)


class _BufferBuilder:
    def __init__(self) -> None:
        self.blob = bytearray()
        self.views: List[dict] = []
        self.accessors: List[dict] = []

    def add(
        self,
        array: np.ndarray,
        component_type: int,
        type_name: str,
        target: int | None = None,
        minmax: bool = False,
        normalized: bool = False,
    ) -> int:
        _pad4(self.blob)
        offset = len(self.blob)
        raw = np.ascontiguousarray(array).tobytes()
        self.blob.extend(raw)
        view: dict = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
        if target is not None:
            view["target"] = target
        self.views.append(view)
        accessor: dict = {
            "bufferView": len(self.views) - 1,
            "componentType": component_type,
            "count": int(array.shape[0]),
            "type": type_name,
        }
        if minmax:
            flat = array.reshape(array.shape[0], -1)
            accessor["min"] = [float(v) for v in flat.min(axis=0)]
            accessor["max"] = [float(v) for v in flat.max(axis=0)]
        if normalized:
            accessor["normalized"] = True
        self.accessors.append(accessor)
        return len(self.accessors) - 1


def _quat_normalize(q: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(q, axis=-1, keepdims=True)
    norm[norm < 1e-12] = 1.0
    return q / norm


def write_skinned_glb(
    path: Path,
    verts: np.ndarray,
    faces: np.ndarray,
    normals: np.ndarray,
    colors: np.ndarray,
    joints: np.ndarray,
    weights: np.ndarray,
    bones: Sequence[Bone],
    clips: Sequence[Clip],
    name: str = "MythNPC",
    roughness: float = 0.58,
    metallic: float = 0.0,
    compact: bool = True,
    emissive: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> dict:
    """Write a single-skinned-mesh GLB. Returns a small stats dict."""
    verts = np.asarray(verts, dtype=np.float32)
    faces = np.asarray(faces, dtype=np.uint32)
    normals = np.asarray(normals, dtype=np.float32)
    colors = np.asarray(colors, dtype=np.float32)
    if colors.shape[1] == 3:
        colors = np.concatenate([colors, np.ones((colors.shape[0], 1), np.float32)], axis=1)
    joints = np.asarray(joints, dtype=np.uint8)
    weights = _quat_normalize(np.asarray(weights, dtype=np.float32))

    nb = len(bones)
    b = _BufferBuilder()
    a_pos = b.add(verts, COMPONENT_FLOAT, "VEC3", TARGET_ARRAY_BUFFER, minmax=True)
    a_nrm = b.add(normals, COMPONENT_FLOAT, "VEC3", TARGET_ARRAY_BUFFER)
    if compact:
        a_col = b.add(
            np.clip(colors * 255.0 + 0.5, 0, 255).astype(np.uint8),
            COMPONENT_UBYTE,
            "VEC4",
            TARGET_ARRAY_BUFFER,
            normalized=True,
        )
        a_jnt = b.add(joints, COMPONENT_UBYTE, "VEC4", TARGET_ARRAY_BUFFER)
        a_wgt = b.add(
            np.clip(weights * 255.0 + 0.5, 0, 255).astype(np.uint8),
            COMPONENT_UBYTE,
            "VEC4",
            TARGET_ARRAY_BUFFER,
            normalized=True,
        )
    else:
        a_col = b.add(colors, COMPONENT_FLOAT, "VEC4", TARGET_ARRAY_BUFFER)
        a_jnt = b.add(joints, COMPONENT_UBYTE, "VEC4", TARGET_ARRAY_BUFFER)
        a_wgt = b.add(weights, COMPONENT_FLOAT, "VEC4", TARGET_ARRAY_BUFFER)
    if compact and verts.shape[0] < 65536:
        a_idx = b.add(faces.reshape(-1).astype(np.uint16), COMPONENT_USHORT, "SCALAR", TARGET_ELEMENT_ARRAY_BUFFER)
    else:
        a_idx = b.add(faces.reshape(-1), COMPONENT_UINT, "SCALAR", TARGET_ELEMENT_ARRAY_BUFFER)

    # Inverse bind matrices: rest pose has identity rotations, so IBM = translate(-head)
    ibm = np.zeros((nb, 4, 4), dtype=np.float32)
    for i, bone in enumerate(bones):
        ibm[i] = np.eye(4, dtype=np.float32)
        ibm[i][:3, 3] = -np.asarray(bone.head, dtype=np.float32)
    # glTF matrices are column-major: flatten the transpose
    ibm_col = np.ascontiguousarray(ibm.transpose(0, 2, 1)).reshape(nb, 16)
    a_ibm = b.add(ibm_col, COMPONENT_FLOAT, "MAT4")

    # Node layout: 0 = armature root, 1..nb = bones, nb+1 = skinned mesh
    root_node = 0
    bone_node = [1 + i for i in range(nb)]
    mesh_node = 1 + nb

    nodes: List[dict] = [{"name": f"{name}_Armature", "children": [bone_node[0], mesh_node]}]
    for i, bone in enumerate(bones):
        if bone.parent is None:
            local = np.asarray(bone.head, dtype=float)
        else:
            local = np.asarray(bone.head, dtype=float) - np.asarray(bones[bone.parent].head, dtype=float)
        node: dict = {
            "name": bone.name,
            "translation": [float(v) for v in local],
        }
        kids = [bone_node[c] for c, bb in enumerate(bones) if bb.parent == i]
        if kids:
            node["children"] = kids
        nodes.append(node)
    nodes.append({"name": f"{name}_Mesh", "mesh": 0, "skin": 0})

    animations = []
    for clip in clips:
        times = np.asarray(clip.times, dtype=np.float32)
        a_time = b.add(times, COMPONENT_FLOAT, "SCALAR", minmax=True)
        samplers: List[dict] = []
        channels: List[dict] = []
        rots = _quat_normalize(np.asarray(clip.rots, dtype=np.float32))
        for bi in range(nb):
            a_rot = b.add(np.ascontiguousarray(rots[:, bi, :]), COMPONENT_FLOAT, "VEC4")
            samplers.append({"input": a_time, "output": a_rot, "interpolation": "LINEAR"})
            channels.append(
                {
                    "sampler": len(samplers) - 1,
                    "target": {"node": bone_node[bi], "path": "rotation"},
                }
            )
        if clip.trans is not None:
            trans = np.asarray(clip.trans, dtype=np.float32)
            for bi in range(nb):
                a_tr = b.add(np.ascontiguousarray(trans[:, bi, :]), COMPONENT_FLOAT, "VEC3")
                samplers.append({"input": a_time, "output": a_tr, "interpolation": "LINEAR"})
                channels.append(
                    {
                        "sampler": len(samplers) - 1,
                        "target": {"node": bone_node[bi], "path": "translation"},
                    }
                )
        animations.append({"name": clip.name, "samplers": samplers, "channels": channels})

    gltf = {
        "asset": {"version": "2.0", "generator": "hotel3d-asset-foundry/gltf_skin"},
        "scene": 0,
        "scenes": [{"nodes": [root_node]}],
        "nodes": nodes,
        "meshes": [
            {
                "name": f"{name}_Geo",
                "primitives": [
                    {
                        "attributes": {
                            "POSITION": a_pos,
                            "NORMAL": a_nrm,
                            "COLOR_0": a_col,
                            "JOINTS_0": a_jnt,
                            "WEIGHTS_0": a_wgt,
                        },
                        "indices": a_idx,
                        "material": 0,
                        "mode": 4,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": f"{name}_Mat",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                    "metallicFactor": float(metallic),
                    "roughnessFactor": float(roughness),
                },
                "emissiveFactor": [float(v) for v in emissive],
                "doubleSided": False,
            }
        ],
        "skins": [
            {
                "name": f"{name}_Skin",
                "joints": bone_node,
                "inverseBindMatrices": a_ibm,
                "skeleton": bone_node[0],
            }
        ],
        "animations": animations,
        "accessors": b.accessors,
        "bufferViews": b.views,
        "buffers": [{"byteLength": len(b.blob)}],
    }

    _pad4(b.blob)
    json_chunk = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)

    out = bytearray()
    body_len = 12 + 8 + len(json_chunk) + 8 + len(b.blob)
    out.extend(struct.pack("<III", 0x46546C67, 2, body_len))
    out.extend(struct.pack("<II", len(json_chunk), 0x4E4F534A))
    out.extend(json_chunk)
    out.extend(struct.pack("<II", len(b.blob), 0x004E4942))
    out.extend(b.blob)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(out))

    return {
        "path": str(path),
        "bytes": len(out),
        "verts": int(verts.shape[0]),
        "tris": int(faces.shape[0]),
        "bones": nb,
        "clips": [c.name for c in clips],
    }


def count_glb_parts(path: Path) -> Dict[str, object]:
    """Cheap structural validation of a written GLB (no trimesh round-trip)."""
    import struct

    data = Path(path).read_bytes()
    magic, version, _length = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67, "not a GLB"
    json_len, json_type = struct.unpack("<II", data[12:20])
    assert json_type == 0x4E4F534A, "first chunk is not JSON"
    doc = json.loads(data[20 : 20 + json_len])
    return {
        "version": version,
        "accessors": len(doc.get("accessors", [])),
        "nodes": len(doc.get("nodes", [])),
        "clips": [a.get("name") for a in doc.get("animations", [])],
        "joints": len(doc.get("skins", [{}])[0].get("joints", [])) if doc.get("skins") else 0,
    }
