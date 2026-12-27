"""
Advanced Computer Vision Capabilities for Medicine Identification:
  1. Visual Similarity Search across the 5 trained classes (HOG + RGB subspace breakdown)
  2. Multi-Image Consensus Medicine Identification (quality-weighted LinearSVC fusion)
  3. Foreground Tablet/Strip Segmentation (Otsu gradient + morphological ROI extraction)
  4. Tablet Surface Defect & Uniformity Screening (foreground Laplacian + LAB/RGB outlier overlay)
  5. OCR Preprocessor + Verified Packaging Keyword Matcher (Tesseract.js server support)
"""

import base64
import io
import math
import os
import re
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from scipy import ndimage
from skimage import color, filters, measure, morphology

from features import extract_features, extract_features_from_rgb, open_bounded_rgb
from ai_diagnostics import CALIBRATION_PATH, evaluate_prediction_and_rejection

REF_SAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "ref_samples")

# Verified packaging keyword dictionary extracted directly from dataset blister strips
OCR_KEYWORDS = {
    "Acemiz": {
        "strong": ["ACEMIZ", "ACECLOFENAC", "LUPIN"],
        "support": ["PARACETAMOL", "100 MG", "325 MG", "SUNSET YELLOW"],
    },
    "Meftal 250 DT": {
        "strong": ["MEFTAL", "MEFENAMIC", "BLUE CROSS"],
        "support": ["DISPERSIBLE", "250 DT", "250 MG", "TARTRAZINE"],
    },
    "Melecobalamine": {
        "strong": ["MECOBALAMIN", "METHYLCOBALAMIN", "METHYCOBAL", "MELECOBALAMINE"],
        "support": ["WOCKHARDT", "EISAI", "500 MCG", "COBALT"],
    },
    "Montair": {
        "strong": ["MONTAIR", "MONTELUKAST", "LEVOCETIRIZINE", "CIPLA"],
        "support": ["MONTAIR-LC", "10 MG", "5 MG", "407.08"],
    },
    "Zincovit": {
        "strong": ["ZINCOVIT", "APEX", "GRAPE SEED"],
        "support": ["MULTIVITAMIN", "MULTIMINERAL", "10016042002450", "ZINC"],
    },
}

_CAL_CACHE = None


def _get_cal():
    global _CAL_CACHE
    if _CAL_CACHE is None and os.path.exists(CALIBRATION_PATH):
        d = np.load(CALIBRATION_PATH, allow_pickle=False)
        _CAL_CACHE = ([str(c) for c in d["classes"]], d["centroids"].astype(np.float64))
    return _CAL_CACHE


def _img_to_data_url(pil_im: Image.Image, fmt: str = "PNG") -> str:
    buf = io.BytesIO()
    pil_im.save(buf, format=fmt)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    mime = "image/png" if fmt.upper() == "PNG" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def visual_similarity_search(model, image_path: str) -> dict:
    """Rank all 5 medicine classes by HOG edge similarity, RGB color similarity, and cosine proximity."""
    cal = _get_cal()
    if cal is None:
        return {"matches": [], "error": "Calibration centroids unavailable"}

    classes, centroids = cal
    scaler = model.named_steps["standardscaler"]
    z = scaler.transform(extract_features(image_path).astype(np.float64).reshape(1, -1))[0]

    z_hog, z_col = z[:8100], z[8100:]
    z_hog_n = np.linalg.norm(z_hog) + 1e-9
    z_col_n = np.linalg.norm(z_col) + 1e-9
    z_all_n = np.linalg.norm(z) + 1e-9

    matches = []
    for idx, cls_name in enumerate(classes):
        c = centroids[idx]
        c_hog, c_col = c[:8100], c[8100:]
        cos_all = float(np.dot(z, c) / (z_all_n * (np.linalg.norm(c) + 1e-9)))
        cos_hog = float(np.dot(z_hog, c_hog) / (z_hog_n * (np.linalg.norm(c_hog) + 1e-9)))
        cos_col = float(np.dot(z_col, c_col) / (z_col_n * (np.linalg.norm(c_col) + 1e-9)))
        rms = float(np.linalg.norm(z - c) / np.sqrt(len(z)))
        slug = cls_name.lower().replace(" ", "_")
        # Map cosine [-0.2..0.6] -> visual affinity score [0..100] cleanly without calling it calibrated probability
        affinity = round(float(np.clip((cos_all + 0.15) / 0.60 * 100.0, 2.0, 99.0)), 1)
        matches.append({
            "medicine": cls_name,
            "affinityScore": affinity,
            "overallCosine": round(cos_all, 4),
            "shapeEdgeCosine": round(cos_hog, 4),
            "colorCosine": round(cos_col, 4),
            "rmsDistance": round(rms, 4),
            "referenceSampleUrl": f"/api/cv/ref-sample/{slug}",
        })

    matches.sort(key=lambda m: m["overallCosine"], reverse=True)
    for r, item in enumerate(matches, start=1):
        item["rank"] = r
    return {
        "matches": matches,
        "metricNote": "Cosine similarity in StandardScaler (8,100-D HOG + 48-D RGB) feature space against dataset class centroids.",
    }


