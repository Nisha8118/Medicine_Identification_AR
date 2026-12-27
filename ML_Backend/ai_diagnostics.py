"""
Advanced AI Diagnostics for Medicine Identification:
  A. Top-3 LinearSVC margin predictions (explicitly labeled non-probabilistic)
  B. Pre-classification Image Quality Analysis (blur, lighting, contrast, size)
  C. Validated Out-of-Distribution / Unknown Medicine Rejection using feature-manifold centroids
  D. Explainable AI (XAI): Exact linear HOG 15x15 spatial block + RGB color contribution saliency map
"""

import base64
import io
import os
import numpy as np
from PIL import Image, ImageDraw

from features import extract_features_from_rgb, open_bounded_rgb

CALIBRATION_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "calibration_stats.npz")

_CALIBRATION_CACHE = None


def _load_calibration():
    global _CALIBRATION_CACHE
    if _CALIBRATION_CACHE is None and os.path.exists(CALIBRATION_PATH):
        data = np.load(CALIBRATION_PATH, allow_pickle=False)
        _CALIBRATION_CACHE = {
            "classes": [str(c) for c in data["classes"]],
            "centroids": data["centroids"].astype(np.float64),
        }
    return _CALIBRATION_CACHE


def analyze_image_quality(image_path: str, rgb_info=None) -> dict:
    """Assess sharpness, brightness, dynamic contrast, and pixel dimensions before/during classification."""
    if rgb_info is None:
        rgb, orig_w, orig_h = open_bounded_rgb(image_path, max_dim=1024)
    else:
        rgb, orig_w, orig_h = rgb_info
    gray = np.asarray(rgb.convert("L").resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float32)

    lap = np.abs(
        gray[1:-1, 1:-1] * 4.0
        - gray[:-2, 1:-1]
        - gray[2:, 1:-1]
        - gray[1:-1, :-2]
        - gray[1:-1, 2:]
    )
    blur_var = float(lap.var())
    mean_luma = float(gray.mean())
    contrast_std = float(gray.std())
    min_dim = int(min(orig_w, orig_h))

    warnings = []
    if min_dim < 120:
        warnings.append({
            "code": "low_resolution",
            "severity": "high" if min_dim < 72 else "medium",
            "message": f"Image resolution is very small ({orig_w}x{orig_h} px). Capture closer or upload >= 256x256 px.",
        })
    if blur_var < 60.0:
        warnings.append({
            "code": "blurry_image",
            "severity": "high" if blur_var < 25.0 else "medium",
            "message": f"Image appears blurry or lacks sharp text/capsule edges (sharpness {blur_var:.1f} < 60). Hold camera steady.",
        })
    if mean_luma < 35.0:
        warnings.append({
            "code": "insufficient_lighting",
            "severity": "high",
            "message": f"Image is too dark (mean brightness {mean_luma:.0f}/255). Move to brighter lighting.",
        })
    elif mean_luma > 235.0:
        warnings.append({
            "code": "overexposed",
            "severity": "high",
            "message": f"Image is heavily overexposed/washed out (mean brightness {mean_luma:.0f}/255). Avoid direct glare.",
        })
    if contrast_std < 14.0:
        warnings.append({
            "code": "low_contrast",
            "severity": "medium",
            "message": f"Very low visual contrast ({contrast_std:.1f}). Ensure tablet or blister strip contrasts cleanly with background.",
        })

    if any(w["severity"] == "high" for w in warnings):
        status = "poor"
    elif warnings:
        status = "fair"
    else:
        status = "good"

    return {
        "status": status,
        "width": int(orig_w),
        "height": int(orig_h),
        "sharpnessScore": round(blur_var, 2),
        "brightnessMean": round(mean_luma, 1),
        "contrastStd": round(contrast_std, 1),
        "warnings": warnings,
    }


def _relative_margin_strength(scores: np.ndarray) -> np.ndarray:
    """
    Smooth bounded visual indicator in [0, 100] from raw LinearSVC margins for UI bar comparison ONLY.
    Explicitly NOT a statistical posterior probability.
    """
    shifted = scores - np.max(scores)
    exps = np.exp(np.clip(shifted, -30.0, 0.0))
    return (exps / np.sum(exps)) * 100.0


