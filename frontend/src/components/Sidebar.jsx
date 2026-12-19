import {
  FileText,
  Plus,
  Search,
  Sun,
  Moon,
  Trash2,
  PanelLeftClose,
  PanelLeftOpen,
  ShieldCheck,
  MessageSquare,
  X
} from "lucide-react";
import { Logo } from "./Logo";
export const Sidebar = ({
  collapsed,
  mobileOpen,
  onCloseMobile,
  onToggleCollapse,
  darkMode,
  onToggleDarkMode,
  conversations,
  activeConversationId,
  searchQuery,
  onSearchChange,
  onNewConversation,
  onSelectConversation,
  onDeleteConversation,
  onOpenDocuments,
  onOpenInspector,
  onRefreshStatus,
  systemStatus
}) => {
  const navContent = <div className="flex flex-col h-full glass-sidebar text-[var(--text-primary)] select-none">
      {
    /* Header */
  }
      <div className="h-16 px-4 flex items-center justify-between border-b border-[var(--border)]/60 shrink-0">
        <Logo collapsed={collapsed} />
        <div className="flex items-center gap-1">
          <button
    onClick={onToggleCollapse}
    title={collapsed ? "Expand navigation" : "Collapse navigation"}
    aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
    className="hidden md:flex p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors"
  >
            {collapsed ? <PanelLeftOpen size={15} /> : <PanelLeftClose size={15} />}
          </button>
          <button
    onClick={onCloseMobile}
    aria-label="Close navigation"
    className="md:hidden p-1.5 rounded-md text-[var(--text-muted)] hover:text-[var(--text-primary)]"
  >
            <X size={16} />
          </button>
        </div>
      </div>

      {
    /* Primary Navigation */
  }
      <div className="p-2.5 space-y-1">
        <button
    onClick={() => {
      onNewConversation();
      onCloseMobile();
    }}
    title="New conversation"
    className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] font-medium transition-colors bg-[var(--accent-primary)] text-[var(--accent-primary-text)] hover:opacity-90 ${collapsed ? "justify-center" : ""}`}
  >
          <Plus size={15} className="shrink-0" />
          {!collapsed && <span>New Inquiry</span>}
        </button>

        <button
    onClick={() => {
      onOpenDocuments();
      onCloseMobile();
    }}
    title="Document Library"
    className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors ${collapsed ? "justify-center" : ""}`}
  >
          <FileText size={15} className="shrink-0" />
          {!collapsed && <span>Document Library</span>}
        </button>

        <button
    onClick={() => {
      onOpenInspector();
      onCloseMobile();
    }}
    title="Verification Activity"
    className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors ${collapsed ? "justify-center" : ""}`}
  >
          <ShieldCheck size={15} className="shrink-0" />
          {!collapsed && <span>Verification Trail</span>}
        </button>
      </div>

      {
    /* Search */
  }
      {!collapsed && <div className="px-2.5 pb-2">
          <div className="relative">
            <Search
    size={13}
    className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)]"
  />
            <input
    type="text"
    value={searchQuery}
    onChange={(e) => onSearchChange(e.target.value)}
    placeholder="Filter history..."
    aria-label="Filter conversation history"
    className="w-full pl-8 pr-2.5 py-1.5 text-[12px] rounded-md border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--accent-primary)] transition-colors"
  />
          </div>
        </div>}

      {
    /* Conversation History */
  }
      <div className="flex-1 overflow-y-auto px-2 py-1 space-y-0.5">
        {!collapsed && <div className="px-2 py-1.5 text-[11px] font-medium text-[var(--text-muted)]">
            Recent Inquiries
          </div>}
        {!collapsed && conversations.length === 0 && <div className="px-3 py-6 text-[12px] text-[var(--text-muted)] text-center">
            No saved inquiries yet.
          </div>}
        {!collapsed && conversations.map((conv) => {
    const active = conv.id === activeConversationId;
    return <div
      key={conv.id}
      onClick={() => {
        onSelectConversation(conv.id);
        onCloseMobile();
      }}
      className={`group flex items-center justify-between px-2.5 py-2 rounded-md cursor-pointer text-[13px] transition-colors border-l-2 ${active ? "border-[var(--accent-primary)] bg-[var(--bg-interactive)] text-[var(--text-primary)] font-medium" : "border-transparent text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"}`}
    >
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <MessageSquare size={13} className="shrink-0 text-[var(--text-muted)]" />
                  <div className="truncate">
                    <div className="truncate">{conv.title}</div>
                  </div>
                </div>
                <button
      onClick={(e) => {
        e.stopPropagation();
        onDeleteConversation(conv.id);
      }}
      title="Delete inquiry"
      aria-label={`Delete ${conv.title}`}
      className="opacity-0 group-hover:opacity-100 p-1 rounded text-[var(--text-muted)] hover:text-[var(--status-error)] transition-opacity"
    >
                  <Trash2 size={13} />
                </button>
              </div>;
  })}
      </div>

      {
    /* Footer: System Status & Theme */
  }
      <div className="p-2.5 border-t border-[var(--border-subtle)] space-y-2 shrink-0">
        {!collapsed && systemStatus && <div
    className="px-2.5 py-2 rounded-md bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[11px] space-y-1.5"
    title={systemStatus.llm_status_message}
  >
            <div className="flex items-center justify-between">
              <span className="text-[var(--text-secondary)]">Engine</span>
              <span className="flex items-center gap-1.5 font-mono text-[11px]">
                <span
    className={`w-1.5 h-1.5 rounded-full ${systemStatus.llm_status === "connected" ? "bg-[var(--status-success)]" : systemStatus.llm_status === "auth_failed" || systemStatus.llm_status === "provider_error" ? "bg-[var(--status-error)]" : "bg-[var(--status-warning)]"}`}
  />
                {systemStatus.llm_status === "connected" ? "Connected" : systemStatus.llm_status === "auth_failed" ? "Auth Failed" : systemStatus.llm_status === "api_key_missing" ? "Key Missing" : systemStatus.llm_status === "rate_limited" ? "Rate Limited" : systemStatus.llm_status === "model_unavailable" ? "Model Error" : "Unavailable"}
              </span>
            </div>
            {systemStatus.llm_status !== "connected" && <button
    onClick={onRefreshStatus}
    className="w-full py-1 rounded text-[11px] font-medium border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors"
  >
                Retry Connection
              </button>}
          </div>}

        <button
    onClick={onToggleDarkMode}
    title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
    className={`w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] text-[12px] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-interactive)] transition-colors ${collapsed ? "justify-center" : ""}`}
  >
          {darkMode ? <Sun size={14} /> : <Moon size={14} />}
          {!collapsed && <span>{darkMode ? "Light Theme" : "Midnight Jade"}</span>}
        </button>
      </div>
    </div>;
  return <>
      {
    /* Desktop Rail */
  }
      <aside
    className={`hidden md:block shrink-0 transition-all duration-200 ${collapsed ? "w-16" : "w-64"}`}
  >
        {navContent}
      </aside>

      {
    /* Mobile Drawer */
  }
      {mobileOpen && <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={onCloseMobile} />
          <div className="relative w-68 max-w-[85vw] h-full z-10">{navContent}</div>
        </div>}
    </>;
};
