import React, { useEffect, useRef } from "react";
import { FileImage, FileText, RefreshCw, Trash2, UploadCloud } from "lucide-react";
import { formatBytes } from "../services/api";

const ACCEPT_STRING = ".pdf,.doc,.docx,.jpg,.jpeg,.png";

export function FileUploader({
  files,
  onFilesChange,
  multiple = true,
  progress = 0,
  uploading = false,
  hint = "PDF, DOC, DOCX, JPG, JPEG, or PNG • Max 20 MB per file",
}) {
  const inputRef = useRef(null);
  const replaceIdxRef = useRef(null);

  const buildEntries = (fileList) =>
    Array.from(fileList).map((file) => ({
      id: `${file.name}-${file.size}-${Math.random().toString(36).slice(2, 8)}`,
      file,
      previewUrl: file.type.startsWith("image/") ? URL.createObjectURL(file) : null,
    }));

  // Cleanup object URLs on unmount
  useEffect(() => {
    return () => {
      files.forEach((f) => f.previewUrl && URL.revokeObjectURL(f.previewUrl));
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSelected = (fileList) => {
    if (!fileList || !fileList.length) return;
    if (replaceIdxRef.current !== null) {
      const idx = replaceIdxRef.current;
      replaceIdxRef.current = null;
      const replacement = buildEntries([fileList[0]])[0];
      const next = [...files];
      if (next[idx]?.previewUrl) URL.revokeObjectURL(next[idx].previewUrl);
      next[idx] = replacement;
      onFilesChange(next);
      return;
    }
    const added = buildEntries(fileList);
    onFilesChange(multiple ? [...files, ...added].slice(0, 10) : [added[0]]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    handleSelected(e.dataTransfer.files);
  };

  const removeAt = (idx) => {
    const next = [...files];
    if (next[idx]?.previewUrl) URL.revokeObjectURL(next[idx].previewUrl);
    next.splice(idx, 1);
    onFilesChange(next);
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        onClick={() => {
          replaceIdxRef.current = null;
          inputRef.current?.click();
        }}
        className="group relative cursor-pointer rounded-2xl border-2 border-dashed border-silver-300 dark:border-silver-700 hover:border-iris-400 dark:hover:border-silver-400 bg-white/50 dark:bg-silver-900/40 hover:bg-iris-50/40 dark:hover:bg-silver-800/40 transition-all duration-200 p-8 text-center"
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT_STRING}
          multiple={multiple}
          className="hidden"
          onChange={(e) => {
            handleSelected(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="mx-auto w-14 h-14 rounded-2xl bg-gradient-to-br from-silver-100 to-iris-100 dark:from-silver-800 dark:to-silver-700 border border-silver-200 dark:border-silver-600 flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
          <UploadCloud className="w-7 h-7 text-iris-600 dark:text-silver-100" />
        </div>
        <h3 className="mt-4 text-sm sm:text-base font-semibold text-silver-900 dark:text-silver-50">
          Drag & drop {multiple ? "files" : "a file"} here, or click to browse
        </h3>
        <p className="mt-1 text-xs text-silver-500 dark:text-silver-400">{hint}</p>
      </div>

      {/* Upload Progress */}
      {uploading && (
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs font-medium text-silver-600 dark:text-silver-300">
            <span>Uploading securely...</span>
            <span className="font-mono">{progress}%</span>
          </div>
          <div className="h-2 rounded-full bg-silver-200 dark:bg-silver-800 overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-iris-500 to-silver-700 dark:from-silver-400 dark:to-white transition-all duration-200"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Selected Files Preview Grid */}
      {files.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {files.map((item, idx) => {
            const isImg = Boolean(item.previewUrl);
            return (
              <div
                key={item.id}
                className="flex items-center gap-3 p-3 rounded-xl bg-white/80 dark:bg-silver-800/60 border border-silver-200 dark:border-silver-700"
              >
                <div className="w-12 h-12 rounded-lg overflow-hidden bg-silver-100 dark:bg-silver-900 border border-silver-200 dark:border-silver-700 flex items-center justify-center shrink-0">
                  {isImg ? (
                    <img
                      src={item.previewUrl}
                      alt={item.file.name}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <FileText className="w-5 h-5 text-iris-600 dark:text-silver-300" />
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-semibold text-silver-900 dark:text-silver-100 truncate">
                    {item.file.name}
                  </p>
                  <p className="text-[11px] text-silver-500 dark:text-silver-400 font-mono">
                    {formatBytes(item.file.size)} • {(item.file.name.split(".").pop() || "").toUpperCase()}
                    {isImg && (
                      <span className="ml-1.5 inline-flex items-center gap-0.5 font-sans">
                        <FileImage className="w-3 h-3" /> image
                      </span>
                    )}
                  </p>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    title="Replace file"
                    disabled={uploading}
                    onClick={(e) => {
                      e.stopPropagation();
                      replaceIdxRef.current = idx;
                      inputRef.current?.click();
                    }}
                    className="p-2 rounded-lg text-silver-500 hover:text-iris-600 hover:bg-silver-100 dark:hover:bg-silver-700 transition-colors"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    title="Remove file"
                    disabled={uploading}
                    onClick={(e) => {
                      e.stopPropagation();
                      removeAt(idx);
                    }}
                    className="p-2 rounded-lg text-silver-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
