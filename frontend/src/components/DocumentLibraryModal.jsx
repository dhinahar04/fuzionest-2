import { useState, useRef } from "react";
import {
  X,
  Upload,
  FileText,
  CheckCircle2,
  Trash2,
  RefreshCw,
  AlertCircle
} from "lucide-react";
import { api } from "../services/api";
export const DocumentLibraryModal = ({
  isOpen,
  onClose,
  documents,
  onRefresh
}) => {
  const [sourceUrl, setSourceUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef(null);
  if (!isOpen) return null;
  const handleFile = async (file) => {
    setError(null);
    setUploading(true);
    try {
      await api.uploadDocument(file, sourceUrl.trim() || void 0);
      setSourceUrl("");
      await onRefresh();
    } catch (err) {
      const msg = err?.response?.data?.detail || err?.message || "Failed to upload policy PDF.";
      setError(msg);
    } finally {
      setUploading(false);
    }
  };
  const handleActivate = async (docId) => {
    setError(null);
    await api.activateDocument(docId);
    await onRefresh();
  };
  const handleReindex = async (docId) => {
    setError(null);
    await api.reindexDocument(docId);
    await onRefresh();
  };
  const handleDelete = async (docId) => {
    if (!window.confirm("Delete this policy document and its vector embeddings?")) return;
    setError(null);
    await api.deleteDocument(docId);
    await onRefresh();
  };
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4"
    role="dialog"
    aria-modal="true"
    aria-label="Policy Document Library"
  >
      <div className="w-full max-w-3xl max-h-[86vh] rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] flex flex-col overflow-hidden shadow-2xl">
        <div className="h-14 px-5 flex items-center justify-between border-b border-[var(--border-subtle)] shrink-0">
          <div className="flex items-center gap-2.5">
            <FileText size={16} className="text-[var(--accent-primary)]" />
            <h2
    className="text-[15px] font-semibold text-[var(--text-primary)]"
    style={{ fontFamily: "var(--font-heading)" }}
  >
              Document Library
            </h2>
          </div>
          <button
    onClick={onClose}
    aria-label="Close document library"
    className="p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)]"
  >
            <X size={17} />
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-6">
          {
    /* Refined Upload Surface */
  }
          <div
    onDragOver={(e) => {
      e.preventDefault();
      setDragOver(true);
    }}
    onDragLeave={() => setDragOver(false)}
    onDrop={(e) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files?.[0];
      if (f) handleFile(f);
    }}
    className={`rounded-lg border p-5 transition-colors ${dragOver ? "border-[var(--accent-primary)] bg-[var(--bg-interactive)]" : "border-[var(--border-subtle)] bg-[var(--bg-elevated)]"}`}
  >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="text-[14px] font-medium text-[var(--text-primary)]">
                  Upload Policy PDF
                </div>
                <p className="text-[12px] text-[var(--text-secondary)]">
                  Text-based PDFs (3–5 pages, max 10 MB). Indexed locally with{" "}
                  <span className="font-mono text-[11px]">all-MiniLM-L6-v2</span>.
                </p>
              </div>
              <div className="shrink-0">
                <input
    ref={fileInputRef}
    type="file"
    accept=".pdf,application/pdf"
    className="hidden"
    onChange={(e) => {
      const f = e.target.files?.[0];
      if (f) handleFile(f);
      e.target.value = "";
    }}
  />
                <button
    disabled={uploading}
    onClick={() => fileInputRef.current?.click()}
    className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-[var(--accent-primary)] text-[var(--accent-primary-text)] text-[13px] font-medium hover:opacity-90 disabled:opacity-50 transition-opacity"
  >
                  <Upload size={14} />
                  <span>{uploading ? "Indexing..." : "Select PDF"}</span>
                </button>
              </div>
            </div>

            <div className="mt-3 pt-3 border-t border-[var(--border-subtle)]">
              <input
    type="url"
    value={sourceUrl}
    onChange={(e) => setSourceUrl(e.target.value)}
    placeholder="Optional: Official public source URL for attribution"
    aria-label="Official public source URL"
    className="w-full px-3 py-1.5 text-[12px] rounded-md border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--accent-primary)]"
  />
            </div>

            {uploading && <div className="mt-3 text-[12px] text-[var(--accent-primary)] font-mono">
                Validating document → Extracting text → Creating chunks → Generating embeddings → Indexing in ChromaDB...
              </div>}
          </div>

          {error && <div className="p-3 rounded-lg bg-[var(--status-error)]/10 border border-[var(--status-error)]/30 text-[var(--status-error)] text-[13px] flex items-center gap-2">
              <AlertCircle size={15} className="shrink-0" />
              <span>{error}</span>
            </div>}

          {
    /* Document List */
  }
          <div className="space-y-2.5">
            <div className="text-[12px] font-medium text-[var(--text-muted)]">
              Indexed Policies ({documents.length})
            </div>
            {documents.length === 0 ? <div className="text-[13px] text-[var(--text-muted)] py-6 text-center border border-[var(--border-subtle)] rounded-lg">
                No policy documents uploaded yet.
              </div> : <div className="divide-y divide-[var(--border-subtle)] border border-[var(--border-subtle)] rounded-lg overflow-hidden bg-[var(--bg-elevated)]">
                {documents.map((doc) => <div
    key={doc.id}
    className="p-3.5 flex items-center justify-between gap-3 hover:bg-[var(--bg-interactive)]/40 transition-colors"
  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-[13px] font-medium text-[var(--text-primary)] truncate">
                          {doc.original_filename}
                        </span>
                        {doc.is_active && <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-[var(--status-success)]/15 text-[var(--status-success)]">
                            <CheckCircle2 size={11} /> Active
                          </span>}
                      </div>
                      <div className="font-mono text-[11px] text-[var(--text-muted)] mt-0.5">
                        {doc.page_count} pages · {doc.chunk_count} chunks ·{" "}
                        {(doc.file_size / 1024).toFixed(1)} KB
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      {!doc.is_active && <button
    onClick={() => handleActivate(doc.id)}
    className="px-2.5 py-1.5 rounded-md bg-[var(--accent-primary)] text-[var(--accent-primary-text)] text-[12px] font-medium hover:opacity-90"
  >
                          Set Active
                        </button>}
                      <button
    onClick={() => handleReindex(doc.id)}
    title="Re-index document"
    aria-label={`Re-index ${doc.original_filename}`}
    className="p-1.5 rounded-md border border-[var(--border-subtle)] text-[var(--text-muted)] hover:text-[var(--text-primary)]"
  >
                        <RefreshCw size={13} />
                      </button>
                      <button
    onClick={() => handleDelete(doc.id)}
    title="Delete document"
    aria-label={`Delete ${doc.original_filename}`}
    className="p-1.5 rounded-md border border-[var(--border-subtle)] text-[var(--text-muted)] hover:text-[var(--status-error)]"
  >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </div>)}
              </div>}
          </div>
        </div>
      </div>
    </div>;
};