def segment_tablet_and_defects(image_path: str) -> dict:
    """
    Segment tablet/blister foreground ROI, inspect surface uniformity & anomalies,
    and generate an OCR-enhanced contrast grayscale image.
    """
    rgb, rw, rh = open_bounded_rgb(image_path, max_dim=1024)
    work = rgb.resize((256, 256), Image.Resampling.BILINEAR)

    arr = np.asarray(work, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Combine Sobel edge magnitude + chroma distance from border median background to segment foreground cleanly
    border_pixels = np.concatenate([arr[0, :, :], arr[-1, :, :], arr[:, 0, :], arr[:, -1, :]], axis=0)
    bg_med = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(arr - bg_med, axis=2)
    grad = filters.sobel(gray / 255.0) * 255.0
    salience = 0.72 * color_dist + 0.48 * ndimage.gaussian_filter(grad, sigma=2.5)

    try:
        thr = filters.threshold_otsu(salience)
    except Exception:
        thr = float(np.mean(salience))

    mask = salience > max(thr * 0.85, 8.0)
    mask = morphology.closing(mask, morphology.disk(4))
    mask = ndimage.binary_fill_holes(mask)
    mask = morphology.remove_small_objects(mask, max_size=450) if np.any(mask) else mask

    # Keep largest foreground region or fallback to center crop if uniform photo
    lbl = measure.label(mask)
    props = measure.regionprops(lbl)
    if props:
        largest = max(props, key=lambda r: r.area)
        fg_mask = (lbl == largest.label)
        minr, minc, maxr, maxc = [int(v) for v in largest.bbox]
        solidity = round(float(largest.solidity), 3)
        fg_ratio = round(float(largest.area) / (256.0 * 256.0) * 100.0, 1)
    else:
        fg_mask = np.zeros((256, 256), dtype=bool)
        fg_mask[24:232, 24:232] = True
        minr, minc, maxr, maxc = 24, 24, 232, 232
        solidity = 0.0
        fg_ratio = 66.0

    # Create isolated segmented cutout over dark Slate backdrop + faint cyan contour
    seg_rgba = np.zeros((256, 256, 4), dtype=np.uint8)
    seg_rgba[:, :, :3] = arr.astype(np.uint8)
    seg_rgba[:, :, 3] = np.where(fg_mask, 255, 42)
    bg_dark = Image.new("RGBA", (256, 256), (11, 19, 34, 255))
    seg_im = Image.alpha_composite(bg_dark, Image.fromarray(seg_rgba, mode="RGBA"))
    edge_contour = fg_mask ^ morphology.erosion(fg_mask, morphology.disk(1))
    seg_draw = seg_im.convert("RGB")
    seg_px = np.asarray(seg_draw).copy()
    seg_px[edge_contour] = [56, 189, 248]
    seg_data_url = _img_to_data_url(Image.fromarray(seg_px), "PNG")

    # Tablet Surface Defect / Irregularity Screening inside foreground mask
    lap = np.abs(
        gray[1:-1, 1:-1] * 4.0
        - gray[:-2, 1:-1]
        - gray[2:, 1:-1]
        - gray[1:-1, :-2]
        - gray[1:-1, 2:]
    )
    lap_pad = np.pad(lap, 1, mode="edge")
    fg_interior = morphology.erosion(fg_mask, morphology.disk(4))
    if not np.any(fg_interior):
        fg_interior = fg_mask

    fg_cols = arr[fg_interior]
    fg_mean = np.mean(fg_cols, axis=0)
    fg_dist = np.linalg.norm(arr - fg_mean, axis=2)
    dist_vals = fg_dist[fg_interior]
    lap_vals = lap_pad[fg_interior]

    spot_thr = float(np.median(dist_vals) + 2.6 * (np.std(dist_vals) + 1e-5))
    crack_thr = float(max(32.0, np.median(lap_vals) + 3.2 * (np.std(lap_vals) + 1e-5)))

    spot_mask = fg_interior & (fg_dist > spot_thr)
    crack_mask = fg_interior & (lap_pad > crack_thr)
    defect_mask = spot_mask | crack_mask

    defect_pct = round(float(np.sum(defect_mask)) / max(1, int(np.sum(fg_interior))) * 100.0, 2)
    color_unif = round(float(max(0.0, 100.0 - np.mean(np.std(fg_cols, axis=0)) * 0.9)), 1)
    if defect_pct < 3.5:
        surf_status = "Uniform / Smooth Surface"
    elif defect_pct < 11.0:
        surf_status = "Moderate High-Contrast Marks / Foil Print"
    else:
        surf_status = "Elevated Surface Irregularities / Glare"

    defect_vis = np.asarray(work).copy()
    defect_vis[spot_mask] = [245, 158, 11]   # Amber highlight for spots/discoloration
    defect_vis[crack_mask] = [239, 68, 68]   # Red highlight for sharp crack/edge lines
    defect_pil = Image.fromarray(defect_vis)
    ImageDraw.Draw(defect_pil).rectangle([minc, minr, maxc, maxr], outline=(34, 211, 238), width=2)
    defect_url = _img_to_data_url(defect_pil, "PNG")

    # OCR-enhanced contrast grayscale image inside bounded foreground bounding box
    brw, brh = rgb.size
    crop_box = (
        max(0, int(minc / 256.0 * brw) - 8),
        max(0, int(minr / 256.0 * brh) - 8),
        min(brw, int(maxc / 256.0 * brw) + 8),
        min(brh, int(maxr / 256.0 * brh) + 8),
    )
    ocr_crop = rgb.convert("L").crop(crop_box)
    if max(ocr_crop.size) < 640:
        scale = 640.0 / max(1, max(ocr_crop.size))
        ocr_crop = ocr_crop.resize((int(ocr_crop.width * scale), int(ocr_crop.height * scale)), Image.Resampling.BICUBIC)
    ocr_crop = ImageEnhance.Contrast(ocr_crop).enhance(1.65).filter(ImageFilter.SHARPEN)
    ocr_url = _img_to_data_url(ocr_crop, "PNG")

    return {
        "segmentation": {
            "segmentedDataUrl": seg_data_url,
            "foregroundCoveragePct": fg_ratio,
            "solidity": solidity,
            "bbox": {"x0": minc, "y0": minr, "x1": maxc, "y1": maxr, "scale": 256},
        },
        "defectAnalysis": {
            "surfaceStatus": surf_status,
            "irregularityPct": defect_pct,
            "colorUniformityPct": color_unif,
            "spotPixelPct": round(float(np.sum(spot_mask)) / max(1, int(np.sum(fg_interior))) * 100.0, 2),
            "edgeAnomalyPct": round(float(np.sum(crack_mask)) / max(1, int(np.sum(fg_interior))) * 100.0, 2),
            "defectOverlayDataUrl": defect_url,
            "disclaimer": (
                "Visual image-processing check highlights foreground texture discontinuities, cracks, specks, "
                "or printed strip typography/foil glare. It does not perform physical tablet quality certification."
            ),
        },
        "ocrPreprocess": {
            "ocrEnhancedDataUrl": ocr_url,
        },
    }


def match_ocr_text_to_medicine(raw_text: str) -> dict:
    """Match client Tesseract OCR text against verified blister strip terms without inventing text."""
    text = str(raw_text or "").strip()
    upper = re.sub(r"[^A-Z0-9.\- ]+", " ", text.upper())
    upper = re.sub(r"\s+", " ", upper).strip()

    candidates = []
    for med_name, kw in OCR_KEYWORDS.items():
        strong_hits = [tok for tok in kw["strong"] if tok in upper]
        support_hits = [tok for tok in kw["support"] if tok in upper]
        score = len(strong_hits) * 3 + len(support_hits)
        if score > 0:
            candidates.append({
                "medicine": med_name,
                "score": score,
                "matchedStrongTerms": strong_hits,
                "matchedSupportTerms": support_hits,
            })
    candidates.sort(key=lambda c: c["score"], reverse=True)
    return {
        "rawText": text,
        "normalizedText": upper,
        "matched": len(candidates) > 0,
        "topMatch": candidates[0]["medicine"] if candidates else None,
        "candidates": candidates,
    }


def multi_image_predict(model, image_items: list[tuple[str, str]]) -> dict:
    """
    Fuse LinearSVC decisions across multiple photos [(tmp_path, original_filename), ...]
    weighted by per-image sharpness quality so crisp close-ups dominate blurry frames.
    """
    classes = [str(c) for c in model.classes_]
    weighted_scores = np.zeros(len(classes), dtype=np.float64)
    total_w = 0.0
    per_image = []
    best_xai = None
    best_w = -1.0

    for tmp_path, orig_name in image_items:
        res = evaluate_prediction_and_rejection(model, tmp_path)
        sharp = float(res["quality"]["sharpnessScore"])
        w = min(1.5, max(0.30, sharp / 350.0))
        if res["rejected"]:
            w *= 0.45

        # Map top-3 back + recompute full decision vector deterministically via model
        feats = extract_features(tmp_path).astype(np.float64).reshape(1, -1)
        df = model.decision_function(feats)[0]
        weighted_scores += w * df
        total_w += w

        if w > best_w:
            best_w = w
            best_xai = res["explanation"]

        top_sc_val = (
            res["top_predictions"][0]["decisionScore"]
            if res.get("top_predictions")
            else float(res.get("rejection", {}).get("metrics", {}).get("topDecisionScore", 0.0))
        )
        per_image.append({
            "filename": orig_name,
            "predicted": res["predicted_medicine"],
            "closest": res.get("closest_medicine"),
            "rejected": res["rejected"],
            "topScore": top_sc_val,
            "qualityStatus": res["quality"]["status"],
            "sharpnessScore": res["quality"]["sharpnessScore"],
            "weightUsed": round(w, 3),
        })

    fused = weighted_scores / max(total_w, 1e-9)
    order = np.argsort(fused)[::-1]
    shifted = fused - np.max(fused)
    exps = np.exp(np.clip(shifted, -30.0, 0.0))
    rel = (exps / np.sum(exps)) * 100.0

    all_rejected = all(r["rejected"] for r in per_image)
    top3 = [] if all_rejected else [
        {
            "rank": rank_idx,
            "medicine": classes[int(ci)],
            "decisionScore": round(float(fused[ci]), 4),
            "relativeStrengthPct": round(float(rel[ci]), 1),
        }
        for rank_idx, ci in enumerate(order[:3], start=1)
    ]

    top_med = "Unknown Medicine" if all_rejected else classes[int(order[0])]
    return {
        "imageCount": len(image_items),
        "predicted_medicine": top_med,
        "closest_medicine": None if all_rejected else classes[int(order[0])],
        "rejected": all_rejected,
        "top_predictions": top3,
        "perImageResults": per_image,
        "explanation": None if all_rejected else best_xai,
        "fusionNote": (
            "Consensus combines LinearSVC hyperplane margins across uploaded views weighted by image sharpness; "
            "scores are uncalibrated margins, not probabilities."
        ),
    }


_REF_LAB_CACHE = None


def _compute_ref_lab_profiles():
    """Extract deterministic CIE Lab median foreground colors from actual saved reference samples."""
    global _REF_LAB_CACHE
    if _REF_LAB_CACHE is not None:
        return _REF_LAB_CACHE
    profs = {}
    name_map = {
        "acemiz.jpg": ("Acemiz", "Orange / Yellow-Orange Oblong + Silver Foil"),
        "meftal_250_dt.jpg": ("Meftal 250 DT", "Pale Yellow Uncoated + Gold-Tint Foil"),
        "melecobalamine.jpg": ("Melecobalamine", "Deep Red Oval + Red/Silver Foil"),
        "montair.jpg": ("Montair", "Pink/White Bilayer + Metallic Silver Alu-Alu"),
        "zincovit.jpg": ("Zincovit", "Dark Green Glossy + Silver Alu-Alu"),
    }
    for fname, (med_name, desc) in name_map.items():
        p = os.path.join(REF_SAMPLES_DIR, fname)
        if not os.path.exists(p):
            continue
        with Image.open(p) as im:
            arr = np.asarray(im.convert("RGB").resize((128, 128), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
        lab = color.rgb2lab(arr)
        # Center 60% ROI avoids background table extremes
        roi = lab[24:104, 24:104, :].reshape(-1, 3)
        med_lab = np.median(roi, axis=0)
        med_rgb = np.median((arr[24:104, 24:104, :] * 255.0).reshape(-1, 3), axis=0)
        profs[med_name] = {
            "lab": med_lab,
            "rgb": [int(v) for v in med_rgb],
            "desc": desc,
        }
    _REF_LAB_CACHE = profs
    return profs


def quality_intelligence_inspect(model, image_path: str) -> dict:
    """
    Pharmaceutical Quality Intelligence:
      - Tablet/strip foreground shape analysis (eccentricity, circularity, aspect ratio, silhouette class)
      - CIE Lab Delta-E perceptual colour comparison against reference samples
      - Visible surface defect detection (reuses Otsu foreground Laplacian/color anomalies)
      - Blister pocket & missing/punched cavity optical screening + visual overlay
    """
    base_cv = segment_tablet_and_defects(image_path)
    rgb_im, _, _ = open_bounded_rgb(image_path, max_dim=1024)
    sim = visual_similarity_search(model, image_path)

    work = rgb_im.resize((256, 256), Image.Resampling.BILINEAR)
    arr_u8 = np.asarray(work, dtype=np.uint8)
    arr = arr_u8.astype(np.float32) / 255.0
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Foreground geometry props (re-extract largest component cleanly)
    border_pixels = np.concatenate([arr_u8[0, :, :], arr_u8[-1, :, :], arr_u8[:, 0, :], arr_u8[:, -1, :]], axis=0).astype(np.float32)
    bg_med = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(arr_u8.astype(np.float32) - bg_med, axis=2)
    grad = filters.sobel(gray) * 255.0
    sal = 0.72 * color_dist + 0.48 * ndimage.gaussian_filter(grad, sigma=2.5)
    try:
        thr = filters.threshold_otsu(sal)
    except Exception:
        thr = float(np.mean(sal))
    fg_mask = ndimage.binary_fill_holes(morphology.closing(sal > max(thr * 0.85, 8.0), morphology.disk(4)))
    fg_mask = morphology.remove_small_objects(fg_mask, max_size=450) if np.any(fg_mask) else fg_mask

    lbl = measure.label(fg_mask)
    props = measure.regionprops(lbl)
    if props:
        r = max(props, key=lambda x: x.area)
        fg_mask = (lbl == r.label)
        maj = max(float(r.axis_major_length), 1e-3)
        min_ax = max(float(r.axis_minor_length), 1e-3)
        aspect = round(maj / min_ax, 2)
        perim = max(float(r.perimeter), 1.0)
        circ = round(min(1.0, (4.0 * math.pi * float(r.area)) / (perim * perim)), 3)
        ecc = round(float(r.eccentricity), 3)
        sol = round(float(r.solidity), 3)
    else:
        aspect, circ, ecc, sol = 1.0, 0.78, 0.0, 1.0

    if aspect <= 1.24 and circ >= 0.72:
        shape_class = "Round / Circular Tablet Profile"
    elif aspect <= 1.65:
        shape_class = "Oval / Soft-Rectangular Profile"
    else:
        shape_class = "Oblong Capsule / Blister Strip Profile"

    # CIE Lab Colour Comparison
    lab_img = color.rgb2lab(arr)
    fg_lab_pts = lab_img[fg_mask] if np.any(fg_mask) else lab_img[48:208, 48:208].reshape(-1, 3)
    fg_rgb_pts = arr_u8[fg_mask] if np.any(fg_mask) else arr_u8[48:208, 48:208].reshape(-1, 3)
    med_lab = np.median(fg_lab_pts, axis=0)
    med_rgb = [int(v) for v in np.median(fg_rgb_pts, axis=0)]

    ref_profs = _compute_ref_lab_profiles()
    color_comparisons = []
    for med_name, rp in ref_profs.items():
        de = float(np.linalg.norm(med_lab - rp["lab"]))
        color_comparisons.append({
            "medicine": med_name,
            "deltaE": round(de, 2),
            "similarityPct": round(float(np.clip(100.0 - de * 1.15, 5.0, 99.0)), 1),
            "referenceRgb": rp["rgb"],
            "description": rp["desc"],
        })
    color_comparisons.sort(key=lambda c: c["deltaE"])

    # Blister Pocket & Missing / Empty Cavity Screening inside foreground ROI
    # Detect rounded domes/cavities via bandpass DoG response inside fg_mask: bright/smooth domes vs dark punched voids
    fg_in = morphology.erosion(fg_mask, morphology.disk(3))
    if not np.any(fg_in):
        fg_in = fg_mask
    if not np.any(fg_in):
        fg_in = np.zeros_like(fg_mask, dtype=bool)
        fg_in[24:232, 24:232] = True
    g_smooth = ndimage.gaussian_filter(gray, sigma=2.2) - ndimage.gaussian_filter(gray, sigma=9.5)
    local_vals = g_smooth[fg_in]
    filled_cand_mask = fg_in & (g_smooth > np.percentile(local_vals, 84))
    empty_cand_mask = fg_in & (g_smooth < np.percentile(local_vals, 10)) & (gray < np.median(gray[fg_in]) * 0.72)

    filled_lbl = measure.label(morphology.closing(filled_cand_mask, morphology.disk(2)))
    empty_lbl = measure.label(morphology.closing(empty_cand_mask, morphology.disk(2)))
    filled_pockets = [p for p in measure.regionprops(filled_lbl) if 65 <= p.area <= 2400]
    empty_pockets = [p for p in measure.regionprops(empty_lbl) if 75 <= p.area <= 2400]

    insp_pil = work.copy()
    draw = ImageDraw.Draw(insp_pil)
    for fp in filled_pockets[:18]:
        cy, cx = fp.centroid
        draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], outline=(34, 211, 238), width=2)
    for ep in empty_pockets[:18]:
        cy, cx = ep.centroid
        draw.rectangle([cx - 11, cy - 11, cx + 11, cy + 11], outline=(239, 68, 68), width=2)
    blister_url = _img_to_data_url(insp_pil, "PNG")

    # Multi-Tablet / Pocket Instance Detection with bounding box, orientation angle, shape & hex colour
    det_pil = work.copy()
    det_draw = ImageDraw.Draw(det_pil)
    det_candidates = sorted(
        [p for p in measure.regionprops(filled_lbl) if 55 <= p.area <= 2600],
        key=lambda p: (round(p.centroid[0] / 28), p.centroid[1]),
    )
    # Fallback to whole foreground object if loose single tablet didn't trigger DoG sub-regions
    if not det_candidates and props:
        det_candidates = [max(props, key=lambda x: x.area)]

    detected_units = []
    for idx, u in enumerate(det_candidates[:16], start=1):
        ymin, xmin, ymax, xmax = [int(v) for v in u.bbox]
        cy, cx = float(u.centroid[0]), float(u.centroid[1])
        maj_u = max(float(u.axis_major_length), 1e-3)
        min_u = max(float(u.axis_minor_length), 1e-3)
        ar_u = round(maj_u / min_u, 2)
        perim_u = max(float(u.perimeter), 1.0)
        circ_u = round(min(1.0, (4.0 * math.pi * float(u.area)) / (perim_u * perim_u)), 3)
        ang_deg = round(math.degrees(float(u.orientation)), 1)
        u_shape = "Round" if (ar_u <= 1.25 and circ_u >= 0.70) else ("Oval" if ar_u <= 1.65 else "Oblong / Capsule")
        crop_rgb = arr_u8[max(0, ymin):min(256, ymax), max(0, xmin):min(256, xmax)]
        if crop_rgb.size:
            med_u_rgb = [int(v) for v in np.median(crop_rgb.reshape(-1, 3), axis=0)]
        else:
            med_u_rgb = med_rgb
        u_hex = f"#{med_u_rgb[0]:02X}{med_u_rgb[1]:02X}{med_u_rgb[2]:02X}"

        det_draw.rectangle([xmin, ymin, xmax, ymax], outline=(16, 185, 129), width=2)
        axis_len = min(14.0, maj_u * 0.45)
        dx = math.sin(float(u.orientation)) * axis_len
        dy = math.cos(float(u.orientation)) * axis_len
        det_draw.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=(56, 189, 248), width=2)
        det_draw.text((min(242, xmin + 2), max(2, ymin - 10)), f"#{idx}", fill=(16, 185, 129))

        detected_units.append({
            "id": idx,
            "bbox": {"x0": xmin, "y0": ymin, "x1": xmax, "y1": ymax},
            "centerPx": [round(cx, 1), round(cy, 1)],
            "aspectRatio": ar_u,
            "circularity": circ_u,
            "orientationDeg": ang_deg,
            "approxShape": u_shape,
            "approxColorHex": u_hex,
        })

    detection_url = _img_to_data_url(det_pil, "PNG")
    dom_orient = detected_units[0]["orientationDeg"] if detected_units else 0.0

    return {
        "tabletDetection": {
            "detectedCount": len(detected_units),
            "dominantOrientationDeg": dom_orient,
            "instances": detected_units,
            "detectionOverlayDataUrl": detection_url,
            "note": "Green boxes mark detected tablet/pocket candidate regions (in 256x256 normalized coordinates) with cyan principal orientation axes.",
        },
        "shapeAnalysis": {
            "shapeClassification": shape_class,
            "aspectRatio": aspect,
            "circularity": circ,
            "eccentricity": ecc,
            "solidity": sol,
            "foregroundCoveragePct": base_cv["segmentation"]["foregroundCoveragePct"],
        },
        "colorAnalysis": {
            "measuredRgb": med_rgb,
            "measuredHex": f"#{med_rgb[0]:02X}{med_rgb[1]:02X}{med_rgb[2]:02X}",
            "closestColorMatch": color_comparisons[0]["medicine"] if color_comparisons else None,
            "comparisons": color_comparisons,
        },
        "blisterInspection": {
            "detectedFilledCandidates": len(filled_pockets[:18]),
            "detectedMissingOrDarkCavities": len(empty_pockets[:18]),
            "blisterOverlayDataUrl": blister_url,
            "note": (
                "Cyan circles denote bright pocket/tablet candidates; red squares denote dark punched/empty cavity or shadow candidates. "
                "Reflective aluminium blisters or angled lighting affect automated pocket counts."
            ),
        },
        "defectAnalysis": base_cv["defectAnalysis"],
        "segmentation": base_cv["segmentation"],
        "ocrPreprocess": base_cv["ocrPreprocess"],
        "similarity": sim,
        "authenticityDisclaimer": (
            "IMPORTANT: Visual CV quality screening (shape, colour Delta-E, pocket candidates, surface marks, and OCR) assists research "
            "education only. It CANNOT verify drug authenticity, active ingredient purity, expiration safety, or batch sterility."
        ),
    }
