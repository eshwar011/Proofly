"""
Real OpenCV / Pillow Image Forensics Engine.
Performs deterministic, explainable visual authenticity analysis:
1. Error Level Analysis (ELA) — saves a color-mapped heatmap PNG and locates
   outlier blocks that suggest localized editing, splicing, or text alteration.
2. Noise Variance Analysis — computes high-pass residual variance across grid cells
   to detect regions with inconsistent sensor noise / smoothing.
3. FFT Spectral Analysis — checks 2D frequency distribution for unnatural smoothness
   or periodic upsampling artefacts sometimes present in AI-generated images.
4. Color & Saturation Distribution — flags extreme synthetic clipping / uniformity.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np
from PIL import Image, ImageChops

from app.core.config import get_settings

settings = get_settings()


def _create_heatmap(gray_norm: np.ndarray, output_path: Path) -> None:
    """Save a refined silver-lavender-to-crimson diagnostic heatmap."""
    u8 = np.clip(gray_norm * 255.0, 0, 255).astype(np.uint8)
    colored = cv2.applyColorMap(u8, cv2.COLORMAP_INFERNO)
    cv2.imwrite(str(output_path), colored)


def analyze_image_forensics(image_path: Path, record_id: str) -> Dict[str, Any]:
    indicators: List[Dict[str, str]] = []
    suspicious_regions: List[Dict[str, Any]] = []
    risk_score = 10.0
    ai_hint_score = 14.0
    artifact_filename = ""
    noise_artifact_filename = ""
    metrics: Dict[str, Any] = {}

    try:
        with Image.open(image_path) as orig_pil:
            orig_format = (orig_pil.format or "").upper()
            rgb = orig_pil.convert("RGB")
            width, height = rgb.size
            metrics["resolution"] = f"{width}x{height}"
            metrics["aspect_ratio"] = round(width / max(1, height), 2)

            # Downscale huge images for predictable forensic runtime while preserving detail
            work_pil = rgb.copy()
            if max(width, height) > 1600:
                work_pil.thumbnail((1600, 1600), Image.Resampling.LANCZOS)

            # ---------- 1. Error Level Analysis (ELA) ----------
            buf = io.BytesIO()
            work_pil.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            resaved = Image.open(buf).convert("RGB")

            diff = ImageChops.difference(work_pil, resaved)
            diff_arr = np.asarray(diff, dtype=np.float32)
            ela_gray = np.mean(diff_arr, axis=2)

            ela_mean = float(np.mean(ela_gray))
            ela_std = float(np.std(ela_gray))
            ela_p99 = float(np.percentile(ela_gray, 99))
            ela_max = float(np.max(ela_gray))
            metrics["ela_mean"] = round(ela_mean, 2)
            metrics["ela_std"] = round(ela_std, 2)
            metrics["ela_p99"] = round(ela_p99, 2)
            metrics["ela_max"] = round(ela_max, 2)

            # Normalize for visual heatmap (amplified gently so subtle edits stand out)
            scale_div = max(ela_p99, 12.0)
            ela_norm = np.clip(ela_gray / scale_div, 0.0, 1.0)
            artifact_filename = f"{record_id}_ela.png"
            _create_heatmap(ela_norm, settings.artifacts_path / artifact_filename)

            # Grid-based block anomaly detection for suspicious localized regions
            grid_n = 8
            gh, gw = ela_gray.shape
            cell_h, cell_w = max(1, gh // grid_n), max(1, gw // grid_n)
            cell_means = []
            coords = []
            for r in range(grid_n):
                for c in range(grid_n):
                    y0, x0 = r * cell_h, c * cell_w
                    y1 = gh if r == grid_n - 1 else (r + 1) * cell_h
                    x1 = gw if c == grid_n - 1 else (c + 1) * cell_w
                    patch = ela_gray[y0:y1, x0:x1]
                    cell_means.append(float(np.mean(patch)))
                    coords.append((x0 / gw, y0 / gh, (x1 - x0) / gw, (y1 - y0) / gh))

            cm_arr = np.array(cell_means)
            cm_med = float(np.median(cm_arr))
            cm_mad = float(np.median(np.abs(cm_arr - cm_med))) + 1e-5
            z_scores = (cm_arr - cm_med) / (1.4826 * cm_mad)

            outlier_indices = np.where(z_scores > 4.2)[0]
            # Sort by highest anomaly z-score
            outlier_indices = sorted(outlier_indices, key=lambda idx: z_scores[idx], reverse=True)[:5]

            for idx in outlier_indices:
                x, y, w, h = coords[idx]
                suspicious_regions.append({
                    "type": "ela_outlier",
                    "label": f"Elevated compression residual (z={z_scores[idx]:.1f})",
                    "x": round(x * 100, 1),
                    "y": round(y * 100, 1),
                    "width": round(w * 100, 1),
                    "height": round(h * 100, 1),
                    "severity": "high" if z_scores[idx] > 6.5 else "medium",
                })

            ela_ratio = ela_p99 / max(ela_mean, 0.5)
            metrics["ela_peak_ratio"] = round(ela_ratio, 2)

            if len(outlier_indices) >= 2 and orig_format in ("JPEG", "JPG"):
                risk_score += min(32, len(outlier_indices) * 9)
                indicators.append({
                    "severity": "high" if len(outlier_indices) >= 4 else "medium",
                    "title": f"Inconsistent ELA compression regions ({len(outlier_indices)} zones)",
                    "detail": (
                        "Certain image blocks show markedly higher JPEG recompression error than surrounding areas, "
                        "which can indicate pasted text, altered numbers, or localized retouching."
                    ),
                })
            elif ela_ratio > 6.8 and ela_std > 4.5:
                risk_score += 18
                indicators.append({
                    "severity": "medium",
                    "title": "Uneven error-level distribution",
                    "detail": f"Peak-to-mean ELA ratio is {ela_ratio:.1f}x. Review the ELA heatmap for high-contrast edges around text or faces.",
                })
            elif orig_format == "PNG":
                indicators.append({
                    "severity": "info",
                    "title": "Lossless PNG source format",
                    "detail": "ELA is most diagnostic on lossy JPEGs; lossless PNG images show more uniform residuals unless previously saved from JPEG.",
                })

            # ---------- 2. Noise Residual Variance Analysis ----------
            np_rgb = np.asarray(work_pil, dtype=np.uint8)
            np_gray = cv2.cvtColor(np_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
            blur = cv2.GaussianBlur(np_gray, (5, 5), 0)
            residual = np.abs(np_gray - blur)
            res_norm = np.clip(residual / max(float(np.percentile(residual, 98)), 10.0), 0.0, 1.0)
            noise_artifact_filename = f"{record_id}_noise.png"
            _create_heatmap(res_norm, settings.artifacts_path / noise_artifact_filename)

            # Variance across patches to detect abnormally smooth or spliced zones
            cell_vars = []
            for r in range(grid_n):
                for c in range(grid_n):
                    patch = residual[r * cell_h:(r + 1) * cell_h, c * cell_w:(c + 1) * cell_w]
                    cell_vars.append(float(np.var(patch)))
            cv_arr = np.array(cell_vars)
            noise_mean = float(np.mean(cv_arr))
            noise_cv = float(np.std(cv_arr) / (noise_mean + 1e-5))
            metrics["noise_mean_var"] = round(noise_mean, 2)
            metrics["noise_cv"] = round(noise_cv, 2)

            if noise_cv > 2.4 and noise_mean > 6.0:
                risk_score += 14
                indicators.append({
                    "severity": "medium",
                    "title": "Non-uniform spatial noise signature",
                    "detail": "Different regions exhibit sharply divergent high-frequency noise levels, which may result from compositing, blur masking, or digital overlays.",
                })
            elif noise_mean < 1.8:
                ai_hint_score += 18
                indicators.append({
                    "severity": "low",
                    "title": "Unusually smooth micro-texture",
                    "detail": "Very low residual noise variance can occur in clean screenshots, vector graphics, or denoised AI-generated imagery.",
                })

            # ---------- 3. 2D FFT Spectral Analysis ----------
            fft_size = 512
            gray_sq = cv2.resize(np_gray, (fft_size, fft_size))
            f = np.fft.fft2(gray_sq)
            fshift = np.fft.fftshift(f)
            magnitude = np.log1p(np.abs(fshift))

            cy, cx = fft_size // 2, fft_size // 2
            y_idx, x_idx = np.ogrid[:fft_size, :fft_size]
            radius = np.sqrt((x_idx - cx) ** 2 + (y_idx - cy) ** 2)

            low_energy = float(np.mean(magnitude[radius < 35]))
            mid_energy = float(np.mean(magnitude[(radius >= 35) & (radius < 120)]))
            high_energy = float(np.mean(magnitude[radius >= 120]))
            hf_ratio = high_energy / max(low_energy, 1e-5)
            metrics["fft_hf_ratio"] = round(hf_ratio, 3)
            metrics["fft_mid_ratio"] = round(mid_energy / max(low_energy, 1e-5), 3)

            if hf_ratio < 0.34:
                ai_hint_score += 22
                indicators.append({
                    "severity": "low",
                    "title": "Attenuated high-frequency spectrum",
                    "detail": f"FFT high-to-low energy ratio ({hf_ratio:.2f}) indicates soft high-frequency content, seen in heavily compressed photos or diffusion-generated renders.",
                })
            elif hf_ratio > 0.68:
                risk_score += 8

            # Check for AI-typical square canvas dimensions (512, 768, 1024, etc.)
            if width == height and width in (512, 768, 1024, 1536, 2048):
                ai_hint_score += 20
                indicators.append({
                    "severity": "info",
                    "title": f"Common generative canvas size ({width}x{height})",
                    "detail": "Square power-of-two/diffusion-standard dimensions are frequently produced by image generators (though social avatars also use them).",
                })

            # ---------- 4. Sharpness & Color Stats ----------
            lap_var = float(cv2.Laplacian(np_gray, cv2.CV_32F).var())
            metrics["sharpness_laplacian"] = round(lap_var, 1)
            hsv = cv2.cvtColor(np_rgb, cv2.COLOR_RGB2HSV)
            sat_mean = float(np.mean(hsv[:, :, 1]))
            sat_high_pct = float(np.mean(hsv[:, :, 1] > 235) * 100.0)
            metrics["saturation_mean"] = round(sat_mean, 1)
            metrics["saturation_clipped_pct"] = round(sat_high_pct, 2)

            if sat_high_pct > 14.0:
                ai_hint_score += 10

            if not indicators:
                indicators.append({
                    "severity": "pass",
                    "title": "Consistent compression & noise baseline",
                    "detail": "No strong localized ELA spikes, unusual spectral falloff, or noise discontinuities were flagged.",
                })

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
            "artifact_filename": "",
            "noise_artifact_filename": "",
            "metrics": {},
            "indicators": [{
                "severity": "info",
                "title": "Image forensics could not complete",
                "detail": f"Encountered an image decoding issue: {exc}",
            }],
            "suspicious_regions": [],
            "manipulation_risk": None,
            "ai_hint_score": None,
        }

    return {
        "success": True,
        "artifact_filename": artifact_filename,
        "noise_artifact_filename": noise_artifact_filename,
        "metrics": metrics,
        "indicators": indicators,
        "suspicious_regions": suspicious_regions,
        "manipulation_risk": round(max(4.0, min(95.0, risk_score)), 1),
        "ai_hint_score": round(max(6.0, min(88.0, ai_hint_score)), 1),
    }
