import { useEffect, useState, useRef } from "react";
import ReactMarkdown from "react-markdown";
import {
  Send,
  ShieldCheck,
  AlertTriangle,
  XCircle,
  Copy,
  Check,
  ThumbsUp,
  ThumbsDown,
  Download,
  PanelRightOpen,
  Paperclip,
  FileText,
  Menu,
  X,
  RefreshCw
} from "lucide-react";
import { api, classifyApiError } from "./services/api";
import { Sidebar } from "./components/Sidebar";
import { EvidenceInspector } from "./components/EvidenceInspector";
import { DocumentLibraryModal } from "./components/DocumentLibraryModal";
import { CitationModal } from "./components/CitationModal";
export function App() {
  const [darkMode, setDarkMode] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [selectedMsgIdx, setSelectedMsgIdx] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [errorBanner, setErrorBanner] = useState(null);
  const [copiedId, setCopiedId] = useState(null);
  const [docModalOpen, setDocModalOpen] = useState(false);
  const [suggestedQuestions, setSuggestedQuestions] = useState([]);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState(null);
  const [citationState, setCitationState] = useState({ open: false, page: 1, chunk: null });
  const chatEndRef = useRef(null);
  const textareaRef = useRef(null);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    document.documentElement.style.colorScheme = darkMode ? "dark" : "light";
    localStorage.setItem("vericlause_theme", darkMode ? "dark" : "light");
  }, [darkMode]);
  const refreshAll = async () => {
    try {
      const [status, docs, convs] = await Promise.all([
        api.getStatus(),
        api.listDocuments(),
        api.listConversations(searchQuery || void 0)
      ]);
      setSystemStatus(status);
      setDocuments(docs);
      setConversations(convs);
    } catch {
      setErrorBanner("Unable to reach VeriClause AI backend on port 8000.");
    }
  };
  useEffect(() => {
    refreshAll();
  }, [searchQuery]);
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, asking]);
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  }, [question]);
  const activeDocument = systemStatus?.active_document || documents.find((d) => d.is_active) || null;
  const loadSuggestions = async (docId, refresh = false) => {
    setSuggestionsLoading(true);
    setSuggestionsError(null);
    if (refresh) {
      setSuggestedQuestions([]);
    }
    try {
      const res = await api.getSuggestedQuestions(docId, refresh);
      if (res.document_id === docId) {
        setSuggestedQuestions(res.questions);
      }
    } catch {
      setSuggestionsError("Suggestions are temporarily unavailable. You can still ask a question.");
      setSuggestedQuestions([]);
    } finally {
      setSuggestionsLoading(false);
    }
  };
  useEffect(() => {
    if (!activeDocument?.id) {
      setSuggestedQuestions([]);
      setSuggestionsError(null);
      return;
    }
    let cancelled = false;
    setSuggestionsLoading(true);
    setSuggestionsError(null);
    setSuggestedQuestions([]);
    api.getSuggestedQuestions(activeDocument.id, false).then((res) => {
      if (!cancelled && res.document_id === activeDocument.id) {
        setSuggestedQuestions(res.questions);
      }
    }).catch(() => {
      if (!cancelled) {
        setSuggestionsError(
          "Suggestions are temporarily unavailable. You can still ask a question."
        );
        setSuggestedQuestions([]);
      }
    }).finally(() => {
      if (!cancelled) setSuggestionsLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [activeDocument?.id, activeDocument?.content_hash]);
  const inspectedMessage = selectedMsgIdx !== null && messages[selectedMsgIdx] ? messages[selectedMsgIdx] : messages.length > 0 ? messages[messages.length - 1] : null;
  const handleSelectConversation = async (id) => {
    setErrorBanner(null);
    setActiveConvId(id);
    const data = await api.getConversation(id);
    setMessages(data.messages);
    setSelectedMsgIdx(data.messages.length > 0 ? data.messages.length - 1 : null);
    if (data.conversation?.document_id && data.conversation.document_id !== activeDocument?.id) {
      try {
        await api.activateDocument(data.conversation.document_id);
        await refreshAll();
      } catch {
      }
    }
  };
  const handleNewConversation = () => {
    setActiveConvId(null);
    setMessages([]);
    setSelectedMsgIdx(null);
    setErrorBanner(null);
  };
  const handleDeleteConversation = async (id) => {
    await api.deleteConversation(id);
    if (activeConvId === id) {
      handleNewConversation();
    }
    await refreshAll();
  };
  const handleAsk = async (customQ) => {
    const q = (customQ ?? question).trim();
    if (!q || asking || !activeDocument) return;
    setErrorBanner(null);
    setAsking(true);
    try {
      const res = await api.askQuestion(q, activeDocument.id, activeConvId || void 0);
      if (res.verification_status === "ERROR" || res.answerability_status === "ERROR") {
        setErrorBanner(res.error || "The AI service could not process your question. Please retry.");
        return;
      }
      if (!customQ) setQuestion("");
      setActiveConvId(res.conversation_id);
      setMessages((prev) => {
        const next = [...prev, res];
        setSelectedMsgIdx(next.length - 1);
        return next;
      });
      refreshAll().catch(() => {
      });
    } catch (err) {
      const classified = classifyApiError(err);
      setErrorBanner(classified.message);
    } finally {
      setAsking(false);
    }
  };
  const handleCopy = (id, text) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };
  const handleExportMarkdown = () => {
    if (messages.length === 0) return;
    const md = messages.map((m) => {
      const cites = m.source_citations.map(
        (c) => `- [Page ${c.page_number}${c.section_name ? `, ${c.section_name}` : ""}]: ${c.excerpt}`
      ).join("\n");
      const agents = m.agent_conversation.map(
        (a2) => `**[${a2.agent} \xB7 Round ${a2.round_number}]** ${a2.verdict ? `(${a2.verdict})` : ""}
${a2.content}`
      ).join("\n\n");
      return `## Question
${m.question}

### Final Answer (${m.verification_status})
${m.final_answer}

### Sources
${cites || "None"}

### Agent Verification Trail
${agents}

---`;
    }).join("\n\n");
    const blob = new Blob([md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `vericlause-inquiry-${activeConvId || "export"}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };
  const openCitation = (pageNumber, chunkId) => {
    const chunk = inspectedMessage?.retrieved_evidence.find((c) => c.chunk_id === chunkId) || inspectedMessage?.retrieved_evidence.find((c) => c.page_number === pageNumber) || null;
    setCitationState({ open: true, page: pageNumber, chunk });
  };
  const composerElement = <div className="w-full max-w-3xl mx-auto">
      <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] shadow-sm focus-within:border-[var(--accent-primary)] transition-colors">
        {
    /* Active Document Bar */
  }
        <div className="px-3.5 py-2 border-b border-[var(--border-subtle)] flex items-center justify-between text-[12px]">
          <button
    onClick={() => setDocModalOpen(true)}
    className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-primary)] truncate"
  >
            <FileText size={13} className="text-[var(--accent-primary)] shrink-0" />
            {activeDocument ? <span className="truncate">
                <strong className="font-medium text-[var(--text-primary)]">
                  {activeDocument.original_filename}
                </strong>{" "}
                <span className="font-mono text-[11px] text-[var(--text-muted)]">
                  ({activeDocument.page_count}p · {activeDocument.chunk_count} chunks)
                </span>
              </span> : <span>No active policy PDF — click to upload</span>}
          </button>
          {question.trim() && <button
    onClick={() => setQuestion("")}
    aria-label="Clear question"
    className="text-[var(--text-muted)] hover:text-[var(--text-primary)] p-0.5"
  >
              <X size={13} />
            </button>}
        </div>

        {
    /* Textarea */
  }
        <div className="px-3.5 py-2.5 flex items-end gap-2">
          <button
    onClick={() => setDocModalOpen(true)}
    title="Attach or switch policy PDF"
    aria-label="Attach or switch policy PDF"
    className="p-2 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors shrink-0"
  >
            <Paperclip size={16} />
          </button>

          <textarea
    ref={textareaRef}
    rows={1}
    value={question}
    disabled={!activeDocument || asking}
    onChange={(e) => setQuestion(e.target.value)}
    onKeyDown={(e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleAsk();
      }
    }}
    placeholder={activeDocument ? "Ask a question about this document..." : "Upload a 3\u20135 page PDF to begin..."}
    aria-label="Policy question input"
    className="flex-1 resize-none bg-transparent py-1.5 text-[15px] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none disabled:opacity-50"
  />

          <button
    disabled={!activeDocument || !question.trim() || asking}
    onClick={() => handleAsk()}
    aria-label="Send question"
    className="px-3.5 py-2 rounded-md bg-[var(--accent-primary)] text-[var(--accent-primary-text)] text-[13px] font-medium hover:opacity-90 disabled:opacity-40 transition-opacity flex items-center gap-1.5 shrink-0"
  >
            <Send size={14} />
            <span className="hidden sm:inline">Ask</span>
          </button>
        </div>
      </div>
      <div className="mt-1.5 px-1 flex items-center justify-between text-[11px] text-[var(--text-muted)]">
        <span>Enter to send · Shift + Enter for new line</span>
        <span>Document-grounded · Dual-agent verified</span>
      </div>
    </div>;
  return <div className="h-screen w-screen flex overflow-hidden bg-[var(--bg-main)] text-[var(--text-primary)]">
      {
    /* Left Navigation Rail */
  }
      <Sidebar
    collapsed={sidebarCollapsed}
    mobileOpen={mobileNavOpen}
    onCloseMobile={() => setMobileNavOpen(false)}
    onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
    darkMode={darkMode}
    onToggleDarkMode={() => setDarkMode(!darkMode)}
    conversations={conversations}
    activeConversationId={activeConvId}
    searchQuery={searchQuery}
    onSearchChange={setSearchQuery}
    onNewConversation={handleNewConversation}
    onSelectConversation={handleSelectConversation}
    onDeleteConversation={handleDeleteConversation}
    onOpenDocuments={() => setDocModalOpen(true)}
    onOpenInspector={() => setInspectorOpen(true)}
    onRefreshStatus={() => api.getStatus(true).then(setSystemStatus)}
    systemStatus={systemStatus}
  />

      {
    /* Main Workspace */
  }
      <main className="flex-1 flex flex-col min-w-0 h-full">
        {
    /* Top Bar */
  }
        <header className="h-14 px-4 sm:px-6 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <button
    onClick={() => setMobileNavOpen(true)}
    aria-label="Open navigation"
    className="md:hidden p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)]"
  >
              <Menu size={18} />
            </button>
            <span className="text-[13px] font-medium text-[var(--text-secondary)] truncate">
              {activeDocument ? activeDocument.original_filename : "Policy Workspace"}
            </span>
          </div>

          <div className="flex items-center gap-2">
            {messages.length > 0 && <button
    onClick={handleExportMarkdown}
    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] text-[12px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors"
  >
                <Download size={13} />
                <span className="hidden sm:inline">Export</span>
              </button>}
            {!inspectorOpen && <button
    onClick={() => setInspectorOpen(true)}
    title="Open Evidence Inspector"
    aria-label="Open Evidence Inspector"
    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] text-[12px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors"
  >
                <PanelRightOpen size={14} />
                <span className="hidden sm:inline">Inspector</span>
              </button>}
          </div>
        </header>

        {
    /* Error Banner */
  }
        {errorBanner && <div className="mx-4 sm:mx-6 mt-3 px-4 py-2.5 rounded-lg bg-[var(--status-error)]/10 border border-[var(--status-error)]/30 text-[var(--status-error)] text-[13px] flex items-center justify-between">
            <span>{errorBanner}</span>
            <button onClick={() => setErrorBanner(null)} className="underline ml-3 text-[12px]">
              Dismiss
            </button>
          </div>}

        {
    /* Editorial Welcome or Active Conversation */
  }
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-8">
          {messages.length === 0 ? <div className="max-w-3xl mx-auto pt-6 sm:pt-12 space-y-8">
              <div className="space-y-3">
                <h1
    className="text-[30px] sm:text-[36px] font-semibold leading-tight text-[var(--text-primary)]"
    style={{ fontFamily: "var(--font-heading)" }}
  >
                  Clarity in every clause.
                </h1>
                <p className="text-[16px] text-[var(--text-secondary)] max-w-xl">
                  Explore your policies with evidence-backed answers.
                </p>
              </div>

              {composerElement}

              {activeDocument ? <div className="space-y-2.5 pt-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-[13px] font-medium text-[var(--text-primary)]">
                        Explore this document
                      </div>
                      <div className="text-[12px] text-[var(--text-muted)]">
                        Suggested questions based on your uploaded document.
                      </div>
                    </div>
                    <button
    disabled={suggestionsLoading}
    onClick={() => loadSuggestions(activeDocument.id, true)}
    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] text-[12px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] disabled:opacity-50 transition-colors"
  >
                      <RefreshCw size={12} className={suggestionsLoading ? "animate-spin" : ""} />
                      <span>Refresh Suggestions</span>
                    </button>
                  </div>

                  {suggestionsLoading ? <div className="px-4 py-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[13px] text-[var(--text-muted)] font-mono">
                      Analysing your document to generate relevant questions...
                    </div> : suggestionsError ? <div className="px-4 py-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[13px] text-[var(--text-secondary)]">
                      {suggestionsError}
                    </div> : suggestedQuestions.length === 0 ? <div className="px-4 py-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[13px] text-[var(--text-muted)]">
                      No validated suggestions available for this document yet.
                    </div> : <div className="divide-y divide-[var(--border-subtle)] border border-[var(--border-subtle)] rounded-lg bg-[var(--bg-surface)]">
                      {suggestedQuestions.map((item, idx) => <button
    key={idx}
    onClick={() => handleAsk(item.question)}
    className="w-full text-left px-4 py-3 text-[13px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)]/50 transition-colors flex items-center justify-between gap-3"
  >
                          <span>{item.question}</span>
                          {item.supporting_pages.length > 0 && <span className="font-mono text-[11px] text-[var(--text-muted)] shrink-0">
                              p.{item.supporting_pages.join(",")}
                            </span>}
                        </button>)}
                    </div>}
                </div> : <div className="space-y-2 pt-2">
                  <div className="text-[13px] text-[var(--text-muted)]">
                    Upload a document to receive relevant question suggestions.
                  </div>
                  <div className="flex flex-wrap items-center gap-6 text-[13px] text-[var(--text-muted)]">
                    <span>Document-grounded answers</span>
                    <span>·</span>
                    <span>Source transparency</span>
                    <span>·</span>
                    <span>Dual-agent verification</span>
                  </div>
                </div>}
            </div> : <div className="max-w-3xl mx-auto space-y-8">
              {messages.map((msg, idx) => <article
    key={msg.message_id}
    onClick={() => setSelectedMsgIdx(idx)}
    className={`space-y-4 pb-6 border-b border-[var(--border-subtle)] last:border-b-0 transition-opacity ${selectedMsgIdx === idx ? "opacity-100" : "opacity-90 hover:opacity-100"}`}
  >
                  {
    /* User Question — subtle elevated surface */
  }
                  <div className="px-4 py-3 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)]">
                    <div className="text-[11px] font-mono text-[var(--text-muted)] mb-1">
                      Inquiry
                    </div>
                    <div className="text-[15px] font-medium text-[var(--text-primary)]">
                      {msg.question}
                    </div>
                  </div>

                  {
    /* AI Answer — document-like reading format */
  }
                  <div className="pl-1 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        {msg.verification_status === "VERIFIED" ? <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[var(--status-success)]">
                            <ShieldCheck size={14} /> Verified
                          </span> : msg.verification_status === "ABSTAINED" ? <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[var(--status-warning)]">
                            <AlertTriangle size={14} /> Unavailable in Policy
                          </span> : <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[var(--status-error)]">
                            <XCircle size={14} /> {msg.verification_status}
                          </span>}
                        <span className="font-mono text-[11px] text-[var(--text-muted)]">
                          {msg.revision_count} revision{msg.revision_count === 1 ? "" : "s"}
                        </span>
                      </div>

                      <div className="flex items-center gap-1">
                        <button
    onClick={(e) => {
      e.stopPropagation();
      handleCopy(msg.message_id, msg.final_answer);
    }}
    title="Copy answer"
    aria-label="Copy answer"
    className="p-1.5 rounded hover:bg-[var(--bg-interactive)] text-[var(--text-muted)] hover:text-[var(--text-primary)]"
  >
                          {copiedId === msg.message_id ? <Check size={13} /> : <Copy size={13} />}
                        </button>
                        <button
    onClick={(e) => {
      e.stopPropagation();
      api.submitFeedback(msg.message_id, "helpful");
    }}
    title="Helpful"
    aria-label="Mark helpful"
    className="p-1.5 rounded hover:bg-[var(--bg-interactive)] text-[var(--text-muted)] hover:text-[var(--status-success)]"
  >
                          <ThumbsUp size={13} />
                        </button>
                        <button
    onClick={(e) => {
      e.stopPropagation();
      api.submitFeedback(msg.message_id, "unhelpful");
    }}
    title="Unhelpful"
    aria-label="Mark unhelpful"
    className="p-1.5 rounded hover:bg-[var(--bg-interactive)] text-[var(--text-muted)] hover:text-[var(--status-error)]"
  >
                          <ThumbsDown size={13} />
                        </button>
                      </div>
                    </div>

                    <div className="prose prose-sm dark:prose-invert max-w-none text-[15px] leading-relaxed text-[var(--text-primary)]">
                      <ReactMarkdown>{msg.final_answer}</ReactMarkdown>
                    </div>
                    {msg.error && <div className="text-[12px] font-mono text-[var(--status-error)] bg-[var(--status-error)]/10 px-3 py-2 rounded border border-[var(--status-error)]/25 flex items-center justify-between gap-3">
                        <span>{msg.error}</span>
                        <button
    onClick={(e) => {
      e.stopPropagation();
      handleAsk(msg.question);
    }}
    className="px-2.5 py-1 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[var(--text-primary)] hover:border-[var(--accent-primary)] shrink-0"
  >
                          Retry
                        </button>
                      </div>}

                    {msg.source_citations.length > 0 && <div className="pt-1 flex flex-wrap gap-2">
                        {msg.source_citations.map((cite) => <button
    key={cite.chunk_id}
    onClick={(e) => {
      e.stopPropagation();
      openCitation(cite.page_number, cite.chunk_id);
    }}
    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[12px] font-mono text-[var(--accent-primary)] hover:border-[var(--accent-primary)] transition-colors"
  >
                            [Page {cite.page_number}
                            {cite.section_name ? `, ${cite.section_name}` : ""}]
                          </button>)}
                      </div>}
                  </div>
                </article>)}

              {asking && <div className="py-4 text-[13px] font-mono text-[var(--text-muted)]">
                  Retrieving top 3 excerpts → Answerer drafting → Checker verifying claims...
                </div>}
              <div ref={chatEndRef} />
            </div>}
        </div>

        {
    /* Bottom Floating Composer when in active conversation */
  }
        {messages.length > 0 && <div className="px-4 sm:px-6 pb-4 pt-2 bg-[var(--bg-main)] shrink-0">
            {composerElement}
          </div>}
      </main>

      {
    /* Right Contextual Inspector */
  }
      <EvidenceInspector
    message={inspectedMessage}
    activeDocument={activeDocument}
    open={inspectorOpen}
    onClose={() => setInspectorOpen(false)}
    onSelectCitation={(page, chunkId) => openCitation(page, chunkId)}
  />

      {
    /* Modals */
  }
      <DocumentLibraryModal
    isOpen={docModalOpen}
    onClose={() => setDocModalOpen(false)}
    documents={documents}
    onRefresh={refreshAll}
  />

      <CitationModal
    isOpen={citationState.open}
    onClose={() => setCitationState((s) => ({ ...s, open: false }))}
    documentId={activeDocument?.id || null}
    documentName={activeDocument?.original_filename}
    pageNumber={citationState.page}
    chunk={citationState.chunk}
  />
    </div>;
}
export default App;