def _evaluate_tablet_manifold(model, image_path: str, quality: dict, rgb_im=None):
    """Evaluate feature-space distance and visual document/uniform-screen guards without modifying the SVM."""
    if rgb_im is None:
        rgb_im, _, _ = open_bounded_rgb(image_path, max_dim=1024)
    rgb = np.asarray(rgb_im.resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float32)
    near_white = float(np.mean(np.min(rgb, axis=2) > 242.0))
    near_black = float(np.mean(np.max(rgb, axis=2) < 12.0))
    flat_px = near_white + near_black

    raw_feat = extract_features_from_rgb(rgb_im).astype(np.float64)
    scaler = model.named_steps["standardscaler"]
    svc = model.named_steps["linearsvc"]
    z = scaler.transform(raw_feat.reshape(1, -1))[0]
    df_scores = svc.decision_function(z.reshape(1, -1))[0]
    classes = [str(c) for c in model.classes_]

    order = np.argsort(df_scores)[::-1]
    top_idx = int(order[0])
    top_class = classes[top_idx]
    top_score = float(df_scores[top_idx])
    margin_gap = float(df_scores[order[0]] - df_scores[order[1]])

    cal = _load_calibration()
    rms_all = None
    rms_color = None
    if cal is not None and len(cal["centroids"]) == len(classes):
        centroids = cal["centroids"]
        rms_all = float(np.min(np.linalg.norm(centroids - z, axis=1)) / np.sqrt(len(z)))
        rms_color = float(np.min(np.linalg.norm(centroids[:, 8100:] - z[8100:], axis=1)) / np.sqrt(48.0))

    rejection_reasons = []
    if top_score < 0.25:
        rejection_reasons.append(f"Image does not match any trained tablet profile (score {top_score:.2f} < 0.25)")
    if margin_gap < 0.12 and top_score < 0.70:
        rejection_reasons.append(f"Ambiguous non-tablet feature response (margin {margin_gap:.2f}, score {top_score:.2f})")
    if rms_all is not None and rms_all > 1.295:
        rejection_reasons.append(f"Visual texture & shape lie outside medicine tablet manifold (RMS {rms_all:.3f} > 1.295)")
    if rms_color is not None and rms_color > 2.40 and top_score < 4.50:
        rejection_reasons.append(f"Color signature diverges from reference tablets/strips (Color RMS {rms_color:.2f} > 2.40)")
    if rms_all is not None and ((flat_px > 0.85 and rms_all > 1.15) or (flat_px > 0.55 and rms_all > 1.20)):
        rejection_reasons.append("Digital document, screenshot, or blank background detected instead of a tablet photo")
    if quality["status"] == "poor" and quality["sharpnessScore"] < 20.0:
        rejection_reasons.append("Extremely blurry or uniform frame with negligible tablet/strip detail")
    if quality["contrastStd"] < 14.0 or quality["brightnessMean"] < 28.0 or quality["brightnessMean"] > 242.0:
        rejection_reasons.append("Uniform, overly dark, or washed-out non-tablet frame")

    return {
        "z": z,
        "df_scores": df_scores,
        "classes": classes,
        "order": order,
        "top_idx": top_idx,
        "top_class": top_class,
        "top_score": top_score,
        "margin_gap": margin_gap,
        "rms_all": rms_all,
        "rms_color": rms_color,
        "flat_px": flat_px,
        "rejection_reasons": rejection_reasons,
    }


def evaluate_tablet_prescan(model, image_path: str) -> dict:
    """Pre-scan gate: assesses image quality AND verifies image belongs to tablet/blister manifold before scanning."""
    rgb_info = open_bounded_rgb(image_path, max_dim=1024)
    quality = analyze_image_quality(image_path, rgb_info=rgb_info)
    m = _evaluate_tablet_manifold(model, image_path, quality, rgb_im=rgb_info[0])
    is_tablet = len(m["rejection_reasons"]) == 0
    return {
        "quality": quality,
        "tabletGate": {
            "isTabletImage": is_tablet,
            "reasons": m["rejection_reasons"],
            "message": (
                "Tablet / blister strip structure verified for scanning."
                if is_tablet
                else "Non-tablet or unrecognized image detected — only medicine tablet or blister strip images can be scanned."
            ),
        },
    }


