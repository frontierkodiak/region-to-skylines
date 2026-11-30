"""Measured crown traits and a reweightable, distribution-based scoring function.

Masks/region annotations are inputs, not botanical ground truth. Scores compare
displayed appearance, not lighting-corrected physical leaf reflectance.
"""

import math

import numpy as np
from scipy.ndimage import binary_dilation
from skimage.color import rgb2lab
from skimage.morphology import convex_hull_image

DEFAULT_WEIGHTS = {"shape": 1, "gap": 1, "colour": 1}
FLOORS = {
    "shape": np.array([0.15] + [0.08] * 32),
    "gap": np.array([0.05]),
    "colour": np.array([10, 6, 6, 6, 6, 6]),
}


def extract_traits(rgb, mask, *, domain):
    """Measure a foliage-bearing crown mask, excluding the bare trunk by ROI.

    Shape: log height:width plus 16 left/right outline samples. Gap: visible
    background within the convex crown envelope. In photos, only blue/neutral
    sky can be identified as a gap; in native views the ground background is
    estimated from an eight-pixel exterior ring. Colour: CIELAB median and IQR
    on green/yellow foliage pixels, excluding near-black and most woody pixels.
    """
    rgb = np.asarray(rgb, dtype=np.float64) / 255
    mask = np.asarray(mask, dtype=bool)
    if mask.shape != rgb.shape[:2] or mask.sum() < 20:
        raise ValueError("Missing/insufficient crown mask")
    if domain not in ("native", "photo"):
        raise ValueError("Unknown source domain")
    lab = rgb2lab(rgb)
    hull = convex_hull_image(mask)
    if domain == "photo":
        # Blue sky or bright neutral cloud. RGB channel ratios also reject
        # shaded green foliage; keep that out of the sky estimate.
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        sky = (
            (rgb[..., 2] > 1.10 * rgb[..., 1])
            & (rgb[..., 2] - rgb[..., 1] > 0.08)
            & (rgb[..., 2] > 1.25 * rgb[..., 0])
        ) | ((lab[..., 0] > 60) & (chroma < 10))
        foreground = mask & ~sky
    else:
        ring = binary_dilation(hull, iterations=8) & ~hull
        if ring.sum() < 30:
            raise ValueError("No exterior background support")
        bg = lab[ring]
        centre = np.median(bg, axis=0)
        scale = np.maximum(
            (np.percentile(bg, 75, axis=0) - np.percentile(bg, 25, axis=0)) / 1.349,
            [3, 2, 2],
        )
        background_distance = np.sum(((lab - centre) / scale) ** 2, axis=-1)
        foreground = mask & (background_distance > 9)
    y, x = np.where(mask)
    x0, x1, y0, y1 = x.min(), x.max() + 1, y.min(), y.max() + 1
    width, height = x1 - x0, y1 - y0
    outlines = []
    for i in range(16):
        lo = y0 + int(i * height / 16)
        hi = max(lo + 1, y0 + int((i + 1) * height / 16))
        _, xx = np.where(mask[lo:hi])
        if not len(xx):
            outlines.extend([0.5, 0.5])
        else:
            outlines.extend([(xx.min() - x0) / width, (xx.max() + 1 - x0) / width])
    leaves = foreground & (lab[..., 1] < 5) & (lab[..., 2] > 0) & (lab[..., 0] > 5)
    if leaves.sum() < 20:
        raise ValueError("Insufficient foliage pixels for leaf colour")
    values = lab[leaves]
    median = np.median(values, axis=0)
    spread = np.percentile(values, 75, axis=0) - np.percentile(values, 25, axis=0)
    gap = float(1 - foreground.sum() / hull.sum())
    return {
        "height_width_ratio": float(height / width),
        "outline": outlines,
        "gap_fraction": gap,
        "lab_median": median.tolist(),
        "lab_iqr": spread.tolist(),
        "vectors": {
            "shape": [math.log(height / width), *outlines],
            "gap": [gap],
            "colour": [*median.tolist(), *spread.tolist()],
        },
        "crown_bbox_xyxy": [int(x0), int(y0), int(x1), int(y1)],
        "crown_mask_pixels": int(mask.sum()),
        "envelope_pixels": int(hull.sum()),
        "foliage_colour_pixels": int(leaves.sum()),
    }, foreground


def score_traits(features, targets, weights=None):
    """One scoring function; changing weights never reruns masks/measurements.

    Each target trait has its own qualified photo subset. Per-dimension median
    and 1.4826*MAD describe it, with frozen measurement floors. Squared errors
    saturate at 16 so a single outlier cannot dominate a trait. Shape gives
    equal weight to aspect and the aggregate outline. Sub-scores are 0..100.
    """
    weights = DEFAULT_WEIGHTS if weights is None else weights
    if (
        set(weights) != set(DEFAULT_WEIGHTS)
        or any(not math.isfinite(v) or v < 0 for v in weights.values())
        or not sum(weights.values()) > 0
    ):
        raise ValueError("Expected three nonnegative weights with positive sum")
    scores = {}
    for trait in DEFAULT_WEIGHTS:
        refs = np.asarray(targets[trait], dtype=float)
        if len(refs) < 2 or not np.isfinite(refs).all():
            raise ValueError(f"Insufficient qualified target distribution: {trait}")
        centre = np.median(refs, axis=0)
        scale = np.maximum(
            1.4826 * np.median(np.abs(refs - centre), axis=0), FLOORS[trait]
        )
        errors = np.minimum(((np.asarray(features[trait]) - centre) / scale) ** 2, 16)
        distance = (
            0.5 * (errors[0] + errors[1:].mean()) if trait == "shape" else errors.mean()
        )
        scores[trait] = float(100 * np.exp(-0.5 * distance))
    total = sum(scores[k] * weights[k] for k in scores) / sum(weights.values())
    return {"subscores": scores, "total": float(total), "weights": dict(weights)}
