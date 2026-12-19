import { X, FileText, ArrowLeft } from "lucide-react";
import { api } from "../services/api";
export const CitationModal = ({
  isOpen,
  onClose,
  documentId,
  documentName,
  pageNumber,
  chunk
}) => {
  if (!isOpen || !documentId) return null;
  const pdfUrl = `${api.getDocumentPreviewUrl(documentId)}#page=${pageNumber}`;
  return <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4"
    role="dialog"
    aria-modal="true"
    aria-label={`Source verification page ${pageNumber}`}
  >
      <div className="w-full max-w-5xl h-[86vh] rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] flex flex-col overflow-hidden shadow-2xl">
        <div className="h-13 px-4 flex items-center justify-between border-b border-[var(--border-subtle)] shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <button
    onClick={onClose}
    className="inline-flex items-center gap-1.5 text-[12px] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
  >
              <ArrowLeft size={14} /> Return to answer
            </button>
            <span className="text-[var(--border-subtle)]">|</span>
            <div className="flex items-center gap-2 text-[13px] font-medium text-[var(--text-primary)] truncate">
              <FileText size={15} className="text-[var(--accent-primary)] shrink-0" />
              <span className="truncate">{documentName || "Policy Document"}</span>
              <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-[var(--bg-interactive)] text-[var(--accent-primary)]">
                Page {pageNumber}
              </span>
            </div>
          </div>
          <button
    onClick={onClose}
    aria-label="Close citation viewer"
    className="p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)]"
  >
            <X size={17} />
          </button>
        </div>

        <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 overflow-hidden">
          <div className="lg:col-span-2 h-full border-r border-[var(--border-subtle)] bg-[var(--bg-main)]">
            <iframe
    src={pdfUrl}
    title={`PDF Page ${pageNumber}`}
    className="w-full h-full border-0"
  />
          </div>
          <div className="p-5 overflow-y-auto space-y-3 bg-[var(--bg-elevated)]">
            <div className="text-[11px] font-medium text-[var(--text-muted)] uppercase tracking-wider">
              Supporting Excerpt
            </div>
            {chunk ? <div className="space-y-2.5 text-[13px]">
                <div className="flex items-center justify-between font-mono text-[11px] text-[var(--accent-primary)]">
                  <span>Page {chunk.page_number}</span>
                  <span>dist {chunk.distance.toFixed(4)}</span>
                </div>
                {chunk.section_name && <div className="text-[12px] font-medium text-[var(--text-secondary)]">
                    {chunk.section_name}
                  </div>}
                <div className="p-3.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] leading-relaxed whitespace-pre-wrap text-[var(--text-primary)] text-[13px]">
                  {chunk.text}
                </div>
              </div> : <div className="text-[13px] text-[var(--text-muted)]">
                Viewing page {pageNumber} of the active policy document.
              </div>}
          </div>
        </div>
      </div>
    </div>;
};