def evaluate_prediction_and_rejection(model, image_path: str) -> dict:
    """Run full diagnostic prediction: Quality + Tablet Rejection Guard + Top-3 Scores (only if accepted) + XAI."""
    rgb_info = open_bounded_rgb(image_path, max_dim=1024)
    quality = analyze_image_quality(image_path, rgb_info=rgb_info)
    m = _evaluate_tablet_manifold(model, image_path, quality, rgb_im=rgb_info[0])
    df_scores = m["df_scores"]
    classes = m["classes"]
    order = m["order"]
    top_idx = m["top_idx"]
    top_class = m["top_class"]
    top_score = m["top_score"]
    margin_gap = m["margin_gap"]
    rms_all = m["rms_all"]
    rms_color = m["rms_color"]
    rejection_reasons = m["rejection_reasons"]

    rejected = len(rejection_reasons) > 0
    low_confidence = (not rejected) and (margin_gap < 0.55 or top_score < 0.90)

    if rejected:
        # Stop predicting/exposing medicine names when input is not a valid trained tablet/strip
        top3 = []
        explanation = None
        pred_med = "Unknown Medicine"
        closest_med = None
    else:
        rel_strength = _relative_margin_strength(df_scores)
        top3 = []
        for rank_idx, cls_idx in enumerate(order[:3], start=1):
            top3.append({
                "rank": rank_idx,
                "medicine": classes[int(cls_idx)],
                "decisionScore": round(float(df_scores[cls_idx]), 4),
                "relativeStrengthPct": round(float(rel_strength[cls_idx]), 1),
                "scoreType": "LinearSVC hyperplane margin (uncalibrated; not calibrated probability)",
            })
        explanation = build_linear_svm_explanation(model, image_path, m["z"], top_idx, top_class, rgb_im=rgb_info[0])
        pred_med = top_class
        closest_med = top_class

    return {
        "predicted_medicine": pred_med,
        "closest_medicine": closest_med,
        "rejected": rejected,
        "low_confidence": low_confidence,
        "rejection": {
            "isUnknown": rejected,
            "reasons": rejection_reasons,
            "thresholds": {
                "minTopScore": 0.25,
                "maxManifoldRms": 1.295,
                "maxColorRmsComposite": 2.40,
                "minMarginGapWarning": 0.55,
            },
            "metrics": {
                "topDecisionScore": round(top_score, 4),
                "marginGapToSecond": round(margin_gap, 4),
                "manifoldRmsDistance": round(rms_all, 4) if rms_all is not None else None,
                "colorRmsDistance": round(rms_color, 4) if rms_color is not None else None,
            },
            "modelScopeWarning": (
                "Only clear medicine tablet or blister strip photos of the 5 trained classes "
                "(Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit) are scanned and identified."
            ),
        },
        "top_predictions": top3,
        "score_disclaimer": (
            "Displayed scores are LinearSVC hyperplane decision margins (f_k(x) = w_k^T z + b_k) and "
            "relative score indicators — they are NOT calibrated statistical probabilities."
        ),
        "quality": quality,
        "explanation": explanation,
    }


def _vectorized_color_ramp(norm_grid: np.ndarray) -> np.ndarray:
    """Vectorized [0, 1] saliency -> RGBA uint8 map (transparent -> cyan -> yellow -> red)."""
    v = np.clip(norm_grid, 0.0, 1.0)
    rgba = np.zeros((v.shape[0], v.shape[1], 4), dtype=np.uint8)
    active = v >= 0.18
    if not np.any(active):
        return rgba

    alpha = np.minimum(185, 35.0 + 150.0 * ((v - 0.18) / 0.82)).astype(np.uint8)
    low = active & (v < 0.5)
    high = active & (v >= 0.5)

    t_low = (v[low] - 0.18) / 0.32
    rgba[low, 0] = (14.0 + 230.0 * t_low).astype(np.uint8)
    rgba[low, 1] = (165.0 + 75.0 * t_low).astype(np.uint8)
    rgba[low, 2] = (233.0 - 150.0 * t_low).astype(np.uint8)
    rgba[low, 3] = alpha[low]

    t_high = (v[high] - 0.5) / 0.5
    rgba[high, 0] = 248
    rgba[high, 1] = (210.0 - 155.0 * t_high).astype(np.uint8)
    rgba[high, 2] = (40.0 - 30.0 * t_high).astype(np.uint8)
    rgba[high, 3] = alpha[high]
    return rgba


