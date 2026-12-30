import React, { useEffect, useState } from "react";
import { AnimatePresence } from "framer-motion";
import { Image as ImageIcon, ShieldAlert, Sparkles } from "lucide-react";
import { api, fetchAuthorizedBlobUrl } from "../services/api";
import { FileUploader } from "../components/FileUploader";
import { ScanningOverlay } from "../components/ScanningOverlay";
import { ResultCard } from "../components/ResultCard";
import { DemoModeBanner } from "../components/StatusBadge";

export function ImageDetectPage() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [origUrl, setOrigUrl] = useState("");
  const [elaUrl, setElaUrl] = useState("");
  const [noiseUrl, setNoiseUrl] = useState("");

  useEffect(() => {
    let active = true;
    const urls = [];
    if (result) {
      Promise.all([
        fetchAuthorizedBlobUrl(`/api/history/${result.id}/file`).catch(() => ""),
        result.artifact_filename
          ? fetchAuthorizedBlobUrl(`/api/history/${result.id}/artifact/ela`).catch(() => "")
          : Promise.resolve(""),
        result.noise_artifact_filename
          ? fetchAuthorizedBlobUrl(`/api/history/${result.id}/artifact/noise`).catch(() => "")
          : Promise.resolve(""),
      ]).then(([o, e, n]) => {
        if (!active) {
          [o, e, n].forEach((u) => u && URL.revokeObjectURL(u));
          return;
        }
        [o, e, n].forEach((u) => u && urls.push(u));
        setOrigUrl(o);
        setElaUrl(e);
        setNoiseUrl(n);
      });
    }
    return () => {
      active = false;
      urls.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [result]);

  const handleAnalyze = async () => {
    if (!files.length) return;
    setError("");
    setUploading(true);
    setProgress(0);
    setResult(null);
    setOrigUrl("");
    setElaUrl("");
    setNoiseUrl("");

    const formData = new FormData();
    formData.append("files", files[0].file);
    formData.append("category", "image");

    try {
      const res = await api.post("/api/analyze/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total));
        },
      });
      setResult(res.data?.[0] || null);
    } catch (err) {
      setError(err.response?.data?.detail || "Image forensics failed. Please upload a JPG or PNG image.");
    } finally {
      setUploading(false);
    }
  };

  const fields = result?.metadata_report?.fields || {};

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Visual Forensics Studio
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          AI Image Detection & Forensics
        </h1>
        <p className="mt-1.5 text-sm text-silver-600 dark:text-silver-400 max-w-2xl">
          Inspect photos and screenshots using Error Level Analysis (ELA) heatmaps, spatial noise variance maps,
          2D FFT frequency ratios, C2PA provenance headers, and EXIF/PNG generation chunk inspection.
        </p>
      </div>

      <DemoModeBanner text="Local OpenCV + Pillow forensic engine active. For cloud pretrained deepfake/AI diffusion models, configure HIVE_AI_API_KEY or SIGHTENGINE credentials in backend/.env." />

      <div className="glass-panel rounded-2xl p-6 space-y-5">
        <FileUploader
          files={files}
          onFilesChange={setFiles}
          multiple={false}
          uploading={uploading}
          progress={progress}
          hint="JPG, JPEG, or PNG • Side-by-side Original vs ELA vs Noise maps generated automatically"
        />

        {error && (
          <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            id="analyze-image-btn"
            type="button"
            disabled={!files.length || uploading}
            onClick={handleAnalyze}
            className="btn-platinum px-6 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            {uploading ? "Scanning..." : "Run Image Forensics"}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {uploading && <ScanningOverlay key="img-scan" label="Generating ELA heatmap, noise map & FFT spectrum..." />}
      </AnimatePresence>

      {result && (
        <div className="space-y-5">
          <ResultCard record={result} />

          {/* Side-by-side Visual Forensics */}
          <div className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50 flex items-center gap-2">
              <ImageIcon className="w-4 h-4 text-iris-600 dark:text-silver-300" />
              Forensic Layer Comparison
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-2">
                <p className="text-xs font-semibold text-silver-600 dark:text-silver-300">Original + Flagged Zones</p>
                <div className="relative rounded-xl overflow-hidden border border-silver-200 dark:border-silver-700 bg-silver-100 dark:bg-silver-900 aspect-[4/3] flex items-center justify-center">
                  {origUrl && <img src={origUrl} alt="Original upload" className="w-full h-full object-contain" />}
                  {(result.suspicious_regions || []).map((reg, idx) => (
                    <div
                      key={idx}
                      title={reg.label}
                      className="absolute border-2 border-rose-500 bg-rose-500/15 rounded"
                      style={{
                        left: `${reg.x}%`,
                        top: `${reg.y}%`,
                        width: `${reg.width}%`,
                        height: `${reg.height}%`,
                      }}
                    />
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-silver-600 dark:text-silver-300">Error Level Analysis (ELA)</p>
                <div className="rounded-xl overflow-hidden border border-silver-200 dark:border-silver-700 bg-silver-950 aspect-[4/3] flex items-center justify-center">
                  {elaUrl ? (
                    <img src={elaUrl} alt="ELA heatmap" className="w-full h-full object-contain" />
                  ) : (
                    <span className="text-xs text-silver-400">ELA unavailable</span>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-silver-600 dark:text-silver-300">Noise Residual Map</p>
                <div className="rounded-xl overflow-hidden border border-silver-200 dark:border-silver-700 bg-silver-950 aspect-[4/3] flex items-center justify-center">
                  {noiseUrl ? (
                    <img src={noiseUrl} alt="Noise map" className="w-full h-full object-contain" />
                  ) : (
                    <span className="text-xs text-silver-400">Noise map unavailable</span>
                  )}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 text-xs">
              {[
                ["ELA Peak Ratio", fields.forensics_ela_peak_ratio ? `${fields.forensics_ela_peak_ratio}x` : "—"],
                ["Noise CV", fields.forensics_noise_cv ?? "—"],
                ["FFT HF Ratio", fields.forensics_fft_hf_ratio ?? "—"],
                ["Sharpness (Laplacian)", fields.forensics_sharpness_laplacian ?? "—"],
              ].map(([k, v]) => (
                <div key={k} className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                  <p className="text-[10px] uppercase tracking-wider text-silver-500">{k}</p>
                  <p className="mt-1 font-mono font-bold text-silver-900 dark:text-silver-100">{String(v)}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
