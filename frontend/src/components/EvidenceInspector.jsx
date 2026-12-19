import { useState } from "react";
import {
  FileSearch,
  ShieldCheck,
  PenTool,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Info,
  PanelRightClose,
  Clock,
  ChevronDown,
  ChevronRight
} from "lucide-react";
export const EvidenceInspector = ({
  message,
  activeDocument,
  open,
  onClose,
  onSelectCitation
}) => {
  const [activeTab, setActiveTab] = useState("evidence");
  const [expandedTurn, setExpandedTurn] = useState(0);
  if (!open) return null;
  const panelContent = <div className="flex flex-col h-full bg-[var(--bg-surface)] border-l border-[var(--border-subtle)]">
      {
    /* Header */
  }
      <div className="h-14 px-4 flex items-center justify-between border-b border-[var(--border-subtle)] shrink-0">
        <span
    className="text-[13px] font-semibold text-[var(--text-primary)]"
    style={{ fontFamily: "var(--font-heading)" }}
  >
          Evidence & Verification
        </span>
        <button
    onClick={onClose}
    title="Close inspector"
    aria-label="Close inspector"
    className="p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors"
  >
          <PanelRightClose size={15} />
        </button>
      </div>

      {
    /* Tabs */
  }
      <div className="grid grid-cols-4 border-b border-[var(--border-subtle)] text-[12px] font-medium shrink-0">
        {[
    { key: "evidence", label: "Sources", icon: FileSearch },
    { key: "timeline", label: "Agents", icon: ShieldCheck },
    { key: "checks", label: "Claims", icon: CheckCircle2 },
    { key: "document", label: "Policy", icon: Info }
  ].map(({ key, label, icon: Icon }) => {
    const isActive = activeTab === key;
    return <button
      key={key}
      onClick={() => setActiveTab(key)}
      className={`flex items-center justify-center gap-1.5 py-2.5 border-b-2 transition-colors ${isActive ? "border-[var(--accent-primary)] text-[var(--text-primary)]" : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"}`}
    >
              <Icon size={13} />
              <span>{label}</span>
            </button>;
  })}
      </div>

      {
    /* Content */
  }
      <div className="flex-1 overflow-y-auto p-4 space-y-3 text-[13px]">
        {activeTab === "evidence" && <>
            {!message || message.retrieved_evidence.length === 0 ? <div className="text-center py-10 text-[var(--text-muted)] text-[13px]">
                Submit an inquiry to inspect the top 3 retrieved policy excerpts.
              </div> : <div className="space-y-3">
                <div className="text-[11px] text-[var(--text-muted)]">
                  Top {message.retrieved_evidence.length} semantic matches from{" "}
                  <span className="text-[var(--text-secondary)] font-medium">
                    {message.document_name}
                  </span>
                </div>
                {message.retrieved_evidence.map((chunk, idx) => <div
    key={chunk.chunk_id}
    onClick={() => onSelectCitation(chunk.page_number, chunk.chunk_id)}
    className="p-3.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[var(--accent-primary)] cursor-pointer transition-colors space-y-2"
  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px] font-medium text-[var(--accent-primary)]">
                        Evidence #{idx + 1} · Page {chunk.page_number}
                      </span>
                      <span
    className="font-mono text-[11px] text-[var(--text-muted)]"
    title="Cosine distance (lower = closer semantic match; does not guarantee factual correctness)"
  >
                        dist {chunk.distance.toFixed(4)}
                      </span>
                    </div>
                    {chunk.section_name && <div className="text-[12px] font-medium text-[var(--text-secondary)]">
                        {chunk.section_name}
                      </div>}
                    <p className="text-[12px] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                      {chunk.text}
                    </p>
                  </div>)}
              </div>}
          </>}

        {activeTab === "timeline" && <>
            {!message || message.agent_conversation.length === 0 ? <div className="text-center py-10 text-[var(--text-muted)] text-[13px]">
                No agent verification trail recorded yet.
              </div> : <div className="space-y-4">
                <div className="flex items-center justify-between text-[12px] text-[var(--text-muted)] pb-2 border-b border-[var(--border-subtle)]">
                  <span>
                    Revisions: <strong className="text-[var(--text-primary)]">{message.revision_count}</strong> / 2
                  </span>
                  <span className="flex items-center gap-1 font-mono text-[11px]">
                    <Clock size={12} /> {message.processing_duration_ms} ms
                  </span>
                </div>

                {
    /* Connected Vertical Verification Timeline */
  }
                <div className="relative pl-5 space-y-4 before:content-[''] before:absolute before:left-[9px] before:top-2 before:bottom-2 before:w-px before:bg-[var(--border-subtle)]">
                  {message.agent_conversation.map((turn, i) => {
    const isAnswerer = turn.agent === "Answerer";
    const isExpanded = expandedTurn === i;
    return <div key={i} className="relative">
                        {
      /* Timeline Node */
    }
                        <div
      className={`absolute -left-5 top-1 w-[18px] h-[18px] rounded-full flex items-center justify-center border ${isAnswerer ? "bg-[var(--bg-surface)] border-[var(--accent-primary)] text-[var(--accent-primary)]" : "bg-[var(--bg-surface)] border-[var(--accent-secondary)] text-[var(--accent-secondary)]"}`}
    >
                          {isAnswerer ? <PenTool size={10} /> : <ShieldCheck size={10} />}
                        </div>

                        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] overflow-hidden">
                          <button
      onClick={() => setExpandedTurn(isExpanded ? null : i)}
      className="w-full px-3 py-2.5 flex items-center justify-between text-left hover:bg-[var(--bg-interactive)] transition-colors"
    >
                            <div className="min-w-0">
                              <div className="flex items-center gap-2">
                                <span
      className={`text-[12px] font-semibold ${isAnswerer ? "text-[var(--accent-primary)]" : "text-[var(--accent-secondary)]"}`}
    >
                                  {isAnswerer ? "Answer generation" : "Evidence verification"}
                                </span>
                                <span className="font-mono text-[10px] text-[var(--text-muted)]">
                                  R{turn.round_number}
                                </span>
                              </div>
                              <div className="text-[11px] text-[var(--text-muted)] truncate">
                                {turn.role}
                              </div>
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                              {turn.verdict && <span
      className={`font-mono text-[10px] px-1.5 py-0.5 rounded font-medium ${turn.verdict === "APPROVED" ? "bg-[var(--status-success)]/15 text-[var(--status-success)]" : turn.verdict === "REVISE" ? "bg-[var(--status-warning)]/15 text-[var(--status-warning)]" : "bg-[var(--status-error)]/15 text-[var(--status-error)]"}`}
    >
                                  {turn.verdict}
                                </span>}
                              {isExpanded ? <ChevronDown size={14} className="text-[var(--text-muted)]" /> : <ChevronRight size={14} className="text-[var(--text-muted)]" />}
                            </div>
                          </button>

                          {isExpanded && <div className="px-3 pb-3 pt-1 border-t border-[var(--border-subtle)] text-[12px] leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                              {turn.content}
                            </div>}
                        </div>
                      </div>;
  })}
                </div>
              </div>}
          </>}

        {activeTab === "checks" && <>
            {!message ? <div className="text-center py-10 text-[var(--text-muted)] text-[13px]">
                Claim-level verification results will appear here.
              </div> : <div className="space-y-3">
                <div className="p-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[12px] font-medium text-[var(--text-secondary)]">
                      Verification Outcome
                    </span>
                    <span
    className={`font-mono text-[11px] px-2 py-0.5 rounded font-medium ${message.verification_status === "VERIFIED" ? "bg-[var(--status-success)]/15 text-[var(--status-success)]" : message.verification_status === "ABSTAINED" ? "bg-[var(--status-warning)]/15 text-[var(--status-warning)]" : "bg-[var(--status-error)]/15 text-[var(--status-error)]"}`}
  >
                      {message.verification_status}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 gap-1.5 pt-1 text-center font-mono text-[11px]">
                    <div className="p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
                      <div className="text-[var(--text-primary)] font-semibold">{message.claim_checks.length}</div>
                      <div className="text-[10px] text-[var(--text-muted)]">Total</div>
                    </div>
                    <div className="p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
                      <div className="text-[var(--status-success)] font-semibold">
                        {message.claim_checks.filter((c) => c.status === "SUPPORTED").length}
                      </div>
                      <div className="text-[10px] text-[var(--text-muted)]">Supported</div>
                    </div>
                    <div className="p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
                      <div className="text-[var(--status-warning)] font-semibold">
                        {message.claim_checks.filter((c) => c.status === "PARTIALLY_SUPPORTED").length}
                      </div>
                      <div className="text-[10px] text-[var(--text-muted)]">Partial</div>
                    </div>
                    <div className="p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
                      <div className="text-[var(--status-error)] font-semibold">
                        {message.claim_checks.filter((c) => c.status === "UNSUPPORTED").length}
                      </div>
                      <div className="text-[10px] text-[var(--text-muted)]">Unsupported</div>
                    </div>
                  </div>
                </div>

                {message.verification_status === "ERROR" ? <div className="p-3.5 rounded-lg border border-[var(--status-error)]/30 bg-[var(--status-error)]/10 text-[12px] text-[var(--status-error)]">
                    {message.agent_conversation.length === 0 ? "Claim verification was not performed because answer generation failed." : "Verification could not be completed. Please retry."}
                  </div> : message.verification_status === "ABSTAINED" && message.claim_checks.length === 0 ? <div className="p-3.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[12px] text-[var(--text-secondary)]">
                    Insufficient evidence in the active policy document to extract verifiable claims.
                  </div> : message.claim_checks.length === 0 ? <div className="text-[12px] text-[var(--text-muted)] py-4 text-center">
                    No individual claim checks returned for this response.
                  </div> : message.claim_checks.map((cc, idx) => {
    const matchedChunk = message.retrieved_evidence.find(
      (e) => cc.supporting_chunk_ids.includes(e.chunk_id)
    );
    return <div
      key={idx}
      className="p-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] space-y-1.5"
    >
                        <div className="flex items-start gap-2">
                          {cc.status === "SUPPORTED" ? <CheckCircle2
      size={14}
      className="text-[var(--status-success)] shrink-0 mt-0.5"
    /> : cc.status === "PARTIALLY_SUPPORTED" ? <AlertTriangle
      size={14}
      className="text-[var(--status-warning)] shrink-0 mt-0.5"
    /> : <XCircle
      size={14}
      className="text-[var(--status-error)] shrink-0 mt-0.5"
    />}
                          <span className="text-[12px] font-medium text-[var(--text-primary)]">
                            {cc.claim}
                          </span>
                        </div>
                        <p className="text-[11px] text-[var(--text-secondary)] pl-5">{cc.reason}</p>
                        {matchedChunk && <div className="pl-5 pt-1">
                            <button
      onClick={() => onSelectCitation(matchedChunk.page_number, matchedChunk.chunk_id)}
      className="font-mono text-[11px] text-[var(--accent-primary)] hover:underline"
    >
                              [Page {matchedChunk.page_number}]
                            </button>
                          </div>}
                      </div>;
  })}
              </div>}
          </>}

        {activeTab === "document" && <>
            {!activeDocument ? <div className="text-center py-10 text-[var(--text-muted)] text-[13px]">
                No active policy document selected.
              </div> : <div className="p-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] space-y-2.5 text-[12px]">
                <div className="font-semibold text-[13px] text-[var(--text-primary)]">
                  {activeDocument.original_filename}
                </div>
                <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">Pages</span>
                  <span className="font-mono">{activeDocument.page_count}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">Indexed Chunks</span>
                  <span className="font-mono">{activeDocument.chunk_count}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">File Size</span>
                  <span className="font-mono">{(activeDocument.file_size / 1024).toFixed(1)} KB</span>
                </div>
                <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">Embeddings</span>
                  <span className="font-mono text-[11px] truncate max-w-[160px]">
                    {activeDocument.embedding_model}
                  </span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-[var(--text-muted)]">Status</span>
                  <span className="font-mono text-[var(--status-success)] uppercase">
                    {activeDocument.status}
                  </span>
                </div>
                {activeDocument.source_url && <div className="pt-2 border-t border-[var(--border-subtle)]">
                    <span className="text-[var(--text-muted)] block mb-1">Source URL</span>
                    <a
    href={activeDocument.source_url}
    target="_blank"
    rel="noreferrer"
    className="text-[var(--accent-primary)] underline break-all text-[11px]"
  >
                      {activeDocument.source_url}
                    </a>
                  </div>}
              </div>}
          </>}
      </div>
    </div>;
  return <>
      <aside className="hidden lg:block w-96 shrink-0 h-full">{panelContent}</aside>
      <div className="fixed inset-0 z-50 lg:hidden flex justify-end">
        <div className="fixed inset-0 bg-black/50" onClick={onClose} />
        <div className="relative w-96 max-w-[90vw] h-full z-10">{panelContent}</div>
      </div>
    </>;
};