def build_linear_svm_explanation(model, image_path: str, z: np.ndarray, class_idx: int, class_name: str, rgb_im=None) -> dict:
    """
    Exact additive linear attribution for StandardScaler + LinearSVC on (HOG 8100-D + RGB Hist 48-D).
    HOG block size: 128x128 -> 16x16 cells (8x8 px) -> 15x15 blocks of (2x2x9 = 36 dims).
    """
    svc = model.named_steps["linearsvc"]
    w = svc.coef_[class_idx].astype(np.float64)
    contrib = w * z  # exact per-feature additive attribution: sum(contrib) + bias == decision_function[class_idx]

    hog_contrib = contrib[:8100].reshape(15, 15, 36).sum(axis=2)  # exact attribution per 16x16px block
    col_contrib = contrib[8100:]  # 16 bins R, 16 bins G, 16 bins B

    # Project positive HOG block evidence onto 128x128 spatial map (each block covers a 16x16 px square with 8px stride)
    hog_grid = np.zeros((128, 128), dtype=np.float64)
    counts = np.zeros((128, 128), dtype=np.float64)
    for by in range(15):
        y0, y1 = by * 8, by * 8 + 16
        for bx in range(15):
            x0, x1 = bx * 8, bx * 8 + 16
            hog_grid[y0:y1, x0:x1] += max(0.0, float(hog_contrib[by, bx]))
            counts[y0:y1, x0:x1] += 1.0
    hog_spatial = hog_grid / np.maximum(counts, 1.0)

    # Spatial color bin attribution over the 128x128 RGB image
    if rgb_im is None:
        rgb_im, _, _ = open_bounded_rgb(image_path, max_dim=1024)
    rgb_128 = np.asarray(rgb_im.resize((128, 128), Image.Resampling.BILINEAR), dtype=np.int32)
    base_256 = rgb_im.resize((256, 256), Image.Resampling.BILINEAR).convert("RGBA")

    col_spatial = np.zeros((128, 128), dtype=np.float64)
    for ch in range(3):
        bins = np.clip(rgb_128[:, :, ch] // 16, 0, 15)
        ch_w = np.maximum(0.0, col_contrib[ch * 16:(ch + 1) * 16])
        col_spatial += ch_w[bins]

    # Normalize & blend spatial saliency (75% spatial HOG structure + 25% spatial color bin influence)
    hog_norm = hog_spatial / (np.percentile(hog_spatial, 99.0) + 1e-9)
    col_norm = col_spatial / (np.percentile(col_spatial, 99.0) + 1e-9)
    combined = np.clip(0.75 * hog_norm + 0.25 * col_norm, 0.0, 1.0)

    # Vectorized 128x128 saliency -> 256x256 smooth RGBA overlay
    heat_small = _vectorized_color_ramp(combined)
    heat_256 = Image.fromarray(heat_small, mode="RGBA").resize((256, 256), Image.Resampling.BILINEAR)
    composited = Image.alpha_composite(base_256, heat_256)

    # Highlight top-2 highest positive HOG 16x16 regions cleanly with dashed boxes
    flat_top = np.argsort(hog_contrib.ravel())[::-1][:2]
    draw = ImageDraw.Draw(composited)
    top_regions = []
    for idx in flat_top:
        by, bx = divmod(int(idx), 15)
        val = float(hog_contrib[by, bx])
        if val <= 0:
            continue
        x0, y0 = bx * 16, by * 16
        x1, y1 = min(255, x0 + 32), min(255, y0 + 32)
        draw.rectangle([x0, y0, x1, y1], outline=(56, 189, 248, 235), width=2)
        top_regions.append({
            "blockRow": int(by),
            "blockCol": int(bx),
            "hogScore": round(val, 4),
        })

    buf = io.BytesIO()
    composited.convert("RGB").save(buf, format="PNG")
    b64_png = base64.b64encode(buf.getvalue()).decode("ascii")

    pos_hog = float(np.sum(np.maximum(0.0, contrib[:8100])))
    pos_col = float(np.sum(np.maximum(0.0, contrib[8100:])))
    tot_pos = max(pos_hog + pos_col, 1e-9)

    return {
        "targetClass": class_name,
        "heatmapDataUrl": f"data:image/png;base64,{b64_png}",
        "hogContributionPct": round(100.0 * pos_hog / tot_pos, 1),
        "colorContributionPct": round(100.0 * pos_col / tot_pos, 1),
        "topAttendedBlocks": top_regions,
        "method": "Exact LinearSVC Feature Attribution (15x15 HOG Edge Blocks + 48-Bin RGB Color Saliency)",
        "disclaimer": (
            "Visual attribution highlights image textures, blister outlines, printed bands, and tablet colors that "
            "influenced the SVM decision score. It does NOT perform chemical or microscopic identification."
        ),
    }
