export const Logo = ({ collapsed = false }) => {
  return <div className="flex items-center gap-2.5 select-none">
      <div
    className="w-7 h-7 rounded-md flex items-center justify-center shrink-0 border border-[var(--border-subtle)] bg-[var(--bg-elevated)]"
    aria-hidden="true"
  >
        <svg
    width="15"
    height="15"
    viewBox="0 0 24 24"
    fill="none"
    stroke="var(--accent-primary)"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="m9 12 2 2 4-4" stroke="var(--accent-secondary)" strokeWidth="2.2" />
        </svg>
      </div>
      {!collapsed && <div className="flex flex-col leading-none">
          <span
    className="font-semibold text-[14px] tracking-tight text-[var(--text-primary)]"
    style={{ fontFamily: "var(--font-heading)" }}
  >
            VeriClause
          </span>
          <span className="text-[10px] text-[var(--text-muted)] mt-0.5">
            Policy Intelligence
          </span>
        </div>}
    </div>;
};
