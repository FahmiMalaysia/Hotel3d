"""Matched-camera reference→render comparison evidence.

Produces the artefacts required by the "REFERENCE-TO-RENDER VISUAL
RECONSTRUCTION" rules:

* per-view side-by-side panels of the original reference and the render of the
  **actual exported GLB**;
* silhouette overlay and amplified difference images;
* per-view silhouette IoU metrics so that acceptance is measurable instead of
  being a matter of opinion.

The comparison does not fake framing: each render cell is cropped to its own
silhouette and scaled to the reference silhouette box, then overlaid at native
reference size. What remains after that normalisation is genuine shape
difference (silhouette, proportions, component placement).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DEFAULT_VIEWS = ("front", "rear", "left", "right", "top", "bottom")


def _cells(img: Image.Image, rows: int = 2, cols: int = 3) -> List[Image.Image]:
    w, h = img.size
    cw, ch = w // cols, h // rows
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append(img.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)))
    return out


def _background(cell: np.ndarray) -> np.ndarray:
    corners = np.concatenate(
        [
            cell[:8, :8].reshape(-1, 3),
            cell[:8, -8:].reshape(-1, 3),
            cell[-8:, :8].reshape(-1, 3),
            cell[-8:, -8:].reshape(-1, 3),
        ]
    )
    return np.median(corners, axis=0)


def _largest_components(mask: np.ndarray, keep_ratio: float = 0.03) -> np.ndarray:
    """Drop sheet borders / speckle: keep major connected components only."""
    try:
        from scipy import ndimage
    except Exception:  # pragma: no cover
        return mask
    labels, count = ndimage.label(mask)
    if count <= 1:
        return mask
    sizes = ndimage.sum(mask, labels, range(1, count + 1))
    biggest = float(sizes.max()) if len(sizes) else 0.0
    if biggest <= 0:
        return mask
    keep = np.zeros(count + 1, dtype=bool)
    for i, size in enumerate(sizes, start=1):
        if size >= keep_ratio * biggest:
            keep[i] = True
    return keep[labels]


def silhouette(cell: Image.Image, threshold: float = 18.0) -> np.ndarray:
    """Segment the object out of a reference/render cell.

    Reference sheets can place white porcelain and bright chrome on a near-white
    background, so a colour threshold alone loses the basin, the countertop and the
    faucet. The mask therefore combines colour distance with a gradient (edge) test,
    closes the outline and fills enclosed holes. The same procedure runs on the
    reference and on the GLB render, so the silhouette comparison stays fair.
    """
    arr = np.asarray(cell.convert("RGB"), dtype=np.float32)
    bg = _background(arr)
    diff = np.linalg.norm(arr - bg[None, None, :], axis=2)
    # exclude the soft neutral drop shadow the reference renders carry: it is grey
    # (no chroma) and only slightly darker than the background
    sat = arr.max(axis=2) - arr.min(axis=2)
    lum = arr.mean(axis=2)
    bg_lum = float(bg.mean())
    shadow = (sat < 7.0) & (lum < bg_lum - 1.0) & (lum > bg_lum - 46.0)
    colour = (diff > threshold) & ~shadow
    try:
        from scipy import ndimage

        lum = arr.mean(axis=2)
        gx = ndimage.sobel(lum, axis=1)
        gy = ndimage.sobel(lum, axis=0)
        mag = np.hypot(gx, gy)
        edges = ndimage.binary_dilation(mag > 55.0, iterations=2)
        mask = colour | edges
        mask = ndimage.binary_closing(mask, iterations=5)
        mask = ndimage.binary_fill_holes(mask)
    except Exception:  # pragma: no cover - scipy unavailable
        mask = colour
    # sheet gutters and frame lines sit on the cell border; they are not geometry
    border = 4
    mask[:border, :] = False
    mask[-border:, :] = False
    mask[:, :border] = False
    mask[:, -border:] = False
    mask = _largest_components(mask)
    if mask.sum() < 20:
        mask = colour
    return mask


def _bbox(mask: np.ndarray) -> tuple:
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return (0, 0, mask.shape[1], mask.shape[0])
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def _crop(cell: Image.Image, mask: np.ndarray) -> Image.Image:
    return cell.crop(_bbox(mask))


def _resize_to(img: Image.Image, size: tuple) -> Image.Image:
    return img.resize(size, Image.LANCZOS)


def _fit_to_box(img: Image.Image, size: tuple) -> Image.Image:
    """Scale uniformly so the object fits the reference silhouette box, then centre it.

    Scaling must be uniform: a non-uniform stretch would erase the very proportion
    differences the comparison is supposed to measure.
    """
    w, h = img.size
    if w == 0 or h == 0:
        return Image.new("RGB", size, (255, 255, 255))
    scale = min(size[0] / w, size[1] / h)
    new = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    resized = img.resize(new, Image.LANCZOS)
    canvas = Image.new("RGB", size, (255, 255, 255))
    canvas.paste(resized, ((size[0] - new[0]) // 2, (size[1] - new[1]) // 2))
    return canvas


def _overlay(ref: Image.Image, render: Image.Image) -> Image.Image:
    base = ref.convert("RGB").copy()
    r = render.convert("RGB")
    if r.size != base.size:
        r = _resize_to(r, base.size)
    blend = Image.blend(base, r, 0.5)
    # red edge of the render on top so displacement is obvious
    edges = r.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
    red = Image.new("RGB", base.size, (255, 40, 40))
    blend.paste(red, (0, 0), edges)
    return blend


def _diff(ref: Image.Image, render: Image.Image) -> Image.Image:
    a = np.asarray(ref.convert("RGB"), dtype=np.float32)
    b = np.asarray(_resize_to(render.convert("RGB"), ref.size), dtype=np.float32)
    d = np.clip(np.abs(a - b) * 2.2, 0, 255).astype(np.uint8)
    return Image.fromarray(d)


def _label(img: Image.Image, text: str, size: int = 22) -> Image.Image:
    canvas = Image.new("RGB", (img.size[0], img.size[1] + 34), (255, 255, 255))
    canvas.paste(img.convert("RGB"), (0, 34))
    ImageDraw.Draw(canvas).text((10, 8), text, fill=(20, 20, 20))
    return canvas


def _grid(panels: Sequence[Image.Image], cols: int, pad: int = 8) -> Image.Image:
    w = max(p.size[0] for p in panels)
    h = max(p.size[1] for p in panels)
    rows = (len(panels) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * h + (rows + 1) * pad), (255, 255, 255))
    for i, p in enumerate(panels):
        r, c = divmod(i, cols)
        canvas.paste(p, (pad + c * (w + pad), pad + r * (h + pad)))
    return canvas


def compare_sheets(
    reference_path: Path,
    render_path: Path,
    out_dir: Path,
    *,
    prefix: str = "comparison",
    views: Sequence[str] = DEFAULT_VIEWS,
    rows: int = 2,
    cols: int = 3,
    allow_mirror: bool = True,
) -> Dict[str, object]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ref = Image.open(reference_path).convert("RGB")
    ren = Image.open(render_path).convert("RGB")
    ref_cells = _cells(ref, rows, cols)
    ren_cells = _cells(ren, rows, cols)
    n = min(len(ref_cells), len(ren_cells), len(views))

    metrics = []
    side_panels: List[Image.Image] = []
    overlay_panels: List[Image.Image] = []
    diff_panels: List[Image.Image] = []

    for i in range(n):
        name = views[i]
        rc, nc = ref_cells[i], ren_cells[i]
        rmask, nmask = silhouette(rc), silhouette(nc)
        rbox, nbox = _bbox(rmask), _bbox(nmask)
        rw, rh = rbox[2] - rbox[0], rbox[3] - rbox[1]
        nw, nh = nbox[2] - nbox[0], nbox[3] - nbox[1]

        rcrop = _crop(rc, rmask)
        ncrop = _crop(nc, nmask)
        ncrop_scaled = _fit_to_box(ncrop, rcrop.size)

        # silhouette IoU at the reference crop resolution
        rm = silhouette(rcrop)
        nm = silhouette(ncrop_scaled)
        if rm.shape != nm.shape:
            nm = np.asarray(Image.fromarray((nm * 255).astype(np.uint8)).resize((rm.shape[1], rm.shape[0]), Image.NEAREST)) > 127
        inter = float(np.logical_and(rm, nm).sum())
        union = float(np.logical_or(rm, nm).sum()) or 1.0
        iou = inter / union
        mirrored = False
        # reference sheets do not label which side is "left"/"right"; a side view
        # may therefore be the mirror of the rendered one. Keep the better score
        # and record the choice instead of silently penalising handedness.
        if allow_mirror and name in ("left", "right", "top", "bottom"):
            nm_flip = np.fliplr(nm)
            iou_flip = float(np.logical_and(rm, nm_flip).sum()) / (float(np.logical_or(rm, nm_flip).sum()) or 1.0)
            if iou_flip > iou:
                iou, mirrored = iou_flip, True

        # aspect ratio agreement (silhouette proportions, per axis)
        aspect_ref = rw / max(rh, 1)
        aspect_ren = nw / max(nh, 1)
        aspect_err = abs(aspect_ren - aspect_ref) / max(aspect_ref, 1e-6)

        ov = _overlay(rcrop, ncrop_scaled)
        side_panels.append(_label(rcrop, f"{name} (reference)", 20))
        side_panels.append(_label(ncrop_scaled, f"{name} (GLB)", 20))
        side_panels.append(_label(ov, f"{name} overlay", 20))
        overlay_panels.append(_label(ov, f"{name}  IoU {iou:.3f}", 20))
        diff_panels.append(_label(_diff(rcrop, ncrop_scaled), f"{name} diff", 20))

        metrics.append(
            {
                "view": name,
                "silhouetteIoU": round(iou, 4),
                "referencePixels": [rw, rh],
                "renderPixels": [nw, nh],
                "aspectErrorPct": round(aspect_err * 100.0, 2),
                "mirroredMatch": mirrored,
            }
        )

    side = _grid(side_panels, cols=3)
    overlay_img = _grid(overlay_panels, cols=2)
    diff_img = _grid(diff_panels, cols=2)

    paths = {
        "sideBySide": out_dir / f"{prefix}_side_by_side.png",
        "overlay": out_dir / f"{prefix}_overlay.png",
        "diff": out_dir / f"{prefix}_diff.png",
    }
    side.save(paths["sideBySide"])
    overlay_img.save(paths["overlay"])
    diff_img.save(paths["diff"])

    ious = [m["silhouetteIoU"] for m in metrics]
    summary = {
        "reference": str(reference_path),
        "render": str(render_path),
        "views": metrics,
        "meanIoU": round(float(np.mean(ious)), 4) if ious else 0.0,
        "minIoU": round(float(np.min(ious)), 4) if ious else 0.0,
        "maxAspectErrorPct": round(float(max(m["aspectErrorPct"] for m in metrics)), 2) if metrics else 0.0,
        "images": {k: str(v) for k, v in paths.items()},
        "normalisation": "per-view silhouette crop, render scaled to the reference silhouette box",
    }
    (out_dir / f"{prefix}_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
