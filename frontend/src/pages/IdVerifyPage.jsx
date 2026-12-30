import React, { useState } from "react";
import { AnimatePresence } from "framer-motion";
import { CheckCircle2, IdCard, Lock, ShieldAlert, XCircle } from "lucide-react";
import { api } from "../services/api";
import { FileUploader } from "../components/FileUploader";
import { ScanningOverlay } from "../components/ScanningOverlay";
import { ResultCard } from "../components/ResultCard";
import { DemoModeBanner } from "../components/StatusBadge";

const ID_TYPES = [
  { id: "aadhaar", label: "Aadhaar Card", check: "Verhoeff 12-digit checksum" },
  { id: "pan", label: "PAN Card", check: "10-char format & entity code" },
  { id: "driving_licence", label: "Driving Licence", check: "State RTO prefix & year" },
  { id: "voter_id", label: "Voter ID (EPIC)", check: "3-letter + 7-digit pattern" },
  { id: "passport", label: "Passport", check: "ICAO 9303 MRZ check digits" },
  { id: "other", label: "Other ID Proof", check: "Forensic & metadata checks" },
];

export function IdVerifyPage() {
  const [files, setFiles] = useState([]);
  const [idType, setIdType] = useState("aadhaar");
  const [consent, setConsent] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleVerify = async () => {
    if (!files.length || !consent) return;
    setError("");
    setUploading(true);
    setProgress(0);
    setResult(null);

    const formData = new FormData();
    formData.append("file", files[0].file);
    formData.append("id_type", idType);
    formData.append("consent", String(consent));

    try {
      const res = await api.post("/api/verify/identity", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total));
        },
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Identity inspection failed.");
    } finally {
      setUploading(false);
    }
  };

  const ef = result?.extracted_fields || {};

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Privacy-First Inspection
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          Identity Proof Verification
        </h1>
        <p className="mt-1.5 text-sm text-silver-600 dark:text-silver-400 max-w-2xl">
          Extract visible fields via OCR, validate structural checksums, and detect editing anomalies.
          Sensitive ID numbers are automatically masked and never logged.
        </p>
      </div>

      <DemoModeBanner text="DEMO / LOCAL STRUCTURAL MODE: No authorised government API (DigiLocker, UIDAI, NSDL) is connected. PROOFLY never simulates government verification — passing a format checksum does NOT mean an ID is officially verified." />

      <div className="glass-panel rounded-2xl p-6 space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-silver-500 mb-3">
            Select Identity Document Type
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {ID_TYPES.map((t) => {
              const active = idType === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setIdType(t.id)}
                  className={`text-left p-3.5 rounded-xl border transition-all ${
                    active
                      ? "bg-silver-900 text-white border-silver-900 dark:bg-silver-100 dark:text-silver-950"
                      : "bg-white/60 dark:bg-silver-800/40 text-silver-700 dark:text-silver-300 border-silver-200 dark:border-silver-700 hover:border-iris-300"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <IdCard className="w-4 h-4 shrink-0" />
                    <span className="text-xs font-bold">{t.label}</span>
                  </div>
                  <p className={`mt-1 text-[11px] ${active ? "text-silver-300 dark:text-silver-600" : "text-silver-500"}`}>
                    {t.check}
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        <FileUploader
          files={files}
          onFilesChange={setFiles}
          multiple={false}
          uploading={uploading}
          progress={progress}
          hint="Upload clear scan or PDF of the identity document • Sensitive ID numbers are masked"
        />

        {/* Mandatory Privacy Consent */}
        <label className="flex items-start gap-3 p-4 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200 dark:border-silver-700 cursor-pointer">
          <input
            id="id-consent-checkbox"
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 w-4 h-4 rounded accent-iris-600"
          />
          <span className="text-xs text-silver-700 dark:text-silver-300 leading-relaxed">
            <strong className="inline-flex items-center gap-1 text-silver-900 dark:text-silver-100">
              <Lock className="w-3.5 h-3.5" /> User Consent & Privacy Confirmation:
            </strong>{" "}
            I confirm that I have lawful permission to inspect this identity document. I understand that
            it will be processed locally for structural checks and forensics only, and is{" "}
            <strong>not</strong> being officially verified with a government database.
          </span>
        </label>

        {error && (
          <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            id="verify-id-btn"
            type="button"
            disabled={!files.length || !consent || uploading}
            onClick={handleVerify}
            className="btn-platinum px-6 py-2.5 rounded-xl text-sm font-semibold disabled:opacity-50"
          >
            {uploading ? "Inspecting..." : "Run ID Structure & Forensic Check"}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {uploading && <ScanningOverlay key="id-scan" label="Running OCR, checksum & editing-trace analysis..." />}
      </AnimatePresence>

      {result && (
        <div className="space-y-5">
          <ResultCard record={result} />

          {/* Masked Extracted Fields Panel */}
          <div className="glass-panel rounded-2xl p-6">
            <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50 mb-4">
              Extracted Structure (Masked for Privacy)
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                <p className="text-silver-500 uppercase text-[10px] tracking-wider">Masked Identifier</p>
                <p className="mt-1 font-mono font-bold text-silver-900 dark:text-silver-100">
                  {ef.masked_id_number || "Not extracted"}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                <p className="text-silver-500 uppercase text-[10px] tracking-wider">Format / Checksum</p>
                <p className="mt-1 font-semibold inline-flex items-center gap-1.5">
                  {ef.format_valid === true ? (
                    <>
                      <CheckCircle2 className="w-4 h-4 text-emerald-500" /> Valid structure
                    </>
                  ) : ef.format_valid === false ? (
                    <>
                      <XCircle className="w-4 h-4 text-rose-500" /> Checksum / format failed
                    </>
                  ) : (
                    "Insufficient OCR text"
                  )}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                <p className="text-silver-500 uppercase text-[10px] tracking-wider">Official API Status</p>
                <p className="mt-1 font-semibold text-amber-700 dark:text-amber-300">
                  {(ef.official_api_status || "DEMO_MODE_LOCAL_ONLY").replaceAll("_", " ")}
                </p>
              </div>
              {ef.entity_type && (
                <div className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                  <p className="text-silver-500 uppercase text-[10px] tracking-wider">PAN Entity Category</p>
                  <p className="mt-1 font-semibold">{ef.entity_type}</p>
                </div>
              )}
              {ef.dob_detected && (
                <div className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                  <p className="text-silver-500 uppercase text-[10px] tracking-wider">DOB Detected</p>
                  <p className="mt-1 font-mono font-semibold">{ef.dob_detected}</p>
                </div>
              )}
            </div>
            {result.ocr_summary?.note && (
              <p className="mt-4 text-[11px] text-silver-500 dark:text-silver-400">
                OCR Status: {result.ocr_summary.note}
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
