import React, { useState } from "react";
import { AnimatePresence } from "framer-motion";
import { CheckCircle2, GraduationCap, ShieldAlert, XCircle } from "lucide-react";
import { api } from "../services/api";
import { FileUploader } from "../components/FileUploader";
import { ScanningOverlay } from "../components/ScanningOverlay";
import { ResultCard } from "../components/ResultCard";
import { DemoModeBanner } from "../components/StatusBadge";

export function AcademicVerifyPage() {
  const [files, setFiles] = useState([]);
  const [subtype, setSubtype] = useState("marks_card");
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleVerify = async () => {
    if (!files.length) return;
    setError("");
    setUploading(true);
    setProgress(0);
    setResult(null);

    const formData = new FormData();
    formData.append("file", files[0].file);
    formData.append("doc_subtype", subtype);

    try {
      const res = await api.post("/api/verify/academic", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total));
        },
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Academic verification failed.");
    } finally {
      setUploading(false);
    }
  };

  const ef = result?.extracted_fields || {};
  const subjects = ef.subjects || [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Academic Forensics
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          Marks Card & Certificate Verification
        </h1>
        <p className="mt-1.5 text-sm text-silver-600 dark:text-silver-400 max-w-2xl">
          Extracts student name, USN/registration number, institution, semester, subjects, and verifies
          whether individual marks sum accurately to the declared total while checking font consistency and editing traces.
        </p>
      </div>

      <DemoModeBanner text="No university registrar API is connected in this local environment. Documents are marked 'Officially Verified' ONLY when confirmed by an authorised university source." />

      <div className="glass-panel rounded-2xl p-6 space-y-5">
        <div className="flex flex-wrap gap-2.5">
          {[
            { id: "marks_card", label: "Semester Marks Card" },
            { id: "degree_certificate", label: "Degree / Provisional Certificate" },
            { id: "transcript", label: "Consolidated Transcript" },
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setSubtype(opt.id)}
              className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-all ${
                subtype === opt.id
                  ? "bg-silver-900 text-white border-silver-900 dark:bg-silver-100 dark:text-silver-950"
                  : "bg-white/60 dark:bg-silver-800/40 text-silver-600 dark:text-silver-300 border-silver-200 dark:border-silver-700"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        <FileUploader
          files={files}
          onFilesChange={setFiles}
          multiple={false}
          uploading={uploading}
          progress={progress}
          hint="Digital PDF marks cards yield the sharpest font & arithmetic checks • JPG/PNG uses OCR if installed"
        />

        {error && (
          <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            id="verify-academic-btn"
            type="button"
            disabled={!files.length || uploading}
            onClick={handleVerify}
            className="btn-platinum px-6 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-50"
          >
            <GraduationCap className="w-4 h-4" />
            {uploading ? "Inspecting..." : "Verify Academic Document"}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {uploading && <ScanningOverlay key="acad-scan" label="Parsing marks table, verifying sums & inspecting fonts..." />}
      </AnimatePresence>

      {result && (
        <div className="space-y-5">
          <ResultCard record={result} />

          <div className="glass-panel rounded-2xl p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">
                Extracted Academic Summary
              </h2>
              {ef.arithmetic_check === "MATCH" && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" /> Total Sum Matches ({ef.computed_total})
                </span>
              )}
              {ef.arithmetic_check === "MISMATCH" && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-rose-700 dark:text-rose-300">
                  <XCircle className="w-4 h-4" /> Sum Mismatch ({ef.computed_total} vs {ef.declared_total})
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              {[
                ["Student Name", ef.student_name],
                ["USN / Reg. No.", ef.usn_or_reg_no],
                ["Institution", ef.institution],
                ["Semester", ef.semester],
                ["SGPA", ef.sgpa],
                ["CGPA", ef.cgpa],
                ["Declared Total", ef.declared_total ?? "Not detected"],
                ["Computed Sum", ef.computed_total ?? "Not enough rows"],
              ].map(([k, v]) => (
                <div key={k} className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                  <p className="text-[10px] uppercase tracking-wider text-silver-500">{k}</p>
                  <p className="mt-1 font-semibold text-silver-900 dark:text-silver-100 break-words">{String(v)}</p>
                </div>
              ))}
            </div>

            {subjects.length > 0 && (
              <div className="overflow-x-auto rounded-xl border border-silver-200 dark:border-silver-700">
                <table className="w-full text-xs text-left">
                  <thead className="bg-silver-100 dark:bg-silver-800 text-silver-600 dark:text-silver-300">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Code</th>
                      <th className="px-4 py-2.5 font-semibold">Subject</th>
                      <th className="px-4 py-2.5 font-semibold text-right">Marks</th>
                      <th className="px-4 py-2.5 font-semibold text-right">Max</th>
                      <th className="px-4 py-2.5 font-semibold text-center">Grade</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-silver-200/70 dark:divide-silver-800">
                    {subjects.map((sub, i) => (
                      <tr key={i} className="bg-white/50 dark:bg-transparent">
                        <td className="px-4 py-2.5 font-mono text-silver-600 dark:text-silver-400">{sub.code || "—"}</td>
                        <td className="px-4 py-2.5 font-medium text-silver-900 dark:text-silver-100">{sub.subject}</td>
                        <td className="px-4 py-2.5 font-mono text-right font-semibold">{sub.marks}</td>
                        <td className="px-4 py-2.5 font-mono text-right text-silver-500">{sub.max_marks}</td>
                        <td className="px-4 py-2.5 text-center font-semibold">{sub.grade || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
